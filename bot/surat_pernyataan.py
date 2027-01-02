"""Upload Surat Pernyataan (Kak Intan 17 Des 2026) - dipanggil eksekutor_pengajuan.py.

Halaman admin cabang & admin pusat menulis perbarui/surat_<acak>:
  srt_baca   {cabang, berkas {id, nama}}          -> PDF diunduh, dibaca (OCR), dicocokkan ke Accurate. Belum menulis apa pun.
  srt_simpan {cabang, md5, isi, pelanggan, oleh}  -> 5 tahap: arsip, rekap, master_sheet, master_excel, catatan.
  srt_daftar {cabang}                             -> surat yang tahapnya belum selesai.
17 Des 2026 (Kogja: "submit saja dulu biar ai mengolah", "bisa pdf atau foto"):
  srt_antre  {cabang, berkas}  -> berkas disimpan di PC lalu langsung dijawab; OCR & pencocokan jalan di belakang (utas _kerja),
                                  halaman boleh ditutup. srt_hasil {md5} -> hasil bacanya. srt_buang {md5} -> batal sebelum disimpan.
30 Des 2026: arsip Drive per jenis - CAP SAJA / TTD SAJA ke subfolder "CAP TTD SAJA", CAP + TTD ke "DONE REKAP EXCEL" (FOLDER_CAP).
PDF dari komputer dibaca dari teksnya (tanpa OCR); scan & foto lewat OCR.
Tiap tahap yang berhasil dicatat per isi PDF (md5) di skrip/log/surat_pernyataan/, jadi Coba Lagi hanya meneruskan sisanya.
Cabang selalu diperiksa dari HALAMAN pengirim (kunci halaman), bukan dari isian. Folder tujuan dicek ID Drive-nya.
"""
import base64
import datetime
import difflib
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from xml.sax.saxutils import escape

GIO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIMPAN = os.path.join(GIO, "skrip", "log", "surat_pernyataan")
INDUK = r"G:\Shared drives\1. DOKUMEN INVOICE SVARNA ALL CABANG"
AWAL_AKAR = "SURAT KETERANGAN IDENTITAS TOKO"   # nama foldernya berakhiran karakter khusus, jadi dicari lewat awalannya
# kode -> (jalur, ID folder Drive dari permintaan Kak Intan)
FOLDER = {"JKT": (r"JAKARTA\SURAT PERNYATAAN TOKO", "1nUDTj94Vf46pNrReVv0CRhP7DGZX-IG1"),
          "BDG": (r"BANDUNG\SURAT KETERANGAN TOKO", "1QaDsYIHk7sonTd3nI_mIFVs5M3UArWTV"),
          "PLB": (r"PALEMBANG", "1MyRoCyTVqBRH6L0oSZfp4ooqo_LPkl58"),
          "MDN": (r"MEDAN\SURAT PERNYATAAN TOKO", "1k4BoFyysG-T5WKa1XXge67BNIQ506j8d"),
          "SMD": (r"SAMARINDA\SURAT KETERANGAN TOKO", "1B_egVgx2ooW3OjtNCeiiOQz_HJspDZKd"),
          "SBY": (r"GRESIK\TOKO", "1zcQVrzejK6bkkRQ38flvh1q45-Tt-jhw"),
          "LPG": (r"LAMPUNG\SURAT PERNYATAAN TOKO", "1ENFWYYZUT0Y-fHJgJ0i6S-mCX40jjusW"),
          "UPG": (r"MAKASSAR\PERNYATAAN TOKO", "14-TtKe4OqTMFY6eyi_upZCUSD_Al1gj7")}
# 30 Des 2026 (Kak Intan): "upload surat sesuai jenisnya ya kalau cap saja atau ttd saja masuk ke link itu, kalau ada cap+ttd
# masuk ke link satunya". Subfolder di dalam folder cabang di atas: (nama, ID Drive) untuk "saja" (CAP SAJA / TTD SAJA) dan
# "lengkap" (CAP + TTD). TIDAK ADA CAP & TTD -> subfolder BUTUH KONFIRMASI (FOLDER_KONFIRMASI).
FOLDER_CAP = {"BDG": {"saja": ("CAP TTD SAJA", "1KlNikKHd7y2qHTR4dFY65lr5auKJMaB2"), "lengkap": ("DONE REKAP EXCEL", "1fYRnkR3_yquukOq1DCvTWetO-PG74JYs")},
              "SBY": {"saja": ("CAP TTD SAJA", "18ilexmLcQw4dkJ__zgAhHEDznq5psNJ8"), "lengkap": ("DONE REKAP EXCEL", "1d0zUSey0LZF539nm5sILzNC8j0lbl7dO")},
              "JKT": {"saja": ("CAP TTD SAJA", "1dGy_6P8VYQIo5bKLMaXjt3ktmq3L1awu"), "lengkap": ("DONE REKAP EXCEL", "1cToeckvBbTch6WvQjHFZTNxKdF9AtXYP")},
              "LPG": {"saja": ("CAP TTD SAJA", "1emdVuXWiS3mY1uARqCmtXSqQgy5-_BeH"), "lengkap": ("DONE REKAP EXCEL", "17AfH24TooRVao4njx-gNM5RmH7GT583M")},
              "UPG": {"saja": ("CAP TTD SAJA", "1IwAPFtPRS0CDm18uu6BBodacSd9r_GJL"), "lengkap": ("DONE REKAP EXCEL", "1qy7_xnTLWTIksoATpzq7qriT1qYCczhw")},
              "MDN": {"saja": ("CAP TTD SAJA", "1Z39uMNWGZ8kGKXymgTlrZ-FL0dnWNuzs"), "lengkap": ("DONE REKAP EXCEL", "1A_AeLTDLxqBg5D9csZqG8hBYv-77GlrY")},
              "PLB": {"saja": ("CAP TTD SAJA", "1jFA4y_uuCyjoxdLIs8O3dHh0f5KXuQeO"), "lengkap": ("DONE REKAP EXCEL", "1_CaV0jVfg6dx2I78vrOTBKioLo2rnxiH")},
              "SMD": {"saja": ("CAP TTD SAJA", "1FLPtFRcMwCOyM4ec-HCF-qlXk0Hk5U82"), "lengkap": ("DONE REKAP EXCEL", "17yXeREGy5Qqn7izLBTH-TLDu_x-DJopi")}}
JENIS_CAP = {"CAP SAJA": "saja", "TTD SAJA": "saja", "CAP + TTD": "lengkap"}
# 30 Des 2026 (Kak Intan): "kamu buat satu lagi folder BUTUH KONFIRMASI saja, dan seterusnya untuk status tidak ada cap & ttd
# masukkan ke folder tersebut" - subfolder di folder cabang (ID folder cabang sudah dicek), dibuat kalau belum ada.
FOLDER_KONFIRMASI = "BUTUH KONFIRMASI"
MASTER = r"G:\Shared drives\AI BERSAMA\MIMINRAN\master print surat.xlsm"
MASTER_ID = "1fW5hRR8rfPsEoPL9e_mN5cZ0oda89UP-"
LEMBAR = "data pelanggan blm ada surat"
CAP = {"CAP + TTD": "surat cap+ttd", "CAP SAJA": "surat cap saja", "TTD SAJA": "surat ttd saja", "TIDAK ADA CAP & TTD": None}
TAHAP = ("arsip", "rekap", "master_sheet", "master_excel", "catatan")
BULAN = ["JAN", "FEB", "MAR", "APR", "MEI", "JUN", "JUL", "AGU", "SEP", "OKT", "NOV", "DES"]


class Gagal(RuntimeError):
    """pesan untuk admin"""


class Tunggu(Gagal):
    """tahap belum bisa dikerjakan (menunggu akun / sambungan)"""


def rapat(s):
    return re.sub(r"[^A-Z0-9]", "", str(s or "").upper())


def digit(s):
    return re.sub(r"\D", "", str(s or ""))


def bersih(s, n=160):
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f]", " ", str(s or ""))).strip()[:n]


def id_drive(p):
    try:
        with open(p + ":user.drive.id", encoding="utf-8") as f:
            x = f.read().strip()
    except OSError:
        return ""
    return x if re.fullmatch(r"[\w-]{20,}", x) and not x.startswith("local") else ""


def tautan(i):
    return "https://drive.google.com/file/d/%s/view" % i


