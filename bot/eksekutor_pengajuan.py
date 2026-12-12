"""Bot PENGAJUAN SALES -> Accurate (Kak Intan, 13 Nov 2026). Versi 2: aturan kerja lengkap 30 Okt 2026
(MACAN / KANCIL / KELINCI, berkas "ATURAN PENGAJUAN SALES 2026").

Tiap 5 detik membaca penyimpan Apps Script (kunci ADMIN). Pengajuan ACC / ACC sementara dikerjakan:

  limit   Naik limit: Batas maks. piutang = limit ACC Ibu (kosong = yang diajukan). Catatan `dd/mm/yy naik 30jt dr 160jt (agen)`.
          Limit lama Rp 1 (buka blokir): dikerjakan, salesman & kategori harga akun dilaporkan.
  umur    Naik umur: Batas umur piutang. Batas umur yang sedang tidak aktif dilaporkan.
  ACC sementara (limit/umur): nilai lama dipasang lagi jam 16.00 hari itu.
  toko    Toko baru: nama tanpa awalan "TOKO ", kategori harga per cabang (Medan BIT MDN, Palembang BIT PLB -0,85%,
          Bandung/Gresik/Lampung Umum, Jakarta+Tangerang zona 1, Kaltim/Makassar zona 3, toko online ONLINE TOKO),
          kategori diskon pkp / non pkp ikut isian sales, termin C.O.D 1 hari atau net N N hari (ACC Ibu menang),
          limit = limit ACC Ibu ("rp1" = Rp 1). Langkah pajak (klik Nama Wajib Pajak) tetap di layar Accurate:
          dicatat untuk admin.
  kompen  Kompen harga (KANCIL): cari dokumen Penyesuaian Harga "KOMPEN <BLN> <YY>" untuk kategori harga + cabang
          toko, ubah HANYA harga minimum = harga kompen / 1,11 - 2 (Kogja 17 Nov). Kode yang ditolak Ibu (barang[].acc
          false, ACC per kode) dilewati. Minimum yang berlaku sudah lebih rendah: tidak diubah.
          Kode belum ada: baris baru. Harga jual Accurate beda dengan rekap harga (harga_modal.json): kode itu ditahan.
          Aktif hanya bila BOT_KOMPEN=1 di .env (menunggu uji simpan sebagian dokumen SPA).
  edit_harga: sejak 27 Nov 2026 LANGSUNG sesudah ACC Ibu (kerjakan_edit_harga): faktur + DO + SO ke harga baru,
          termasuk faktur ber-faktur-pajak / sudah dibayar / Bandung. Nota di luar jendela: ACC DISKON PEMBAYARAN.
  revisi / edit_tgl: BOT_REVISI=1 -> dikerjakan langsung sesuai aturan KELINCI terbaru (Kak Intan 18 Nov 2026,
          lihat kerjakan_revisi / kerjakan_edit_tgl); tanpa BOT_REVISI tetap rekap.
  ktp     Ganti KTP (semua cabang, aturan MACAN 30 Okt / 14 & 17 Nov 2026): akun baru = salinan akun lama + KTP/NPWP
          baru, ID pelanggan = ID lama + nomor berikutnya (DILA 2 -> DILA 3), limit = SISA LIMIT seluruh rantai akun
          dibulatkan ke bawah ke juta (limit asli - faktur belum lunas - belum terfaktur; ACC Ibu
          bernominal menang), catatan SATU baris "dd/m/yy akun lama <NAMA LAMA> ganti ktp, limit asli Yjt";
          akun lama diblokir limit Rp 1 + baris catatan blokir. Sisa limit <= 0 -> PERLU TANYA.
  buka    Buka blokir toko: limit akun (sekarang Rp 1) = limit ACC Ibu; salesman, kategori harga cabang, dan alasan
          blokir di catatan akun dilaporkan.
  ktp & buka dikerjakan hanya bila BOT_KTP=1 di .env; tanpa itu antre admin seperti sebelumnya.

Syarat sebelum dikerjakan = syarat di halaman (syaratKurang): konfirmasi WA KTP & bayar (hanya toko baru sejak 27 Nov 2026), catatan
supervisor untuk tempo, catatan supervisor cabang + Ko Li untuk naik limit, ceklis SPV (perlu_spv).
Sudah dikerjakan admin (catatan akun hari ini memuat nilai yang sama): Accurate tidak diubah.

Rahasia di D:\\AGEN AI\\AGEN IT (GIO)\\.env: PENGAJUAN_APPS_URL, PENGAJUAN_MASTER, ACCURATE_TULIS_TOKEN,
ACCURATE_TULIS_SECRET, opsional ACCURATE_HOST, PENGAJUAN_PENYETUJU, BOT_KOMPEN.

    python -I bot\\eksekutor_pengajuan.py --uji     tampilkan apa yang AKAN ditulis, tanpa menulis apa pun
    python -I bot\\eksekutor_pengajuan.py           jalan terus
Log: D:\\AGEN AI\\AGEN IT (GIO)\\skrip\\log\\pengajuan-bot.log, cadangan dokumen SPA sebelum diubah: skrip\\log\\cadangan_spa\\
"""
import base64, datetime, hashlib, hmac, json, os, re, socket, sys, time, urllib.error, urllib.parse, urllib.request

# 10 Des 2026: IPv6 ke Google dari laptop ini gagal (SynSent), dan urllib mencoba tiap alamat IPv6 dulu
# dengan timeout penuh -> satu panggilan Apps Script bisa makan menit, tombol Update toko "Memperbarui..." lama.
# Pakai IPv4 saja.
_gai_asli = socket.getaddrinfo
socket.getaddrinfo = lambda host, port, family=0, *a, **k: _gai_asli(host, port, socket.AF_INET, *a, **k)

GIO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV = os.path.join(GIO, ".env")
LOG = os.path.join(GIO, "skrip", "log", "pengajuan-bot.log")
CADANGAN = os.path.join(GIO, "skrip", "log", "cadangan_spa")
HARGA_MODAL = os.path.join(GIO, "dashboard", "data", "harga_modal.json")
ARSIP_LAMPIRAN = r"G:\Shared drives\1. DOKUMEN INVOICE SVARNA ALL CABANG\PENGAJUAN SALES"
JEDA = 2  # Kak Intan 13 Nov: hitungan detik sesudah ACC
JAM_KEMBALI = (16, 0)
UJI = "--uji" in sys.argv
KAT_HARGA = {"MEDAN": "BIT MDN", "PALEMBANG": "BIT PLB -0,85%", "BANDUNG": "Umum", "GRESIK": "Umum", "LAMPUNG": "Umum",
             "JAKARTA": "zona 1", "TANGERANG": "zona 1", "KALIMANTAN TIMUR": "zona 3", "MAKASSAR": "zona 3"}
SPV_CABANG = {"PALEMBANG": "Ci Yanty", "LAMPUNG": "Mba Nani", "BANDUNG": "Bu Sulis", "GRESIK": "Mbak Lina"}
BULAN = ["JAN", "FEB", "MAR", "APR", "MEI", "JUN", "JUL", "AGS", "SEPT", "OKT", "NOV", "DES"]
# Kategori pelanggan (tab Umum Accurate) untuk toko baru, buka blokir & ganti KTP = "Umum" di SEMUA cabang
# (admin lewat Kak Intan 4 Des 2026: "toko baru, buka blokir, ganti ktp pilih umum untuk semua cabang").
# Ini kategori PELANGGAN (categoryName), bukan kategori harga (KAT_HARGA).
KAT_PELANGGAN = "Umum"
REKAP_DULU = ("revisi", "edit_tgl")   # edit_harga keluar dari sini 27 Nov 2026: langsung dikerjakan (kerjakan_edit_harga)
# 21 Nov 2026 (Kak Intan: "pengajuan kompen jakarta, palembang, makassar, langsung kompen saja, soalnya kategori
# harganya cuma 1 ya mba, jadi ga perlu cek nama pelanggan dan kategori harganya"): cabang ini tidak mencari akun
# pelanggan di Accurate; kategori harga = KAT_HARGA cabang. Tangerang ikut Jakarta (zona 1).
KOMPEN_SATU_KATEGORI = {"JAKARTA", "TANGERANG", "PALEMBANG", "MAKASSAR"}
ANTRE_ADMIN = {"kompen_sharp": "kompensasi Sharp diurus lewat ACC pabrik, bukan Accurate",
               # 30 Nov 2026: revisi lain-lain (uncheck pajak, hapus penerimaan/retur, ...) dari form baru - admin
               "revisi_lain": "revisi lain-lain dikerjakan admin langsung di Accurate"}
# ganti KTP & buka blokir sudah ditulis bot (aturan MACAN), tapi hanya jalan kalau BOT_KTP=1 di .env
ANTRE_TANPA_KTP = {"ktp": "ganti KTP: bot siap, menunggu BOT_KTP=1 di .env",
                   "buka": "buka blokir: bot siap, menunggu BOT_KTP=1 di .env"}

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def env():
    isi = {}
    if os.path.exists(ENV):
        for b in open(ENV, encoding="utf-8"):
            if "=" in b and not b.lstrip().startswith("#"):
                k, v = b.split("=", 1)
                isi[k.strip()] = v.strip().strip('"')
    return isi


E = env()


def catat(*a):
    t = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a)
    print(t, flush=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(t + "\n")


class PerluTanya(Exception):
    pass


class Dikembalikan(Exception):
    """data pengajuan beda dengan Accurate - kembalikan ke sales (status dikembalikan + catatan)"""


class Sebagian(Exception):
    """sebagian langkah SUDAH tertulis di Accurate, sisanya berhenti (Kak Intan 21 Nov 2026: jangan tampil
    'Gagal - cek agen' kalau DO-nya sudah terhapus; tulis 'Hapus DO berhasil · SO perlu cek')."""
    def __init__(self, ringkas, rinci):
        super().__init__(rinci)
        self.ringkas = ringkas


class Sibuk(Exception):
    """Accurate 429 terus-menerus (kuota token dipakai proses lain) - coba lagi nanti, jangan Gagal"""


_sibuk_sampai = 0.0


# ---------------- penyimpan Apps Script ----------------
def kunci_admin():
    return hmac.new(E["PENGAJUAN_MASTER"].encode(), b"ADMIN", hashlib.sha256).hexdigest()


def apps(isi):
    body = json.dumps({"halaman": "ADMIN", "kunci": kunci_admin(), **isi}).encode()
    req = urllib.request.Request(E["PENGAJUAN_APPS_URL"], data=body, method="POST", headers={"Content-Type": "text/plain;charset=utf-8"})
    with urllib.request.urlopen(req, timeout=60) as r:
        j = json.load(r)
    if not j.get("ok"):
        raise RuntimeError("penyimpan: " + str(j.get("galat")))
    return j


def ubah_pengajuan(pid, data):
    if UJI:
        catat("  [uji] dashboard ->", json.dumps(data, ensure_ascii=False)[:400]); return
    apps({"aksi": "tulis", "tulis": [{"halaman": "pusat", "koleksi": "pengajuan", "id": pid, "mode": "update", "data": data}]})


# ---------------- Accurate (token khusus bot) ----------------
HOST = E.get("ACCURATE_HOST") or "https://zeus.accurate.id"


def _kepala():
    ts = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    sig = base64.b64encode(hmac.new(E["ACCURATE_TULIS_SECRET"].encode(), ts.encode(), hashlib.sha256).digest()).decode()
    return {"Authorization": "Bearer " + E["ACCURATE_TULIS_TOKEN"], "X-Api-Timestamp": ts, "X-Api-Signature": sig}


def acc(ep, params=None, tulis=False):
    url = HOST + "/accurate/api/" + ep
    data = None
    if tulis:
        if UJI:
            catat("  [uji] POST", ep, json.dumps(params, ensure_ascii=False)[:700]); return {"s": True, "d": "uji", "r": {}}
        data = urllib.parse.urlencode(params).encode()
    elif params:
        url += "?" + urllib.parse.urlencode(params)
    # 429 = batas 8 permintaan/detik (bisa terpakai proses lain di database yang sama): tunggu lalu coba lagi
    for coba in range(6):
        req = urllib.request.Request(url, data=data, method="POST" if tulis else "GET", headers=_kepala())
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                j = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and coba < 5:
                time.sleep(1 + coba)
                continue
            if e.code == 429:
                raise Sibuk("Accurate sibuk (HTTP 429, kuota token dipakai proses lain)")
            raise RuntimeError("Accurate HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace")))
    time.sleep(0.15)  # batas Accurate 8 permintaan/detik
    if not j.get("s"):
        raise RuntimeError("Accurate menolak: " + json.dumps(j.get("d"), ensure_ascii=False)[:400])
    return j


def jt(v):
    v = float(v or 0)
    if v >= 1e6:
        return ("%.2f" % (v / 1e6)).rstrip("0").rstrip(".") + "jt"
    return "rp%d" % v


def jt_catatan(v):
    """nominal di kolom Catatan (Kak Intan 10 Des 2026): 50jt, 1,5jt, 1m, 1,5m"""
    v = float(v or 0)
    for bagi, sat in ((1e9, "m"), (1e6, "jt")):
        if v >= bagi:
            return ("%.2f" % (v / bagi)).rstrip("0").rstrip(".").replace(".", ",") + sat
    return "rp%d" % v


def nominal(v):
    """50jt / 50 juta / 50.000.000 / 1,5m / rp1 / angka -> float atau None"""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = re.sub(r"(\d{1,3})\s*(?:hr|hari|h)\b\.?", " ", str(v).lower())
    m = re.search(r"(\d[\d.,]*)\s*(jt|juta|m|miliar|milyar|rb|ribu)?\b", t)
    if not m:
        return None
    sat = {"jt": 1e6, "juta": 1e6, "rb": 1e3, "ribu": 1e3}.get(m[2] or "", 1e9 if m[2] else 1)
    a = m[1]
    a = re.sub(r"[.,]", "", a) if sat == 1 else re.sub(r"\.(?=\d{3}(\D|$))", "", a).replace(",", ".")
    try:
        return round(float(a) * sat)
    except ValueError:
        return None


def tgl_catatan():
    return datetime.date.today().strftime("%d/%m/%Y")


def catatan_acc_bersih(p):
    """Catatan ACC sebenarnya (tanpa teks buatan halaman: "umur ACC N hari · ", "tanpa ACC Ibu...")"""
    t = str(p.get("catatan_acc") or "").strip()
    t = re.sub(r"^umur ACC \d{1,3} hari\s*(·\s*)?", "", t)
    if re.match(r"tanpa ACC Ibu", t, re.I):
        return ""
    return t.strip()


def baris_supplier(p):
    """12 Des 2026 (Kak Intan: "iya tulis ke catatan pelanggan saat bot mengeksekusi"): supplier & rekomendasi toko dari
    form posting ikut ditulis ke catatan Accurate, satu baris tanpa tanggal di bawah baris posting - supaya terbaca
    kotak "Supplier (catatan Accurate)" di dashboard (supplierDari: teks sesudah kata "supplier" sampai " / ")."""
    sup = " ".join(str(p.get("supplier") or "").split())[:120]
    rek = " ".join(str(p.get("rekomendasi") or "").split())[:120]
    return " / ".join(x for x in (("supplier " + sup) if sup else "", ("rekomendasi dari " + rek) if rek else "") if x)


def baris_posting(utama, p):
    """[tanggal] UTAMA + baris supplier/rekomendasi (kalau diisi) + baris Catatan ACC (kalau ada) - format posting
    Kak Intan 10 Des 2026"""
    cat = catatan_acc_bersih(p)
    sr = baris_supplier(p)
    return "%s %s%s%s" % (tgl_catatan(), utama, ("\n" + sr) if sr else "", ("\n" + cat) if cat else "")


def catatan_akhir_dari(notes):
    """Dua tanggal catatan terakhir, sama seperti catatan_akhir di skrip/dashboard_penjualan.py:
    [[dd/mm/yyyy, isi], ...] terbaru dulu. Dipakai tombol Update per pengajuan (isi_toko)."""
    ent, cur = [], None
    for b in [x.strip() for x in str(notes or "").splitlines() if x.strip()]:
        m = re.match(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})\b\s*[:,\-]?\s*(.*)$", b)
        if m:
            th = int(m.group(3)) + (2000 if len(m.group(3)) <= 2 else 0)
            try:
                tg = datetime.date(th, int(m.group(2)), int(m.group(1)))
            except ValueError:
                if cur:
                    cur[2] += " / " + b
                continue
            cur = [tg, tg.strftime("%d/%m/%Y"), m.group(4)]
            ent.append(cur)
        elif cur:
            cur[2] += (" / " if cur[2] else "") + b
    if not ent:
        return []
    dua = sorted({e[0] for e in ent}, reverse=True)[:2]
    return [[e[1], e[2][:300]] for e in sorted(ent, key=lambda e: e[0], reverse=True) if e[0] in dua]


def tambah_catatan(lama, baris):
    """catatan lama dipertahankan, catatan posting baru ditambahkan di bawahnya"""
    return ((lama or "").rstrip() + "\n" + baris).strip()[-2000:]


def limit_acc(p):
    """ACC Limit terisi -> ACC; kosong -> limit pengajuan; dua-duanya kosong -> None (Accurate dipertahankan)"""
    a = nominal(p.get("acc_limit"))
    return a if a is not None else nominal(p.get("nilai"))


def umur_acc_isi(p):
    """umur ACC terisi (field acc_umur, atau acc_tempo toko baru) -> int, else None"""
    for k in ("acc_umur", "acc_tempo"):
        try:
            n = int(float(p.get(k)))
        except (TypeError, ValueError):
            continue
        if n > 0:
            if not 1 <= n <= 180:
                raise PerluTanya("umur ACC %s hari tidak wajar" % n)
            return n
    return None


def rp(v):
    return "{:,.0f}".format(float(v or 0)).replace(",", ".")


def hari_ini():
    return datetime.datetime.now().strftime("%d/%m/%y")


def catatan_baru(lama, baris):
    return ((lama or "").rstrip() + "\n" + baris + " (agen)").strip()[-2000:]


def pelanggan_dari(p):
    pid = p.get("pelanggan_id")
    if not pid:
        # nama akun Accurate dari halaman; kalau kosong (akun baru, belum ada di tarikan malam) pakai nama toko
        for nama in [(p.get("pelanggan_accurate") or "").strip(), (p.get("toko") or "").strip()]:
            if not nama:
                continue
            cocok = {nama.upper(), nama_toko(nama), "TOKO " + nama_toko(nama)}
            ada = [x for x in acc("customer/list.do", {"fields": "id,name,suspended", "filter.keywords.op": "CONTAIN",
                                                        "filter.keywords.val[0]": nama_toko(nama) or nama, "sp.pageSize": "50"})["d"]
                   if str(x.get("name", "")).strip().upper() in cocok]
            # 21 Nov 2026 (TUNAS ELEKTRONIK Palembang): akun lama yang sudah di-suspend bukan kembaran - abaikan
            if len(ada) > 1 and len([x for x in ada if not x.get("suspended")]) == 1:
                ada = [x for x in ada if not x.get("suspended")]
            if len(ada) == 1:
                pid = ada[0]["id"]
                break
    if not pid:
        raise Dikembalikan("cek nama toko: nama akun Accurate '%s' tidak cocok persis satu akun" % (p.get("pelanggan_accurate") or p.get("toko")))
    return acc("customer/detail.do", {"id": pid})["d"]


def sudah_admin(c, kata):
    """catatan akun hari ini sudah memuat nilai yang sama -> admin sudah mengerjakan"""
    t = (hari_ini(), tgl_catatan())
    kata = [kata] if isinstance(kata, str) else kata
    return any(any(x in b for x in t) and any(k.lower() in b.lower() for k in kata) for b in (c.get("notes") or "").splitlines())


# ---------------- syarat (sama dengan syaratKurang di halaman) ----------------
def butuh_spv(p):
    return p.get("jenis") in ("limit", "umur") or (p.get("jenis") in ("toko", "ktp", "buka") and p.get("bayar") and p.get("bayar") != "COD")


def syarat_kurang(p):
    k = []
    j = p.get("jenis")
    konf = p.get("konfirmasi") or {}
    # Kak Intan 30 Nov 2026 (toko baru): "ini gausah aja, yang penting kalau ibu udah klik acc kerjakan aja" -
    # konfirmasi WA KTP/pembayaran tidak lagi menahan toko baru (27 Nov sudah dilepas untuk ganti KTP & buka blokir).
    # Kak Intan 17 Nov 2026 (aturan MACAN): catatan supervisor (Ko Li / Bu Sulis / Mba Nani / Mbak Lina / Ci Yanty)
    # TIDAK lagi menahan eksekusi - "yang penting sudah ada ACC di kolom ACC". Catatannya tetap diisi di halaman dan
    # tetap terlihat di kolom Syarat agen, hanya tidak dipakai menunda pekerjaan lagi.
    # 7 Des 2026 (Kogja, disetujui Kak Intan): isi posting langsung ke admin & Ibu, ceklis SPV tidak lagi menahan ACC
    return k


# ---------------- lampiran: arsip Drive per toko + link di Catatan akun ----------------
def _aman(t):
    return re.sub(r'[\\/:*?"<>|]+', " ", str(t or "")).strip()[:80]


# 30 Nov 2026 (Kak Intan): lampiran pengajuan yang di-ACC TIDAK lagi ditulis sebagai link di catatan pelanggan Accurate,
# tapi disalin langsung ke Drive FOTO TOKO (folder 13qJP7pg..., tersinkron di G:) dengan penamaan yang sama seperti
# unggahan web (polaLampiran di dashboard/index.html): "<TOKO> 1.jpeg" foto toko, "<TOKO> ss", "<TOKO> wa",
# "<TOKO> nota1", "<TOKO> ktp upg", "<TOKO> npwp upg", "<TOKO> spv", lainnya "<TOKO> lain". Nomor lanjut dari berkas
# yang sudah ada, tidak menimpa. Jejak id Drive -> nama di skrip/log/arsip_foto_toko.json supaya tidak dobel.
FOTO_TOKO_ARSIP = r"G:\Shared drives\AI BERSAMA\MIMINRAN\PENGAJUAN SALES\FOTO TOKO"
JEJAK_ARSIP = os.path.join(GIO, "skrip", "log", "arsip_foto_toko.json")
KODE_CABANG = {"JAKARTA": "jkt", "TANGERANG": "jkt", "BANDUNG": "bdg", "PALEMBANG": "plb", "LAMPUNG": "lpg", "MEDAN": "mdn",
               "GRESIK": "sby", "MAKASSAR": "upg", "KALIMANTAN TIMUR": "smd"}
# 3 Des 2026 (admin lewat Kak Intan): format nama "<NAMA TOKO> - <JENIS> - <CBG>", CBG hanya untuk identitas
# (KTP/NPWP); jenis TOKO, NOTA, SS WA, KTP, NPWP. Ganti KTP memakai NAMA AKUN BARU. Berkas kedua dst diberi nomor " 2".
AKHIRAN_LAMPIRAN = {"foto toko": "TOKO", "ss whatsapp": "SS WA", "konfirmasi wa": "SS WA", "invoice supplier lain": "NOTA",
                    "nota kompetitor": "NOTA", "foto nota": "NOTA", "invoice sharp": "NOTA", "konfirmasi spv": "SPV"}


def _aman_nama(s):
    return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]+', " ", str(s or ""))).strip()[:90]


def pola_lampiran(ket, toko, cabang):
    k = str(ket or "").strip().lower()
    kode = KODE_CABANG.get(str(cabang or "").upper(), "").upper()
    a = " - ".join(x for x in (k.upper(), kode) if x) if k in ("ktp", "npwp") else AKHIRAN_LAMPIRAN.get(k, "LAIN")
    return {"judul": _aman_nama(toko).upper() + " - " + a, "wajib": False, "rapat": False}