# ---------------- catatan per surat ----------------
def berkas_catat(md5):
    if not re.fullmatch(r"[0-9a-f]{32}", str(md5 or "")):
        raise Gagal("Surat tidak dikenal. Unggah ulang PDF-nya.")
    return os.path.join(SIMPAN, md5 + ".json")


def baca_catat(md5):
    try:
        with open(berkas_catat(md5), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def tulis_catat(s):
    os.makedirs(SIMPAN, exist_ok=True)
    p = berkas_catat(s["md5"])
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


# ---------------- baca PDF (proses terpisah: OCR berat / macet tidak mengganggu bot) ----------------
def _baris(r):
    out = []
    # foto agak miring: koordinat diluruskan menurut kemiringan baris-baris panjang
    sd = sorted(math.atan2(k[1][1] - k[0][1], k[1][0] - k[0][0]) for k, t, _ in r or [] if len(t) >= 8 and k[1][0] - k[0][0] > 3 * abs(k[3][1] - k[0][1]))
    a = -sd[len(sd) // 2] if sd else 0
    c, s = math.cos(a), math.sin(a)
    for kotak, teks, _ in r or []:
        kotak = [(x * c - y * s, x * s + y * c) for x, y in kotak]
        xs, ys = [p[0] for p in kotak], [p[1] for p in kotak]
        out.append({"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys), "t": teks.strip()})
    return sorted(out, key=lambda b: (b["y0"], b["x0"]))


def _nilai(bs, i):
    """teks di kanan label, sebaris"""
    a = bs[i]
    h, yc = a["y1"] - a["y0"], (a["y0"] + a["y1"]) / 2
    xs = [b for j, b in enumerate(bs) if j != i and b["x0"] > a["x1"] - h * 0.5 and abs((b["y0"] + b["y1"]) / 2 - yc) < h * 0.75]
    return re.sub(r"^[\s:\uff1a;.]+", "", " ".join(b["t"] for b in sorted(xs, key=lambda b: b["x0"]))).strip()


def urai(bs):
    """hasil OCR satu halaman -> isian. Nomor tidak pernah ditebak: hanya diambil kalau seluruhnya angka."""
    h = {"toko": "", "wp": "", "nomor": "", "jenis": "", "tgl": ""}
    terang = next((b["y0"] for b in bs if "menerangkan" in b["t"].lower().replace(" ", "")), None)
    for i, b in enumerate(bs):
        m = re.match(r"^\s*(nama\s*toko|nama|nik|npwp)\s*(?:[:\uff1a]\s*(.*))?$", b["t"], re.I)
        if not m:
            continue
        k = re.sub(r"\s", "", m.group(1).lower())
        v = (m.group(2) or "").strip() or _nilai(bs, i)
        if k == "namatoko":
            h["toko"] = h["toko"] or v
        elif k == "nama" and terang is not None and b["y0"] > terang:
            h["wp"] = h["wp"] or v
        elif k in ("nik", "npwp") and v and not h["nomor"]:
            n = re.sub(r"[\s.\-]", "", v)
            if n.isdigit():
                h["nomor"], h["jenis"] = n, k.upper()
    semua = " ".join(b["t"] for b in bs)
    if not h["toko"]:
        m = re.search(r"digunakan\s*oleh\s*(.+?),?\s*untuk\s*pembelian", semua, re.I)
        h["toko"] = m.group(1).strip() if m else ""
    m = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](20\d{2})\b", semua)
    if m:
        h["tgl"] = "%s-%02d-%02d" % (m.group(3), int(m.group(2)), int(m.group(1)))
    else:
        m = re.search(r"\b(\d{1,2})\s*(jan|feb|mar|apr|mei|jun|jul|agu|sep|okt|nov|des)[a-z]*\s*(20\d{2})\b", semua, re.I)
        if m:
            h["tgl"] = "%s-%02d-%02d" % (m.group(3), BULAN.index(m.group(2).upper()) + 1, int(m.group(1)))
    try:
        if h["tgl"] and datetime.date.fromisoformat(h["tgl"]) > datetime.date.today():
            h["tgl"] = ""
    except ValueError:
        h["tgl"] = ""
    return h


def teks_pdf(doc):
    """PDF buatan komputer: isi dibaca dari teksnya, tepat dan seketika. None kalau suratnya scan / foto."""
    hal = []
    for n in range(min(len(doc), 8)):
        bs = []
        for b in doc[n].get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(s["text"] for s in l["spans"]).strip()
                if t:
                    x0, y0, x1, y1 = l["bbox"]
                    bs.append({"x0": x0, "x1": x1, "y0": y0, "y1": y1, "t": t})
        t = "".join(b["t"] for b in bs).lower().replace(" ", "")
        if "menerangkan" in t and "namatoko" in t:
            hal.append((n, sorted(bs, key=lambda b: (b["y0"], b["x0"]))))
    if not hal:
        return None
    n, bs = hal[0]
    return {**urai(bs), "halaman": len(doc), "surat": len(hal), "dikenali": True, "n": n, "digital": not doc[n].get_images() and not list(doc[n].annots() or [])}


def foto_ke_pdf(isi):
    """foto surat (JPG/PNG/WEBP) -> PDF satu halaman, tegak sesuai EXIF, sisi panjang maks 2200 px"""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(isi))).convert("RGB")
    im.thumbnail((2200, 2200))
    g = io.BytesIO()
    im.save(g, "PDF", resolution=200, quality=85)
    return g.getvalue()


def baca_cap(ptg, kotak):
    """18 Des 2026 (Kak Intan: "ini juga otomatis baca cap+ttd"): tebakan dari potongan bagian tanda tangan.
    Tinta BERWARNA (cap ungu/biru/merah, pulpen biru) dan coretan GELAP di luar tulisan cetak dihitung terpisah;
    garis lurus panjang (bingkai tabel) dibuang. Hasil: (pilihan atau "", ukuran) - "" = tidak yakin, admin memilih sendiri."""
    import numpy as np
    a = np.asarray(ptg.convert("RGB")).astype(np.int16)
    t, l = a.shape[:2]
    mx, mn = a.max(2), a.min(2)
    kertas = mx > 150
    if kertas.mean() < 0.5:        # bukan kertas terang (foto gelap / latar meja) -> tidak ditebak
        return "", {"kertas": round(float(kertas.mean()), 3)}
    # warna kertas disetarakan dulu (foto kekuningan / kebiruan), supaya cap yang pucat pun terhitung berwarna
    med = np.median(a[kertas].reshape(-1, 3), axis=0)
    an = np.clip(a * (255.0 / np.maximum(med, 1)), 0, 255)
    mxn, mnn = an.max(2), an.min(2)
    warna = (mxn - mnn > 38) & (mxn > 110)
    gelap = (mx < 105) & (mxn - mnn <= 38)
    luar = np.ones((t, l), bool)
    for x0, y0, x1, y1 in kotak:
        luar[max(0, int(y0) - 5):int(y1) + 5, max(0, int(x0) - 5):int(x1) + 5] = False
    for m in (gelap, warna):       # garis lurus panjang = bingkai, bukan tanda tangan
        m[m.sum(1) > l * 0.35, :] = False
        m[:, m.sum(0) > t * 0.35] = False
    # cap tidak dikurangi kotak tulisan: tulisan cetak hitam, sedangkan tulisan cap ikut terbaca OCR
    fw, fg = float(warna.sum()) / (t * l), float((gelap & luar).sum()) / (t * l)
    # ragam warna: cap + pulpen berwarna biasanya dua rona berbeda
    rona = 0
    if warna.sum() > 50:
        r, gg, b = (an[..., i][warna].astype(float) for i in range(3))
        h = (np.degrees(np.arctan2(np.sqrt(3) * (gg - b), 2 * r - gg - b)) % 360 // 60).astype(int)
        rona = int((np.bincount(h, minlength=6) > 0.2 * len(h)).sum())
    ada_w, ada_g = fw >= 0.002, fg >= 0.0012
    ukur = {"warna": round(fw, 4), "gelap": round(fg, 4), "rona": rona}
    if ada_w and (ada_g or rona >= 2):
        return "CAP + TTD", ukur
    if ada_g and fw < 0.0008:
        return "TTD SAJA", ukur
    if not ada_w and not ada_g and fw < 0.001 and fg < 0.0006:
        return "TIDAK ADA CAP & TTD", ukur
    return "", ukur                # berwarna satu rona saja (cap saja atau ttd pulpen biru) / samar -> admin memilih


def ocr_pdf(pdf):
    import warnings
    warnings.filterwarnings("ignore")
    import numpy as np
    import pymupdf
    from PIL import Image
    doc, hal = pymupdf.open(pdf), []
    if doc.needs_pass:
        return {"galat": "PDF dikunci kata sandi."}
    t = teks_pdf(doc)
    if t:
        n = t.pop("n")
        if t.pop("digital"):   # tidak ada gambar / coretan di halamannya -> pasti belum dicap & ditandatangani
            t["cap"] = "TIDAK ADA CAP & TTD"
        pg = doc[n]
        tahu = pg.search_for("Mengetahui")
        y = tahu[0].y0 if tahu else pg.rect.height * 0.55
        pm = pg.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False, clip=pymupdf.Rect(0, y, pg.rect.width, min(pg.rect.height, y + pg.rect.height * 0.33)))
        g = io.BytesIO()
        Image.frombytes("RGB", (pm.width, pm.height), pm.samples).save(g, "JPEG", quality=50)
        return {**t, "potret": "data:image/jpeg;base64," + base64.b64encode(g.getvalue()).decode()}
    from rapidocr_onnxruntime import RapidOCR
    o = RapidOCR()
    for n in range(min(len(doc), 4)):
        pg = doc[n]
        z = min(1700 / max(pg.rect.width, 1), 4)
        pm = pg.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
        im = Image.frombytes("RGB", (pm.width, pm.height), pm.samples)
        for putar in (0, 90, 270, 180):   # foto yang miring diputar sampai suratnya terbaca
            im2 = im.rotate(putar, expand=True) if putar else im
            bs = _baris(o(np.array(im2))[0])
            t = "".join(b["t"] for b in bs).lower().replace(" ", "")
            # arah benar = tulisannya mendatar dan "Menerangkan" ada di atas "Mengetahui"
            pjg = [b for b in bs if len(b["t"]) >= 8]
            ya = [next((b["y0"] for b in bs if w in b["t"].lower().replace(" ", "")), None) for w in ("menerangkan", "mengetahui")]
            tegak = sum(b["x1"] - b["x0"] > b["y1"] - b["y0"] for b in pjg) * 2 > len(pjg) and not (None not in ya and ya[0] > ya[1])
            nilai = 0 if not tegak else ("menerangkan" in t) * 3 + ("suratketerangan" in t or "suratpernyataan" in t) * 2 + ("namatoko" in t)
            hal.append((nilai, n, bs, im2))
            if nilai >= 3:
                break
    if not hal:
        return {"galat": "PDF tidak berisi halaman."}
    nilai, n, bs, im = max(hal, key=lambda x: (x[0], -x[1]))
    tahu = next((b for b in bs if "mengetahui" in b["t"].lower()), None)
    atas = int(tahu["y0"]) if tahu else int(im.height * 0.55)
    bawah = min(im.height, atas + int(im.height * 0.33))
    ptg = im.crop((0, atas, im.width, bawah))
    try:
        cap, ukur = baca_cap(ptg, [(b["x0"], b["y0"] - atas, b["x1"], b["y1"] - atas) for b in bs if b["y1"] > atas and b["y0"] < bawah])
    except Exception as e:  # noqa: BLE001
        cap, ukur = "", {"galat": str(e)[:80]}
    ptg.thumbnail((520, 420))
    g = io.BytesIO()
    ptg.save(g, "JPEG", quality=50)
    return {**urai(bs), "cap": cap, "cap_ukur": ukur, "cap_otomatis": bool(cap), "halaman": len(doc), "surat": sum(1 for x in hal if x[0] >= 3), "dikenali": nilai >= 3,
            "potret": "data:image/jpeg;base64," + base64.b64encode(g.getvalue()).decode()}


# ---------------- cocokkan ke Accurate ----------------
def baca_acc(B, jalur, isi):
    """kuota Accurate dipakai bergantian dengan bot lain (HTTP 429) -> pembacaan dicoba sampai 4 kali"""
    for n in range(4):
        try:
            return B.acc(jalur, isi)["d"]
        except B.Sibuk:
            if n == 3:
                raise
            time.sleep(2 + 2 * n)


def data_akun(B, cid):
    c = baca_acc(B, "customer/detail.do", {"id": str(int(cid))})

    def alamat(a):
        xs = (re.sub(r"\s+", " ", str(c.get(a + k) or "")).strip(" ,") for k in ("Street", "City", "Province", "ZipCode"))
        return ", ".join(t for t in xs if t)

    def nama(k):
        return ((c.get(k) or {}).get("name") or "") if isinstance(c.get(k), dict) else ""
    return {"id": c["id"], "nama": bersih(c.get("name")), "no": bersih(c.get("customerNo")), "cabang": c.get("customerBranchName") or "", "branch": c.get("branchId"),
            "wp_nama": bersih(c.get("wpName")), "wp_tipe": c.get("wpType") or "", "wp_nomor": digit(c.get("wpNumber") or c.get("npwpNo")),
            "limit": float(c.get("customerLimitAmountValue") or 0) if c.get("customerLimitAmount") else 0,
            "umur": int(c.get("customerLimitAgeValue") or 0) if c.get("customerLimitAge") else 0, "kategori": nama("category"),
            "diskon": nama("discountCategory"), "penjual": nama("defaultSalesman"), "alamat": alamat("bill") or alamat("ship"),
            "alamat_pajak": alamat("tax"), "notes": c.get("notes") or "", "nonaktif": bool(c.get("suspended"))}


def kecocokan(isi, a):
    n = digit(isi.get("nomor"))
    no = bool(n) and n == a["wp_nomor"]
    nm = bool(rapat(isi.get("toko"))) and rapat(isi.get("toko")) in (rapat(a["nama"]), rapat(a["no"]))
    if no and nm:
        return "NOMOR & NAMA SAMA"
    if no:
        return "NOMOR SAMA, NAMA TOKO BEDA"
    if nm:
        return "NAMA TOKO SAMA, NOMOR " + ("BEDA" if n else "TIDAK ADA DI SURAT")
    return "NOMOR & NAMA BEDA"


def kandidat(B, isi, cabs):
    """akun cabang itu saja: nomor identitas sama persis, atau nama toko mirip. Tiap akun dibaca terbaru dari Accurate."""
    skor, no, nm = {}, digit(isi.get("nomor")), rapat(isi.get("toko"))

    def mirip(a, b):
        return max(difflib.SequenceMatcher(None, nm, rapat(x)).ratio() for x in (a, b)) if nm else 0

    def catat(x):
        s = (2 if no and no in (digit(x.get("wpNumber")), digit(x.get("npwpNo"))) else 0) + mirip(x.get("name"), x.get("customerNo"))
        if s >= 0.72:
            skor[x["id"]] = max(s, skor.get(x["id"], 0))
    umum = {"TOKO", "ELEKTRONIK", "ELECTRONIC", "ELECTRONIK", "ELEKTRO"}
    kata = sorted(set(re.findall(r"[A-Z0-9]{4,}", str(isi.get("toko") or "").upper())) - umum, key=len, reverse=True)[:2]
    for cid, _ in cabs:
        for k in ([no] if len(no) >= 15 else []) + kata:
            for x in baca_acc(B, "customer/list.do", {"fields": "id,name,customerNo,wpNumber,npwpNo", "filter.suspended": "false", "sp.pageSize": "100",
                                                "filter.branchId": str(cid), "filter.keywords.op": "CONTAIN", "filter.keywords.val[0]": k}):
                catat(x)
    if nm:   # daftar toko lokal: menemukan nama yang spasinya hilang waktu dibaca
        try:
            with open(os.path.join(GIO, "dashboard", "data", "pelanggan_kredit.json"), encoding="utf-8") as f:
                kr = json.load(f)
        except (OSError, ValueError):
            kr = []
        nmcab = {c for _, c in cabs}
        xs = [(mirip(r.get("pelanggan"), r.get("no")), r["id"]) for r in kr
              if r.get("id") and nmcab & {t.strip() for t in str(r.get("cab") or "").upper().split(",")}]
        for s, i in sorted(xs, reverse=True)[:4]:
            if s >= 0.8:
                skor[i] = max(s, skor.get(i, 0))
    out, ids = [], {c for c, _ in cabs}
    for i in sorted(skor, key=skor.get, reverse=True)[:6]:
        a = data_akun(B, i)
        if a["branch"] in ids and not a["nonaktif"] and not a["nama"].startswith("#"):
            out.append({**{k: a[k] for k in ("id", "nama", "no", "cabang", "wp_nama", "wp_nomor", "penjual")}, "surat": B.surat_catatan(a["notes"]), "cocok": kecocokan(isi, a),
                        "blokir": a["limit"] == 1})
    return out


# ---------------- tahap 1: arsip Drive ----------------
def folder_cabang(kode):
    jalur, iden = FOLDER[kode]
    akar = next((os.path.join(INDUK, n) for n in (os.listdir(INDUK) if os.path.isdir(INDUK) else []) if n.upper().startswith(AWAL_AKAR)), "")
    p = os.path.join(akar, jalur)
    if not akar or not os.path.isdir(p):
        raise Gagal("Folder surat cabang %s tidak terbuka di PC kantor (Google Drive mati?)." % kode)
    if id_drive(p) != iden:
        raise Gagal("Folder surat cabang %s tidak sama dengan tautan yang ditentukan. Berkas tidak disimpan." % kode)
    return p


def folder_jenis(kode, cap):
    """folder tujuan surat menurut cabang + status cap/ttd (30 Des 2026)."""
    akar = folder_cabang(kode)
    j = JENIS_CAP.get(cap)
    if not j:
        if cap == "TIDAK ADA CAP & TTD":
            p = os.path.join(akar, FOLDER_KONFIRMASI)
            os.makedirs(p, exist_ok=True)
            return p
        return akar
    nama, iden = FOLDER_CAP[kode][j]
    p = os.path.join(akar, nama)
    if not os.path.isdir(p):
        raise Gagal("Folder surat %s cabang %s tidak ada di PC kantor (Google Drive mati?)." % (cap, kode))
    if id_drive(p) != iden:
        raise Gagal("Folder surat %s cabang %s tidak sama dengan tautan yang ditentukan. Berkas tidak disimpan." % (cap, kode))
    return p


def cari_sama(akar, isi):
    md5 = hashlib.md5(isi).hexdigest()
    for a, _, fs in os.walk(akar):
        for f in fs:
            p = os.path.join(a, f)
            try:
                if os.path.getsize(p) == len(isi):
                    with open(p, "rb") as g:
                        if hashlib.md5(g.read()).hexdigest() == md5:
                            return p
            except OSError:
                continue
    return None


def nama_arsip(folder, toko):
    """Kak Intan 17 Des 2026: "nama suratnya pake nama toko pas save di drive"."""
    d = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]+', " ", toko)).strip(" .").upper()[:100]
    if not d:
        raise Gagal("Nama toko kosong, jadi berkasnya belum bisa diberi nama.")
    ada = {f.upper() for _, _, fs in os.walk(folder) for f in fs}
    n, nm = 1, d
    while nm + ".PDF" in ada:
        n += 1
        nm = "%s (%d)" % (d, n)
    return nm + ".pdf"


def t_arsip(B, s):
    akar = folder_cabang(s["kode"])
    tujuan = folder_jenis(s["kode"], s["isi"]["cap"])
    with open(os.path.join(SIMPAN, s["md5"] + ".pdf"), "rb") as f:
        isi = f.read()
    p = s["jalur"] if s.get("jalur") and os.path.isfile(s["jalur"]) else None
    if not p:
        p = cari_sama(akar, isi)
        s["sudah_lama"] = bool(p)   # arsip lama: baris rekapnya dicari juga lewat nama berkas
    baru = not s.get("sudah_lama")
    nama_toko = (s.get("akun") or {}).get("nama") or s["isi"]["toko"]
    if not p:
        p = os.path.join(tujuan, nama_arsip(tujuan, nama_toko))
        with open(p, "xb") as f:
            f.write(isi)
    elif baru and os.path.normcase(os.path.dirname(p)) != os.path.normcase(tujuan):
        # berkas yang dulu disimpan bot ini sendiri, lalu status cap/ttd-nya diganti: pindahkan ke folder jenis yang benar
        # (dipindah di Drive yang sama -> ID berkas tetap). Arsip lama milik orang lain (sudah_lama) tidak dipindah.
        q = os.path.join(tujuan, nama_arsip(tujuan, nama_toko))
        os.replace(p, q)
        p = q
    s["jalur"] = p
    tulis_catat(s)
    if os.path.getsize(p) != len(isi):
        raise Gagal("Ukuran berkas di Drive tidak sama dengan PDF asli.")
    for _ in range(15):
        i = id_drive(p)
        if i:
            break
        time.sleep(2)
    else:
        raise Tunggu("Berkas sudah di folder, tautannya masih menunggu sinkron Google Drive.")
    sub = os.path.relpath(os.path.dirname(p), akar)
    s["arsip"] = {"id": i, "url": tautan(i), "nama": os.path.basename(p), "folder": "(root)" if sub == "." else sub.split(os.sep)[0]}
    return {"ket": s["arsip"]["nama"] + ("" if baru else " (PDF yang sama sudah ada, dipakai lagi)"), "url": s["arsip"]["url"]}