def nama_berikutnya(pola, folder):
    pat = re.compile("^" + re.escape(pola["judul"]) + r" ?(\d*)(\.[^.]*)?$", re.I)
    maks = 0
    for nm in os.listdir(folder):
        m = pat.match(nm.strip())
        if m:
            maks = max(maks, int(m.group(1)) if m.group(1) else 1)
    if not pola["wajib"] and not maks:
        return pola["judul"]
    return pola["judul"] + ("" if pola["rapat"] else " ") + str(maks + 1)


def arsip_lampiran(p):
    """Salin lampiran pengajuan ke Drive FOTO TOKO (nama sesuai pola web). Kembalikan daftar nama berkas yang disalin.
    Foto yang memang diambil dari FOTO TOKO (foto otomatis) dilewati. Gagal arsip tidak menggagalkan pengajuan."""
    hasil = []
    if UJI or not os.path.isdir(FOTO_TOKO_ARSIP):
        return hasil
    try:
        jejak = json.load(open(JEJAK_ARSIP, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        jejak = {}
    toko = p.get("toko") or p.get("pelanggan_accurate") or ""
    if p.get("jenis") == "ktp" and p.get("akun_baru"):
        toko = p["akun_baru"]   # ganti KTP: nama berkas memakai NAMA AKUN BARU
    hasil_sama = []
    for f in p.get("foto") or []:
        m = re.search(r"/d/([\w-]{20,})", f.get("url") or "")
        if not m or f.get("otomatis") or m.group(1) in jejak:
            continue
        try:
            url = "https://drive.usercontent.google.com/download?id=%s&export=download" % m.group(1)
            with urllib.request.urlopen(url, timeout=120) as r:
                isi = r.read()
                jenis_isi = r.headers.get("Content-Type", "")
            if not isi or jenis_isi.startswith("text/html"):
                raise RuntimeError("unduhan kosong / bukan berkas (%s)" % jenis_isi)
            # 1 Des 2026: foto yang dilampirkan sales sering SAMA PERSIS dengan foto toko yang sudah ada di folder
            # (mis. TOKO AKBAR a/b) - isinya dicocokkan (MD5) dengan berkas toko itu, kalau sama tidak disalin lagi
            md5 = hashlib.md5(isi).hexdigest()
            awal = _aman_nama(toko).upper()
            sama = next((nm for nm in os.listdir(FOTO_TOKO_ARSIP) if nm.upper().startswith(awal)
                         and os.path.getsize(os.path.join(FOTO_TOKO_ARSIP, nm)) == len(isi)
                         and hashlib.md5(open(os.path.join(FOTO_TOKO_ARSIP, nm), "rb").read()).hexdigest() == md5), None)
            if sama:
                jejak[m.group(1)] = sama
                hasil_sama.append(sama)
                continue
            ext = os.path.splitext(f.get("nama") or "")[1].lower() or {"image/png": ".png", "application/pdf": ".pdf"}.get(jenis_isi.split(";")[0], ".jpeg")
            if ext == ".jpg":
                ext = ".jpeg"   # pola folder FOTO TOKO
            nama = nama_berikutnya(pola_lampiran(f.get("ket"), toko, p.get("cabang")), FOTO_TOKO_ARSIP) + ext
            tujuan = os.path.join(FOTO_TOKO_ARSIP, nama)
            with open(tujuan + ".tmp", "wb") as w:
                w.write(isi)
            os.replace(tujuan + ".tmp", tujuan)
            if os.path.getsize(tujuan) != len(isi):
                raise RuntimeError("ukuran berkas di Drive tidak sama")
            jejak[m.group(1)] = nama
            hasil.append(nama)
        except Exception as e:  # noqa: BLE001
            catat("  arsip foto toko gagal:", f.get("nama"), e)
    if hasil_sama:
        catat("  arsip FOTO TOKO: sudah ada (isi sama):", ", ".join(hasil_sama))
    if hasil or hasil_sama:
        os.makedirs(os.path.dirname(JEJAK_ARSIP), exist_ok=True)
        with open(JEJAK_ARSIP, "w", encoding="utf-8") as w:
            json.dump(jejak, w, ensure_ascii=False, indent=1)
    if hasil:
        catat("  arsip FOTO TOKO:", ", ".join(hasil))
    p["_lampiran_acc"] = list(dict.fromkeys((p.get("_lampiran_acc") or []) + hasil + hasil_sama))   # 9 Des 2026: antre unggah ke Accurate
    return hasil


# ---------------- arsip foto REVISI NOTA yang sudah dikerjakan (Kak Intan 3 Des 2026) ----------------
# "foto revisi nota yang udah dikerjain disimpan ke sini, sesuai cabang dan tanggal pengajuan": Drive
# AI BERSAMA > MIMINRAN > PENGAJUAN SALES > FOTO NOTA REVISI (11qtAb-Dr8f...) / <CABANG> / <yyyy-mm> / <tgl pengajuan yyyy-mm-dd> /
# "<NAMA TOKO> - NOTA - <NO DO>.jpeg" (berkas kedua dst " 2"). Hanya pengajuan revisi (qty/harga/tanggal/lain) berstatus
# selesai. Jejak id Drive -> nama di skrip/log/arsip_foto_revisi.json supaya tidak disalin dua kali. Maks 15 berkas per
# putaran supaya foto lama (susulan) tidak menahan putaran ACC.
FOTO_REVISI = r"G:\Shared drives\AI BERSAMA\MIMINRAN\PENGAJUAN SALES\FOTO NOTA REVISI"
JEJAK_REVISI = os.path.join(GIO, "skrip", "log", "arsip_foto_revisi.json")
JENIS_REVISI = ("revisi", "edit_harga", "edit_tgl", "revisi_lain")


def _unduh_drive(fid):
    url = "https://drive.usercontent.google.com/download?id=%s&export=download" % fid
    with urllib.request.urlopen(url, timeout=120) as r:
        isi = r.read()
        jenis_isi = r.headers.get("Content-Type", "")
    if not isi or jenis_isi.startswith("text/html"):
        raise RuntimeError("unduhan kosong / bukan berkas (%s)" % jenis_isi)
    return isi, jenis_isi


def arsip_foto_revisi(semua, maks=15):
    if UJI or not os.path.isdir(FOTO_REVISI):
        return 0
    try:
        jejak = json.load(open(JEJAK_REVISI, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        jejak = {}
    n = 0
    for pid, p in semua.items():
        if n >= maks:
            break
        if p.get("jenis") not in JENIS_REVISI or (p.get("status") or "") != "selesai":
            continue
        for f in p.get("foto") or []:
            m = re.search(r"/d/([\w-]{20,})", f.get("url") or "")
            if not m or m.group(1) in jejak or n >= maks:
                continue
            try:
                isi, jenis_isi = _unduh_drive(m.group(1))
                tg = str(p.get("tgl") or "tanpa tanggal")[:10]
                # 3 Des 2026 (Kak Intan): ada folder per bulan juga -> <CABANG> / <yyyy-mm> / <yyyy-mm-dd>
                folder = os.path.join(FOTO_REVISI, _aman_nama(p.get("cabang") or "TANPA CABANG").upper(), tg[:7], tg)
                os.makedirs(folder, exist_ok=True)
                ext = os.path.splitext(f.get("nama") or "")[1].lower() or {"image/png": ".png", "application/pdf": ".pdf"}.get(jenis_isi.split(";")[0], ".jpeg")
                ext = ".jpeg" if ext == ".jpg" else ext
                no = _aman_nama(re.sub(r"\s+", "", str(p.get("nomor") or "")).upper())
                judul = _aman_nama(p.get("toko") or p.get("pelanggan_accurate") or "TANPA TOKO").upper() + " - NOTA" + (" - " + no if no else "")
                nama = nama_berikutnya({"judul": judul, "wajib": False, "rapat": False}, folder) + ext
                tujuan = os.path.join(folder, nama)
                with open(tujuan + ".tmp", "wb") as w:
                    w.write(isi)
                os.replace(tujuan + ".tmp", tujuan)
                if os.path.getsize(tujuan) != len(isi):
                    raise RuntimeError("ukuran berkas di Drive tidak sama")
                jejak[m.group(1)] = os.path.relpath(tujuan, FOTO_REVISI)
                n += 1
            except Exception as e:  # noqa: BLE001
                catat("  arsip foto revisi gagal:", pid, p.get("toko"), f.get("nama"), e)
    if n:
        os.makedirs(os.path.dirname(JEJAK_REVISI), exist_ok=True)
        with open(JEJAK_REVISI, "w", encoding="utf-8") as w:
            json.dump(jejak, w, ensure_ascii=False, indent=1)
        catat("ARSIP FOTO REVISI:", n, "berkas ->", FOTO_REVISI)
    return n


# ---------------- foto toko otomatis (admin lewat Kak Intan, 30 Nov 2026) ----------------
# "pengajuan posting makassar kecuali toko baru sama buka blokir minta dilampirin foto toko ambil otomatis dari
# Drive FOTO TOKO, dicari by nama toko". Folder itu tersinkron di G: (shared drive AI BERSAMA). Foto toko di sana
# bernama "<NAMA TOKO>.jpeg" / "<NAMA TOKO> 3.jpeg" / "<NAMA TOKO> a.jpeg"; KTP, NPWP, ss, wa, nota TIDAK diambil.
# Foto disalin lewat penyimpan Apps Script (halaman makassar) supaya link-nya bisa dibuka siapa saja seperti
# lampiran biasa. Dicoba SEKALI per pengajuan (field foto_otomatis), jadi tidak berulang tiap putaran.
FOTO_TOKO = r"G:\Shared drives\AI BERSAMA\MIMINRAN\PENGAJUAN SALES\FOTO TOKO"
FOTO_OTO_CABANG = {"MAKASSAR": "makassar"}
FOTO_OTO_JENIS = ("limit", "umur", "ktp")     # isi posting tanpa toko baru & buka blokir
FOTO_OTO_MAKS = 8
TIPE_FOTO = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def _norm_foto(s):
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", str(s or "").upper()).split())


def cari_foto_toko(*nama):
    """berkas foto toko di FOTO_TOKO yang namanya = nama toko (+ nomor / satu huruf), terbaru dulu"""
    target = {_norm_foto(n) for n in nama if _norm_foto(n)}
    target |= {t[5:] for t in target if t.startswith("TOKO ")} | {"TOKO " + t for t in target if not t.startswith("TOKO ")}
    if not target or not os.path.isdir(FOTO_TOKO):
        return []
    hasil = []
    for f in os.scandir(FOTO_TOKO):
        dasar, ext = os.path.splitext(f.name)
        if not f.is_file() or ext.lower() not in TIPE_FOTO:
            continue
        n = _norm_foto(dasar)
        n2 = re.sub(r" (\d+|[A-Z])$", "", n)
        if n in target or n2 in target:
            hasil.append(f)
    hasil.sort(key=lambda f: f.stat().st_mtime, reverse=True)
    return hasil[:FOTO_OTO_MAKS]


def unggah_sebagai(halaman, path):
    """salin satu berkas ke Drive penyimpan (aksi unggah hanya untuk kunci halaman, bukan ADMIN)"""
    kunci = hmac.new(E["PENGAJUAN_MASTER"].encode(), halaman.encode(), hashlib.sha256).hexdigest()
    with open(path, "rb") as r:
        b64 = base64.b64encode(r.read()).decode()
    body = json.dumps({"halaman": halaman, "kunci": kunci, "oleh": halaman + ":bot foto", "aksi": "unggah",
                       "tipe": TIPE_FOTO[os.path.splitext(path)[1].lower()], "nama": os.path.basename(path),
                       "folder": "FOTO TOKO OTOMATIS", "b64": b64}).encode()
    req = urllib.request.Request(E["PENGAJUAN_APPS_URL"], data=body, method="POST", headers={"Content-Type": "text/plain;charset=utf-8"})
    with urllib.request.urlopen(req, timeout=120) as r:
        j = json.load(r)
    if not j.get("ok"):
        raise RuntimeError("unggah: " + str(j.get("galat")))
    return j["url"]


def foto_otomatis(semua):
    for pid, p in list(semua.items()):
        hal = FOTO_OTO_CABANG.get(str(p.get("cabang") or "").upper())
        if (not hal or p.get("jenis") not in FOTO_OTO_JENIS or p.get("foto_otomatis")
                or (p.get("status") or "menunggu") in ("selesai", "ditolak")):
            continue
        fs = list(p.get("foto") or [])
        sudah = {f.get("nama") for f in fs}
        cocok = [f for f in cari_foto_toko(p.get("toko"), p.get("pelanggan_accurate")) if f.name not in sudah]
        jam = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        if UJI:
            catat("  [uji] foto otomatis", pid, p.get("toko"), [f.name for f in cocok]); continue
        baru = []
        for f in cocok:
            try:
                baru.append({"url": unggah_sebagai(hal, f.path), "nama": f.name, "ket": "foto toko (Drive)", "otomatis": True})
            except Exception as e:  # noqa: BLE001
                catat("  foto otomatis gagal:", f.name, e)
        teks = ("%d foto dari Drive FOTO TOKO" % len(baru)) if baru else "tidak ada foto toko bernama ini di Drive FOTO TOKO"
        if cocok and not baru:
            continue   # unggah gagal semua: coba lagi putaran berikutnya
        data = {"foto_otomatis": teks, "foto_otomatis_jam": jam}
        if baru:
            data["foto"] = fs + baru
        ubah_pengajuan(pid, data)
        semua[pid] = {**p, **data}
        catat("FOTO OTOMATIS", pid, p.get("toko"), teks)


# ---------------- foto NOTA toko otomatis (Kak Intan 11 Des 2026) ----------------
# "pengajuan posting yang tempo, lampirannya juga otomatis ambilin foto nota toko dari drive (nama toko nota)".
# Semua cabang, posting tempo (= butuh_spv: naik limit/umur, toko baru/ganti KTP/buka blokir yang bukan COD).
# Nama berkas di FOTO TOKO: "<TOKO> nota1", "<TOKO> nota 2", "<TOKO> NOTA7", "<TOKO> - NOTA 2" (pola web).
# Dicoba SEKALI per pengajuan (field nota_otomatis).
NOTA_OTO_MAKS = 8


def cari_foto_nota(*nama):
    target = {_norm_foto(n) for n in nama if _norm_foto(n)}
    target |= {t[5:] for t in target if t.startswith("TOKO ")} | {"TOKO " + t for t in target if not t.startswith("TOKO ")}
    if not target or not os.path.isdir(FOTO_TOKO):
        return []
    hasil = []
    for f in os.scandir(FOTO_TOKO):
        dasar, ext = os.path.splitext(f.name)
        if not f.is_file() or ext.lower() not in TIPE_FOTO:
            continue
        m = re.match(r"(.+?) NOTA ?\d*$", _norm_foto(dasar))
        if m and m.group(1) in target:
            hasil.append(f)
    hasil.sort(key=lambda f: f.stat().st_mtime, reverse=True)
    return hasil[:NOTA_OTO_MAKS]


CACHE_NOTA_URL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache_foto_nota.json")


def url_nota(hal, f):
    """unggah sekali per berkas (nama + waktu ubah) - pencarian berikutnya memakai link yang sama"""
    try:
        c = json.load(open(CACHE_NOTA_URL, encoding="utf-8"))
    except (OSError, ValueError):
        c = {}
    k = "%s|%d" % (f.name, int(f.stat().st_mtime))
    if not c.get(k):
        c[k] = unggah_sebagai(hal, f.path)
        with open(CACHE_NOTA_URL, "w", encoding="utf-8") as w:
            json.dump(c, w, ensure_ascii=False, indent=0)
    return c[k]


def jawab_foto_nota(q, hal):
    toko = str(q.get("toko") or "").strip()
    hal_cab = {c: h for h, cs in CAB_HAL_NOTA.items() for c in cs}
    # halaman cabang memakai kuncinya sendiri; pusat/admin memakai halaman cabang toko itu (aksi unggah bukan untuk ADMIN)
    hal_u = hal if hal in CAB_HAL_NOTA else hal_cab.get(str(q.get("cabang") or "").upper()) or "jakarta"
    fs = cari_foto_nota(toko)
    foto = []
    for f in fs:
        try:
            foto.append({"nama": f.name, "url": url_nota(hal_u, f)})
        except Exception as e:  # noqa: BLE001
            catat("  foto nota gagal diunggah:", f.name, e)
    if fs and not foto:
        return {"ok": False, "galat": "Foto nota ada di Drive tetapi gagal disiapkan."}
    return {"ok": True, "foto": foto, "dicari": _norm_foto(toko) + " NOTA"}


def nota_otomatis(semua):
    hal_cab = {c: h for h, cs in CAB_HAL_NOTA.items() for c in cs}
    for pid, p in list(semua.items()):
        if (not butuh_spv(p) or p.get("nota_otomatis") or p.get("dihapus")
                or (p.get("status") or "menunggu") in ("selesai", "ditolak")):
            continue
        hal = hal_cab.get(str(p.get("cabang") or "").upper())
        if not hal:
            continue
        fs = list(p.get("foto") or [])
        sudah = {f.get("nama") for f in fs}
        cocok = [f for f in cari_foto_nota(p.get("toko"), p.get("pelanggan_accurate")) if f.name not in sudah]
        if UJI:
            catat("  [uji] nota otomatis", pid, p.get("toko"), [f.name for f in cocok]); continue
        baru = []
        for f in cocok:
            try:
                baru.append({"url": url_nota(hal, f), "nama": f.name, "ket": "invoice supplier lain", "otomatis": True})
            except Exception as e:  # noqa: BLE001
                catat("  nota otomatis gagal:", f.name, e)
        if cocok and not baru:
            continue   # unggah gagal semua: coba lagi putaran berikutnya
        teks = ("%d foto nota dari Drive FOTO TOKO" % len(baru)) if baru else "tidak ada foto nota bernama toko ini di Drive FOTO TOKO"
        data = {"nota_otomatis": teks, "nota_otomatis_jam": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
        if baru:
            data["foto"] = fs + baru
        ubah_pengajuan(pid, data)
        semua[pid] = {**p, **data}
        catat("NOTA OTOMATIS", pid, p.get("toko"), teks)


def catatan_lampiran(notes, p):
    # 30 Nov 2026 (Kak Intan): link Drive TIDAK ditulis lagi di catatan pelanggan - lampiran disalin ke FOTO TOKO
    arsip_lampiran(p)
    return notes


# ---------------- MACAN: limit, umur, toko ----------------
def kerjakan_limit(p):
    c = pelanggan_dari(p)
    baru = limit_acc(p)   # 10 Des 2026: ACC Limit terisi -> ACC, kosong -> pengajuan
    if not baru:
        raise Dikembalikan("cek limit: nilai limit kosong")
    baru = float(baru)
    umur_baru = umur_acc_isi(p)   # ACC Umur terisi -> dipasang juga; kosong -> umur di Accurate dipertahankan
    lama = float(c.get("customerLimitAmountValue") or 0) if c.get("customerLimitAmount") else 0
    if baru < lama and p.get("acc_limit") is None:
        # aturan MACAN: ACC "OK" = limit JADI angka pengajuan; "+X" / "naik X" = limit lama + X. Bot tidak menebak.
        raise Dikembalikan("cek limit: limit diajukan %s lebih kecil dari limit sekarang %s - kalau maksudnya naik %s jadi %s, "
                         "isi limit TOTAL yang diminta, atau Ibu tulis nominalnya di kolom ACC" % (jt(baru), jt(lama), jt(baru), jt(lama + baru)))
    sem = p.get("status") == "acc_sementara"
    # format admin: "26/10/26 naik 25jt dr 100jt" = naik SELISIHNYA dari limit lama (Kak Intan 13 Nov 2026)
    arah = "naik" if baru >= lama else "turun"
    # format catatan posting (Kak Intan 10 Des 2026): "10/12/2026 NAIK LIMIT JADI 50jt DARI 30jt" / "BUKA BLOKIR 1,5m"
    umur_lama = int(c.get("customerLimitAgeValue") or 0) if c.get("customerLimitAge") else 0
    if p.get("jenis") == "buka":
        utama = "BUKA BLOKIR %s" % jt_catatan(baru)
    else:
        utama = "%s LIMIT JADI %s DARI %s" % ("NAIK" if arah == "naik" else "TURUN", jt_catatan(baru), jt_catatan(lama))
    if umur_baru and umur_baru != umur_lama:
        utama += "\n%s UMUR JADI %s HARI DARI %s HARI" % (tgl_catatan(), umur_baru, umur_lama)
    if sem:
        utama += " SEMENTARA S.D. 16.00"
    ket = baris_posting(utama, p)
    if sudah_admin(c, ["%s %s" % (arah, jt(abs(baru - lama))), utama.splitlines()[0]]):
        return "sudah dikerjakan admin (catatan akun hari ini sama), Accurate tidak diubah", {}
    simpan = {"id": c["id"], "customerLimitAmount": "true", "customerLimitAmountValue": str(int(baru)),
              "notes": catatan_lampiran(tambah_catatan(c.get("notes"), ket), p)}
    if umur_baru and umur_baru != umur_lama:
        simpan.update({"customerLimitAge": "true", "customerLimitAgeValue": str(umur_baru)})
    if p.get("jenis") == "buka":
        simpan["categoryName"] = KAT_PELANGGAN   # 4 Des 2026: buka blokir -> kategori pelanggan Umum
    acc("customer/save.do", simpan, tulis=True)
    if not UJI:
        c2 = acc("customer/detail.do", {"id": c["id"]})["d"]
        if float(c2.get("customerLimitAmountValue") or 0) != baru:
            raise RuntimeError("dibaca ulang: limit di Accurate %s, bukan %s" % (jt(c2.get("customerLimitAmountValue")), jt(baru)))
        if umur_baru and umur_baru != umur_lama and int(c2.get("customerLimitAgeValue") or 0) != umur_baru:
            raise RuntimeError("dibaca ulang: umur di Accurate %s, bukan %s" % (c2.get("customerLimitAgeValue"), umur_baru))
    tambah = ""
    if lama == 1:
        # aturan MACAN: buka blokir ditandai HIJAU dan tab Penjualan akun dicek - akun yang diblokir sering
        # salesman-nya kosong dan kategori harganya masih "Umum" padahal cabangnya berkategori khusus.
        # Alasan blokir = baris "blokir" terakhir di catatan akun (Kogja 18 Nov 2026).
        kat = (c.get("priceCategory") or {}).get("name")
        wajib = KAT_HARGA.get((p.get("cabang") or c.get("customerBranchName") or "").upper())
        sls = (c.get("salesman") or {}).get("name") if isinstance(c.get("salesman"), dict) else None
        tambah = " | buka blokir: salesman %s, kategori harga %s%s" % (
            sls or "KOSONG - admin isi", kat or "kosong",
            "" if not wajib or (kat or "").strip().lower() == wajib.lower() else " (cabang ini memakai %s - admin cek)" % wajib)
        alasan = [b.strip() for b in (c.get("notes") or "").splitlines() if "blokir" in b.lower()]
        if alasan:
            tambah += " | alasan blokir di catatan: " + alasan[-1][:140]
    lama_simpan = {"limit": lama, "limit_aktif": bool(c.get("customerLimitAmount")), "id": c["id"]}
    if umur_baru and umur_baru != umur_lama:
        lama_simpan.update({"umur": umur_lama, "umur_aktif": bool(c.get("customerLimitAge"))})
        tambah = ", umur %s -> %s hari%s" % (umur_lama, umur_baru, tambah)
    return "limit %s -> %s, id %s%s" % (jt(lama), jt(baru), c["id"], tambah), lama_simpan


def umur_acc(p):
    """Umur yang di-ACC. 8 Des 2026 (TOKO 7 PUTRA: diajukan 30 hr, kolom ACC ditulis "21hr", bot memasang 30):
    angka hari di kolom ACC MENANG atas pengajuan. Catatan yang menyebut hari lain tapi tidak jelas -> PERLU TANYA."""
    minta, cat = int(p.get("nilai") or 0), str(p.get("catatan_acc") or "").strip()
    m = re.match(r"umur ACC (\d{1,3}) hari", cat) or re.fullmatch(
        r"(?:(?:acc|ok|oke|okay|ya|setuju|jadi|umur|tempo|net|kasih|saja|aja)\W*)*(\d{1,3})\s*(?:hr|hari|h)?(?:\W*(?:ya|saja|aja|dulu|acc|ok|oke))*\W*", cat, re.I)
    if m:
        n = int(m.group(1))
        if not 1 <= n <= 180:
            raise PerluTanya("umur di kolom ACC %s hari tidak wajar" % n)
        return n
    lain = {int(x) for x in re.findall(r"(?<!\d)(\d{1,3})\s*(?:hr|hari)\b", cat, re.I)} - {minta}
    if lain:
        raise PerluTanya("umur diajukan %s hari, kolom ACC menulis \"%s\" - isi kolom Umur ACC dengan angkanya saja" % (minta, cat[:120]))
    return minta


def kerjakan_umur(p):
    c = pelanggan_dari(p)
    baru = umur_acc_isi(p) or umur_acc(p)   # 10 Des 2026: kolom Umur ACC (acc_umur) menang; lalu catatan / pengajuan
    if not baru:
        raise Dikembalikan("cek umur: umur (hari) kosong")
    aktif = bool(c.get("customerLimitAge"))
    lama = int(c.get("customerLimitAgeValue") or 0) if aktif else 0
    sem = p.get("status") == "acc_sementara"
    if aktif and baru == lama:
        return "umur tetap %s hari sesuai ACC, Accurate tidak diubah" % lama, {}
    utama = "UMUR JADI %s HARI DARI %s HARI%s" % (baru, lama, " SEMENTARA S.D. 16.00" if sem else "")
    ket = baris_posting(utama, p)
    if sudah_admin(c, ["umur %s" % baru, "UMUR JADI %s HARI" % baru]):
        return "sudah dikerjakan admin, Accurate tidak diubah", {}
    acc("customer/save.do", {"id": c["id"], "customerLimitAge": "true", "customerLimitAgeValue": str(baru),
                             "notes": catatan_lampiran(tambah_catatan(c.get("notes"), ket), p)}, tulis=True)
    if not UJI:
        c2 = acc("customer/detail.do", {"id": c["id"]})["d"]
        if int(c2.get("customerLimitAgeValue") or 0) != baru:
            raise RuntimeError("dibaca ulang: umur di Accurate %s, bukan %s" % (c2.get("customerLimitAgeValue"), baru))
    return "umur %s -> %s hari, id %s%s" % (lama, baru, c["id"], "" if aktif else " | batas umur akun tadinya TIDAK aktif"), \
        {"umur": lama, "umur_aktif": aktif, "id": c["id"]}


def nama_toko(t):
    t = re.sub(r"\s+", " ", (t or "").strip().upper())
    return re.sub(r"^TOKO\s+", "", t)


def kerjakan_toko(p):
    # 7 Des 2026 (Kogja lewat Kak Intan): nama & ID pelanggan toko baru SAMA PERSIS dengan yang diajukan ("TOKO " tidak dibuang)
    nama = re.sub(r"\s+", " ", str(p.get("toko") or "")).strip()
    inti = nama_toko(nama)
    if not nama:
        raise Dikembalikan("cek nama toko: nama toko kosong")
    for f in ("alamat", "hp", "owner"):
        if not str(p.get(f) or "").strip():
            raise Dikembalikan("cek data toko: isian kosong - " + f)
    ada = acc("customer/list.do", {"fields": "id,name,customerNo", "filter.keywords.op": "CONTAIN", "filter.keywords.val[0]": inti or nama, "sp.pageSize": "50"})["d"]
    if any(nama_toko(x.get("name")) == inti for x in ada):
        return "sudah ada akun bernama %s (dibuat admin?), Accurate tidak diubah" % nama, {}
    # ID Pelanggan = nama pelanggan (Kogja 16 Nov 2026); ID sudah dipakai akun lain -> tanya, jangan menebak
    if any(str(x.get("customerNo", "")).strip().upper() == nama.upper() for x in ada):
        raise PerluTanya("ID pelanggan %s sudah dipakai akun lain - admin tentukan ID" % nama)
    # Kogja 27 Nov 2026: "setiap buat akun baru, pastikan nomor NIK/NPWP yang didaftarkan belum pernah dipakai
    # di akun manapun" - NIK/NPWP kembar bikin dua akun untuk satu wajib pajak dan faktur pajaknya salah alamat.
    kembar_nik = akun_ber_nik(p.get("nik"))
    if kembar_nik:
        raise PerluTanya("NIK/NPWP %s sudah dipakai akun lain: %s - admin pastikan dulu akun mana yang dipakai"
                         % (kembar_nik[0], "; ".join("%s / %s" % (x.get("name"), x.get("customerNo")) for x in kembar_nik[1])))
    cab = (p.get("cabang") or "").upper()
    kat = "ONLINE TOKO" if (p.get("jenis_toko") or "").upper() == "ONLINE" else KAT_HARGA.get(cab)
    if not kat:
        raise PerluTanya("kategori harga untuk cabang %s belum ada aturannya" % cab)
    cod = bool(p.get("acc_cod")) or not p.get("bayar") or p.get("bayar") == "COD"
    hari = 1 if cod else int(umur_acc_isi(p) or p.get("tempo") or 30)
    termin = "C.O.D" if cod else "net %d" % hari
    limit = limit_acc(p)
    if not limit:
        raise PerluTanya("limit ACC kosong")
    pkp = str(p.get("pkp") or "").strip().upper()
    diskon = "pkp" if pkp in ("PKP", "YA", "TRUE", "1") else "non pkp"
    data = {"name": nama, "customerNo": nama, "transDate": datetime.date.today().strftime("%d/%m/%Y"), "branchName": cab,
            "categoryName": KAT_PELANGGAN, "priceCategoryName": kat, "discountCategoryName": diskon, "termName": termin,
            "customerLimitAmount": "true", "customerLimitAmountValue": str(int(float(limit))),
            "customerLimitAge": "true", "customerLimitAgeValue": str(hari),
            "billStreet": (p.get("alamat") or "")[:250], "mobilePhone": (p.get("hp") or "")[:30],
            "notes": catatan_lampiran(baris_posting("TOKO BARU", p), p)}   # format posting Kak Intan 10 Des 2026
    pajak, ket_pajak = data_pajak(p, kat)
    data.update(pajak)
    if p.get("sales_id"):
        try:
            data["salesmanNumber"] = acc("employee/detail.do", {"id": p["sales_id"]})["d"].get("number") or ""
        except Exception:  # noqa: BLE001
            pass
    r = acc("customer/save.do", data, tulis=True)
    rid = (r.get("r") or {}).get("id") if isinstance(r.get("r"), dict) else None
    sales_ok = ""
    if rid and not UJI:
        c2 = acc("customer/detail.do", {"id": rid})["d"]
        sales_ok = "" if c2.get("defaultSalesmanId") or c2.get("salesman") else " | sales belum terpasang - admin isi"
        # baca ulang pajak: yang tidak tersimpan dilaporkan, tidak ditebak
        beda = [k for k, v in pajak.items() if k in ("documentCode", "customerTaxType", "wpType", "wpNumber", "wpName", "nitku", "taxStreet")
                and str(c2.get(k) or "") != v]
        if beda:
            ket_pajak += " | PAJAK TIDAK TERSIMPAN: " + ", ".join(beda) + " - admin isi manual"
    return ("akun %s dibuat, id %s, %s, diskon %s, termin %s, umur %s hari, limit %s%s | pajak: %s" % (
                nama, rid, kat, diskon, termin, hari, jt(limit), sales_ok, ket_pajak)), {"id_baru": rid}


def data_pajak(p, kat):
    """Template pajak pelanggan baru (Kak Intan 13 Nov 2026):
    online marketplace -> Digunggung; selain itu Faktur Pajak, detail 04 - DPP Nilai Lain.
    Nomor Wajib Pajak = NIK/NPWP pengajuan; NITKU = nomor 16 digit + 000000; Nama Wajib Pajak = owner (NIK);
    alamat pajak TIDAK sama dengan alamat penagihan, diisi alamat pajak / KTP dari pengajuan."""
    online = (p.get("jenis_toko") or "").upper() == "ONLINE" or kat == "ONLINE TOKO"
    no = re.sub(r"\D", "", str(p.get("nik") or ""))
    d = {"documentCode": "DIGUNGGUNG" if online else "CTAS_INVOICE"}
    if not online:
        d["customerTaxType"] = "CTAS_DPP_NILAI_LAIN"
    ket = "Digunggung" if online else "Faktur Pajak, 04 - DPP Nilai Lain"
    if len(no) == 15:
        no = "0" + no  # NPWP lama 15 digit -> 16 digit Coretax
    if len(no) != 16:
        return d, ket + " | NIK/NPWP tidak 16 digit (%s) - admin isi tab Pajak" % (p.get("nik") or "kosong")
    npwp = no.startswith("0")  # NIK tidak pernah diawali 0; NPWP badan 16 digit diawali 0
    d.update({"wpType": "NPWP" if npwp else "NIK", "wpNumber": no, "nitku": no + "000000", "countryCode": "IDN"})
    # = tombol rantai "Ambil Nama Wajib Pajak dari NPWP" di tab Pajak (endpoint yang dipanggil tombol itu)
    # 10 Des 2026 (Kak Intan): DJP kadang lambat - TOKO SABANG BARU "tidak ditemukan" jam 15.17, padahal sesudahnya
    # ketemu. Dicoba 3x sebelum dianggap tidak ada.
    djp = {}
    for coba in range(3):
        try:
            djp = acc("company/load-npwp-information.do", {"wpNpwp": no})["d"] or {}
        except Sibuk:
            raise
        except Exception:  # noqa: BLE001
            djp = {}
        if djp.get("wpName"):
            break
        time.sleep(5)
    if not djp.get("wpName"):
        # 1 Des 2026 (Kak Intan): "yang kaya gini tetep dilanjut kerjain aja, diisi manual aja ya Nomor Wajib Pajak, nama
        # Wajib Pajak, alamat dll nya" - dulu Dikembalikan "cek pajak". Sekarang nama = owner pengajuan (nama sesuai
        # KTP/NPWP), alamat pajak = alamat pajak pengajuan (cadangan: alamat toko). Hanya kalau datanya juga kosong
        # pengajuan dikembalikan, dengan menyebut isian yang kosong.
        # Isian yang kosong TIDAK menahan pekerjaan ("tetep dilanjut kerjain aja"): akun tetap dibuat, yang kosong
        # ditulis di keterangan supaya admin melengkapinya manual di tab Pajak Accurate.
        alamat = str(p.get("alamat_pajak") or "").strip() or str(p.get("alamat") or "").strip()
        # 1 Des 2026: kolom baru "Nama sesuai NIK / NPWP" (nama_wp) dulu, cadangan nama owner
        nama = str(p.get("nama_wp") or p.get("owner") or "").strip().upper()[:100]
        kurang = []
        if nama:
            d["wpName"] = nama
        else:
            kurang.append("Nama Wajib Pajak")
        if not online:
            d["taxSameAsBill"] = "false"
            if alamat:
                d["taxStreet"] = alamat[:250]
            else:
                kurang.append("alamat pajak")
        ket += ", %s %s TIDAK ditemukan di DJP - diisi manual dari pengajuan%s%s%s" % (
            d["wpType"], no, (": " + nama) if nama else "",
            " (alamat pajak kosong, dipakai alamat toko)" if not online and alamat and not p.get("alamat_pajak") else "",
            (" | ADMIN ISI MANUAL di tab Pajak: " + ", ".join(kurang)) if kurang else "")
        return d, ket
    d["wpName"] = djp["wpName"].strip()
    # 10 Des 2026 (Kak Intan): klik Nama Wajib Pajak -> alamat pajak muncul otomatis = terdaftar sebagai NPWP,
    # jadi Tipe ID Pajak NPWP (NIK yang sudah jadi NPWP). Tidak muncul -> tetap NIK (cabang di atas).
    if (djp.get("companyAddress") or "").strip():
        d["wpType"] = "NPWP"
    alamat_djp = (djp.get("companyAddress") or "").strip()
    if not online:
        d["taxSameAsBill"] = "false"  # tidak dicentang: alamat pajak dari DJP
        if alamat_djp or p.get("alamat_pajak"):
            d["taxStreet"] = (alamat_djp or str(p["alamat_pajak"]).strip())[:250]
        if djp.get("companyCity"):
            d["taxCity"] = djp["companyCity"]
    ket += ", %s %s, nama & alamat dari DJP: %s" % (d["wpType"], no, d["wpName"])
    if not online and not alamat_djp:
        ket += " | alamat DJP kosong%s" % (" - dipakai alamat pajak pengajuan" if p.get("alamat_pajak") else " - admin isi alamat pajak")
    return d, ket


def kembalikan_sementara(p):
    lama = p.get("eksekusi_lama") or {}
    if not lama.get("id"):
        return
    c = acc("customer/detail.do", {"id": lama["id"]})["d"]
    if p["jenis"] == "limit":
        par = {"id": lama["id"], "customerLimitAmount": "true" if lama.get("limit_aktif") else "false",
               "customerLimitAmountValue": str(int(float(lama.get("limit") or 0)))}
        ket = "%s limit dikembalikan ke %s (acc sementara selesai)" % (hari_ini(), jt(lama.get("limit")))
    else:
        par = {"id": lama["id"], "customerLimitAge": "true" if lama.get("umur_aktif") else "false",
               "customerLimitAgeValue": str(int(lama.get("umur") or 0))}
        ket = "%s umur dikembalikan ke %s hr (acc sementara selesai)" % (hari_ini(), int(lama.get("umur") or 0))
    par["notes"] = catatan_baru(c.get("notes"), ket)
    acc("customer/save.do", par, tulis=True)
    ubah_pengajuan(p["_id"], {"status": "selesai", "dikembalikan_bot": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                              "eksekusi": (p.get("eksekusi") or "") + " | " + ket})
    catat("KEMBALI", p["_id"], ket)


# ---------------- MACAN: ganti KTP & buka blokir (rantai akun, sisa limit) ----------------
# Aturan rantai akun (Kak Intan 27 Okt 2026, ruang lingkup dipertegas 30 Okt): dipakai HANYA untuk ganti KTP (ID
# pelanggan bernomor) dan akun COD berantai Palembang. Di luar itu piutang & nota tertua dihitung dari akun itu saja.
POLA_NO_RANTAI = re.compile(r"^(.*?)\s+(\d{1,3})$")
# 27 Nov 2026: "1,5 M" = 1,5 MILIAR (kasus TUNAI 17 "guntur" terbaca 1,5 juta -> sisa limit minus palsu)
POLA_LIMIT_ASLI = re.compile(r"limit asli\s*(?:rp\s*)?([\d.,]+)\s*(jt|juta|miliar|milyar|m(?![a-z]))?", re.I)
POLA_BLOKIR = re.compile(r"blokir\s*(?:rp\s*)?([\d.,]+)\s*(jt|juta|miliar|milyar|m(?![a-z]))?", re.I)


def ktp_aktif():
    return E.get("BOT_KTP") == "1"


def alasan_antre(j):
    """jenis yang belum/tidak dikerjakan bot -> alasan untuk kolom eksekusi; None = dikerjakan"""
    if j in ANTRE_ADMIN:
        return ANTRE_ADMIN[j]
    if j in ANTRE_TANPA_KTP and not ktp_aktif():
        return ANTRE_TANPA_KTP[j]
    return None


def no_dasar(no):
    """"DILA 3" -> ("DILA", 3); "TOKO NAGA" -> ("TOKO NAGA", 1)"""
    t = str(no or "").strip()
    m = POLA_NO_RANTAI.match(t)
    return (m.group(1).strip(), int(m.group(2))) if m else (t, 1)


def nominal_catatan(teks, satuan):
    """"341" + "jt" -> 341.000.000; "40.265.000" -> 40265000. Angka tanpa satuan yang kurang dari 100.000
    dianggap juta (catatan admin menulis "blokir 150" untuk 150 juta)."""
    n = float(str(teks).replace(".", "").replace(",", ".") or 0)
    if (satuan or "").lower() in ("m", "miliar", "milyar"):
        return n * 1e9
    if (satuan or "").lower() in ("jt", "juta") or 0 < n < 100000:
        n *= 1e6
    return n


def rantai_akun(c):
    """Akun satu rantai ganti KTP, urut nomor: ID pelanggan dasar + bernomor (DILA, DILA 2 = YOLANDA, DILA 3 = TOKO
    NAGA). NAMA akun bisa berbeda-beda - yang menyambung rantai adalah ID pelanggan (customerNo)."""
    dasar, _n = no_dasar(c.get("customerNo"))
    pola = re.compile(r"^" + re.escape(dasar) + r"(\s+\d{1,3})?$", re.I)
    ada = {}
    for x in acc("customer/list.do", {"fields": "id,name,customerNo,notes,customerLimitAmount,customerLimitAmountValue",
                                      "filter.keywords.op": "CONTAIN", "filter.keywords.val[0]": dasar,
                                      "sp.pageSize": "100"})["d"]:
        if pola.match(str(x.get("customerNo") or "").strip()):
            ada[x["id"]] = x
    ada[c["id"]] = {"id": c["id"], "name": c.get("name"), "customerNo": c.get("customerNo"), "notes": c.get("notes"),
                    "customerLimitAmount": c.get("customerLimitAmount"),
                    "customerLimitAmountValue": c.get("customerLimitAmountValue")}
    return dasar, sorted(ada.values(), key=lambda x: no_dasar(x.get("customerNo"))[1])


def limit_asli_rantai(akun):
    """Limit asli = limit akun PERTAMA rantai sebelum ganti KTP pertama (Kak Intan 14 Nov 2026: DILA 341jt, bukan
    DILA 2 305jt yang sudah diturunkan admin). Dibaca dari catatan: "limit asli Xjt" dulu, lalu baris "blokir Xjt"
    paling bawah, mulai dari akun paling awal. Tidak ada catatan -> limit akun yang sekarang (Rp 1 hasil blokir
    bukan limit asli)."""
    for pola in (POLA_LIMIT_ASLI, POLA_BLOKIR):
        for a in akun:
            for b in reversed((a.get("notes") or "").splitlines()):
                m = pola.search(b)
                if m:
                    n = nominal_catatan(m.group(1), m.group(2))
                    if n > 1:
                        return n, "catatan akun %s: %s" % (a.get("customerNo"), b.strip()[:120])
    for a in akun:
        n = float(a.get("customerLimitAmountValue") or 0) if a.get("customerLimitAmount") else 0
        if n > 1:
            return n, "limit akun %s sekarang (tidak ada catatan limit asli)" % a.get("customerNo")
    return 0, "tidak ada catatan limit asli dan semua akun rantai berlimit Rp 1"


def saldo_piutang(cid):
    """Saldo piutang pelanggan = balanceList[0].balance di customer/detail. TIDAK dipakai lagi untuk sisa limit
    sejak 20 Nov 2026 (lihat piutang_faktur) - disimpan karena masih dipakai untuk membaca detail pelanggan."""
    c = acc("customer/detail.do", {"id": str(cid)})["d"]
    return float(((c.get("balanceList") or [{}])[0] or {}).get("balance") or 0), c


def piutang_faktur(cid):
    """Piutang pelanggan = jumlah sisa (primeOwing) FAKTUR PENJUALAN yang belum lunas.
    Kak Intan 20 Nov 2026: "total piutang yang belum terbayar (total piutang di faktur belum lunas - giro)"."""
    total = 0.0
    for f in acc("sales-invoice/list.do", {"fields": "id,number,primeOwing", "filter.customerId": str(cid),
                                           "filter.outstanding": "true", "sp.pageSize": "100"})["d"]:
        total += float(f.get("primeOwing") or 0)
    return total


def belum_terfaktur(cid):
    """Piutang belum terfaktur: Pengiriman Barang "Dikirim" (SENT, belum difaktur) + Pesanan Penjualan "Menunggu
    diproses" (QUEUE/WAITING). Nilai DO dari delivery-order/detail (jumlah detailItem totalPrice; sudah inc PPN
    bila dokumennya inclusiveTax)."""
    total, rinci = 0.0, []
    for d in acc("sales-order/list.do", {"fields": "id,number,status,totalAmount", "filter.customerId": str(cid),
                                         "sp.pageSize": "100"})["d"]:
        if d.get("status") in ("QUEUE", "WAITING"):
            total += float(d.get("totalAmount") or 0)
            rinci.append("SO %s" % d.get("number"))
    for d in acc("delivery-order/list.do", {"fields": "id,number,status", "filter.customerId": str(cid),
                                            "filter.status.op": "EQUAL", "filter.status.val": "SENT",
                                            "sp.pageSize": "100"})["d"]:
        dd = acc("delivery-order/detail.do", {"id": str(d["id"])})["d"]
        total += sum(float(b.get("totalPrice") or 0) for b in dd.get("detailItem") or [])
        rinci.append("DO %s" % d.get("number"))
    return total, rinci


def giro_belum_cair(cid):
    """Giro belum cair = penerimaan penjualan bertanggal SESUDAH hari ini (giro mundur)."""
    hari = datetime.date.today()
    try:
        rows = acc("sales-receipt/list.do", {
            "fields": "id,number,transDate,totalPayment", "filter.customerId": str(cid),
            "filter.transDate.op": "BETWEEN",
            "filter.transDate.val[0]": (hari + datetime.timedelta(days=1)).strftime("%d/%m/%Y"),
            "filter.transDate.val[1]": (hari + datetime.timedelta(days=365)).strftime("%d/%m/%Y"),
            "sp.pageSize": "100"})["d"]
    except Sibuk:
        raise
    except Exception:  # noqa: BLE001
        return 0.0, 0
    return sum(float(r.get("totalPayment") or 0) for r in rows), len(rows)


def hitung_sisa_limit(c):
    """Sisa limit akun ganti KTP. Definisi dipastikan Kak Intan 20 Nov 2026 (sama dengan MACAN):
        total piutang = piutang FAKTUR BELUM LUNAS seluruh rantai (giro = sudah dibayar, sudah keluar dari piutang)
        sisa limit    = limit asli - total piutang - piutang belum terfaktur (SO & DO belum difaktur)
    Sebelumnya memakai saldo balanceList dan giro ikut DIKURANGI (sisa jadi lebih kecil). Rumusnya sama
    dengan yang dilihat pusat di halaman (nodeKtp), bedanya bot membaca Accurate saat eksekusi."""
    dasar, akun = rantai_akun(c)
    asli, asal = limit_asli_rantai(akun)
    piutang = blm = giro = 0.0
    rinci, giro_n = [], 0
    for a in akun:
        s_a = piutang_faktur(a["id"])
        b_a, r_a = belum_terfaktur(a["id"])
        g_a, gn = giro_belum_cair(a["id"])
        piutang += s_a
        blm += b_a
        giro += g_a
        giro_n += gn
        rinci.extend(r_a)
    # 8 Des 2026 (Kak Intan): giro TIDAK dikurangkan lagi - Accurate sudah melunasi notanya saat giro dicatat
    # (primeOwing 0), jadi dulu terpotong dua kali dan limit akun baru kebesaran
    bersih = max(0.0, piutang)
    sisa = asli - bersih - blm
    return {"dasar": dasar, "akun": akun, "asli": asli, "asal_asli": asal, "piutang": piutang, "belum": blm,
            "giro": giro, "giro_n": giro_n, "rinci": rinci, "sisa": sisa, "piutang_bersih": bersih,
            "ket": "limit asli %s (%s) - total piutang %s (faktur belum lunas %s, giro belum cair %s tidak dikurangkan) - belum terfaktur %s = sisa limit %s%s" % (
                jt(asli), asal, rp(bersih), rp(piutang), rp(giro), rp(blm), rp(sisa),
                (" | belum terfaktur: " + ", ".join(rinci[:8])) if rinci else "")}


BATAS_LIMIT_KTP = 400e6
POLA_BARIS_PINDAH = re.compile(r"blokir|ganti\s*ktp\s*ke|pindah\s*(limit|akun)|ke\s*akun\s*baru", re.I)


def catatan_akun_baru(c, asli):
    """Catatan akun baru MENGIKUTI akun sebelumnya (Kak Intan 27 Nov 2026), contoh GUNDAI -> TUNDA:
        27/11/26 akun lama "GUNDAI" ganti ktp, akun cod     <- baris pertama akun lama, tanggal & nama diganti
        nama asli toko "guntur" limit 1,5 M                  <- baris lain disalin apa adanya
        bayar tiap selasa.
    Baris blokir / "ganti ktp ke ..." akun lama tidak ikut. Akun lama tanpa catatan berpola: format lama satu baris."""
    baris = [b.rstrip() for b in str(c.get("notes") or "").splitlines() if b.strip()]
    nama = str(c.get("name") or "").strip()
    if baris and re.search(r"akun\s+lama", baris[0], re.I):
        b0 = re.sub(r"^\s*\d{1,2}/\d{1,2}(/\d{2,4})?", hari_ini(), baris[0], count=1)
        if not re.match(r"^\d{1,2}/", b0):
            b0 = hari_ini() + " " + b0
        # nama akun lama (berkutip / tanpa kutip / dengan ID dalam kurung) s.d. "ganti ktp" atau koma
        no_lama = str(c.get("customerNo") or "").strip()
        b0 = re.sub(r'(akun\s+lama\s+)(.+?)(?=\s+ganti\b|\s*,|$)',
                    lambda m: m.group(1) + '"%s"' % nama + ((" (%s)" % no_lama) if "(" in m.group(2) and no_lama else ""),
                    b0, count=1, flags=re.I)
        isi = [b0] + [b for b in baris[1:] if not POLA_BARIS_PINDAH.search(b)]
        if not any(re.search(r"limit|\d\s*(m|jt|juta|miliar|milyar)\b", b, re.I) for b in isi):
            isi[0] += ", limit asli %s" % jt(asli)
        return "\n".join(isi)
    return '%s akun lama "%s" ganti ktp, limit asli %s' % (hari_ini(), nama, jt(asli))


def catatan_ktp_cod(c, rantai, asli):
    """Catatan akun baru ganti KTP akun COD PALEMBANG (Kak Intan 1 Des 2026, lewat Bee):
        1/12/26 akun lama "GUNDAI" ganti ktp, akun cod
        nama asli toko "guntur" limit 1,5 M
        bayar tiap selasa
    Nama akun lama = nama pelanggan (bukan ID). Nama asli toko, limit asli, hari bayar dibaca dari catatan akun lama lalu
    akun-akun sebelumnya di rantai (yang paling akhir menang); yang tidak ada TIDAK ditebak (limit -> limit asli hitungan
    rantai). Tanpa rincian piutang / sisa limit."""
    urut = [c] + [x for x in reversed(rantai or []) if x.get("id") != c.get("id")]
    nama_asli = limit = bayar = None
    for x in urut:
        for b in reversed([b for b in str(x.get("notes") or "").splitlines() if b.strip() and not POLA_BARIS_PINDAH.search(b)]):
            if not nama_asli:
                m = re.search(r'nama\s+asli\s+toko\s*"([^"]+)"', b, re.I)
                nama_asli = m.group(1).strip() if m else None
            if not limit and re.search(r"asli", b, re.I):
                m = re.search(r"limit(?:\s+asli)?\s*:?\s*([\d.,]+\s*(?:jt|juta|m|miliar|milyar)\b|\d{6,})", b, re.I)
                limit = m.group(1).strip() if m else None
            if not bayar:
                m = re.search(r"bayar\s+tiap\s+([^,;.]+)", b, re.I)
                bayar = m.group(1).strip() if m else None
        if nama_asli and limit and bayar:
            break
    baris = ['%s akun lama "%s" ganti ktp, akun cod' % (hari_ini(), str(c.get("name") or "").strip())]
    baris.append(('nama asli toko "%s" limit %s' % (nama_asli, limit or jt(asli))) if nama_asli else "limit %s" % (limit or jt(asli)))
    if bayar:
        baris.append("bayar tiap %s" % bayar)
    return "\n".join(baris)


def akun_ber_nik(nik, kecuali=None):
    """Akun Accurate (selain akun lama `kecuali`) yang Nomor Wajib Pajak / NPWP-nya = NIK/NPWP pengajuan.
    -> (nomor, [akun]) atau None. NIK kosong / bukan 16 digit -> None (tidak dicek)."""
    no = re.sub(r"\D", "", str(nik or ""))
    if len(no) == 15:
        no = "0" + no
    if len(no) != 16:
        return None
    rows = acc("customer/list.do", {"fields": "id,name,customerNo,wpNumber,npwpNo,customerLimitAmountValue",
                                    "filter.keywords.op": "CONTAIN", "filter.keywords.val[0]": no, "sp.pageSize": "50"})["d"]
    cocok = [x for x in rows if x.get("id") != kecuali and no in (re.sub(r"\D", "", str(x.get("wpNumber") or "")),
                                                                    re.sub(r"\D", "", str(x.get("npwpNo") or "")))]
    return (no, cocok) if cocok else None


def kerjakan_ktp(p):
    """Ganti KTP: akun baru = salinan akun lama + KTP/NPWP baru (aturan MACAN 30 Okt / 13, 14 & 17 Nov 2026).
    ID pelanggan = ID lama + nomor berikutnya; nama = NAMA AKUN BARU di pengajuan; kategori harga/diskon, termin,
    umur, sales & alamat disalin dari akun lama (kategori harga cabang khusus menang kalau akun lama masih "Umum");
    limit = SISA LIMIT dibulatkan ke bawah ke juta, atau nominal ACC Ibu kalau diisi. Catatan akun baru CUKUP satu
    baris. Sesudah akun baru jadi: akun lama diblokir limit Rp 1 + baris catatan blokir."""
    c = pelanggan_dari(p)
    # Kak Intan 27 Nov 2026: "kalau akunnya niknya sudah ada di accurate maka tandai sudah dikerjakan"
    # (kasus GUNDAI -> TUNDA/TUNAI 40 dibuat admin sementara pengajuan berhenti di PERLU TANYA)
    ada = akun_ber_nik(p.get("nik"), kecuali=c.get("id"))
    # 1 Des 2026 (kasus MOSMOS -> MASTO): akun baru sudah dibuat BOT di putaran sebelumnya, lalu langkah berikutnya kena
    # HTTP 429 (Sibuk) -> putaran ulang menemukan NIK-nya dan dulu langsung "sudah dikerjakan", sehingga akun lama
    # TIDAK diblokir. Kalau catatan akun ber-NIK itu menyebut akun lama ini ('akun lama "<NAMA>" ganti ktp'), itu
    # buatan bot untuk pengajuan ini: selesaikan blokir akun lama. Akun buatan admin tetap tidak disentuh (27 Nov).
    if ada:
        lanjut = None
        for x in ada[1]:
            cx = acc("customer/detail.do", {"id": str(x["id"])})["d"]
            if ('akun lama "%s" ganti ktp' % c.get("name")).upper() in (cx.get("notes") or "").upper():
                lanjut = cx
                break
        lama_limit = float(c.get("customerLimitAmountValue") or 0) if c.get("customerLimitAmount") else 0
        if lanjut and lama_limit != 1:
            blok = "%s blokir %s, ganti ktp ke %s (%s)" % (hari_ini(), jt(lama_limit), lanjut.get("name"), lanjut.get("customerNo"))
            acc("customer/save.do", {"id": c["id"], "customerLimitAmount": "true", "customerLimitAmountValue": "1",
                                     "notes": catatan_baru(c.get("notes"), blok)}, tulis=True)
            return ("akun baru %s (%s) sudah dibuat bot di putaran sebelumnya; akun lama %s diblokir Rp 1, catatan \"%s\""
                    % (lanjut.get("name"), lanjut.get("customerNo"), c.get("name"), blok)), {"id_baru": lanjut.get("id"), "id": c["id"]}
        return "sudah dikerjakan: NIK/NPWP %s sudah ada di Accurate (%s), Accurate tidak diubah" % (
            ada[0], "; ".join("%s / %s, limit %s" % (x.get("name"), x.get("customerNo"), jt(x.get("customerLimitAmountValue")))
                              for x in ada[1])), {}
    nama_baru = re.sub(r"\s+", " ", str(p.get("akun_baru") or "").strip()).upper()
    if not nama_baru:
        raise Dikembalikan("cek nama akun baru: kosong - isi di pengajuan")
    d = hitung_sisa_limit(c)
    no_baru = "%s %d" % (d["dasar"], no_dasar(d["akun"][-1].get("customerNo"))[1] + 1)
    kembar = acc("customer/list.do", {"fields": "id,name,customerNo", "filter.keywords.op": "CONTAIN",
                                      "filter.keywords.val[0]": nama_baru, "sp.pageSize": "50"})["d"]
    if any(str(x.get("customerNo") or "").strip().upper() == no_baru.upper() for x in list(kembar) + d["akun"]):
        return "ID pelanggan %s sudah ada (dibuat admin?), Accurate tidak diubah" % no_baru, {}
    if any(str(x.get("name") or "").strip().upper() == nama_baru for x in kembar):
        return "sudah ada akun bernama %s (dibuat admin?), Accurate tidak diubah" % nama_baru, {}
    # limit akun baru
    if p.get("acc_limit") is not None:
        limit = float(p["acc_limit"])
        dasar_limit = "limit ACC Ibu"
    else:
        if d["sisa"] <= 0:
            raise PerluTanya("sisa limit tidak lebih dari nol: %s - tanya Kak Intan dulu (boleh dilanjutkan dengan "
                             "limit tertentu atau Rp 1 atas perintah Kak Intan)" % d["ket"])
        limit = int(d["sisa"] // 1e6) * 1e6 or d["sisa"]  # dibulatkan ke bawah ke juta (14 Nov: 161.293.777 -> 161jt)
        dasar_limit = "sisa limit dibulatkan ke bawah ke juta"
        # Kak Intan 27 Nov 2026: "kalau sisa limit akun ganti ktp >400 jt, di setting accurate 400jt saja"
        if limit > BATAS_LIMIT_KTP:
            dasar_limit = "sisa limit %s, dibatasi %s" % (jt(limit), jt(BATAS_LIMIT_KTP))
            limit = BATAS_LIMIT_KTP
    # kategori harga: disamakan dengan akun lama; akun lama masih "Umum" di cabang berkategori khusus -> kategori
    # cabang (Kak Intan 13 Nov 2026), dan dilaporkan supaya akun lama ikut dibetulkan
    cab = (p.get("cabang") or c.get("customerBranchName") or (c.get("branch") or {}).get("name") or "").upper()
    kat_lama = ((c.get("priceCategory") or {}).get("name") or "").strip()
    kat, ket_kat = kat_lama, "kategori harga sama dengan akun lama (%s)" % (kat_lama or "kosong")
    wajib = KAT_HARGA.get(cab)
    if wajib and wajib.lower() != "umum" and (not kat_lama or kat_lama.lower() == "umum"):
        kat, ket_kat = wajib, ("kategori harga akun lama masih %s padahal cabang %s memakai %s - akun baru dibuat "
                               "%s, akun lama sebaiknya ikut dibetulkan" % (kat_lama or "kosong", cab, wajib, wajib))
    if not kat:
        raise PerluTanya("kategori harga akun lama kosong dan aturan cabang %s belum ada - admin tentukan" % cab)
    pkp = str(p.get("pkp") or "").strip().upper()
    diskon = ("pkp" if pkp in ("PKP", "YA", "TRUE", "1") else "non pkp") if pkp else \
        (((c.get("discountCategory") or {}).get("name") or "").strip() or "non pkp")
    # termin & umur: ikut pengajuan/ACC kalau diisi, kalau tidak disalin dari akun lama
    if p.get("bayar") or p.get("acc_cod"):
        cod = bool(p.get("acc_cod")) or p.get("bayar") == "COD"
        hari = 1 if cod else int(p.get("acc_tempo") or p.get("tempo") or c.get("customerLimitAgeValue") or 30)
        termin = "C.O.D" if cod else "net %d" % hari
    else:
        termin = ((c.get("term") or {}).get("name") or "C.O.D")
        hari = int(c.get("customerLimitAgeValue") or 1)
    data = {"name": nama_baru, "customerNo": no_baru, "transDate": datetime.date.today().strftime("%d/%m/%Y"),
            "branchName": cab, "categoryName": KAT_PELANGGAN,
            "priceCategoryName": kat, "discountCategoryName": diskon, "termName": termin, "currencyCode": "IDR",
            "customerLimitAmount": "true", "customerLimitAmountValue": str(int(limit)),
            "customerLimitAge": "true", "customerLimitAgeValue": str(int(hari)),
            "billStreet": (str(p.get("alamat") or "").strip() or c.get("billStreet") or "")[:250],
            "mobilePhone": (str(p.get("hp") or "").strip() or c.get("mobilePhone") or "")[:30],
            # catatan akun baru: CUKUP SATU BARIS (Kak Intan 14 Nov 2026, contoh DILA 3 / TOKO NAGA) - rincian
            # piutang & sisa limit tidak ditulis di sini, cukup di laporan
            # 1 Des 2026: akun COD Palembang pakai format catatan 3 baris (catatan_ktp_cod)
            "notes": catatan_ktp_cod(c, d.get("akun"), d["asli"]) if termin == "C.O.D" and cab == "PALEMBANG"
                     else catatan_akun_baru(c, d["asli"])}
    pajak, ket_pajak = data_pajak(p, kat)
    data.update(pajak)
    sls = (c.get("salesman") or {}).get("number") if isinstance(c.get("salesman"), dict) else None
    if sls:
        data["salesmanNumber"] = sls  # dipakai persis seperti di Accurate (bisa berisi titik/spasi)
    links = arsip_lampiran(p)
    r = acc("customer/save.do", data, tulis=True)
    rid = (r.get("r") or {}).get("id") if isinstance(r.get("r"), dict) else None
    cek = ""
    if rid and not UJI:
        c2 = acc("customer/detail.do", {"id": str(rid)})["d"]
        if float(c2.get("customerLimitAmountValue") or 0) != float(int(limit)):
            raise RuntimeError("dibaca ulang: limit akun baru %s, bukan %s" % (jt(c2.get("customerLimitAmountValue")), jt(limit)))
        if not (c2.get("defaultSalesmanId") or c2.get("salesman")):
            cek += " | sales belum terpasang - admin isi"
        beda = [k for k, v in pajak.items() if k in ("documentCode", "customerTaxType", "wpType", "wpNumber", "wpName", "nitku", "taxStreet")
                and str(c2.get(k) or "") != v]
        if beda:
            cek += " | PAJAK TIDAK TERSIMPAN: " + ", ".join(beda) + " - admin isi manual"
    # blokir akun lama: catatan lama DIPERTAHANKAN + satu baris blokir, limit Rp 1
    lama_limit = float(c.get("customerLimitAmountValue") or 0) if c.get("customerLimitAmount") else 0
    blok = "%s blokir %s, ganti ktp ke %s (%s)" % (hari_ini(), jt(lama_limit if lama_limit > 1 else d["asli"]), nama_baru, no_baru)
    acc("customer/save.do", {"id": c["id"], "customerLimitAmount": "true", "customerLimitAmountValue": "1",
                             "notes": catatan_baru(c.get("notes"), blok)}, tulis=True)
    return ("akun %s (%s) dibuat, id %s, limit %s (%s), %s, diskon %s, termin %s, umur %s hari | %s | akun lama %s "
            "diblokir Rp 1, catatan \"%s\" | pajak: %s%s%s") % (
        nama_baru, no_baru, rid, jt(limit), dasar_limit, ket_kat, diskon, termin, hari, d["ket"], c.get("name"),
        blok, ket_pajak, cek,
        (" | %d lampiran disalin ke Drive FOTO TOKO" % len(links)) if links else ""), {"id_baru": rid, "id": c["id"]}


def kerjakan_buka(p):
    """Buka blokir toko = naik limit pada akun yang limitnya Rp 1 (aturan MACAN: ditandai HIJAU, dan tab Penjualan
    akun dicek karena akun yang diblokir sering salesman/kategori harganya kosong). Limit baru = ACC Ibu."""
    c = pelanggan_dari(p)
    lama = float(c.get("customerLimitAmountValue") or 0) if c.get("customerLimitAmount") else 0
    if lama > 1:
        return "akun %s tidak sedang diblokir (limit %s) - Accurate tidak diubah, admin cek dulu" % (c.get("name"), jt(lama)), {}
    return kerjakan_limit(p)


# ---------------- KANCIL: kompen ----------------
# Alur Kak Intan (WA 13 Nov 2026, 14.33):
#   ACC -> cek pelanggan di Accurate: kategori harga & cabang -> Penyesuaian harga/diskon, kata kunci "kompen", cabang +
#   kategori penjualan pelanggan -> cari kode barang:
#     ada  : "harga baru" di dokumen = harga nett (BIT & Cosmos: harga potongan)? sama -> harga minimum = kompen / 1,11
#            beda -> pengajuan DIKEMBALIKAN, catatan "cek harga baru"
#     tidak ada: tambah kode (harga baru = nett / potongan, harga minimum = kompen / 1,11), tanggal dokumen = hari ini
#   Harga minimum tidak pernah dinaikkan (kompen lebih tinggi dari minimum yang ada dibiarkan - aturan 30 Okt).
MERK_POTONGAN = {"COSMOS", "MIYAKO", "SHIMIZU", "RINNAI"}  # "BIT & Cosmos: harga potongan" = nett x 97% (aturan admin)
FAKTOR_POTONGAN = 0.97
# Kak Intan 23 Nov 2026: "harga nett samarinda = harga nett + 3% accurate, harga nett upg = harga nett + 2% accurate".
# Harga baru di dokumen KOMPEN Accurate cabang ini = nett rekap cabangnya x faktor (dicek: SPA.2026.10.00048 Kaltim
# PAC05VH 2.828.936 = 2.746.540 x 1,03).
FAKTOR_NETT_CABANG = {"KALIMANTAN TIMUR": 1.03, "MAKASSAR": 1.02}
_modal = None


def nett_rekap(cab, item, tgl):
    """harga nett inc PPN dari rekap harga (harga_modal.json) yang berlaku di tanggal pengajuan; (harga, merk, edisi)"""
    global _modal
    if _modal is None:
        try:
            _modal = json.load(open(HARGA_MODAL, encoding="utf-8")).get("cabang", {})
        except Exception:  # noqa: BLE001
            _modal = {}
    m = (_modal.get("JAKARTA" if cab == "TANGERANG" else cab) or {}).get(item)
    if not m:
        return None
    harga = m["harga"]
    for t, h in m.get("riwayat") or []:
        if t <= tgl.strftime("%Y-%m-%d"):
            harga = h
    merk = (m.get("merk") or "").upper()
    if merk in MERK_POTONGAN:
        harga = round(harga * FAKTOR_POTONGAN)
    if cab in FAKTOR_NETT_CABANG:
        harga = round(harga * FAKTOR_NETT_CABANG[cab], 2)
    return float(harga), merk, m.get("edisi")


def bulan_harga(p):
    """Bulan harga & campaign yang dipilih di pengajuan (Kogja 18 Nov 2026, kolom "Bulan harga & campaign"):
    "2026-10" -> 31/10/2026 (akhir bulan, supaya edisi pricelist & campaign bulan itu yang dipakai); bulan berjalan
    -> hari ini. Kosong / bukan YYYY-MM -> None (pakai tanggal pengajuan seperti sebelumnya)."""
    m = re.match(r"^(\d{4})-(\d{2})$", str(p.get("bulan") or "").strip())
    if not m:
        return None
    th, bl = int(m.group(1)), int(m.group(2))
    if not 1 <= bl <= 12:
        return None
    akhir = datetime.date(th + (bl == 12), bl % 12 + 1, 1) - datetime.timedelta(days=1)
    hari = min(akhir, datetime.date.today())
    return datetime.datetime(hari.year, hari.month, hari.day)


def dokumen_kompen(kat, cabang, tgl):
    daftar = acc("sellingprice-adjustment/list.do", {"fields": "id,number,transDate,description,priceCategory,suspended",
                                                     "filter.keywords.op": "CONTAIN", "filter.keywords.val[0]": "KOMPEN",
                                                     "sp.pageSize": "100", "sp.sort": "transDate|desc"})["d"]
    bln = BULAN[tgl.month - 1][:3]
    calon = []
    for d in daftar:
        if d.get("suspended") or "KOMPEN" not in (d.get("description") or "").upper() or (d.get("priceCategory") or {}).get("name") != kat:
            continue
        det = acc("sellingprice-adjustment/detail.do", {"id": d["id"]})["d"]
        cabs = [b.get("name") for b in (det.get("listBranch") or [])]
        if not cabs or cabang in cabs:
            calon.append(det)
    if not calon:
        raise PerluTanya("dokumen penyesuaian harga KOMPEN kategori %s cabang %s tidak ada" % (kat, cabang))
    # urutan: khusus cabang itu, bulan pengajuan, tanggal terbaru
    calon.sort(key=lambda d: (bool(d.get("listBranch")), bln in (d.get("description") or "").upper(),
                              datetime.datetime.strptime(d["transDate"], "%d/%m/%Y")), reverse=True)
    return calon[0]


def kerjakan_kompen(p):
    if E.get("BOT_KOMPEN") != "1" and not UJI:
        raise PerluTanya("bot kompen belum diaktifkan (menunggu uji simpan dokumen SPA)")
    cab_aju = (p.get("cabang") or "").strip().upper()
    if cab_aju in KOMPEN_SATU_KATEGORI:
        cab, kat = cab_aju, KAT_HARGA[cab_aju]
    else:
        c = pelanggan_dari(p)
        cab = (c.get("customerBranchName") or p.get("cabang") or "").upper()
        kat = "BIT PLB -0,85%" if cab == "PALEMBANG" else (c.get("priceCategory") or {}).get("name")
    tgl = datetime.datetime.strptime(p.get("tgl") or datetime.date.today().isoformat(), "%Y-%m-%d")
    # Kogja 18 Nov 2026: pengajuan boleh menyebut BULAN stok/campaign-nya (stok campaign Oktober diajukan November)
    # -> harga nett dibandingkan dengan pricelist bulan ITU. Dokumen penyesuaian harga tetap yang berlaku sekarang.
    tgl_h = bulan_harga(p) or tgl
    doc = dokumen_kompen(kat, cab, tgl)
    baris = {r["itemId"]: r for r in doc.get("detailItem") or []}
    barang = p.get("barang") or ([{"item": p.get("item"), "harga": p.get("harga")}] if p.get("item") else [])
    ubah, hasil, beda, tanya = {}, [], [], []
    n, tambah = 0, False
    # Kogja 20 Nov 2026: tombol "Tetap kerjakan di harga minimum" (paksa_minimum) -> harga baru di dokumen tidak
    # dicocokkan dengan rekap (rekap tidak ada / beda tetap jalan); hanya harga minimum yang ditulis.
    paksa = bool(p.get("paksa_minimum"))
    ditolak = [(b.get("item") or "?").strip().upper() for b in barang if b.get("acc") is False]
    barang = [b for b in barang if b.get("acc") is not False]  # ACC per kode (Kogja 16 Nov 2026)
    if not barang:
        raise PerluTanya("semua kode ditolak Ibu, tidak ada yang dikerjakan")
    for b in barang:
        kode, harga = (b.get("item") or "").strip().upper(), float(b.get("harga") or 0)
        if not kode or not harga:
            tanya.append("%s: kode/harga kompen kosong" % (kode or "?")); continue
        try:
            it = acc("item/detail.do", {"no": kode})["d"]
        except Exception:  # noqa: BLE001
            tanya.append("%s: kode tidak ketemu di Accurate" % kode); continue
        rek = nett_rekap(cab, kode, tgl_h)
        r = baris.get(it["id"])
        if not rek and not (paksa and r):
            tanya.append("%s: kode tidak ada di rekap harga cabang %s%s" % (
                kode, cab, " dan belum ada di dokumen kompen (harga baru tidak diketahui)" if paksa else "")); continue
        nett, merk, edisi = rek or (float(r["price"]), "", None)
        # Kogja 17 Nov 2026: harga kompen / 1,11 lalu dikurangi 2 (Accurate membulatkan ke atas)
        minimum = round(harga / 1.11) - 2
        if r:
            if not paksa and abs(float(r["price"]) - nett) > max(100, nett * 0.001):
                beda.append("%s harga baru di Accurate %s, rekap %s %s (%s)" % (
                    kode, rp(r["price"]), "potongan" if merk in MERK_POTONGAN else "nett", rp(nett), edisi or "-"))
                continue
            if float(r.get("minimumPrice") or 0) and minimum >= float(r["minimumPrice"]):
                hasil.append("%s min %s sudah <= kompen %s, tidak diubah" % (kode, rp(r["minimumPrice"]), rp(minimum))); continue
            ubah["detailItem[%d].id" % n] = r["id"]
            ubah["detailItem[%d].minimumPrice" % n] = str(minimum)
            hasil.append("%s min %s -> %s" % (kode, rp(r.get("minimumPrice")), rp(minimum)))
        else:
            ubah.update({"detailItem[%d].itemNo" % n: kode, "detailItem[%d].price" % n: str(int(nett)),
                         "detailItem[%d].minimumPrice" % n: str(minimum)})
            hasil.append("%s kode baru: harga %s, min %s" % (kode, rp(nett), rp(minimum)))
            tambah = True
        n += 1
    if beda:
        # alur Kak Intan: harga baru di Accurate beda -> dikembalikan ke pengajuan, catatan cek harga baru.
        # Tidak ada yang ditulis ke Accurate untuk pengajuan ini.
        raise Dikembalikan("cek harga baru: " + "; ".join(beda))
    if tanya and not n:
        raise PerluTanya("; ".join(tanya))
    if n:
        sebelum = {r["id"] for r in doc["detailItem"]}
        os.makedirs(CADANGAN, exist_ok=True)
        json.dump(doc, open(os.path.join(CADANGAN, "%s_%s.json" % (doc["number"], datetime.datetime.now().strftime("%Y%m%d%H%M%S"))),
                            "w", encoding="utf-8"), ensure_ascii=False)
        if tambah:
            ubah["transDate"] = datetime.date.today().strftime("%d/%m/%Y")
        acc("sellingprice-adjustment/save.do", {"id": doc["id"], **ubah}, tulis=True)
        if not UJI:
            d2 = acc("sellingprice-adjustment/detail.do", {"id": doc["id"]})["d"]
            hilang = sebelum - {r["id"] for r in d2["detailItem"]}
            if hilang:
                raise RuntimeError("BAHAYA: %d baris dokumen %s hilang sesudah simpan - cadangan di skrip\\log\\cadangan_spa" % (len(hilang), doc["number"]))
    return "%s (%s, %s)%s%s: %s%s%s%s" % (doc["number"], kat, cab, " tanggal -> hari ini" if tambah else "",
                                        " [tetap di harga minimum, harga baru tidak dicek]" if paksa else "", "; ".join(hasil) or "-",
                                        (" | harga nett & campaign bulan %s" % tgl_h.strftime("%m/%Y")) if tgl_h != tgl else "",
                                        (" | PERLU TANYA: " + "; ".join(tanya)) if tanya else "",
                                        (" | ditolak Ibu (tidak diubah): " + ", ".join(ditolak)) if ditolak else ""), {}


# ---------------- KELINCI: rekap dulu ----------------
def rekap_nota(p):
    no = (p.get("nomor") or "").strip()
    if not no:
        return "rekap: nomor DO kosong"
    baris = []
    # 27 Nov 2026 (Kak Intan): faktur dibaca DULU (nomor faktur = nomor DO), karena SO/DO tidak ikut berubah saat
    # harga faktur dibetulkan. Harga yang sudah sama dengan harga baru ditulis "SUDAH harga baru" (kasus DO.2600066741).
    for ep, nama in (("sales-invoice", "faktur"), ("delivery-order", "DO"), ("sales-order", "SO")):
        try:
            d = acc(ep + "/detail.do", {"number": no})["d"]
        except Exception:  # noqa: BLE001
            continue
        lunas = d.get("statusName") or d.get("status")
        baris.append("%s %s tgl %s %s" % (nama, no, d.get("transDate"), lunas or ""))
        # 27 Nov 2026 (Kak Intan): boleh diubah kalau notanya sebulan dengan pengajuan, atau bulan lalu asal
        # pengajuannya dibuat sebelum tanggal 4. Di luar itu Accurate TIDAK disentuh - diganti potongan di pelunasan.
        d_nota, aju = tgl(d.get("transDate")), tgl_pengajuan(p)
        boleh = bool(d_nota) and dalam_jendela(d_nota, aju)
        if not boleh:
            baris.append("nota %s di luar jendela (pengajuan %s) -> Accurate TIDAK diubah" % (d.get("transDate"), fmt_tgl(aju)))
        diskon = 0.0
        if p.get("jenis") == "edit_harga":
            for b in p.get("barang") or []:
                kode = (b.get("item") or "").upper()
                cocok = [x for x in d.get("detailItem") or [] if (x.get("item") or {}).get("no", "").upper() == kode]
                if not cocok:
                    baris.append("%s tidak ada di %s" % (kode, nama))
                else:
                    h = float(cocok[0].get("unitPrice") or 0)
                    if b.get("baru") not in (None, "") and abs(h - float(b.get("baru") or 0)) < 2:
                        baris.append("%s SUDAH harga baru %s di %s - tidak perlu diubah" % (kode, rp(h), nama))
                        continue
                    qty = float(cocok[0].get("quantity") or cocok[0].get("detailQuantity") or 0)
                    selisih = (h - float(b.get("baru") or 0)) * qty
                    if not boleh and selisih > 0:
                        diskon += selisih
                    baris.append("%s harga nota %s (diajukan lama %s, baru %s)%s%s" % (
                        kode, rp(h), rp(b.get("lama")), rp(b.get("baru")),
                        "" if abs(h - float(b.get("lama") or 0)) < 2 else " TIDAK COCOK",
                        "" if boleh else " x %g unit = %s" % (qty, rp(selisih))))
        if diskon > 0:
            baris.append("ACC DISKON PEMBAYARAN %s - masukkan MANUAL oleh bagian pelunasan di Penerimaan Penjualan, "
                         "akun Potongan Penjualan, senilai %s" % (rp(diskon), rp(diskon)))
        break
    if not baris:
        baris.append("nomor %s tidak ketemu di DO/faktur/SO" % no)
    kepala = ("ACC DISKON PEMBAYARAN (Accurate tidak diubah): " if any(x.startswith("ACC DISKON") for x in baris)
              else "REKAP (menunggu persetujuan Kak Intan, Accurate belum diubah): ")
    return kepala + "; ".join(baris)


# ---------------- revisi nota & edit tanggal (KELINCI, Kak Intan 18 Nov 2026) ----------------
# "Edit tanggal & revisi nota tidak perlu ACC Ibu; revisi qty dan edit tanggal sesuai ketentuan" - aturan terbaru berkas
# "revisi nota dan tanggal.md" (agen KELINCI). Aktif hanya bila BOT_REVISI=1 di .env; kalau tidak, tetap REKAP saja.
#   - Bandung (cabang atau branchId 150) TIDAK disentuh.
#   - Nota harus bulan berjalan; nota bulan lalu hanya s.d. tanggal 3. Di luar itu: revisi manual.
#   - Nama toko, nomor DO/SO, kode barang, qty sebelum / tanggal nota dicek dengan Accurate; beda -> dikembalikan.
#   - DO sudah difaktur: faktur dihapus dulu, hanya kalau belum ada pembayaran, belum ada nomor faktur pajak,
#     TTD gudang diceklis. Faktur dibuat ulang oleh admin (dicatat di kolom eksekusi).
#   - Hanya scope keterangan: "revisi DO" = DO saja, "revisi SO" = SO saja, "revisi DO SO" = keduanya, dst.
#   - Qty hanya boleh turun (naik = perlu tanya). Revisi harga tetap lewat edit_harga (REKAP, otoritas Kak Intan).
#   - Sebelum mengubah, dokumen asli disimpan ke skrip\log\cadangan_revisi\; sesudahnya dibaca ulang.
CADANGAN_REVISI = os.path.join(GIO, "skrip", "log", "cadangan_revisi")
CABANG_BANDUNG_ID = 150
# "hapus DO edit SO" (Kogja 20 Nov 2026): DO dihapus, SO-nya TIDAK dihapus - qty SO diubah sesuai pengajuan
AKSI_REVISI = ("revisi DO", "revisi DO SO", "revisi SO", "hapus SO", "hapus DO saja", "hapus DO SO",
               "hapus DO edit SO", "hapus faktur")


def revisi_aktif():
    return E.get("BOT_REVISI") == "1"


def acc_hapus(ep, iden):
    """DELETE <ep>/delete.do?id=..  (UJI: hanya dicatat)"""
    if UJI:
        catat("  [uji] HAPUS", ep, iden)
        return {"s": True}
    url = HOST + "/accurate/api/" + ep + "/delete.do?" + urllib.parse.urlencode({"id": iden})
    for coba in range(6):
        req = urllib.request.Request(url, method="DELETE", headers=_kepala())
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                j = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and coba < 5:
                time.sleep(1 + coba)
                continue
            raise RuntimeError("Accurate HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace")))
    time.sleep(0.15)
    if not j.get("s"):
        raise RuntimeError("Accurate menolak hapus %s: %s" % (ep, json.dumps(j.get("d"), ensure_ascii=False)[:400]))
    return j


def no_dok(no, awalan="DO."):
    no = re.sub(r"\s+", "", str(no or "")).upper()
    if re.fullmatch(r"\d{6,}", no):
        no = awalan + no
    return no


def baca_dok(ep, no):
    try:
        return acc(ep + "/detail.do", {"number": no})["d"]
    except RuntimeError as e:
        if str(e).startswith("Accurate menolak"):   # nomor tidak ada; galat HTTP tetap dilempar (jangan dikira tidak ketemu)
            return None
        raise


def faktur_dari(no):
    """faktur bernomor sama dengan DO (pola Svarna) -> dict ringkas atau None"""
    d = acc("sales-invoice/list.do", {"fields": "id,number,transDate,totalAmount,primeOwing,lastPaymentDate,taxNumber,taxDate,branchId",
                                      "filter.number.op": "EQUAL", "filter.number.val[0]": no})["d"]
    return d[0] if d else None


def tgl(s):
    """'18/11/2026', '2026-11-18', '18-11-2026', '18 Nov 2026', '18/11/26' -> date"""
    s = str(s or "").strip()
    bln = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6, "jul": 7, "agu": 8, "ags": 8, "aug": 8,
           "sep": 9, "okt": 10, "oct": 10, "nov": 11, "des": 12, "dec": 12}
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return datetime.date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})", s)
    if m:
        th = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
        return datetime.date(th, int(m[2]), int(m[1]))
    m = re.fullmatch(r"(\d{1,2})\s+([A-Za-z]{3})[A-Za-z]*\s+(\d{4})", s)
    if m and m[2].lower() in bln:
        return datetime.date(int(m[3]), bln[m[2].lower()], int(m[1]))
    return None


def dalam_jendela(d, acuan=None):
    """Boleh diubah di Accurate? Bulan yang sama dengan pengajuan; atau bulan lalu asal PENGAJUAN dibuat
    sebelum tanggal 4 (aturan 5; Kak Intan 27 Nov 2026: acuannya tanggal PENGAJUAN, bukan tanggal bot jalan)."""
    h = acuan or datetime.date.today()
    if (d.year, d.month) == (h.year, h.month):
        return True
    lalu = (h.replace(day=1) - datetime.timedelta(days=1))
    return (d.year, d.month) == (lalu.year, lalu.month) and h.day <= 3


def bulan_lalu(d, acuan=None):
    """tanggal di bulan tepat sebelum bulan berjalan?"""
    h = acuan or datetime.date.today()
    lalu = h.replace(day=1) - datetime.timedelta(days=1)
    return (d.year, d.month) == (lalu.year, lalu.month)


def kode_belum_difaktur(p, do):
    """semua kode yang diajukan ada di DO dan belum difaktur (Kogja lewat Kak Intan 7 Des 2026)"""
    kode = [b.get("item") for b in p.get("barang") or [] if b.get("item")]
    baris = [baris_kode(do, k) for k in kode]
    return bool(kode) and all(x and float(x.get("invoiceQuantity") or 0) == 0 for x in baris)


def tgl_pengajuan(p):
    """tanggal pengajuan dibuat (acuan jendela); kalau tidak terbaca -> hari ini"""
    for v in (p.get("tgl"), str(p.get("dibuat") or "")[:10]):
        try:
            return datetime.date.fromisoformat(str(v)[:10])
        except (TypeError, ValueError):
            continue
    return datetime.date.today()


def fmt_tgl(d):
    return d.strftime("%d/%m/%Y")


def norm_toko(s):
    s = re.sub(r"[^A-Z0-9]+", " ", str(s or "").upper()).strip()
    return re.sub(r"^(TOKO|TK|CV|PT|UD|TB)\s+", "", s)


def cek_toko(p, cust):
    nama = {norm_toko((cust or {}).get("name")), norm_toko((cust or {}).get("customerNo"))} - {""}
    aju = {norm_toko(p.get("pelanggan_accurate")), norm_toko(p.get("toko"))} - {""}
    if not any(a == n or (len(a) >= 4 and (a in n or n in a)) for a in aju for n in nama):
        raise Dikembalikan("cek nama toko: di Accurate '%s', diajukan '%s'" % ((cust or {}).get("name"), p.get("toko")))


def simpan_cadangan(nama, doc):
    if UJI:
        return
    os.makedirs(CADANGAN_REVISI, exist_ok=True)
    json.dump(doc, open(os.path.join(CADANGAN_REVISI, "%s_%s.json" % (re.sub(r"[^\w.]+", "_", nama), datetime.datetime.now().strftime("%Y%m%d%H%M%S"))),
                        "w", encoding="utf-8"), ensure_ascii=False)


def baris_kode(dok, kode):
    kode = str(kode or "").strip().upper()
    hasil = [x for x in dok.get("detailItem") or [] if str((x.get("item") or {}).get("no", "")).upper() == kode]
    if len(hasil) > 1:
        raise PerluTanya("kode %s ada %d baris di %s - revisi manual" % (kode, len(hasil), dok.get("number")))
    return hasil[0] if hasil else None


def rencana_qty(p, dok, nama):
    """[(baris_dok, qty_baru)] dari barang pengajuan; cek kode & qty sebelum"""
    hasil = []
    for b in p.get("barang") or []:
        x = baris_kode(dok, b.get("item"))
        if not x:
            raise Dikembalikan("cek tipe barang: %s tidak ada di %s %s" % (b.get("item"), nama, dok.get("number")))
        lama, baru = float(b.get("qty_lama")), float(b.get("qty_baru"))
        if abs(float(x.get("quantity") or 0) - lama) > 1e-9:
            raise Dikembalikan("cek qty: %s di %s %s qty %g, diajukan sebelum %g" % (b.get("item"), nama, dok.get("number"), float(x.get("quantity") or 0), lama))
        if baru > lama or baru < 0:
            raise PerluTanya("qty %s naik / negatif (%g -> %g) - revisi manual" % (b.get("item"), lama, baru))
        if baru != lama:
            hasil.append((x, baru))
    if not hasil:
        raise Dikembalikan("cek qty: tidak ada qty yang berubah")
    return hasil


def tulis_qty(ep, dok, rencana):
    if all(baru == 0 for _, baru in rencana) and len(rencana) == len(dok.get("detailItem") or []):
        raise PerluTanya("semua barang di %s jadi 0 - pilih keterangan hapus" % dok.get("number"))
    par = {"id": dok["id"], "branchId": dok.get("branchId")}
    for i, (x, baru) in enumerate(rencana):
        par["detailItem[%d].id" % i] = x["id"]
        par["detailItem[%d].itemNo" % i] = x["item"]["no"]
        if baru == 0:
            par["detailItem[%d]._status" % i] = "delete"
        else:
            par["detailItem[%d].quantity" % i] = int(baru) if float(baru).is_integer() else baru
    acc(ep + "/save.do", par, tulis=True)
    if UJI:
        return
    d2 = acc(ep + "/detail.do", {"id": dok["id"]})["d"]
    for x, baru in rencana:
        y = baris_kode(d2, x["item"]["no"])
        q = float(y.get("quantity") or 0) if y else 0.0
        if abs(q - baru) > 1e-9:
            raise RuntimeError("dibaca ulang: %s %s qty %g, bukan %g" % (d2.get("number"), x["item"]["no"], q, baru))


def hapus_faktur_dulu(p, no, langkah, cek_saja=False):
    f = faktur_dari(no)
    if not f:
        raise PerluTanya("DO %s sudah difaktur tapi faktur bernomor sama tidak ketemu - revisi manual" % no)
    if f.get("branchId") == CABANG_BANDUNG_ID:
        raise PerluTanya("faktur Bandung - tidak disentuh bot")
    if f.get("lastPaymentDate") or abs(float(f.get("primeOwing") or 0) - float(f.get("totalAmount") or 0)) > 1:
        raise PerluTanya("faktur %s sudah ada pembayaran - tidak boleh dihapus" % no)
    if f.get("taxNumber"):
        raise PerluTanya("faktur %s sudah punya nomor faktur pajak %s - revisi manual" % (no, f.get("taxNumber")))
    if not (p.get("ket_revisi") or {}).get("ttd"):
        raise PerluTanya("hapus faktur wajib TTD gudang - ceklis TTD kosong")
    d = tgl(f.get("transDate"))
    if not d or not dalam_jendela(d):
        raise PerluTanya("faktur %s tanggal %s bukan bulan berjalan - revisi manual" % (no, f.get("transDate")))
    if cek_saja:
        return
    simpan_cadangan("faktur_" + no, acc("sales-invoice/detail.do", {"id": f["id"]})["d"])
    acc_hapus("sales-invoice", f["id"])
    langkah.append("FAKTUR %s DIHAPUS (buat faktur ulang)" % no)


def sudah_difaktur(do):
    return any(float(x.get("invoiceQuantity") or 0) > 0 for x in do.get("detailItem") or [])


def cadangan_terakhir(nama):
    """cadangan dokumen terakhir yang disimpan agen sebelum menulis (skrip\\log\\cadangan_revisi) atau None"""
    if not os.path.isdir(CADANGAN_REVISI):
        return None
    pola = re.sub(r"[^\w.]+", "_", nama) + "_"
    f = sorted(x for x in os.listdir(CADANGAN_REVISI) if re.fullmatch(re.escape(pola) + r"\d{14}\.json", x))
    return json.load(open(os.path.join(CADANGAN_REVISI, f[-1]), encoding="utf-8")) if f else None


def qty_do_untuk_so(do, no_so):
    """{kode: qty} baris DO yang mengambil dari SO itu"""
    hasil = {}
    for x in (do or {}).get("detailItem") or []:
        if str((x.get("salesOrder") or {}).get("number") or "") == no_so:
            k = str((x.get("item") or {}).get("no", "")).upper()
            hasil[k] = hasil.get(k, 0.0) + float(x.get("quantity") or 0)
    return hasil


def rencana_hapus_so(p, so, do_ambil, do_masih_ada):
    """'hapus SO' / 'hapus DO SO' (Kak Intan 21 Nov 2026, Kogja): SO yang sebagian sudah dipakai DO / faktur lain
    TIDAK bisa dihapus Accurate ("telah digunakan di Rincian Faktur Penjualan") -> SO diedit, bukan dihapus:
      - hapus DO SO : qty SO dikurangi qty DO yang ikut dihapus;
      - hapus SO    : sisa SO yang belum terpakai (kode yang diajukan, atau semua kode kalau kosong) dibuang.
    Boleh asal kode & qty yang diminta belum dipakai DO / faktur lain. Semua dicek SEBELUM menulis apa pun.
    -> ("hapus", None) atau ("edit", [(baris_so, qty_baru)])"""
    baris = so.get("detailItem") or []
    pakai_lain = {}
    for x in baris:
        k = str((x.get("item") or {}).get("no", "")).upper()
        kirim = float(x.get("shipQuantity") or 0)
        if do_masih_ada:            # DO pengajuan ini masih ada -> qty-nya ikut terhitung di shipQuantity
            kirim -= do_ambil.get(k, 0.0)
        pakai_lain[x["id"]] = max(0.0, kirim)
    if not any(pakai_lain.values()):
        return "hapus", None
    rencana = []
    if do_ambil:
        for k, q in do_ambil.items():
            x = baris_kode(so, k)
            if not x:
                raise Dikembalikan("cek nomor SO: %s tidak ada di SO %s" % (k, so.get("number")))
            baru = float(x.get("quantity") or 0) - q
            if baru < pakai_lain[x["id"]] - 1e-9 or baru < 0:
                raise Dikembalikan("cek qty: %s di SO %s qty %g, %g sudah dipakai DO/faktur lain - tidak bisa dikurangi %g"
                                   % (k, so.get("number"), float(x.get("quantity") or 0), pakai_lain[x["id"]], q))
            rencana.append((x, baru))
    else:
        kode = [str(b.get("item") or "").strip().upper() for b in p.get("barang") or [] if b.get("item")]
        for k in kode:
            if not baris_kode(so, k):
                raise Dikembalikan("cek tipe barang: %s tidak ada di SO %s" % (k, so.get("number")))
        for x in baris:
            k = str((x.get("item") or {}).get("no", "")).upper()
            if (not kode or k in kode) and float(x.get("quantity") or 0) > pakai_lain[x["id"]] + 1e-9:
                rencana.append((x, pakai_lain[x["id"]]))
        if not rencana:
            raise Dikembalikan("cek qty: SO %s sudah terpakai semua di DO/faktur - tidak ada sisa yang bisa dihapus" % so.get("number"))
    return "edit", rencana


def teks_qty(rencana):
    return ", ".join("%s %g->%g" % (x["item"]["no"], float(x["quantity"]), b) for x, b in rencana)


def _num(v):
    return int(v) if float(v).is_integer() else v


def _sales_no(x):
    return [str(s.get("number")) for s in (x or {}).get("salesmanList") or [] if s.get("number")]


def kerjakan_revisi_ubah(p, aksi, do, so, no, no_so, qty_lalu):
    """Qty NAIK & GANTI TIPE (Kak Intan 10 Des 2026):
      qty naik  : hapus kode di DO -> revisi qty di SO -> kode masuk lagi ke DO dengan qty revisi;
      ganti tipe: hapus kode lama di DO -> di SO kode lama dihapus + kode pengganti ditambah (penjual & gudang
                  mengikuti kode lain di SO, harga = harga kode lama) -> kode pengganti masuk ke DO.
    Qty turun di pengajuan yang sama ikut alur ini. Semua dicek dulu; gagal di SO -> baris DO dikembalikan."""
    if aksi not in ("revisi DO", "revisi DO SO", "revisi SO"):
        raise PerluTanya("qty naik / ganti barang dengan keterangan '%s' - revisi manual" % aksi)
    if not so:
        if not no_so:
            raise Dikembalikan("cek nomor SO: qty naik / ganti barang butuh nomor SO")
        so = baca_dok("sales-order", no_so)
        if not so:
            raise Dikembalikan("cek nomor SO: %s tidak ketemu di Accurate" % no_so)
        if so.get("branchId") == CABANG_BANDUNG_ID:
            raise PerluTanya("SO Bandung - tidak disentuh bot (revisi manual)")
        cek_toko(p, so.get("customer"))
    pakai_do = bool(do) and aksi != "revisi SO"
    do_ambil = qty_do_untuk_so(do, no_so) if pakai_do else {}
    # ---- rencana (belum menulis apa pun) ----
    rencana = []   # dict: kode, lama, baru, ganti, gqty, so_x, do_x, pakai_lain
    for b in p.get("barang") or []:
        k = str(b.get("item") or "").strip().upper()
        if not k:
            continue
        sx = baris_kode(so, k)
        if not sx:
            raise Dikembalikan("cek tipe barang: %s tidak ada di SO %s" % (k, no_so))
        dx = baris_kode(do, k) if pakai_do else None
        if pakai_do and not dx:
            raise Dikembalikan("cek tipe barang: %s tidak ada di DO %s" % (k, no))
        if dx and str((dx.get("salesOrder") or {}).get("number") or "") != no_so:
            raise Dikembalikan("cek nomor SO: %s di DO %s diambil dari SO lain" % (k, no))
        lama, baru = float(b.get("qty_lama") or 0), float(b.get("qty_baru") if b.get("qty_baru") not in (None, "") else b.get("qty_lama") or 0)
        acuan = dx if pakai_do else sx
        if abs(float(acuan.get("quantity") or 0) - lama) > 1e-9:
            raise Dikembalikan("cek qty: %s di %s qty %g, diajukan sebelum %g" % (k, "DO " + no if pakai_do else "SO " + no_so, float(acuan.get("quantity") or 0), lama))
        ganti = str(b.get("ganti_item") or "").strip().upper()
        gqty = float(b.get("ganti_qty") or 0) or (lama - baru if ganti else 0)
        if baru < 0 or gqty < 0:
            raise Dikembalikan("cek qty: %s qty negatif" % k)
        if ganti:
            if ganti == k:
                raise Dikembalikan("cek tipe barang: kode pengganti sama dengan kode lama (%s)" % k)
            try:
                it = acc("item/detail.do", {"no": ganti})["d"]
            except RuntimeError:
                it = None
            if not it or it.get("suspended"):
                raise Dikembalikan("cek tipe barang: kode pengganti %s tidak ada / nonaktif di Accurate" % ganti)
            if baris_kode(so, ganti):
                raise PerluTanya("kode pengganti %s sudah ada di SO %s - revisi manual" % (ganti, no_so))
            if gqty <= 0:
                raise Dikembalikan("cek qty: qty barang pengganti %s kosong" % ganti)
        elif abs(baru - lama) < 1e-9:
            continue
        kirim = float(sx.get("shipQuantity") or 0) - (do_ambil.get(k, 0.0) if pakai_do else 0.0)
        pakai_lain = max(0.0, kirim)   # qty SO yang dipakai DO / faktur LAIN - tidak boleh dikurangi
        so_baru = (float(sx.get("quantity") or 0) - lama + baru) if pakai_do else baru
        if so_baru < pakai_lain - 1e-9:
            raise Dikembalikan("cek qty: %s di SO %s sudah %g dipakai DO/faktur lain - tidak bisa jadi %g" % (k, no_so, pakai_lain, so_baru))
        rencana.append(dict(kode=k, lama=lama, baru=baru, ganti=ganti, gqty=gqty, so_x=sx, do_x=dx, so_baru=so_baru))
    if not rencana:
        raise Dikembalikan("cek qty: tidak ada qty / barang yang berubah")
    if pakai_do and sudah_difaktur(do) and not qty_lalu:
        hapus_faktur_dulu(p, no, [], cek_saja=True)
    # penjual & gudang kode pengganti mengikuti kode LAIN di SO (yang tidak diganti); tidak ada -> kode lama
    diganti = {r["kode"] for r in rencana if r["ganti"]}
    lain = [x for x in so.get("detailItem") or [] if str((x.get("item") or {}).get("no", "")).upper() not in diganti]
    langkah, ringkas_sudah, sedang = [], [], ""
    do_dihapus = []
    try:
        # 1. faktur (kalau DO sudah difaktur) lalu hapus kode di DO
        if pakai_do:
            if sudah_difaktur(do) and not qty_lalu:
                sedang = "faktur"
                hapus_faktur_dulu(p, no, langkah)
                ringkas_sudah.append("Hapus faktur berhasil")
                do = baca_dok("delivery-order", no) or do
            sedang = "DO"
            simpan_cadangan("do_" + no, do)
            par = {"id": do["id"], "branchId": do.get("branchId")}
            for i, r in enumerate(rencana):
                x = baris_kode(do, r["kode"])
                par["detailItem[%d].id" % i] = x["id"]
                par["detailItem[%d].itemNo" % i] = r["kode"]
                par["detailItem[%d]._status" % i] = "delete"
            if len(rencana) == len(do.get("detailItem") or []):
                raise PerluTanya("semua barang di DO %s ikut direvisi - DO tidak boleh kosong, revisi manual" % no)
            acc("delivery-order/save.do", par, tulis=True)
            do_dihapus = [r["kode"] for r in rencana]
            langkah.append("DO %s: kode %s dihapus" % (no, ", ".join(do_dihapus)))
            ringkas_sudah.append("Hapus kode di DO berhasil")
            if not UJI:
                so = baca_dok("sales-order", no_so) or so
        # 2. SO: qty revisi / kode lama dihapus + kode pengganti ditambah
        sedang = "SO"
        simpan_cadangan("so_" + no_so, so)
        par, i = {"id": so["id"], "branchId": so.get("branchId")}, 0
        for r in rencana:
            x = baris_kode(so, r["kode"]) or r["so_x"]
            par["detailItem[%d].id" % i] = x["id"]
            par["detailItem[%d].itemNo" % i] = r["kode"]
            if r["so_baru"] <= 1e-9:
                par["detailItem[%d]._status" % i] = "delete"
            else:
                par["detailItem[%d].quantity" % i] = _num(r["so_baru"])
            i += 1
            if r["ganti"]:
                acuan = lain[0] if lain else r["so_x"]
                par["detailItem[%d].itemNo" % i] = r["ganti"]
                par["detailItem[%d].quantity" % i] = _num(r["gqty"])
                par["detailItem[%d].unitPrice" % i] = r["so_x"].get("unitPrice") or 0
                if r["so_x"].get("itemDiscPercent"):
                    par["detailItem[%d].itemDiscPercent" % i] = r["so_x"]["itemDiscPercent"]
                gd = (acuan.get("warehouse") or {}).get("name")
                if gd:
                    par["detailItem[%d].warehouseName" % i] = gd
                for j, sn in enumerate(_sales_no(acuan) or _sales_no(r["so_x"])):
                    par["detailItem[%d].salesmanListNumber[%d]" % (i, j)] = sn
                i += 1
        acc("sales-order/save.do", par, tulis=True)
        langkah.append("SO %s: %s" % (no_so, ", ".join(
            ("%s dihapus + %s x %g ditambah" % (r["kode"], r["ganti"], r["gqty"]) if r["so_baru"] <= 1e-9 else "%s %g->%g + %s x %g ditambah" % (r["kode"], float(r["so_x"]["quantity"]), r["so_baru"], r["ganti"], r["gqty"]))
            if r["ganti"] else "%s %g->%g" % (r["kode"], float(r["so_x"]["quantity"]), r["so_baru"]) for r in rencana)))
        ringkas_sudah.append("Revisi SO berhasil")
        # 3. DO ulang: kode (qty revisi) / kode pengganti diambil lagi dari SO
        if pakai_do:
            sedang = "DO ulang"
            so2 = so if UJI else baca_dok("sales-order", no_so)
            masuk = [(r["kode"], r["baru"]) for r in rencana if r["baru"] > 1e-9] + [(r["ganti"], r["gqty"]) for r in rencana if r["ganti"]]
            par = {"id": do["id"], "branchId": do.get("branchId")}
            for i, (k, q) in enumerate(masuk):
                sx = baris_kode(so2, k) if not UJI else None
                if not UJI and not sx:
                    raise RuntimeError("kode %s tidak terbaca di SO %s sesudah direvisi" % (k, no_so))
                par["detailItem[%d].itemNo" % i] = k
                par["detailItem[%d].quantity" % i] = _num(q)
                par["detailItem[%d].salesOrderNumber" % i] = no_so
                gd = ((sx or {}).get("warehouse") or {}).get("name") or ((lain[0] if lain else {}).get("warehouse") or {}).get("name")
                if gd:
                    par["detailItem[%d].warehouseName" % i] = gd
                un = ((sx or {}).get("itemUnit") or {}).get("name")
                if un:
                    par["detailItem[%d].itemUnitName" % i] = un
            if masuk:
                acc("delivery-order/save.do", par, tulis=True)
                if not UJI:
                    d2 = acc("delivery-order/detail.do", {"id": do["id"]})["d"]
                    for k, q in masuk:
                        y = baris_kode(d2, k)
                        if not y or abs(float(y.get("quantity") or 0) - q) > 1e-9:
                            raise RuntimeError("dibaca ulang: DO %s %s qty %s, bukan %g" % (no, k, y and y.get("quantity"), q))
                langkah.append("DO %s ulang: %s" % (no, ", ".join("%s x %g" % (k, q) for k, q in masuk)))
                ringkas_sudah.append("DO ulang berhasil")
    except Exception as e:  # noqa: BLE001
        # SO gagal sesudah kode DO dihapus -> kembalikan baris DO seperti semula (SO belum berubah)
        if sedang == "SO" and do_dihapus and not UJI:
            try:
                par = {"id": do["id"], "branchId": do.get("branchId")}
                for i, r in enumerate(rencana):
                    par["detailItem[%d].itemNo" % i] = r["kode"]
                    par["detailItem[%d].quantity" % i] = _num(r["lama"])
                    par["detailItem[%d].salesOrderNumber" % i] = no_so
                    gd = (r["do_x"].get("warehouse") or {}).get("name")
                    if gd:
                        par["detailItem[%d].warehouseName" % i] = gd
                    un = (r["do_x"].get("itemUnit") or {}).get("name")
                    if un:
                        par["detailItem[%d].itemUnitName" % i] = un
                acc("delivery-order/save.do", par, tulis=True)
                langkah.append("SO gagal -> kode di DO %s DIKEMBALIKAN seperti semula" % no)
                ringkas_sudah = [x for x in ringkas_sudah if x != "Hapus kode di DO berhasil"]
            except Exception as e2:  # noqa: BLE001
                langkah.append("mengembalikan kode DO GAGAL: %s" % e2)
        if ringkas_sudah:
            raise Sebagian("%s · %s perlu cek" % (", ".join(ringkas_sudah), sedang or "sisanya"),
                           "%s | SUDAH dikerjakan: %s" % (e, "; ".join(langkah)))
        raise
    return "%s (%s)" % ("; ".join(langkah), datetime.date.today().strftime("%d %b %Y")), {}


def kerjakan_revisi(p):
    aksi = p.get("aksi_revisi") or "revisi DO"   # pengajuan lama tanpa keterangan: qty di DO (penjelasan form lama)
    if aksi not in AKSI_REVISI:
        raise PerluTanya("keterangan revisi tidak dikenal: %s" % aksi)
    kr = p.get("ket_revisi") or {}
    # 30 Nov 2026: form baru punya "ganti barang" (kode pengganti) - bot hanya bisa mengubah qty, jadi berhenti
    # SEBELUM menulis apa pun dan diserahkan ke admin
    # 10 Des 2026 (Kak Intan): qty NAIK dan GANTI TIPE kini dikerjakan bot -> kerjakan_revisi_ubah
    def _naik(b):
        try:
            return float(b.get("qty_baru")) > float(b.get("qty_lama"))
        except (TypeError, ValueError):
            return False
    ubah = any(b.get("ganti_item") or _naik(b) for b in (p.get("barang") or []))
    # Kogja 20 Nov 2026: cukup SALAH SATU syarat (nota tanpa TTD gudang biasanya barangnya memang belum keluar)
    if not any(kr.get(k) for k in ("gudang", "cetak", "ttd")):
        raise Dikembalikan("ceklis salah satu: belum keluar gudang / belum cetak / TTD gudang")
    langkah = []
    no = no_dok(p.get("nomor"))
    no_so = no_dok(p.get("nomor_so"), "SO.") if p.get("nomor_so") else ""
    do = so = None
    qty_lalu = False         # DO bulan lalu, kode yang diajukan belum difaktur: qty saja, faktur tidak disentuh
    do_sudah_hapus = False   # DO sudah dihapus agen di putaran sebelumnya (pengajuan yang sama dikerjakan ulang)
    if aksi in ("revisi SO", "hapus SO") and no.startswith("SO."):
        no_so, no = no, ""
    if no:
        do = baca_dok("delivery-order", no)
        if not do and aksi.startswith("hapus DO"):
            # Kak Intan 21 Nov 2026: dulu dikerjakan ulang -> "cek nomor DO: tidak ketemu" padahal agen sendiri yang
            # menghapusnya. Cadangan DO dari agen ada -> DO dianggap selesai, lanjut ke SO.
            do = cadangan_terakhir("do_" + no)
            do_sudah_hapus = bool(do)
        if not do and aksi != "hapus faktur":
            raise Dikembalikan("cek nomor DO: %s tidak ketemu di Accurate" % no)
    if do:
        if do.get("branchId") == CABANG_BANDUNG_ID:
            raise PerluTanya("DO Bandung - tidak disentuh bot (revisi manual)")
        cek_toko(p, do.get("customer"))
        so_do = sorted({str((x.get("salesOrder") or {}).get("number") or "") for x in do.get("detailItem") or []} - {""})
        if no_so and no_so not in so_do:
            raise Dikembalikan("cek nomor SO: DO %s memakai %s, diajukan %s" % (no, ", ".join(so_do) or "-", no_so))
        if not no_so and len(so_do) == 1:
            no_so = so_do[0]
        d = tgl(do.get("transDate"))
        # 7 Des 2026 (Kogja lewat Kak Intan): lewat tanggal 3, revisi QTY DO bulan lalu boleh asal kode yang diajukan
        # belum difaktur. Hapus DO / faktur bulan lalu tetap manual.
        qty_lalu = bool(d) and not dalam_jendela(d) and bulan_lalu(d) and aksi in ("revisi DO", "revisi DO SO") and kode_belum_difaktur(p, do)
        if not do_sudah_hapus and (not d or not dalam_jendela(d)) and not qty_lalu:
            raise PerluTanya("nota %s tanggal %s bukan bulan berjalan - revisi manual (KE PAJAK)" % (no, do.get("transDate")))
    if aksi in ("revisi SO", "revisi DO SO", "hapus SO", "hapus DO SO", "hapus DO edit SO"):
        if not no_so:
            raise Dikembalikan("cek nomor SO: nomor SO kosong")
        so = baca_dok("sales-order", no_so)
        if not so:
            raise Dikembalikan("cek nomor SO: %s tidak ketemu di Accurate" % no_so)
        if so.get("branchId") == CABANG_BANDUNG_ID:
            raise PerluTanya("SO Bandung - tidak disentuh bot (revisi manual)")
        cek_toko(p, so.get("customer"))
        # Kogja 20 Nov 2026: SO tidak berjurnal & tidak ke pajak -> SO bulan lalu boleh direvisi / dihapus asal syarat
        # terpenuhi. Batas bulan berjalan tetap untuk DO dan faktur.
    if ubah:
        if do_sudah_hapus:
            raise PerluTanya("DO %s sudah dihapus agen sebelumnya - qty naik / ganti barang dikerjakan manual" % no)
        return kerjakan_revisi_ubah(p, aksi, do, so, no, no_so, qty_lalu)
    # Kak Intan 21 Nov 2026: SEMUA dicek dulu - ada yang tidak sesuai -> dikembalikan ke admin, TIDAK ada yang dieksekusi
    r_do = rencana_qty(p, do, "DO") if aksi in ("revisi DO", "revisi DO SO") and not do_sudah_hapus else None
    r_so = rencana_qty(p, so, "SO") if aksi in ("revisi SO", "revisi DO SO", "hapus DO edit SO") else None
    cara_so = None
    if aksi in ("hapus SO", "hapus DO SO"):
        do_ambil = qty_do_untuk_so(do, no_so) if aksi == "hapus DO SO" else {}
        cara_so, r_hapus = rencana_hapus_so(p, so, do_ambil, do_masih_ada=bool(do) and not do_sudah_hapus)
        if cara_so == "edit":
            r_so = r_hapus
    if do and not do_sudah_hapus and aksi != "hapus faktur" and aksi in ("revisi DO", "revisi DO SO", "hapus DO saja", "hapus DO SO", "hapus DO edit SO") and sudah_difaktur(do) and not qty_lalu:
        hapus_faktur_dulu(p, no, [], cek_saja=True)   # syarat hapus faktur dicek sekarang, bukan sesudah ada yang ditulis
    if do_sudah_hapus:
        langkah.append("DO %s sudah dihapus agen sebelumnya" % no)
    ringkas_sudah, sedang = [], ""
    try:
        if aksi == "hapus faktur":
            sedang = "faktur"
            hapus_faktur_dulu(p, no, langkah)
            ringkas_sudah.append("Hapus faktur berhasil")
        elif aksi in ("revisi DO", "revisi DO SO", "hapus DO saja", "hapus DO SO", "hapus DO edit SO") and not do_sudah_hapus:
            sedang = "DO"
            if sudah_difaktur(do) and not qty_lalu:
                sedang = "faktur"
                hapus_faktur_dulu(p, no, langkah)
                ringkas_sudah.append("Hapus faktur berhasil")
                sedang = "DO"
            simpan_cadangan("do_" + no, do)
            if aksi.startswith("hapus"):
                acc_hapus("delivery-order", do["id"])
                langkah.append("DO %s DIHAPUS" % no)
                ringkas_sudah.append("Hapus DO berhasil")
            else:
                tulis_qty("delivery-order", do, r_do)
                langkah.append("REVISI DO %s - %s" % (no, teks_qty(r_do)))
                ringkas_sudah.append("Revisi DO berhasil")
        if aksi in ("revisi SO", "revisi DO SO", "hapus SO", "hapus DO SO", "hapus DO edit SO"):
            sedang = "SO"
            if so is None or not so.get("id"):
                raise PerluTanya("SO tidak terbaca")
            if do and langkah and not do_sudah_hapus:
                so = baca_dok("sales-order", no_so) or so   # shipQuantity SO berubah sesudah DO dihapus/direvisi
                if cara_so == "edit":
                    r_so = [(baris_kode(so, x["item"]["no"]) or x, b) for x, b in r_so]
            simpan_cadangan("so_" + no_so, so)
            if cara_so == "hapus":
                acc_hapus("sales-order", so["id"])
                langkah.append("SO %s DIHAPUS" % no_so)
            else:
                tulis_qty("sales-order", so, r_so)
                langkah.append("%sSO %s - %s" % ("EDIT (tidak bisa dihapus: sebagian sudah difaktur) " if cara_so == "edit" else "REVISI ", no_so, teks_qty(r_so)))
    except Exception as e:  # noqa: BLE001
        if ringkas_sudah:
            raise Sebagian("%s · %s perlu cek" % (", ".join(ringkas_sudah), sedang or "sisanya"),
                           "%s | SUDAH dikerjakan: %s" % (e, "; ".join(langkah)))
        raise
    return "%s (%s)" % ("; ".join(langkah), datetime.date.today().strftime("%d %b %Y")), {}


def kerjakan_edit_tgl(p):
    no = no_dok(p.get("nomor"))
    lama, baru = tgl(p.get("lama")), tgl(p.get("baru"))
    if not lama or not baru:
        raise Dikembalikan("cek tanggal: tanggal nota '%s' / tanggal revisi '%s' tidak terbaca (pakai dd/mm/yyyy)" % (p.get("lama"), p.get("baru")))
    # 7 Des 2026 (Kogja lewat Kak Intan): lewat tanggal 3, DO/SO bulan lalu -> bulan berjalan boleh asal DO BELUM difaktur
    h = datetime.date.today()
    luar = not dalam_jendela(lama) or not dalam_jendela(baru)
    if luar and not (bulan_lalu(lama) and (baru.year, baru.month) == (h.year, h.month)):
        raise PerluTanya("tanggal di luar bulan berjalan (%s -> %s) - revisi manual" % (fmt_tgl(lama), fmt_tgl(baru)))
    do = baca_dok("delivery-order", no)
    if not do:
        raise Dikembalikan("cek nomor DO: %s tidak ketemu di Accurate" % no)
    if luar and sudah_difaktur(do):
        raise PerluTanya("DO %s bulan lalu sudah difaktur dan lewat tanggal 3 - revisi manual" % no)
    if do.get("branchId") == CABANG_BANDUNG_ID:
        raise PerluTanya("DO Bandung - tidak disentuh bot (revisi manual)")
    cek_toko(p, do.get("customer"))
    if p.get("nomor_so"):
        so_do = {str((x.get("salesOrder") or {}).get("number") or "") for x in do.get("detailItem") or []}
        if no_dok(p.get("nomor_so"), "SO.") not in so_do:
            raise Dikembalikan("cek nomor SO: DO %s memakai %s" % (no, ", ".join(sorted(so_do - {""})) or "-"))
    # 4 Des 2026 (Kak Intan): revisi "DO SO" harus mengubah tanggal SO juga. Dicek & dibaca SEBELUM ada yang ditulis,
    # supaya SO yang tidak ketemu tidak meninggalkan DO yang sudah berubah.
    so = None
    if p.get("nomor_so"):
        nomor_so_dok = no_dok(p.get("nomor_so"), "SO.")
        so = baca_dok("sales-order", nomor_so_dok)
        if not so:
            raise Dikembalikan("cek nomor SO: %s tidak ketemu di Accurate" % nomor_so_dok)
        if tgl(so.get("transDate")) not in (lama, baru):
            raise Dikembalikan("cek tanggal: SO %s tanggal %s, diajukan tanggal nota %s" % (nomor_so_dok, so.get("transDate"), fmt_tgl(lama)))
    do_sudah = tgl(do.get("transDate")) == baru and lama != baru and cadangan_terakhir("do_" + no) is not None
    if tgl(do.get("transDate")) != lama and not do_sudah:
        raise Dikembalikan("cek tanggal: DO %s tanggal %s, diajukan tanggal nota %s" % (no, do.get("transDate"), fmt_tgl(lama)))
    f = faktur_dari(no) if sudah_difaktur(do) else None
    if sudah_difaktur(do) and not f:
        raise PerluTanya("DO %s sudah difaktur tapi faktur bernomor sama tidak ketemu - revisi manual" % no)
    if f:
        if f.get("taxNumber"):
            raise PerluTanya("faktur %s sudah punya nomor faktur pajak - edit tanggal manual" % no)
        if f.get("lastPaymentDate"):
            raise PerluTanya("faktur %s sudah ada pembayaran - edit tanggal manual" % no)
    langkah = []
    tulis_do = lambda: (simpan_cadangan("do_" + no, do), acc("delivery-order/save.do", {"id": do["id"], "branchId": do.get("branchId"), "transDate": fmt_tgl(baru)}, tulis=True),  # noqa: E731
                        langkah.append("DO %s tgl %s -> %s" % (no, fmt_tgl(lama), fmt_tgl(baru))))

    def tulis_so():
        simpan_cadangan("so_" + nomor_so_dok, so)
        acc("sales-order/save.do", {"id": so["id"], "branchId": so.get("branchId"), "transDate": fmt_tgl(baru)}, tulis=True)
        langkah.append("SO %s tgl %s -> %s" % (nomor_so_dok, fmt_tgl(lama), fmt_tgl(baru)))

    def tulis_faktur():
        fd = acc("sales-invoice/detail.do", {"id": f["id"]})["d"]
        simpan_cadangan("faktur_" + no, fd)
        par = {"id": f["id"], "branchId": f.get("branchId") or do.get("branchId"), "transDate": fmt_tgl(baru)}
        if tgl(f.get("taxDate")) == lama:
            par["taxDate"] = fmt_tgl(baru)
        acc("sales-invoice/save.do", par, tulis=True)
        langkah.append("FAKTUR %s tgl %s -> %s" % (no, f.get("transDate"), fmt_tgl(baru)))
    try:
        # tanggal DO tidak boleh lewat tanggal faktur: maju -> faktur dulu, mundur -> DO dulu
        urut = [tulis_faktur, tulis_do] if (f and baru > lama) else [tulis_do] + ([tulis_faktur] if f else [])
        if do_sudah:   # dikerjakan ulang: tanggal DO sudah diganti agen sebelumnya
            langkah.append("DO %s sudah bertanggal %s" % (no, fmt_tgl(baru)))
            urut = [fn for fn in urut if fn is not tulis_do]
            if f and tgl(f.get("transDate")) == baru:
                urut = []
        if so and tgl(so.get("transDate")) != baru:   # SO ikut diubah: dimundurkan dulu, dimajukan belakangan
            urut = ([tulis_so] + urut) if baru < lama else (urut + [tulis_so])
        for fn in urut:
            fn()
    except Exception as e:  # noqa: BLE001
        if langkah:
            # 4 Des 2026: SO bisa jadi langkah pertama, jadi pesannya tidak lagi menebak dari langkah pertama saja
            raise Sebagian("Edit tanggal sebagian berhasil · ada dokumen yang belum berubah, perlu cek",
                           "%s | SUDAH dikerjakan: %s" % (e, "; ".join(langkah)))
        raise
    if not UJI:
        d2 = acc("delivery-order/detail.do", {"id": do["id"]})["d"]
        if tgl(d2.get("transDate")) != baru:
            raise RuntimeError("dibaca ulang: DO %s tanggal %s, bukan %s | %s" % (no, d2.get("transDate"), fmt_tgl(baru), "; ".join(langkah)))
        if so:   # baca ulang SO juga, supaya "DO SO" tidak pernah dilaporkan berhasil kalau SO belum berubah
            s2 = acc("sales-order/detail.do", {"id": so["id"]})["d"]
            if tgl(s2.get("transDate")) != baru:
                raise RuntimeError("dibaca ulang: SO %s tanggal %s, bukan %s | %s" % (nomor_so_dok, s2.get("transDate"), fmt_tgl(baru), "; ".join(langkah)))
    return "EDIT TANGGAL - %s (%s)" % ("; ".join(langkah), datetime.date.today().strftime("%d %b %Y")), {}


# ---------------- edit harga langsung (Kak Intan 27 Nov 2026) ----------------
# "yang revisi harga sesuai ketentuan tadi aja ya mba, gausah nunggu keputusan mba intan" + "sudah faktur pajak edit
# gpp" (diteruskan sesi Billing NTPN, dikonfirmasi Kak Intan di sesi Gio): sesudah ACC Ibu harga langsung diubah di
# FAKTUR + DO + SO bernomor itu. Faktur sudah ada pembayaran / nomor faktur pajak / Bandung: BOLEH diubah.
# Nota di luar jendela (dalam_jendela, acuan tanggal pengajuan) -> TetapRekap: ACC DISKON PEMBAYARAN, Accurate tidak diubah.
class TetapRekap(Exception):
    """edit harga tidak ditulis ke Accurate - teks rekap ditulis ke kolom eksekusi, status tidak berubah"""


def angka(x):
    v = float(str(x).replace(",", "")) if x not in (None, "") else None
    return None if v is None else (int(v) if float(v).is_integer() else v)


def kerjakan_edit_harga(p):
    no = no_dok(p.get("nomor"))
    if not no:
        raise Dikembalikan("cek nomor DO: nomor kosong")
    barang = [b for b in p.get("barang") or [] if b.get("acc") is not False and b.get("item")]
    if not barang or any(angka(b.get("baru")) is None for b in barang):
        raise Dikembalikan("cek harga: harga baru kosong")
    fak = baca_dok("sales-invoice", no) if not no.startswith("SO.") else None
    do = baca_dok("delivery-order", no) if not no.startswith("SO.") else None
    nomor_so = {no} if no.startswith("SO.") else set()
    if p.get("nomor_so"):
        nomor_so.add(no_dok(p.get("nomor_so"), "SO."))
    for x in (do or {}).get("detailItem") or []:
        n = str((x.get("salesOrder") or {}).get("number") or "")
        if n:
            nomor_so.add(n)
    sos = [s for s in (baca_dok("sales-order", n) for n in sorted(nomor_so)) if s]
    dok = ([("faktur", "sales-invoice", fak)] if fak else []) + ([("DO", "delivery-order", do)] if do else []) + \
          [("SO", "sales-order", s) for s in sos]
    if not dok:
        raise Dikembalikan("cek nomor DO: %s tidak ketemu di faktur/DO/SO Accurate" % no)
    utama = dok[0][2]
    cek_toko(p, utama.get("customer"))
    d_nota, aju = tgl(utama.get("transDate")), tgl_pengajuan(p)
    if not d_nota or not dalam_jendela(d_nota, aju):
        raise TetapRekap(rekap_nota(p))
    # cek dulu di dokumen utama: harga nota harus = harga lama yang diajukan (atau sudah = harga baru)
    for b in barang:
        x = baris_kode(utama, b["item"])
        if not x:
            raise Dikembalikan("cek tipe barang: %s tidak ada di %s %s" % (b["item"], dok[0][0], utama.get("number")))
        h = float(x.get("unitPrice") or 0)
        if abs(h - float(angka(b.get("baru")))) >= 2 and b.get("lama") not in (None, "") and abs(h - float(angka(b.get("lama")))) >= 2:
            raise Dikembalikan("cek harga: %s di %s %s harga %s, diajukan harga lama %s"
                               % (b["item"], dok[0][0], utama.get("number"), rp(h), rp(b.get("lama"))))
    langkah, sudah_ok, catatan = [], [], []
    try:
        for nama, ep, d in dok:
            ubah = []
            for b in barang:
                x = baris_kode(d, b["item"])
                if x and abs(float(x.get("unitPrice") or 0) - float(angka(b.get("baru")))) >= 0.5:
                    ubah.append((x, angka(b.get("baru"))))
            if not ubah:
                langkah.append("%s %s sudah harga baru" % (nama, d.get("number")))
                continue
            simpan_cadangan("%s_%s" % ("faktur" if nama == "faktur" else nama.lower(), d.get("number")), d)
            par = {"id": d["id"], "branchId": d.get("branchId")}
            for i, (x, h) in enumerate(ubah):
                par["detailItem[%d].id" % i] = x["id"]
                par["detailItem[%d].itemNo" % i] = x["item"]["no"]
                par["detailItem[%d].unitPrice" % i] = h
            acc(ep + "/save.do", par, tulis=True)
            if not UJI:
                d2 = acc(ep + "/detail.do", {"id": d["id"]})["d"]
                for x, h in ubah:
                    y = baris_kode(d2, x["item"]["no"])
                    if not y or abs(float(y.get("unitPrice") or 0) - float(h)) >= 0.5:
                        raise RuntimeError("dibaca ulang: %s %s %s harga %s, bukan %s" % (nama, d.get("number"), x["item"]["no"],
                                                                                     rp((y or {}).get("unitPrice") or 0), rp(h)))
            langkah.append("%s %s: %s" % (nama.upper(), d.get("number"), ", ".join(
                "%s %s->%s" % (x["item"]["no"], rp(x.get("unitPrice") or 0), rp(h)) for x, h in ubah)))
            sudah_ok.append("Edit harga %s berhasil" % nama)
            if nama == "faktur":
                if d.get("taxNumber"):
                    catatan.append("FAKTUR PAJAK %s HARUS DIBETULKAN (pengganti)" % d.get("taxNumber"))
                if d.get("lastPaymentDate") or abs(float(d.get("primeOwing") or 0) - float(d.get("totalAmount") or 0)) > 1:
                    catatan.append("faktur sudah ada pembayaran - cek sisa piutang / kelebihan bayar")
    except Exception as e:  # noqa: BLE001
        if sudah_ok:
            raise Sebagian("%s · sisanya perlu cek" % ", ".join(sudah_ok),
                           "%s | SUDAH dikerjakan: %s" % (e, "; ".join(langkah)))
        raise
    return "EDIT HARGA - %s%s (%s)" % ("; ".join(langkah), (" | " + "; ".join(catatan)) if catatan else "",
                                     datetime.date.today().strftime("%d %b %Y")), {}


# ---------------- ambil data nota untuk form Revisi Nota (Kogja lewat Kak Intan, 9 Des 2026) ----------------
# Halaman menulis perbarui/nota_<acak> {minta: "nota", nomor, diminta}; bot MEMBACA faktur / DO / SO di Accurate
# (tidak menulis apa pun) lalu menjawab di dokumen yang sama {jawab: {...}}. Token Accurate tetap di PC.
# Cabang dicek dari HALAMAN penyimpan (ditetapkan server dari kunci halaman), bukan dari isian halaman:
# halaman cabang / admin cabang hanya bisa membaca nota cabangnya sendiri.
CAB_ID_NOTA = {"JAKARTA": {50, 2400}, "TANGERANG": {2400}, "BANDUNG": {150}, "GRESIK": {451}, "KALIMANTAN TIMUR": {2200},
               "LAMPUNG": {250}, "MAKASSAR": {2500}, "MEDAN": {301}, "PALEMBANG": {300}}
CAB_HAL_NOTA = {"jakarta": ["JAKARTA", "TANGERANG"], "bandung": ["BANDUNG"], "medan": ["MEDAN"], "palembang": ["PALEMBANG"],
                "lampung": ["LAMPUNG"], "gresik": ["GRESIK"], "kaltim": ["KALIMANTAN TIMUR"], "makassar": ["MAKASSAR"]}
NOTA_BASI_MENIT = 15
_nota_dijawab = set()


def cabang_branch(bid):
    for c, ids in CAB_ID_NOTA.items():
        if c != "TANGERANG" and bid in ids:
            return "TANGERANG" if bid == 2400 else c
    return None


def baca_nota(nomor):
    """faktur -> DO -> SO dengan nomor itu (nomor faktur = nomor DO di Svarna). Kembalikan (jenis, dok) atau (None, None)."""
    no = no_dok(nomor)
    urut = [("SO", "sales-order")] if no.startswith("SO.") else [("faktur", "sales-invoice"), ("DO", "delivery-order"), ("SO", "sales-order")]
    for jenis, ep in urut:
        # SO: nomor apa adanya (Medan memakai nomor yang sama untuk SO/DO/faktur), lalu pasangan SO dari nomor DO.xxx
        for cari in ([no] if jenis != "SO" else list(dict.fromkeys([no] + (["SO." + no[3:]] if no.startswith("DO.") else [])))):
            d = baca_dok(ep, cari)
            if d:
                return jenis, d
    return None, None


def isi_nota(nomor, halaman):
    jenis, d = baca_nota(nomor)
    if not d:
        return {"ok": False, "galat": "Nota %s tidak ditemukan di Accurate (faktur, DO, maupun SO). Cek lagi nomornya." % no_dok(nomor)}
    cab = cabang_branch(d.get("branchId"))
    hal = str(halaman or "")
    boleh = CAB_HAL_NOTA.get(hal.replace("admin-", "")) if hal not in ("pusat", "pengajuan-admin") else None
    if boleh is not None and cab not in boleh:
        return {"ok": False, "galat": "Nota %s milik cabang %s, bukan cabang halaman ini." % (d.get("number"), cab or "lain")}
    baris = []
    for x in d.get("detailItem") or []:
        it = x.get("item") or {}
        disk = str(x.get("itemDiscPercent") or "").strip()
        baris.append({"kode": it.get("no") or "", "nama": x.get("detailName") or it.get("name") or "",
                      "so": (x.get("salesOrder") or {}).get("number") or (d.get("number") if jenis == "SO" else ""),
                      "do": (x.get("deliveryOrder") or {}).get("number") or (d.get("number") if jenis == "DO" else ""),
                      "qty": float(x.get("quantity") or 0), "harga": float(x.get("unitPrice") or 0),
                      "satuan": (x.get("itemUnit") or {}).get("name") or "", "diskon": disk if disk not in ("0", "0.0") else ""})
    return {"ok": True, "jenis_dok": jenis, "nomor": d.get("number"), "tgl": d.get("transDate"),
            "pelanggan": (d.get("customer") or {}).get("name") or "", "pelanggan_no": (d.get("customer") or {}).get("customerNo") or "",
            "cabang": cab or "", "status": d.get("statusName") or "", "termasuk_ppn": bool(d.get("inclusiveTax")),
            "kena_pajak": bool(d.get("taxable")), "baris": baris,
            "dibaca": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}


def _list_semua(ep, params, maks=20):
    rows, page = [], 1
    while page <= maks:
        j = acc(ep, {**params, "sp.page": str(page), "sp.pageSize": "100"})
        d = j.get("d") or []
        rows.extend(d)
        sp = j.get("sp") or {}
        if len(d) < 100 or (sp.get("pageCount") and page >= int(sp["pageCount"])):
            break
        page += 1
    return rows


def isi_toko(q, semua):
    """10 Des 2026 (Kak Intan: "tombol Update di setiap pengajuan"): data SATU toko langsung dari Accurate - limit,
    umur, faktur belum lunas, SO terbuka, DO terkirim belum faktur. HANYA MEMBACA. Halaman menempelkannya di atas
    tarikan malam untuk toko itu saja (lihat terapkanSegarToko di dashboard/index.html)."""
    if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # bot jalan dengan python -I
    import segar_piutang as SP
    p = dict(semua.get(q.get("pid")) or {})
    p.setdefault("pelanggan_accurate", q.get("pelanggan") or "")
    p.setdefault("toko", q.get("toko") or "")
    try:
        c = pelanggan_dari(p)
    except Dikembalikan:
        return {"ok": False, "galat": "Akun '%s' tidak cocok persis satu pelanggan di Accurate." % (p.get("pelanggan_accurate") or p.get("toko"))}
    cid = str(c["id"])
    hari = datetime.date.today()
    pt = [SP.baris(r, hari) for r in _list_semua("sales-invoice/list.do", {
        "fields": "id,number,transDate,dueDate,primeOwing,totalAmount,customer,masterSalesman,branch,paymentTerm",
        "filter.customerId": cid, "filter.outstanding": "true", "sp.sort": "id|asc"})]
    pt = [r for r in pt if r["sisa"] > 0]
    so_ids, so, so_n = set(), 0.0, 0
    for st in ("QUEUE", "WAITING"):
        for r in _list_semua("sales-order/list.do", {"fields": "id,status,totalAmount,customer", "filter.customerId": cid,
                                                     "filter.status.op": "EQUAL", "filter.status.val": st}):
            if r.get("status") == st and str((r.get("customer") or {}).get("id")) == cid and r["id"] not in so_ids:
                so_ids.add(r["id"]); so += r.get("totalAmount") or 0; so_n += 1
    do, do_n = 0.0, 0
    for r in _list_semua("delivery-order/list.do", {"fields": "id,status,customer", "filter.customerId": cid, "filter.status.val": "SENT"}):
        if r.get("status") != "SENT" or str((r.get("customer") or {}).get("id")) != cid:
            continue
        d = acc("delivery-order/detail.do", {"id": str(r["id"])})["d"]
        v = sum(x.get("availableTotalPrice") or x.get("totalPrice") or 0 for x in d.get("detailItem") or []
                if (x.get("salesOrderId") or (x.get("salesOrder") or {}).get("id")) not in so_ids)
        if v:
            do += v; do_n += 1
    pt.sort(key=lambda r: r["tgl"])
    return {"ok": True, "pelanggan": c.get("name") or "", "id": c["id"],
            "k": {"limit": float(c.get("customerLimitAmountValue") or 0) if c.get("customerLimitAmount") else 0,
                  "umur": int(c.get("customerLimitAgeValue") or 0) if c.get("customerLimitAge") else 0},
            "pt": pt[-150:], "pt_n": len(pt), "pt_total": round(sum(r["sisa"] for r in pt), 2),
            "belum": {"so": round(so), "so_n": so_n, "do": round(do), "do_n": do_n},
            # 12 Des 2026 (Kogja: "udah klik update, tapi catatannya ga ikut ke update"): catatan ikut dibaca
            "catatan_akhir": catatan_akhir_dari(c.get("notes")),
            "dibaca": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}


def jawab_nota(minta, semua=None):
    """minta: {(halaman, id): data}; dijawab sekali per permintaan, permintaan basi (> 15 menit) dilewati.
    minta "nota" = form Revisi Nota (9 Des 2026); minta "toko" = tombol Update per pengajuan (10 Des 2026)."""
    batas = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=NOTA_BASI_MENIT)
    for (hal, did), q in list(minta.items()):
        minta.pop((hal, did), None)
        kunci = (hal, did, q.get("diminta"))
        if kunci in _nota_dijawab or q.get("jawab") or q.get("minta") not in ("nota", "toko", "fotonota"):
            continue
        try:
            t = datetime.datetime.fromisoformat(str(q.get("diminta") or "").replace("Z", "+00:00"))
        except ValueError:
            continue
        if t < batas:
            continue
        if q.get("minta") == "fotonota":   # 11 Des 2026: foto nota toko dari Drive saat toko dipilih di form
            try:
                j = jawab_foto_nota(q, hal)
            except Exception as e:  # noqa: BLE001
                j = {"ok": False, "galat": "Pencarian foto nota gagal: %s" % str(e)[:200]}
            _nota_dijawab.add(kunci)
            catat("FOTO NOTA", hal, q.get("toko"), "->", ("%d foto" % len(j.get("foto") or [])) if j.get("ok") else j.get("galat"))
            if UJI:
                catat("  [uji] jawab", json.dumps(j, ensure_ascii=False)[:600]); continue
            apps({"aksi": "tulis", "tulis": [{"halaman": hal, "koleksi": "perbarui", "id": did, "mode": "update",
                                              "data": {"jawab": j, "dijawab": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")}}]})
            continue
        if q.get("minta") == "toko":
            try:
                j = isi_toko(q, semua or {})
            except Sibuk as e:
                j = {"ok": False, "galat": "Accurate sedang sibuk (%s). Coba Update lagi sebentar lagi." % e}
            except Exception as e:  # noqa: BLE001
                j = {"ok": False, "galat": "Pengambilan data Accurate gagal: %s" % str(e)[:200]}
            _nota_dijawab.add(kunci)
            catat("UPDATE TOKO", hal, q.get("pelanggan") or q.get("toko"), "->",
                  "ok %d nota, SO %s, DO %s" % (j.get("pt_n", 0), (j.get("belum") or {}).get("so"), (j.get("belum") or {}).get("do")) if j.get("ok") else j.get("galat"))
            if UJI:
                catat("  [uji] jawab", json.dumps(j, ensure_ascii=False)[:600]); continue
            apps({"aksi": "tulis", "tulis": [{"halaman": hal, "koleksi": "perbarui", "id": did, "mode": "update",
                                              "data": {"jawab": j, "dijawab": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")}}]})
            continue
        try:
            j = isi_nota(q.get("nomor"), hal)
        except Sibuk as e:
            j = {"ok": False, "galat": "Accurate sedang sibuk (%s). Coba Ambil Data lagi sebentar lagi." % e}
        except Exception as e:  # noqa: BLE001
            j = {"ok": False, "galat": "Pengambilan data Accurate gagal: %s" % str(e)[:200]}
        _nota_dijawab.add(kunci)
        catat("NOTA", hal, q.get("nomor"), "->", "ok %d baris" % len(j.get("baris") or []) if j.get("ok") else j.get("galat"))
        if UJI:
            catat("  [uji] jawab", json.dumps(j, ensure_ascii=False)[:600]); continue
        apps({"aksi": "tulis", "tulis": [{"halaman": hal, "koleksi": "perbarui", "id": did, "mode": "update",
                                          "data": {"jawab": j, "dijawab": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")}}]})


# ---------------- lampiran ke Accurate (Kak Intan 9 Des 2026) ----------------
# Foto toko baru / buka blokir / ganti KTP yang sudah disalin ke FOTO TOKO diantrekan untuk diunggah ke lampiran
# pelanggan di Accurate oleh bot\lampiran_accurate.py (lewat layar Accurate - API tidak bisa unggah lampiran).
# Aktif hanya bila BOT_LAMPIRAN_ACC=1 di .env.
JENIS_LAMPIRAN_ACC = ("toko", "buka", "ktp")


def antre_lampiran_acc(pid, p):
    if E.get("BOT_LAMPIRAN_ACC") != "1" or UJI or p.get("jenis") not in JENIS_LAMPIRAN_ACC or not p.get("_lampiran_acc"):
        return
    try:
        import subprocess
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import lampiran_accurate as LA
        j = p.get("jenis")
        nama = (re.sub(r"\s+", " ", str(p.get("akun_baru") or "")).strip().upper() if j == "ktp"
                else re.sub(r"\s+", " ", str(p.get("pelanggan_accurate") or p.get("toko") or "") if j == "buka" else str(p.get("toko") or "")).strip())
        if LA.tambah_antre(pid, j, nama, p["_lampiran_acc"]):
            catat("  antre lampiran Accurate:", nama, len(p["_lampiran_acc"]), "berkas")
            pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
            subprocess.Popen([pyw if os.path.exists(pyw) else sys.executable, "-I", LA.__file__, "--antre"],
                             creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as e:  # noqa: BLE001
        catat("  GALAT antre lampiran Accurate:", e)


# ---------------- putaran ----------------
KERJA = {"limit": kerjakan_limit, "umur": kerjakan_umur, "toko": kerjakan_toko, "kompen": kerjakan_kompen,
         "ktp": kerjakan_ktp, "buka": kerjakan_buka,  # hanya bila BOT_KTP=1 (lihat alasan_antre)
         "revisi": kerjakan_revisi, "edit_tgl": kerjakan_edit_tgl,  # dua terakhir hanya bila BOT_REVISI=1
         "edit_harga": kerjakan_edit_harga}   # 27 Nov 2026: langsung, tanpa persetujuan Kak Intan


def tanda_acc(p):
    """penanda ACC: acc_jam; edit tanggal / revisi nota dari cabang disimpan "menunggu" + tanpa_ibu tanpa acc_jam
    (server hanya izinkan pusat mengubah status) -> pakai waktu dibuat (18 Nov 2026)"""
    return p.get("acc_jam") or (p.get("dibuat") if tanpa_ibu(p) else None) or "-"


def sudah_untuk_acc_ini(p):
    return (p.get("eksekusi_acc_jam") or "-") == tanda_acc(p)


# tanpa_ibu ditulis halaman cabang dan server web TIDAK menjaganya -> hanya sah untuk jenis yang memang boleh tanpa
# ACC Ibu (Gio 18 Nov 2026). Tanpa ini cabang bisa mengirim pengajuan limit/toko/kompen bertanda tanpa_ibu dan
# langsung dikerjakan ke Accurate.
JENIS_TANPA_IBU = ("edit_tgl", "revisi")


def tanpa_ibu(p):
    return bool(p.get("tanpa_ibu")) and p.get("jenis") in JENIS_TANPA_IBU


def boleh_dikerjakan(p):
    # "diproses" = bot sempat berhenti di tengah (mis. dinyalakan ulang) -> dilanjutkan; pekerjaan aman diulang
    # (cek "sudah dikerjakan admin/agen" di catatan akun & akun kembar mencegah tulis dua kali)
    st = p.get("status") or "menunggu"
    if not (st in ("acc", "acc_sementara", "diproses") or (st == "menunggu" and tanpa_ibu(p))) or sudah_untuk_acc_ini(p):
        return False
    peny = [x.strip().lower() for x in E.get("PENGAJUAN_PENYETUJU", "").split(",") if x.strip()]
    if peny and str(p.get("acc_oleh") or "").strip().lower() not in peny and not tanpa_ibu(p):
        return False
    return True


def batas_sementara(eksekusi_jam):
    """ACC sementara berlaku sampai jam 16.00 hari itu; dikerjakan sesudah 16.00 -> sampai 16.00 besoknya
    (13 Nov: sebelumnya ACC sore langsung dikembalikan beberapa detik kemudian)."""
    t = datetime.datetime.fromisoformat(eksekusi_jam).replace(tzinfo=None)
    batas = t.replace(hour=JAM_KEMBALI[0], minute=JAM_KEMBALI[1], second=0, microsecond=0)
    return batas if t < batas else batas + datetime.timedelta(days=1)


def putaran(semua):
    global _sibuk_sampai
    sekarang = datetime.datetime.now()
    jam = lambda: datetime.datetime.now().astimezone().isoformat(timespec="seconds")  # noqa: E731
    for pid, p in semua.items():
        p = {**p, "_id": pid}
        j = p.get("jenis")
        if boleh_dikerjakan(p) and time.time() >= _sibuk_sampai:
            kurang = syarat_kurang(p)
            if kurang:
                teks = "menunggu syarat: " + "; ".join(kurang)
                if p.get("eksekusi") != teks:
                    ubah_pengajuan(pid, {"eksekusi": teks})  # status tetap ACC, dicek lagi tiap putaran
                continue
            antre = alasan_antre(j)
            if antre:
                ubah_pengajuan(pid, {"eksekusi": "antre admin: " + antre, "eksekusi_acc_jam": tanda_acc(p)})
                continue
            if j in ("revisi", "edit_tgl") and revisi_aktif() and str(p.get("cabang") or "").upper() == "BANDUNG":
                ubah_pengajuan(pid, {"eksekusi": "Bandung: revisi manual (aturan KELINCI, bot tidak menyentuh Bandung)", "eksekusi_acc_jam": tanda_acc(p)})
                continue
            if j in REKAP_DULU and not (j in ("revisi", "edit_tgl") and revisi_aktif()):
                try:
                    teks = rekap_nota(p) if j != "edit_tgl" else "edit tanggal dikerjakan admin langsung (aturan 30 Okt). " + rekap_nota(p)
                except Exception as e:  # noqa: BLE001
                    teks = "rekap gagal: %s" % e
                ubah_pengajuan(pid, {"eksekusi": teks, "eksekusi_acc_jam": tanda_acc(p)})
                catat("REKAP", pid, j, teks[:200])
                continue
            if j not in KERJA:
                continue
            asal = (p.get("status") or "menunggu") if p.get("status") != "diproses" else (p.get("proses_dari") or "acc")
            catat("KERJAKAN", pid, j, p.get("toko"), "ACC", p.get("acc_oleh"))
            if not UJI:
                ubah_pengajuan(pid, {"status": "diproses", "proses_dari": asal, "eksekusi": "bot sedang menulis ke Accurate"})
            p["status"] = asal
            try:
                ket, lama = KERJA[j](p)
                ubah_pengajuan(pid, {"status": "acc_sementara" if p["status"] == "acc_sementara" and lama else "selesai",
                                     "eksekusi": "agen: " + ket, "eksekusi_oleh": "bot", "eksekusi_jam": jam(), "eksekusi_lama": lama,
                                     "eksekusi_acc_jam": tanda_acc(p), "eksekusi_galat": None, "dikembalikan_bot": None,
                                     "eksekusi_sebagian": None})
                catat("  OK", ket)
                antre_lampiran_acc(pid, p)
            except TetapRekap as e:
                # nota di luar jendela: Accurate tidak diubah, status kembali seperti sebelum diproses (seperti REKAP lama)
                ubah_pengajuan(pid, {"status": p["status"], "eksekusi": str(e), "eksekusi_acc_jam": tanda_acc(p)})
                catat("  REKAP", str(e)[:200])
            except Sibuk as e:
                _sibuk_sampai = time.time() + 10
                ubah_pengajuan(pid, {"status": p["status"], "eksekusi": "%s - dicoba lagi otomatis tiap 10 detik" % e})
                catat("  SIBUK", e)
                break
            except Dikembalikan as e:
                ubah_pengajuan(pid, {"status": "dikembalikan", "status_sebelum": p["status"], "catatan_kembali": str(e)[:500],
                                     "kembali_jam": jam(), "kembali_oleh": "bot", "eksekusi": "dikembalikan bot: %s" % e,
                                     # bukan acc_jam: sesudah sales memperbaiki & status kembali ACC, dikerjakan lagi
                                     "eksekusi_acc_jam": "dikembalikan"})
                catat("  DIKEMBALIKAN", e)
            except Sebagian as e:
                # status tetap "gagal" (pusat bisa ▶ Kerjakan lagi / ✓ Sudah dikerjakan), tapi labelnya "Hapus DO berhasil · SO perlu cek"
                ubah_pengajuan(pid, {"status": "gagal", "eksekusi_sebagian": e.ringkas, "eksekusi_galat": str(e)[:500],
                                     "eksekusi": "agen: " + e.ringkas, "eksekusi_jam": jam(), "eksekusi_acc_jam": tanda_acc(p)})
                catat("  SEBAGIAN", e.ringkas, "|", e)
            except PerluTanya as e:
                ubah_pengajuan(pid, {"status": "gagal", "eksekusi_galat": "PERLU TANYA: %s" % e, "eksekusi": "bot berhenti - perlu keputusan", "eksekusi_sebagian": None,
                                     "eksekusi_acc_jam": tanda_acc(p)})
                catat("  PERLU TANYA", e)
            except Exception as e:  # noqa: BLE001
                ubah_pengajuan(pid, {"status": "gagal", "eksekusi_galat": str(e)[:500], "eksekusi": "bot gagal - admin cek", "eksekusi_sebagian": None,
                                     "eksekusi_acc_jam": tanda_acc(p)})
                catat("  GAGAL", e)
        elif (p.get("status") == "acc_sementara" and p.get("eksekusi_jam") and not p.get("dikembalikan_bot")
              and sekarang >= batas_sementara(p["eksekusi_jam"])):
            try:
                kembalikan_sementara(p)
            except Exception as e:  # noqa: BLE001
                catat("  GAGAL KEMBALI", pid, e)


# ---------------- pemindahan barang (Kak Intan 14 Nov 2026) ----------------
# Tab Pemindahan barang ikut repo ini. Ceklis "Hana OK kirim" = persetujuan: bot langsung membuat Pemindahan Barang
# (Proses: Kirim Barang, TRANSFER_OUT) di Accurate, satu IT per gudang asal -> tujuan, lalu mengisi No. Pemindahan
# dan ceklis "Sudah input Accurate". Penerimaan (Terima Barang) tetap oleh cabang / admin.
ACC_PINDAH_SEJAK = "2026-11-14T02:58:30"  # UTC, = 09.58 WIB 14 Nov 2026


_cab_gudang = None


def cabang_gudang(gudang):
    """cabang Accurate untuk IT = cabang gudang asal (pola IT lama: LAKSANA/DAANMOGOT -> JAKARTA, SURABAYA -> GRESIK)"""
    global _cab_gudang
    if _cab_gudang is None:
        _cab_gudang = {}
        try:
            for r in json.load(open(os.path.join(GIO, "dashboard", "data", "slow_moving.json"), encoding="utf-8")):
                for g, _q in r.get("gudang") or []:
                    _cab_gudang.setdefault(g, r["cabang"])
        except Exception:  # noqa: BLE001
            pass
    return _cab_gudang.get(gudang)


_pl = {"waktu": 0, "data": None}


def harga_pricelist(item, cabang_tujuan):
    """keterangan baris IT = harga pricelist bulan terbaru (Kak Intan 14 Nov 2026): Aqua/Haier harga bayar,
    Polytron toko bayar -3% (Palembang -4%), Miyako price list exc PPN, Maspion price list.
    Data dari skrip/pricelist_pindah.py (dibangun ulang otomatis kalau ada folder bulan baru)."""
    if time.time() - _pl["waktu"] > 3600 or _pl["data"] is None:
        try:
            sys.path.insert(0, os.path.join(GIO, "skrip"))
            import pricelist_pindah as PL
            ada = json.load(open(PL.HASIL, encoding="utf-8")) if os.path.exists(PL.HASIL) else {}
            _pl["data"] = _pl["data"] or ada   # hasil terakhir tetap dipakai kalau pembangunan ulang gagal
            # 18 Nov 2026: folder pricelist jadi <TAHUN>/<n. BULAN>/<CABANG>/<MERK>/ - dibangun ulang tiap ada
            # berkas baru diunggah (sidik isi folder), bukan hanya saat ganti bulan
            if PL.perlu_bangun(ada):
                ada, _ = PL.bangun()
                catat("PRICELIST dibangun ulang:", ada.get("bulan"))
            _pl["data"] = ada
        # 18 Nov 2026: modul pricelist dulu melempar SystemExit (folder Drive berganti nama) dan itu lolos dari
        # "except Exception" -> bot mati di tengah membuat IT. SystemExit ikut ditangkap.
        except (Exception, SystemExit) as e:  # noqa: BLE001
            catat("PRICELIST galat (pakai data terakhir):", repr(e))
            _pl["data"] = _pl["data"] or {}
        _pl["waktu"] = time.time()
    r = (_pl["data"].get("harga") or {}).get(item)
    if not r:
        # 18 Nov 2026 (Kak Intan, IT.2026.11.00118 AC SHARP tanpa keterangan): merk di luar aturan pricelist
        # (Sharp, Rinnai, Cosmos, ...) ikut lapisan harga dashboard: REKAP HARGA cabang tujuan > JAKARTA > cabang
        # lain > HPP rata-rata Accurate + 11%. Harga < 10.000 bukan harga (kardus, unit outdoor Rp 1).
        return harga_cadangan_pindah(item, cabang_tujuan)
    h = float(r["harga"])
    if r["merk"] == "POLYTRON":
        h *= 0.96 if str(cabang_tujuan).upper() == "PALEMBANG" else 0.97
    return int(round(h))


HARGA_MIN_PD = 10000
_hpp_pd = None


def harga_cadangan_pindah(item, cabang_tujuan):
    """sama dengan hargaPindahBaris di web (pindah_harga.js) langkah 4-6"""
    global _modal, _hpp_pd
    if _modal is None:
        try:
            _modal = json.load(open(HARGA_MODAL, encoding="utf-8")).get("cabang", {})
        except Exception:  # noqa: BLE001
            _modal = {}
    if POLA_OUT_PD.search(item or ""):
        return None   # unit outdoor AC: harganya menempel di baris unit indoor
    cab = str(cabang_tujuan or "").upper()
    for c in [cab, "JAKARTA", *_modal.keys()]:
        m = (_modal.get(c) or {}).get(item)
        if m and float(m.get("harga") or 0) >= HARGA_MIN_PD:
            return int(round(float(m["harga"])))
    if _hpp_pd is None:
        try:
            _hpp_pd = {i["item"]: float(i.get("hpp_unit") or 0) for i in json.load(open(os.path.join(GIO, "dashboard", "data", "items.json"), encoding="utf-8"))}
        except Exception:  # noqa: BLE001
            _hpp_pd = {}
    h = int(round(_hpp_pd.get(item, 0) * 1.11))
    return h if h >= HARGA_MIN_PD else None


POLA_OUT_PD = re.compile(r"\s*\((OUT|OUTDOOR)\)\s*$", re.I)


def ubah_pindah(pid, data):
    if UJI:
        catat("  [uji] pindah ->", pid, json.dumps(data, ensure_ascii=False)[:300]); return
    apps({"aksi": "tulis", "tulis": [{"halaman": "pusat", "koleksi": "pindah_barang", "id": pid, "mode": "update", "data": data}]})


def putaran_pindah(pindah):
    global _sibuk_sampai
    if E.get("BOT_PINDAH") != "1" or time.time() < _sibuk_sampai:
        return
    # Kak Intan 14 Nov: kolom Hana dihapus dari pusat; ceklis pusat (cek_stok, "ACC pusat -> Accurate") = persetujuan.
    # Hanya centang sesudah aturan ini berlaku (baris yang sudah tercentang sebelumnya tidak ikut terkirim diam-diam).
    siap = [(pid, p) for pid, p in pindah.items() if p.get("cek_stok") and str(p.get("cek_stok_waktu") or "") >= ACC_PINDAH_SEJAK
            and not p.get("input_acc") and not p.get("eksekusi_galat") and float(p.get("qty") or 0) > 0]
    grup = {}
    for pid, p in siap:
        if str(p.get("eksekusi") or "").startswith("bot sedang menulis"):
            # bot berhenti di tengah simpan: jangan buat IT kedua, admin cek dulu
            ubah_pindah(pid, {"eksekusi_galat": "PERLU CEK: bot berhenti saat menulis - cek apakah IT sudah ada di Accurate, isi No. Pemindahan manual"})
            continue
        grup.setdefault((p.get("gudang_asal") or "DAANMOGOT", p.get("gudang_tujuan") or p.get("cabang")), []).append((pid, p))
    jam = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    # harga diubah pusat sesudah IT dibuat -> keterangan baris IT di Accurate ikut direvisi
    for pid, p in pindah.items():
        if not (p.get("input_acc") and p.get("it_id") and p.get("harga_modal") is not None and not p.get("eksekusi_galat")):
            continue
        baru = int(float(p["harga_modal"]))
        if p.get("harga_it") is not None and int(float(p["harga_it"])) == baru:
            continue
        try:
            d = acc("item-transfer/detail.do", {"id": p["it_id"]})["d"]
            r = next((x for x in d.get("detailItem") or [] if (x.get("item") or {}).get("no") == p["item"]), None)
            if not r:
                raise RuntimeError("baris %s tidak ada di %s" % (p["item"], d.get("number")))
            acc("item-transfer/save.do", {"id": d["id"], "branchName": cabang_gudang(d.get("warehouseName") or p.get("gudang_asal")) or "JAKARTA",
                                          "detailItem[0].id": r["id"], "detailItem[0].itemNo": p["item"],
                                          "detailItem[0].quantity": str(int(float(r["quantity"]))),
                                          "detailItem[0].detailNotes": "{:,}".format(baru).replace(",", ".")}, tulis=True)
            ubah_pindah(pid, {"harga_it": baru, "eksekusi": "agen: keterangan %s direvisi ke %s (%s)" % (d.get("number"), "{:,}".format(baru).replace(",", "."), jam)})
            catat("  OK revisi harga", d.get("number"), p["item"], baru)
        except Sibuk as e:
            _sibuk_sampai = time.time() + 10
            catat("  SIBUK", e)
            return
        except Exception as e:  # noqa: BLE001
            ubah_pindah(pid, {"eksekusi": "revisi harga gagal - admin cek", "eksekusi_galat": str(e)[:500]})
            catat("  GAGAL revisi harga", p.get("no_it"), e)
    for (asal, tujuan), baris in grup.items():
        catat("PINDAH", asal, "->", tujuan, ", ".join("%s %s" % (p["item"], p["qty"]) for _, p in baris))
        for pid, _ in baris:
            ubah_pindah(pid, {"eksekusi": "bot sedang menulis ke Accurate"})
        cab = sorted({str(p.get("cabang") or "") for _, p in baris})
        cabang_it = cabang_gudang(asal)
        if not cabang_it:
            for pid, _ in baris:
                ubah_pindah(pid, {"eksekusi": "bot gagal - admin cek", "eksekusi_galat": "cabang Accurate untuk gudang %s tidak diketahui" % asal})
            catat("  GAGAL pindah", asal, "cabang tidak diketahui")
            continue
        par = {"transDate": datetime.date.today().strftime("%d/%m/%Y"), "itemTransferType": "TRANSFER_OUT", "branchName": cabang_it,
               "warehouseName": asal, "referenceWarehouseName": tujuan,
               "description": ("PINDAH BARANG WEB KE %s - ACC PUSAT (agen)" % "/".join(cab))[:250]}
        tanpa_pl, cat = [], []
        for n, (pid, p) in enumerate(baris):
            par["detailItem[%d].itemNo" % n] = p["item"]
            par["detailItem[%d].quantity" % n] = str(int(float(p["qty"])))
            h = int(float(p["harga_modal"])) if p.get("harga_modal") is not None else harga_pricelist(p["item"], p.get("cabang"))
            p["_harga"] = h
            if h:
                par["detailItem[%d].detailNotes" % n] = "{:,}".format(h).replace(",", ".")   # Info lainnya > Keterangan
            else:
                tanpa_pl.append(p["item"])
            cat += [x for x in (p.get("sales"), p.get("catatan")) if x]
        if cat:
            par["description"] = (par["description"] + " | " + "; ".join(cat))[:250]
        try:
            r = acc("item-transfer/save.do", par, tulis=True)
            rid = (r.get("r") or {}).get("id") if isinstance(r.get("r"), dict) else None
            nomor = (r.get("r") or {}).get("number") if isinstance(r.get("r"), dict) else None
            if rid and not nomor and not UJI:
                nomor = acc("item-transfer/detail.do", {"id": rid})["d"].get("number")
            for pid, p in baris:
                ubah_pindah(pid, {"input_acc": True, "input_acc_waktu": jam, "no_it": nomor or "?", "eksekusi_jam": jam,
                                  "it_id": rid, "harga_it": p.get("_harga"),
                                  "eksekusi": "agen: %s dibuat (%s -> %s)%s" % (nomor, asal, tujuan,
                                      (" | tanpa harga pricelist: " + ", ".join(tanpa_pl)) if tanpa_pl else ""), "eksekusi_galat": None})
            catat("  OK pindah", nomor, asal, "->", tujuan)
        except Sibuk as e:
            _sibuk_sampai = time.time() + 10
            for pid, _ in baris:
                ubah_pindah(pid, {"eksekusi": "%s - dicoba lagi otomatis" % e})
            catat("  SIBUK", e)
            return
        except Exception as e:  # noqa: BLE001
            for pid, _ in baris:
                ubah_pindah(pid, {"eksekusi": "bot gagal - admin cek", "eksekusi_galat": str(e)[:500]})
            catat("  GAGAL pindah", asal, "->", tujuan, e)


_KUNCI_SALINAN = None


def kunci_satu_salinan():
    """Hanya boleh ada SATU bot yang jalan.

    18 Nov 2026: ketahuan dua salinan hidup bersamaan (jadwal Task Scheduler menyalakan ulang tiap menit
    kalau proses mati, dan tidak ada yang memeriksa salinan lama). Dua bot membaca antrean yang sama,
    jadi satu pengajuan yang di-ACC bisa dikerjakan dua kali di Accurate (paling berbahaya di pemindahan
    barang: bisa jadi dua dokumen IT). Berkas kunci dipegang selama proses hidup; Windows melepasnya
    sendiri kalau prosesnya mati, jadi tidak ada kunci basi.
    """
    global _KUNCI_SALINAN
    import msvcrt
    f = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot.lock"), "a+", encoding="utf-8")
    f.seek(0)
    try:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        lama = ""
        try:
            lama = open(f.name, encoding="utf-8").read().strip()
        except OSError:
            pass
        catat("berhenti - sudah ada bot lain yang jalan" + (" (PID %s)" % lama if lama else ""))
        sys.exit(0)
    f.seek(0)
    f.truncate()
    f.write(str(os.getpid()))
    f.flush()
    _KUNCI_SALINAN = f          # jangan ditutup / jangan dibuang: kunci ikut terlepas
    return f


def main():
    kurang = [k for k in ("PENGAJUAN_APPS_URL", "PENGAJUAN_MASTER", "ACCURATE_TULIS_TOKEN", "ACCURATE_TULIS_SECRET") if not E.get(k)]
    if kurang:
        sys.exit("Belum lengkap di .env: " + ", ".join(kurang))
    if not UJI and "--sekali" not in sys.argv:
        kunci_satu_salinan()
    catat("Bot pengajuan v2 mulai" + (" (UJI - tidak menulis)" if UJI else "") + (" | kompen AKTIF" if E.get("BOT_KOMPEN") == "1" else " | kompen belum aktif") + (" | pindah AKTIF" if E.get("BOT_PINDAH") == "1" else " | pindah belum aktif")
          + (" | ganti KTP & buka blokir AKTIF" if ktp_aktif() else " | ganti KTP & buka blokir belum aktif"))
    semua, pindah, sejak = {}, {}, 0
    minta_nota = {}   # 9 Des 2026: permintaan "Ambil Data Accurate" form Revisi Nota
    while True:
        try:
            j = apps({"aksi": "daftar", "sejak": sejak})
            # 27 Nov 2026: jawaban tanpa "docs" (galat/sepotong) jangan mematikan putaran - dilewati saja
            for d in j.get("docs") or []:
                sejak = max(sejak, d["diubah"])
                if d["koleksi"] == "perbarui" and str(d["id"]).startswith(("nota_", "toko_", "fnota_")):
                    if not d["dihapus"] and d.get("data"):
                        minta_nota[(d["halaman"], d["id"])] = d["data"]
                    continue
                tempat = semua if d["koleksi"] == "pengajuan" else pindah if (d["koleksi"] == "pindah_barang" and d.get("halaman") == "*") else None
                if tempat is None:
                    continue
                if d["dihapus"]:
                    tempat.pop(d["id"], None)
                else:
                    tempat[d["id"]] = d["data"]
            try:
                jawab_nota(minta_nota, semua)   # dulu, supaya sales tidak menunggu pekerjaan Accurate yang panjang
            except Exception as e:  # noqa: BLE001
                catat("GALAT ambil nota:", e)
            putaran(semua)
            putaran_pindah(pindah)
            try:
                foto_otomatis(semua)
            except Exception as e:  # noqa: BLE001
                catat("GALAT foto otomatis:", e)
            try:
                nota_otomatis(semua)
            except Exception as e:  # noqa: BLE001
                catat("GALAT nota otomatis:", e)
            try:
                arsip_foto_revisi(semua)
            except Exception as e:  # noqa: BLE001
                catat("GALAT arsip foto revisi:", e)
        except Exception as e:  # noqa: BLE001
            catat("GALAT putaran:", e)
        if "--sekali" in sys.argv or UJI:
            break
        time.sleep(JEDA)


if __name__ == "__main__":
    # 18 Nov 2026: bot pernah mati mendadak di tengah membuat Pemindahan Barang dan TIDAK meninggalkan jejak
    # (dijalankan pythonw, galatnya hilang). Sejak sekarang penyebabnya ditulis ke log yang sama.
    try:
        main()
    except SystemExit as e:
        if e.code not in (0, None):
            catat("BERHENTI (SystemExit):", e.code)
        raise
    except BaseException as e:  # noqa: BLE001
        import traceback
        catat("MATI MENDADAK:", repr(e))
        for baris_jejak in traceback.format_exc().rstrip().splitlines()[-12:]:
            catat("   " + baris_jejak)
        raise