# ---------------- tahap 2 & 3: Google Sheet lewat penyimpan Apps Script ----------------
def lewat_sheet(B, isi):
    try:
        return B.apps(isi)
    except RuntimeError as e:
        if "aksi tidak dikenal" in str(e):
            raise Tunggu("Sambungan ke Google Sheet belum dipasang.")
        raise


def tgl_dmy(iso, pendek=False):
    return datetime.date.fromisoformat(iso).strftime("%d/%m/%y" if pendek else "%d/%m/%Y")


def t_rekap(B, s):
    isi, a, d = s["isi"], s.get("akun"), datetime.date.today()
    n = isi["nomor"]
    cat = [("%s di surat" % isi["jenis"]) if isi.get("jenis") and n else "",
           "Nomor tidak ada di surat" if not n else "PERLU DICEK: nomor di surat %d digit" % len(n) if len(n) != 16 else "",
           ("Tanggal surat " + tgl_dmy(isi["tgl"])) if isi.get("tgl") else "Surat tanpa tanggal, dipakai tanggal diterima",
           "Diterima " + tgl_dmy(s["diterima"]), isi.get("catatan") or "", "Arsip: " + s["arsip"]["url"]]
    kol = {"Folder": s["arsip"]["folder"], "File di Drive": s["arsip"]["nama"], "Nama Toko (surat)": isi["toko"], "Nama WP (surat)": isi["wp"],
           "NIK/NPWP (surat)": n, "Cap / TTD di surat": isi["cap"], "Cabang": s["cabang"], "Status cek awal": kecocokan(isi, a) if a else "PERLU DICEK",
           "Catatan": "; ".join(x for x in cat if x)}
    if a:
        kol.update({"Sumber data Accurate": "LIVE %d %s %d" % (d.day, BULAN[d.month - 1], d.year), "ID Pelanggan Accurate": a["no"],
                    "Nama Pelanggan di Accurate": a["nama"], "Nama WP di Accurate": a["wp_nama"], "Nomor WP di Accurate": a["wp_nomor"]})
    j = lewat_sheet(B, {"aksi": "surat_rekap", "tab": s["kode"], "berkas": s["arsip"]["id"], "lama": bool(s.get("sudah_lama")), "kolom": kol})
    return {"ket": "Tab %s baris %s%s%s" % (s["kode"], j["baris"], "" if j.get("baru") else " (dilengkapi)", "" if a else ", status Perlu dicek"), "url": j.get("url")}


def kolom_master(a):
    npwp = a["wp_tipe"] == "NPWP" or (a["wp_tipe"] != "NIK" and a["wp_nomor"].startswith("0"))
    return [None, a["kategori"], a["no"], a["nama"], a["alamat"], a["alamat_pajak"], a["wp_nama"], a["wp_nomor"], "" if npwp else a["wp_nomor"],
            a["wp_nomor"] if npwp else "", a["cabang"].upper(), a["limit"], a["diskon"], None, None, a["penjual"], a["umur"] or ""]


def t_master_sheet(B, s):
    j = lewat_sheet(B, {"aksi": "surat_master", "id_pelanggan": s["akun"]["no"], "cap": s["isi"]["cap"], "nomor": s["isi"]["nomor"], "baru": kolom_master(s["akun"])})
    return {"ket": "Baris %s%s" % (j["baris"], " (pelanggan baru ditambahkan)" if j.get("baru") else ""), "url": j.get("url")}


# ---------------- tahap 4: master Excel .xlsm ----------------
# XML lembarnya ditambal langsung supaya makro, tombol, format, dan lembar lain tetap persis sama.
def _sel(ref, nilai, gaya):
    g = ' s="%s"' % gaya if gaya else ""
    if nilai is None or nilai == "":
        return '<c r="%s"%s/>' % (ref, g)
    if isinstance(nilai, (int, float)):
        return '<c r="%s"%s><v>%s</v></c>' % (ref, g, int(nilai) if float(nilai).is_integer() else nilai)
    return '<c r="%s"%s t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, g, escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(nilai))))


POLA_SEL = re.compile(r"<c (?:[^>]*/>|[^>]*[^/]>.*?</c>)", re.S)


def _cari_baris(x, n):
    """(awal, akhir, tag pembuka, isi) baris n, atau None"""
    m = re.search(r'<row r="%d"[^>]*>' % n, x)
    if not m:
        return None
    if m.group(0).endswith("/>"):
        return m.start(), m.end(), m.group(0)[:-2] + ">", ""
    e = x.index("</row>", m.end())
    return m.start(), e + 6, m.group(0), x[m.end():e]


def _sel_baris(isi):
    return {re.search(r'r="([A-Z]+)', c).group(1): c for c in POLA_SEL.findall(isi)}


def _gaya(c):
    m = re.search(r' s="(\d+)"', re.match(r"<c [^>]*>", c).group(0))
    return m.group(1) if m else None


def _gaya_baris(x, n):
    b = _cari_baris(x, n)
    return {k: _gaya(c) for k, c in _sel_baris(b[3]).items()} if b else {}


def isi_baris(x, n, nilai, gaya=None):
    """nilai {huruf kolom: isi}; sel lain di baris itu tidak disentuh"""
    b = _cari_baris(x, n)
    sel = _sel_baris(b[3]) if b else {}
    buka = re.sub(r' spans="[^"]*"', "", b[2]) if b else '<row r="%d">' % n
    for k, v in nilai.items():
        sel[k] = _sel("%s%d" % (k, n), v, _gaya(sel[k]) if k in sel else (gaya or {}).get(k))
    baru = buka + "".join(sel[k] for k in sorted(sel, key=lambda k: (len(k), k))) + "</row>"
    if b:
        return x[:b[0]] + baru + x[b[1]:]
    i = x.index("</sheetData>")
    return x[:i] + baru + x[i:]


def ubah_master(data, idp, cap, nomor, kolom, tgl):
    """bytes xlsm -> (bytes baru, baris, apakah baru). Dipisah dari berkasnya supaya bisa diuji pada salinan."""
    import openpyxl
    w = openpyxl.load_workbook(io.BytesIO(data), read_only=True)
    R = [(list(r) + [None] * 17)[:17] for r in w[LEMBAR].iter_rows(values_only=True)]
    log_n = sum(1 for _ in w["LOG UPDATE"].iter_rows(values_only=True))
    if [str(R[0][i]).strip() for i in (2, 13, 14)] != ["ID Pelanggan", "cap/ttd", "nik di surat"]:
        raise Gagal("Susunan kolom master Excel berubah, jadi tidak ditulis.")
    kunci = str(idp).strip().upper()
    kena = [i + 1 for i, r in enumerate(R) if i >= 2 and str(r[2] or "").strip().upper() == kunci]
    z = zipfile.ZipFile(io.BytesIO(data))
    wb, rel = z.read("xl/workbook.xml").decode("utf-8"), z.read("xl/_rels/workbook.xml.rels").decode("utf-8")

    def berkas(nm):
        rid = re.search(r'<sheet name="%s"[^>]*r:id="(\w+)"' % re.escape(nm), wb).group(1)
        t = next(t for t in re.findall(r"<Relationship [^>]*>", rel) if 'Id="%s"' % rid in t)
        return "xl/" + re.search(r'Target="/?(?:xl/)?([^"]+)"', t).group(1)
    f1, f2 = berkas(LEMBAR), berkas("LOG UPDATE")
    x, y, catat, baru = z.read(f1).decode("utf-8"), z.read(f2).decode("utf-8"), [], not kena
    if baru:
        akhir = max(i + 1 for i, r in enumerate(R) if r[2])
        n = akhir + 1
        isi = {chr(65 + i): v for i, v in enumerate(kolom) if v not in (None, "")}
        if not (n <= len(R) and R[n - 1][0]):   # nomor urut biasanya sudah terisi di baris kosong
            isi["A"] = akhir - 1
        x = isi_baris(x, n, isi, _gaya_baris(x, akhir))
        kena = [n]
        catat.append([tgl, idp, "BARU", "", "", "%s | limit %s" % (kolom[10], int(kolom[11] or 0))])
    for n in kena:
        lama = [None] * 17 if baru else R[n - 1]
        x = isi_baris(x, n, {"N": cap, **({"O": nomor} if nomor else {})}, _gaya_baris(x, 3))
        for k, i, v in (("cap/ttd", 13, cap), ("nik di surat", 14, nomor)):
            if v and str(lama[i] or "") != v:
                catat.append([tgl, idp, "SURAT", k, str(lama[i] or ""), v])
    for r in catat:
        log_n += 1
        y = isi_baris(y, log_n, {k: v for k, v in zip("ABCDEF", r) if v != ""})
    x = re.sub(r'<dimension ref="[^"]*"/>', '<dimension ref="A1:Q%d"/>' % max(len(R), kena[-1]), x, count=1)
    y = re.sub(r'<dimension ref="[^"]*"/>', '<dimension ref="A1:F%d"/>' % log_n, y, count=1)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for i in z.infolist():
            zo.writestr(i, x.encode("utf-8") if i.filename == f1 else y.encode("utf-8") if i.filename == f2 else z.read(i.filename), zipfile.ZIP_DEFLATED)
    w2 = openpyxl.load_workbook(io.BytesIO(out.getvalue()), read_only=True)
    cek = {i: r for i, r in enumerate(w2[LEMBAR].iter_rows(values_only=True), 1) if i in kena}
    for n in kena:
        if str(cek[n][2] or "").strip().upper() != kunci or cek[n][13] != cap or (nomor and str(cek[n][14]) != nomor):
            raise Gagal("Hasil tulis master Excel tidak terbaca sama. Berkas di Drive tidak diubah.")
    return out.getvalue(), kena[0], baru


def t_master_excel(B, s):
    if not os.path.isfile(MASTER) or id_drive(MASTER) != MASTER_ID:
        raise Gagal("Master Excel tidak terbuka di PC kantor (Google Drive mati, atau berkasnya diganti).")
    folder = os.path.dirname(MASTER)
    if os.path.exists(os.path.join(folder, "~$" + os.path.basename(MASTER))):
        raise Tunggu("Master Excel sedang dibuka orang lain. Tutup dulu, lalu Coba Lagi.")
    waktu = os.path.getmtime(MASTER)
    with open(MASTER, "rb") as f:
        lama = f.read()
    hasil, baris, baru = ubah_master(lama, s["akun"]["no"], s["isi"]["cap"], s["isi"]["nomor"], kolom_master(s["akun"]), datetime.date.today().isoformat())
    # cadangan: satu per hari di Drive (pola nama yang sudah dipakai), tiap versi di PC (30 terakhir)
    hari = os.path.join(folder, "master print surat - backup sebelum UPLOAD WEB %s.xlsm" % datetime.date.today().strftime("%d-%m-%Y"))
    if not os.path.exists(hari):
        with open(hari, "xb") as f:
            f.write(lama)
    lokal = os.path.join(SIMPAN, "cadangan_master")
    os.makedirs(lokal, exist_ok=True)
    with open(os.path.join(lokal, datetime.datetime.now().strftime("%Y%m%d_%H%M%S") + ".xlsm"), "wb") as f:
        f.write(lama)
    for nm in sorted(os.listdir(lokal))[:-30]:
        os.remove(os.path.join(lokal, nm))
    if os.path.getmtime(MASTER) != waktu:
        raise Tunggu("Master Excel baru saja diubah orang lain. Tekan Coba Lagi.")
    with open(MASTER, "r+b") as f:   # ditimpa di tempat: ID berkas Drive tetap
        f.write(hasil)
        f.truncate()
    with open(MASTER, "rb") as f:
        if f.read() != hasil:
            raise Gagal("Master Excel terbaca berbeda sesudah disimpan. Cadangan: " + os.path.basename(hari))
    return {"ket": "Baris %d%s" % (baris, " (pelanggan baru ditambahkan)" if baru else ""), "url": tautan(MASTER_ID)}


# ---------------- tahap 5: catatan pelanggan Accurate ----------------
def t_catatan(B, s):
    teks = CAP[s["isi"]["cap"]]
    if not teks:
        return {"ket": "Surat tanpa cap & ttd, catatan Accurate tidak ditambah"}
    baris = "%s %s" % (tgl_dmy(s["isi"].get("tgl") or s["diterima"], True), teks)
    c = baca_acc(B, "customer/detail.do", {"id": str(s["akun"]["id"])})
    lama = c.get("notes") or ""
    if any(rapat(b) == rapat(baris) for b in lama.splitlines()):
        return {"ket": baris + " (sudah ada)"}
    B.acc("customer/save.do", {"id": c["id"], "notes": (lama.rstrip() + "\n" + baris).strip()}, tulis=True)
    c2 = baca_acc(B, "customer/detail.do", {"id": str(c["id"])})
    if rapat(c2.get("notes")) != rapat(lama + baris):
        raise Gagal("Catatan Accurate terbaca berbeda sesudah disimpan, perlu dicek.")
    beda = [k for k in ("name", "customerNo", "customerLimitAmountValue", "customerLimitAgeValue", "wpNumber", "wpName", "branchId", "suspended") if c.get(k) != c2.get(k)]
    if beda:
        raise Gagal("Ada data lain yang ikut berubah di Accurate (%s), perlu dicek." % ", ".join(beda))
    return {"ket": baris}


KERJA = {"arsip": t_arsip, "rekap": t_rekap, "master_sheet": t_master_sheet, "master_excel": t_master_excel, "catatan": t_catatan}


# ---------------- permintaan dari halaman ----------------
PUSAT = ("pusat", "pengajuan-admin")   # 18 Des 2026 (Kak Intan): halaman Admin Pengajuan = admin pusat juga


def boleh(B, q, hal):
    if not (hal in PUSAT or str(hal).startswith("admin-")):
        raise Gagal("Upload Surat Pernyataan hanya untuk admin cabang dan admin pusat.")
    cabs = B.cabang_surat(q, hal)
    cab = cabs[0][1]
    return cabs, cab, B.KODE_CABANG[cab].upper()


def selesai(s):
    return bool(s.get("akun")) and all((s.get("tahap") or {}).get(t, {}).get("st") == "ok" for t in TAHAP)


def ringkas(s):
    """status untuk halaman"""
    a = s.get("akun")
    return {"md5": s["md5"], "nama": s["nama"], "cabang": s["cabang"], "isi": s.get("isi"),
            "akun": {k: a[k] for k in ("id", "nama", "no", "cabang", "wp_nama", "wp_nomor")} if a else None,
            "tahap": s.get("tahap") or {}, "selesai": selesai(s), "diterima": s["diterima"], "oleh": s.get("oleh") or ""}


def antre(B, q, hal):
    """simpan berkasnya di PC lalu langsung jawab; dibaca di belakang"""
    cabs, cab, kode = boleh(B, q, hal)
    bk = q.get("berkas") or {}
    iden = str(bk.get("id") or "")
    if not re.fullmatch(r"[\w-]{20,80}", iden):
        raise Gagal("Berkas tidak dikenal.")
    with urllib.request.urlopen("https://drive.usercontent.google.com/download?id=%s&export=download" % iden, timeout=90) as r:
        isi = r.read(16 * 1024 * 1024)
    md5 = hashlib.md5(isi).hexdigest()
    if b"%PDF" not in isi[:1024]:
        try:
            isi = foto_ke_pdf(isi)
        except Exception:  # noqa: BLE001
            raise Gagal("Berkas ini bukan PDF atau foto JPG/PNG yang bisa dibuka.")
    s = baca_catat(md5)
    if s and s["kode"] != kode and (s.get("tahap") or {}).get("arsip", {}).get("st") == "ok":
        raise Gagal("PDF yang sama sudah diarsipkan untuk cabang %s." % s["cabang"])
    os.makedirs(SIMPAN, exist_ok=True)
    pdf = os.path.join(SIMPAN, md5 + ".pdf")
    if not (s and s.get("arsip") and os.path.isfile(pdf)):
        with open(pdf, "wb") as f:
            f.write(isi)
    if not s:
        s = {"md5": md5, "diterima": datetime.date.today().isoformat(), "tahap": {}}
    s.update(kode=kode, cabang=cab, cabs=[list(c) for c in cabs], nama=bersih(bk.get("nama")) or "surat.pdf", unggahan=iden, hal=hal,
             proses="antre", coba=0, jam=time.time(), buang=False)
    s.pop("hasil", None)
    with KUNCI:
        tulis_catat(s)
    nyalakan(B)
    return {"ok": True, "md5": md5, "cabang": cab}


def olah(B, s):
    """OCR + pencocokan satu surat (di utas belakang)"""
    md5, pdf, cabs = s["md5"], os.path.join(SIMPAN, s["md5"] + ".pdf"), [tuple(c) for c in s["cabs"]]
    with open(pdf, "rb") as f:
        isi = f.read()
    try:
        r = subprocess.run([sys.executable.replace("pythonw", "python"), "-X", "utf8", os.path.abspath(__file__), "--ocr", pdf], capture_output=True,
                           text=True, encoding="utf-8", timeout=400, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        h = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError, subprocess.TimeoutExpired):
        h = {"galat": "Isi surat tidak terbaca otomatis. Isi manual dari suratnya."}
    galat = h.pop("galat", None)
    hb = {k: bersih(h.get(k)) for k in ("toko", "wp", "nomor", "jenis", "tgl")}
    hb["cap"] = h.get("cap") or ""
    ks = kandidat(B, hb, cabs)
    for k in ks:   # huruf sama persis, hanya spasinya hilang waktu dibaca -> tulisan Accurate yang dipakai
        if hb["toko"] and rapat(k["nama"]) == rapat(hb["toko"]):
            hb["toko"] = k["nama"]
        if hb["wp"] and rapat(k["wp_nama"]) == rapat(hb["wp"]):
            hb["wp"] = k["wp_nama"]
    akar = folder_cabang(s["kode"])
    sama = cari_sama(akar, isi)
    tepat = [k for k in ks if k["cocok"] == "NOMOR & NAMA SAMA"]
    return {"md5": md5, "cabang": s["cabang"], "kode": s["kode"], "baca": hb, "cap_otomatis": bool(hb["cap"]), "galat_baca": galat, "dikenali": bool(h.get("dikenali")),
            "halaman": h.get("halaman"), "jml_surat": h.get("surat"), "potret": h.get("potret"), "kandidat": ks,
            "usul": tepat[0]["id"] if len(tepat) == 1 else None, "sudah_ada": os.path.relpath(sama, akar) if sama else None}


# ---------------- pekerja belakang ----------------
KUNCI = threading.RLock()
_utas = None


def semua_catat():
    out = []
    for f in os.listdir(SIMPAN) if os.path.isdir(SIMPAN) else []:
        if re.fullmatch(r"[0-9a-f]{32}\.json", f):
            s = baca_catat(f[:-5])
            if s:
                out.append(s)
    return out


def _kerja(B):
    """antreannya di berkas catatan, jadi tidak hilang waktu bot dinyalakan ulang"""
    while True:
        xs = sorted((s for s in semua_catat() if s.get("proses") == "antre" and not s.get("buang")), key=lambda s: s.get("jam") or 0)
        if not xs:
            time.sleep(3)
            continue
        s, t0, galat, d = xs[0], time.time(), None, None
        try:
            d = olah(B, s)
        except B.Sibuk:
            galat = "Accurate sedang sibuk"
        except Exception as e:  # noqa: BLE001
            galat = bersih(e, 200)
        with KUNCI:
            k = baca_catat(s["md5"])
            if not k or k.get("jam") != s.get("jam"):   # diunggah ulang selagi dibaca
                continue
            if d:
                k.update(proses="siap", hasil=d)
            else:
                k["coba"] = (k.get("coba") or 0) + 1
                if k["coba"] >= 4:
                    k.update(proses="siap", hasil={"md5": k["md5"], "cabang": k["cabang"], "kode": k["kode"], "baca": {}, "kandidat": [], "usul": None, "dikenali": False,
                                                   "galat_baca": "Surat belum berhasil dibaca (%s). Isi dari suratnya." % galat})
            tulis_catat(k)
        B.catat("  surat dibaca:", k["kode"], k["nama"], "->", (d["baca"].get("toko") or "nama toko tidak terbaca") if d else "gagal ke-%d: %s" % (k["coba"], galat), "(%d dtk)" % (time.time() - t0))
        if not d:
            time.sleep(20)


def nyalakan(B):
    global _utas
    if B.UJI or (_utas and _utas.is_alive()):
        return
    _utas = threading.Thread(target=_kerja, args=(B,), daemon=True, name="surat-pernyataan")
    _utas.start()


def hasil(B, q, hal):
    _, cab, kode = boleh(B, q, hal)
    s = baca_catat(q.get("md5"))
    if not s or s["kode"] != kode:
        raise Gagal("Surat tidak dikenal untuk cabang ini.")
    if s.get("proses") != "siap" or not s.get("hasil"):
        raise Gagal("Surat masih dibaca.")
    return {"ok": True, **s["hasil"], "lanjutan": ringkas(s) if s.get("isi") else None, "unggahan": s.get("unggahan")}


def buang(B, q, hal):
    _, _, kode = boleh(B, q, hal)
    with KUNCI:
        s = baca_catat(q.get("md5"))
        if not s or s["kode"] != kode:
            raise Gagal("Surat tidak dikenal untuk cabang ini.")
        if s.get("isi") or s.get("tahap"):
            raise Gagal("Surat ini sudah disimpan, tidak bisa dibatalkan dari sini.")
        s["buang"] = True
        tulis_catat(s)
    return {"ok": True}


def rapikan_isi(i):
    isi = {"toko": bersih(i.get("toko")), "wp": bersih(i.get("wp")), "nomor": re.sub(r"[\s.\-]", "", str(i.get("nomor") or ""))[:30],
           "jenis": i.get("jenis") if i.get("jenis") in ("NIK", "NPWP") else "", "tgl": str(i.get("tgl") or "")[:10], "cap": i.get("cap"),
           "catatan": bersih(i.get("catatan"), 300)}
    if not isi["toko"]:
        raise Gagal("Nama toko wajib diisi.")
    if isi["cap"] not in CAP:
        raise Gagal("Pilih status cap dan tanda tangan.")
    if isi["nomor"] and not re.fullmatch(r"[0-9]+", isi["nomor"]):
        raise Gagal("NIK/NPWP hanya boleh berisi angka.")
    if isi["tgl"]:
        try:
            t = datetime.date.fromisoformat(isi["tgl"])
        except ValueError:
            raise Gagal("Tanggal surat tidak terbaca.")
        if t > datetime.date.today():
            raise Gagal("Tanggal surat lewat dari hari ini.")
    return isi


def simpan(B, q, hal):
    # 18 Des 2026 (Kak Intan): cabang hanya MENGAJUKAN; yang meneruskan ke rekap, Drive, master & catatan Accurate = Admin Pusat
    if hal not in PUSAT:
        raise Gagal("Surat ini sudah masuk rekapan Admin Pusat. Yang meneruskan ke rekap dan Drive adalah Admin Pusat.")
    cabs, cab, kode = boleh(B, q, hal)
    s = baca_catat(q.get("md5"))
    if not s:
        raise Gagal("Surat tidak dikenal. Unggah ulang PDF-nya.")
    if s["kode"] != kode:
        raise Gagal("Surat ini diunggah untuk cabang %s." % s["cabang"])
    isi, akun = rapikan_isi(q.get("isi") or {}), None
    if q.get("pelanggan"):
        akun = data_akun(B, q["pelanggan"])
        if akun["branch"] not in [c for c, _ in cabs]:
            raise Gagal("Akun ini bukan milik cabang %s." % cab)
        if akun["nonaktif"] or akun["nama"].startswith("#"):
            raise Gagal("Akun ini sudah nonaktif di Accurate.")
        akun.pop("notes")
    T, lama = s.setdefault("tahap", {}), s.get("akun")
    if lama and any(T.get(t, {}).get("st") == "ok" for t in TAHAP[2:]):
        if not akun or akun["id"] != lama["id"]:
            raise Gagal("Surat ini sudah dicatat untuk akun %s. Untuk memindahkannya hubungi Gio." % lama["nama"])
        if T.get("catatan", {}).get("st") == "ok" and (isi["cap"], isi["tgl"]) != (s["isi"]["cap"], s["isi"]["tgl"]):
            raise Gagal("Catatan Accurate untuk surat ini sudah ditulis, jadi cap/ttd dan tanggalnya tidak bisa diubah dari sini. Hubungi Gio.")
    if s.get("arsip") and JENIS_CAP.get(isi["cap"]) != JENIS_CAP.get((s.get("isi") or {}).get("cap")):
        T.pop("arsip", None)   # 30 Des 2026: jenis cap/ttd berubah -> arsip dipindah ke folder jenisnya
    if s.get("isi") != isi or (lama or {}).get("id") != (akun or {}).get("id"):
        for t in TAHAP[1:4]:   # isian berubah: rekap & master ditulis ulang di baris yang sama
            T.pop(t, None)
    s.update(isi=isi, akun=akun, oleh=bersih(q.get("oleh"), 60))
    tulis_catat(s)
    for t in TAHAP:
        if T.get(t, {}).get("st") == "ok":
            continue
        if t != "arsip" and not s.get("arsip"):
            T[t] = {"st": "tunggu", "ket": "Menunggu arsip Drive"}
        elif t in TAHAP[2:] and not akun:
            T[t] = {"st": "tunggu", "ket": "Menunggu akun Accurate dipilih"}
        elif B.UJI:
            T[t] = {"st": "tunggu", "ket": "mode uji"}
        else:
            try:
                T[t] = {"st": "ok", **KERJA[t](B, s)}
            except Tunggu as e:
                T[t] = {"st": "tunggu", "ket": str(e)}
            except B.Sibuk:
                T[t] = {"st": "gagal", "ket": "Accurate sedang sibuk"}
            except Exception as e:  # noqa: BLE001
                T[t] = {"st": "gagal", "ket": bersih(e, 220)}
        tulis_catat(s)
    B.catat("  surat pernyataan", s["kode"], s["isi"]["toko"], "|", ", ".join("%s %s" % (t, T[t]["st"]) for t in TAHAP))
    return {"ok": True, **ringkas(s)}


def daftar(B, q, hal):
    # admin pusat tanpa memilih cabang: semua cabang
    kode = None if hal in PUSAT and not q.get("cabang") else boleh(B, q, hal)[2]
    nyalakan(B)
    # halaman cabang juga melihat surat yang sudah diteruskan Admin Pusat (7 hari terakhir), supaya tahu hasil akhirnya
    batas = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    xs = [s for s in semua_catat() if (kode is None or s.get("kode") == kode) and not s.get("buang") and (s.get("isi") or s.get("proses"))
          and (not selesai(s) or str(s.get("diterima") or "") >= batas)]   # 19 Des 2026: Admin Pusat juga melihat yang selesai 7 hari terakhir
    xs.sort(key=lambda s: (s["diterima"], s.get("jam") or 0), reverse=True)
    baca = lambda s: {k: ((s.get("hasil") or {}).get("baca") or {}).get(k) or "" for k in ("toko", "wp", "nomor", "jenis", "cap")}   # noqa: E731
    return {"ok": True, "n": len(xs), "hasil": [{**ringkas(s), "proses": "" if s.get("isi") else s.get("proses"), "unggahan": s.get("unggahan"),
                                                "toko": baca(s)["toko"], "baca": baca(s)} for s in xs[:60]],
            "beritahu": daftar_beritahu(kode)}


# ---------------- Surat Pemberitahuan (23 Des 2026): langsung ke Drive cabang ----------------
# Admin lewat Kak Intan: "yang surat pemberitahuan langsung masuk ke drive saja" + "pilih kategori surat, masukin nama toko,
# baru upload suratnya". Tidak dibaca, tidak masuk rekap / master / Accurate. Berkas disimpan apa adanya (PDF / JPG / PNG)
# dengan nama toko, seperti isi folder yang sudah ada. ID folder dari tautan yang diberikan, dicek sebelum menulis.
FOLDER_BERITAHU = {"JKT": (r"JAKARTA\SURAT PEMBERITAHUAN TOKO", "1EbJynOacV1NQmd1xrjivPiPw7DAar75O"),
                   "BDG": (r"BANDUNG\SURAT PEMBERITAHUAN TOKO", "1ZEzPF4Qi_DUF_VjjyJ9jJ8lWpBl7KXhl"),
                   "SBY": (r"GRESIK\SURAT PEMBERITAHUAN TOKO", "1c64MsebflbHVeivBgnvVFZcHD3foE1nj"),
                   "LPG": (r"LAMPUNG\SURAT PEMBERITAHUAN TOKO", "1cbTMIoOFNayvOwHq2pfIiIzELRX1xhH_"),
                   "PLB": (r"PALEMBANG\SURAT PEMBERITAHUAN TOKO", "1XmN8baaZJRhXNalJ-UQNKtL6rB6s0_Ci"),
                   "MDN": (r"MEDAN\SURAT PEMBERITAHUAN TOKO", "1OasmfXfMUZCpOipre7jjMimGzdHBFrWb"),
                   "SMD": (r"SAMARINDA\SURAT PEMBERITAHUAN TOKO", "1R2N7kWVrQXSwGRIcnNVTdBqg0RxGTCsA"),
                   "UPG": (r"MAKASSAR\SURAT PEMBERITAHUAN TOKO", "17GFYxKj7kRsvA4Tq9r0w4J-uH7y7Dlm5")}


LOG_BERITAHU = "pemberitahuan.log"


def catat_beritahu(**isi):
    os.makedirs(SIMPAN, exist_ok=True)
    with open(os.path.join(SIMPAN, LOG_BERITAHU), "a", encoding="utf-8") as f:
        f.write(json.dumps({"jam": datetime.datetime.now().isoformat(timespec="seconds"), **isi}, ensure_ascii=False) + "\n")


def daftar_beritahu(kode):
    """23 Des 2026 (Kak Intan: "masuk ke selesai saja, nama toko dan status berhasil atau tertolak"): Surat Pemberitahuan
    7 hari terakhir untuk daftar Selesai. Satu baris per unggahan - yang terakhir menang (Coba Lagi sesudah tertolak)."""
    p, batas, per = os.path.join(SIMPAN, LOG_BERITAHU), (datetime.datetime.now() - datetime.timedelta(days=7)).isoformat(), {}
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        for b in f:
            try:
                r = json.loads(b)
            except ValueError:
                continue
            if str(r.get("jam") or "") < batas or (kode is not None and r.get("kode") != kode):
                continue
            per[r.get("unggahan") or r.get("jam")] = r
    xs = sorted(per.items(), key=lambda x: x[1].get("jam") or "", reverse=True)[:60]
    return [{"kunci": k, "toko": r.get("toko") or "", "cabang": r.get("cabang") or "", "jam": r.get("jam"),
             "status": "tertolak" if r.get("status") == "tertolak" else "berhasil",
             "ket": (r.get("alasan") or "") if r.get("status") == "tertolak" else (r.get("berkas") or ""),
             "url": tautan(r["id"]) if r.get("id") and r.get("status") != "tertolak" else ""} for k, r in xs]


def beritahu(B, q, hal):
    try:
        return simpan_beritahu(B, q, hal)
    except Gagal as e:   # yang tertolak ikut tercatat supaya muncul di daftar Selesai
        try:
            _, cab, kode = boleh(B, q, hal)
            toko = re.sub(r"\s+", " ", bersih(q.get("toko"), 100)).strip().upper()
            iden = str((q.get("berkas") or {}).get("id") or "")
            if toko and re.fullmatch(r"[\w-]{20,80}", iden):
                catat_beritahu(hal=hal, cabang=cab, kode=kode, toko=toko, unggahan=iden, oleh=bersih(q.get("oleh"), 60), status="tertolak", alasan=str(e)[:300])
        except Exception:  # noqa: BLE001 - pencatatan tidak boleh menutupi alasan penolakan
            pass
        raise


def simpan_beritahu(B, q, hal):
    cabs, cab, kode = boleh(B, q, hal)
    if kode not in FOLDER_BERITAHU:
        raise Gagal("Folder Surat Pemberitahuan cabang %s belum ditentukan." % cab)
    toko = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]+', " ", bersih(q.get("toko"), 100))).strip(" .").upper()
    if len(toko) < 3:
        raise Gagal("Nama toko belum diisi.")
    bk = q.get("berkas") or {}
    iden = str(bk.get("id") or "")
    if not re.fullmatch(r"[\w-]{20,80}", iden):
        raise Gagal("Berkas tidak dikenal.")
    with urllib.request.urlopen("https://drive.usercontent.google.com/download?id=%s&export=download" % iden, timeout=90) as r:
        isi = r.read(41 * 1024 * 1024)
    if b"%PDF" in isi[:1024]:
        akhiran = ".pdf"
    elif isi[:3] == b"\xff\xd8\xff":
        akhiran = ".jpg"
    elif isi[:8] == b"\x89PNG\r\n\x1a\n":
        akhiran = ".png"
    else:
        try:   # WEBP dsb. -> JPG supaya bisa dibuka di mana saja
            from PIL import Image, ImageOps
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(isi))).convert("RGB")
            g = io.BytesIO()
            im.save(g, "JPEG", quality=88)
            isi, akhiran = g.getvalue(), ".jpg"
        except Exception:  # noqa: BLE001
            raise Gagal("Berkas ini bukan PDF atau foto JPG/PNG yang bisa dibuka.")
    jalur, idf = FOLDER_BERITAHU[kode]
    akar = next((os.path.join(INDUK, n) for n in (os.listdir(INDUK) if os.path.isdir(INDUK) else []) if n.upper().startswith(AWAL_AKAR)), "")
    folder = os.path.join(akar, jalur)
    if not akar or not os.path.isdir(folder):
        raise Gagal("Folder Surat Pemberitahuan cabang %s tidak terbuka di PC kantor (Google Drive mati?)." % cab)
    if id_drive(folder) != idf:
        raise Gagal("Folder Surat Pemberitahuan cabang %s tidak sama dengan tautan yang ditentukan. Berkas tidak disimpan." % cab)
    with KUNCI:
        p = cari_sama(folder, isi)
        sudah = bool(p)
        if not p:
            ada = {f.upper() for f in os.listdir(folder)}
            n, nm = 1, toko
            while any((nm + a).upper() in ada for a in (".PDF", ".JPG", ".JPEG", ".PNG")):
                n += 1
                nm = "%s (%d)" % (toko, n)
            p = os.path.join(folder, nm + akhiran)
            with open(p, "xb") as f:
                f.write(isi)
            if os.path.getsize(p) != len(isi):
                raise Gagal("Ukuran berkas di Drive tidak sama dengan berkas asli.")
    i = ""
    for _ in range(20):
        i = id_drive(p)
        if i:
            break
        time.sleep(2)
    catat_beritahu(hal=hal, cabang=cab, kode=kode, toko=toko, berkas=os.path.basename(p), id=i, unggahan=iden, oleh=bersih(q.get("oleh"), 60),
                   sudah_ada=sudah, status="berhasil")
    return {"ok": True, "nama": os.path.basename(p), "cabang": cab, "url": tautan(i) if i else "", "sudah_ada": sudah}


def jawab(B, q, hal):
    try:
        return {"srt_beritahu": beritahu, "srt_antre": antre, "srt_hasil": hasil, "srt_buang": buang, "srt_simpan": simpan, "srt_daftar": daftar}[q["minta"]](B, q, hal)
    except B.Sibuk:
        return {"ok": False, "galat": "Accurate sedang sibuk. Tekan Coba Lagi sebentar lagi."}
    except (Gagal, B.PerluTanya) as e:
        return {"ok": False, "galat": str(e)}


if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--ocr":
    print(json.dumps(ocr_pdf(sys.argv[2]), ensure_ascii=False))
