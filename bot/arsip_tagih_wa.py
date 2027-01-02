"""Arsip TAGIH VIA WA (Kak Intan 30 Nov 2026: "yang sudah di WA itu disimpan semua ya rinciannya ke drive jadi bisa
di tracking pdf nya, terus di excelin juga ya excelnya 1 aja update sheetnya aja dipisah sheetnya percabang" +
"taro disini" ('OTOMATISASI) + "setelah aku download kirim ke toko pindah ke sheet sudah ditagih, setelah ada
pembayaran ada sheetnya juga riwayat setiap pembayaran").

Sumber "sudah ditagih" = koleksi sapa_toko kunci t<toko> (jenis tagih) di penyimpan Pengajuan-Sales: nota_wa
{nomor: waktu kirim} ditulis tombol "Sudah terkirim" / unduh PDF rincian di tab Tagih via WA.
Tiap kiriman (toko + waktu kirim yang sama):
  1. PDF rincian tagihan + foto nota asli bercap toko (penyusun sama dengan bot PDF tagih) ->
     G:\\Shared drives\\1. DOKUMEN INVOICE SVARNA ALL CABANG\\'OTOMATISASI\\11. ARSIP TAGIHAN WA\\<CABANG>\\<YYYY-MM>\\
  2. buku besar lokal data_tagih_wa\\arsip.json (nota tidak hilang walau catatan sapa_toko tertimpa kiriman berikutnya)
Pembayaran: penerimaan penjualan Accurate (HANYA BACA, sales-receipt list + detail) yang memuat nota yang sudah
ditagih, sejak tanggal ditagih. Sisa terkini dari piutang.json + selisih bot Segar Piutang (30 menit).
Excel satu berkas REKAP TAGIHAN WA.xlsx di folder yang sama: RINGKASAN, satu sheet per cabang, SUDAH DITAGIH
(log kiriman + tautan PDF), RIWAYAT PEMBAYARAN.

    python -I bot\\arsip_tagih_wa.py            (Task Scheduler "Gio - Arsip Tagih WA", tiap 30 menit)
    python -I bot\\arsip_tagih_wa.py --tanpa-pdf   (Excel saja)
Log: skrip\\log\\arsip-tagih-wa.log
"""
import datetime
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

BOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BOT)
import pdf_tagih as PT  # noqa: E402  (apps, susun, id_drive, nama_berkas)

GIO = PT.GIO
DATA = os.path.join(GIO, "dashboard", "data")
BUKU = os.path.join(GIO, "data_tagih_wa", "arsip.json")
LOG = os.path.join(GIO, "skrip", "log", "arsip-tagih-wa.log")
ARSIP = r"G:\Shared drives\1. DOKUMEN INVOICE SVARNA ALL CABANG\'OTOMATISASI\11. ARSIP TAGIHAN WA"
EXCEL = "REKAP TAGIHAN WA.xlsx"
CABANG = ["JAKARTA", "BANDUNG", "PALEMBANG", "LAMPUNG", "GRESIK", "MEDAN", "KALTIM", "MAKASSAR"]
WIB = datetime.timedelta(hours=7)


def catat(*a):
    t = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " " + " ".join(str(x) for x in a)
    try:
        print(t, flush=True)
    except Exception:  # noqa: BLE001 - pythonw tanpa konsol
        pass
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(t + "\n")


def wib(iso):
    return datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).replace(tzinfo=None) + WIB


def baca_json(p, bawaan=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return bawaan


def acc():
    sys.path.insert(0, r"C:\Users\ai\AccurateMCP")
    import accurate_mcp as A  # noqa: E402
    return A


def tgl_acc(s):
    try:
        return datetime.datetime.strptime(s, "%d/%m/%Y").date().isoformat()
    except (TypeError, ValueError):
        return ""


# ------------------------------------------------------------------ 1. siapa saja yang sudah ditagih
def kiriman_dari_penyimpan(docs):
    """[(kunci_kiriman, data_toko, waktu_iso, [nomor])] dari sapa_toko t*."""
    hasil = []
    for d in docs:
        x = d.get("data") or {}
        if d.get("koleksi") != "sapa_toko" or d.get("dihapus") or not str(d.get("id", "")).startswith("t") or x.get("jenis") != "tagih":
            continue
        grup = {}
        for no, w in (x.get("nota_wa") or {}).items():
            grup.setdefault(w, []).append(no)
        if not grup and x.get("faktur") and x.get("tgl"):          # catatan lama (sebelum tombol Sudah terkirim)
            grup[x["tgl"]] = list(x["faktur"])
        for w, nota in grup.items():
            hasil.append(("%s|%s" % (x.get("pelanggan"), w), x, w, sorted(nota)))
    return hasil


def peta_piutang(docs):
    """nomor -> baris piutang (piutang.json pagi) + sisa terkini dari selisih Segar Piutang halaman pusat."""
    rows = {r["nomor"]: dict(r) for r in baca_json(os.path.join(DATA, "piutang.json"), [])}
    meta = baca_json(os.path.join(DATA, "meta.json"), {}) or {}
    for d in docs:
        if d.get("koleksi") == "perbarui" and d.get("id") == "segar_piutang" and d.get("halaman") == "pusat" and not d.get("dihapus"):
            s = d.get("data") or {}
            if str(s.get("dasar") or "") < str(meta.get("dibuat") or ""):
                break
            for no in s.get("lunas") or []:
                if no in rows:
                    rows[no]["sisa"] = 0
            for no, v in (s.get("ubah") or {}).items():
                if no in rows:
                    rows[no]["sisa"] = v
            for b in s.get("baru") or []:
                rows[b["nomor"]] = b
    return rows


def info_nota(nomor_list, piutang):
    """data nota untuk yang tidak ada di piutang (sudah lunas): Accurate sales-invoice list.do (HANYA BACA)."""
    hilang = [n for n in nomor_list if n not in piutang]
    if not hilang:
        return {}
    A, out = acc(), {}
    for no in hilang:
        try:
            r = A._data_get("sales-invoice/list.do", {"fields": "number,transDate,dueDate,totalAmount,primeOwing,customer",
                                                      "filter.number.op": "EQUAL", "filter.number.val": no})
            d = (r.get("d") or [None])[0] if r.get("s") else None
            if d:
                out[no] = {"nomor": no, "tgl": tgl_acc(d.get("transDate")), "jatuh_tempo": tgl_acc(d.get("dueDate")),
                           "total": d.get("totalAmount") or 0, "sisa": d.get("primeOwing") or 0}
        except Exception as e:  # noqa: BLE001
            catat("  info nota", no, "gagal:", e)
        time.sleep(0.15)
    return out


# ------------------------------------------------------------------ 2. PDF arsip
def foto_nota():
    tt = baca_json(os.path.join(DATA, "tanda_terima.json"), {}) or {}
    peta = {}
    for n in (tt.get("nota") or []) + (tt.get("uji_balik") or []) + (tt.get("foto_lain") or []):
        if n and n.get("do") and n.get("fid"):
            a = peta.setdefault(n["do"], [])
            if n["fid"] not in a:
                a.append(n["fid"])
    return peta


def buat_pdf(k, foto, nama_sales):
    waktu = wib(k["waktu"])
    folder = os.path.join(ARSIP, k["cabang"] or "LAIN", waktu.strftime("%Y-%m"))
    nama = PT.nama_berkas("%s Tagihan %s (%d nota)" % (waktu.strftime("%Y-%m-%d %H%M"), k["pelanggan"], len(k["nota"])))
    minta = {"pelanggan": k["pelanggan"], "cabang": k["cabang"], "sales": nama_sales, "tgl_data": waktu.date().isoformat(),
             "nota": [{"nomor": n["nomor"], "tgl": n.get("tgl"), "jatuh_tempo": n.get("jatuh_tempo"),
                       "hari_lewat": n.get("hari_lewat_saat_ditagih") or 0, "total": n.get("total"), "sisa": n.get("sisa_saat_ditagih")}
                      for n in k["rincian"]],
             "foto": [{"do": n["nomor"], "fid": f} for n in k["rincian"] for f in foto.get(n["nomor"], [])]}
    jalur, nama, _ = PT.susun(minta, folder=folder, nama=nama)
    return jalur, nama


# ------------------------------------------------------------------ 3. pembayaran (Accurate HANYA BACA)
def tarik_bayar(buku, nota_set, mulai):
    """penerimaan sejak `mulai` yang memuat nota tertagih -> buku["bayar"][id] = {...}. Detail dibaca sekali per id
    (penerimaan 3 hari terakhir dibaca ulang - bisa masih diedit)."""
    A = acc()
    sampai = datetime.date.today() + datetime.timedelta(days=120)          # giro bertanggal depan
    hal, cocok = 1, []
    while True:
        r = A._data_get("sales-receipt/list.do", {"fields": "id,number,transDate,detailInvoice", "sp.page": str(hal), "sp.pageSize": "100",
                                                  "filter.transDate.op": "BETWEEN", "filter.transDate.val[0]": mulai.strftime("%d/%m/%Y"),
                                                  "filter.transDate.val[1]": sampai.strftime("%d/%m/%Y")})
        if not r.get("s"):
            raise RuntimeError("sales-receipt/list gagal: %s" % str(r)[:200])
        for d in r.get("d") or []:
            if any(f.get("number") in nota_set for f in d.get("detailInvoice") or []):
                cocok.append(d)
        sp = r.get("sp") or {}
        if hal >= (sp.get("pageCount") or 1):
            break
        hal += 1
        time.sleep(0.15)
    baru_batas = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    ada = buku.setdefault("bayar", {})
    for d in cocok:
        i = str(d["id"])
        if i in ada and ada[i]["tgl"] < baru_batas:
            continue
        r = A._data_get("sales-receipt/detail.do", {"id": i})
        time.sleep(0.15)
        if not r.get("s"):
            continue
        x = r["d"]
        ada[i] = {"id": i, "nomor": x.get("number"), "tgl": tgl_acc(x.get("transDate")), "pelanggan": (x.get("customer") or {}).get("name"),
                  "bank": (x.get("bank") or {}).get("name") or "", "metode": x.get("paymentMethod") or "",
                  "giro": x.get("chequeNo") or "", "tgl_giro": tgl_acc(x.get("chequeDate")), "ket": x.get("description") or "",
                  "baris": [{"nota": (f.get("invoice") or {}).get("number"), "bayar": f.get("paymentAmount") or 0,
                             "diskon": f.get("discountAmount") or 0, "pph": f.get("pphAmount") or 0} for f in x.get("detailInvoice") or []]}
    # penerimaan yang sudah dihapus di Accurate (tidak muncul lagi di daftar) dibuang
    ids = {str(d["id"]) for d in cocok}
    for i in [i for i, v in ada.items() if v["tgl"] >= mulai.isoformat() and i not in ids]:
        del ada[i]
    return len(cocok)


# ------------------------------------------------------------------ 4. Excel
def tulis_excel(buku, piutang, jalur, url_folder):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    F = "Arial"
    hdr_fill, hdr_font = PatternFill("solid", fgColor="B76E79"), Font(name=F, bold=True, color="FFFFFF")
    tipis = Side(style="thin", color="D9C2C6")
    garis = Border(left=tipis, right=tipis, top=tipis, bottom=tipis)
    rp = '#,##0;(#,##0);"-"'
    wb = Workbook()

    def lembar(ws, judul, ket, kolom, baris, lebar, uang=(), tgl=(), tautan=None):
        ws["A1"] = judul
        ws["A1"].font = Font(name=F, bold=True, size=13, color="8E4A55")
        ws["A2"] = ket
        ws["A2"].font = Font(name=F, italic=True, size=9, color="666666")
        for c, h in enumerate(kolom, 1):
            x = ws.cell(4, c, h)
            x.font, x.fill, x.border = hdr_font, hdr_fill, garis
            x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            ws.column_dimensions[get_column_letter(c)].width = lebar[c - 1]
        for r, b in enumerate(baris, 5):
            for c, v in enumerate(b, 1):
                x = ws.cell(r, c, v)
                x.font, x.border = Font(name=F, size=10), garis
                if c in uang:
                    x.number_format = rp
                if c in tgl and v:
                    x.number_format = "dd/mm/yyyy"
                if tautan and c == tautan and v:
                    x.hyperlink, x.value = v, "Buka PDF"
                    x.font = Font(name=F, size=10, color="0563C1", underline="single")
        ws.freeze_panes = "A5"
        if baris:
            ws.auto_filter.ref = "A4:%s%d" % (get_column_letter(len(kolom)), 4 + len(baris))
        return 4 + len(baris)

    def d(s):
        try:
            return datetime.date.fromisoformat(str(s)[:10])
        except ValueError:
            return None

    # bayar per nota sesudah ditagih
    bayar_nota = {}
    riwayat = []
    for p in sorted(buku.get("bayar", {}).values(), key=lambda p: (p["tgl"], p["nomor"])):
        for b in p["baris"]:
            n = buku["nota"].get(b["nota"])
            if not n:
                continue
            tagih = n["ditagih_pertama"][:10]
            if p["tgl"] < tagih:
                continue
            bayar_nota[b["nota"]] = bayar_nota.get(b["nota"], 0) + b["bayar"] + b["diskon"] + b["pph"]
            riwayat.append([d(p["tgl"]), p["nomor"], n["cabang"], n["pelanggan"], b["nota"], d(tagih),
                            (d(p["tgl"]) - d(tagih)).days, b["bayar"], b["diskon"], b["pph"],
                            p["bank"], p["metode"].replace("_", " ").title(), p["giro"], p["ket"]])

    def awal(n):
        # sisa saat ditagih = sisa sekarang + yang dibayar sesudah ditagih (buku dicatat belakangan untuk kiriman lama)
        return max(n.get("sisa_saat_ditagih") or 0, status(n)[0] + bayar_nota.get(n["nomor"], 0))

    def status(n):
        sisa = piutang[n["nomor"]]["sisa"] if n["nomor"] in piutang else 0
        if sisa <= 0.5:
            # lunas tapi tidak ada penerimaan sesudah ditagih: dibayar sebelum ditagih, atau ditutup retur / potongan
            return 0, ("LUNAS" if bayar_nota.get(n["nomor"]) else "LUNAS (bukan dari bayar sesudah ditagih)")
        return sisa, ("BAYAR SEBAGIAN" if bayar_nota.get(n["nomor"]) else "BELUM BAYAR")

    # sheet per cabang (nota)
    kol_c = ["No", "Tgl ditagih", "Pelanggan", "Sales", "Nota", "Tgl nota", "Jatuh tempo", "Lewat tempo saat ditagih (hari)",
             "Total nota", "Sisa saat ditagih", "Dibayar sesudah ditagih", "Sisa sekarang", "Status", "Ditagih ke-", "Lewat", "PDF"]
    ws0 = wb.active
    ws0.title = "RINGKASAN"
    ringkas = []
    semua_cab = CABANG + sorted({n["cabang"] for n in buku["nota"].values()} - set(CABANG))
    for cab in semua_cab:
        nota = sorted((n for n in buku["nota"].values() if (n["cabang"] or "LAIN") == cab), key=lambda n: (n["ditagih_pertama"], n["pelanggan"], n["nomor"]))
        baris = []
        for i, n in enumerate(nota, 1):
            sisa, st = status(n)
            baris.append([i, d(n["ditagih_pertama"]), n["pelanggan"], n.get("sales") or "", n["nomor"], d(n.get("tgl")), d(n.get("jatuh_tempo")),
                          n.get("hari_lewat_saat_ditagih") or 0, n.get("total") or 0, awal(n),
                          bayar_nota.get(n["nomor"], 0), sisa, st, len(n["ditagih"]), n.get("lewat") or "", n.get("pdf_url") or ""])
        if not baris and cab not in CABANG:
            continue
        ws = wb.create_sheet(cab[:31])
        akhir = lembar(ws, "TAGIHAN WA SUDAH DITAGIH - CABANG " + cab,
                       "Satu baris per nota yang sudah dikirim ke toko lewat WA. Sisa sekarang dari Accurate (diperbarui tiap 30 menit). Diperbarui otomatis: "
                       + datetime.datetime.now().strftime("%d/%m/%Y %H:%M"), kol_c, baris,
                       [5, 11, 34, 20, 16, 11, 11, 11, 15, 15, 15, 15, 15, 8, 8, 10], uang=(9, 10, 11, 12), tgl=(2, 6, 7), tautan=16)
        for r in range(5, akhir + 1):
            st = ws.cell(r, 13).value
            ws.cell(r, 13).fill = PatternFill("solid", fgColor=("D9EAD3" if str(st).startswith("LUNAS") else "FFF2CC" if st == "BAYAR SEBAGIAN" else "F4CCCC"))
        if baris:
            t = akhir + 1
            ws.cell(t, 3, "TOTAL").font = Font(name=F, bold=True)
            for c in (9, 10, 11, 12):
                L = get_column_letter(c)
                x = ws.cell(t, c, "=SUBTOTAL(9,%s5:%s%d)" % (L, L, akhir))
                x.number_format, x.font = rp, Font(name=F, bold=True)
        ringkas.append(cab)

    # SUDAH DITAGIH (log kiriman)
    kir = sorted(buku["kiriman"].values(), key=lambda k: k["waktu"], reverse=True)
    baris = [[i, wib(k["waktu"]).replace(second=0, microsecond=0), k["cabang"], k["pelanggan"], k.get("sales") or "", len(k["nota"]), ", ".join(k["nota"]),
              sum(awal(buku["nota"][n["nomor"]]) for n in k["rincian"] if n["nomor"] in buku["nota"]),
              sum(status(buku["nota"][no])[0] for no in k["nota"] if no in buku["nota"]),
              k.get("lewat") or "", k.get("template") or "", k.get("oleh") or "", k.get("pdf_nama") or "", k.get("pdf_url") or ""]
             for i, k in enumerate(kir, 1)]
    ws = wb.create_sheet("SUDAH DITAGIH")
    lembar(ws, "SUDAH DITAGIH - LOG KIRIMAN TAGIHAN WA",
           "Tiap kali tagihan dikirim / diunduh untuk dikirim ke toko, kirimannya pindah ke sini (terbaru di atas) beserta PDF arsipnya.",
           ["No", "Waktu kirim (WIB)", "Cabang", "Pelanggan", "Sales", "Jml nota", "Nota", "Nilai ditagih", "Sisa sekarang", "Lewat",
            "Template", "Oleh", "Berkas PDF", "PDF"], baris, [5, 16, 12, 34, 20, 8, 40, 15, 15, 8, 26, 14, 40, 10], uang=(8, 9), tautan=14)
    for r in range(5, 5 + len(baris)):
        ws.cell(r, 2).number_format = "dd/mm/yyyy hh:mm"

    # RIWAYAT PEMBAYARAN
    riwayat.sort(key=lambda b: (b[0] or datetime.date.min), reverse=True)
    ws = wb.create_sheet("RIWAYAT PEMBAYARAN")
    akhir = lembar(ws, "RIWAYAT PEMBAYARAN NOTA YANG SUDAH DITAGIH",
                   "Setiap penerimaan penjualan di Accurate (hanya dibaca) untuk nota yang sudah ditagih via WA, sejak tanggal ditagih. Terbaru di atas.",
                   ["Tgl bayar", "No penerimaan", "Cabang", "Pelanggan", "Nota", "Tgl ditagih", "Hari sesudah ditagih", "Dibayar",
                    "Diskon", "PPh", "Bank / kas", "Cara bayar", "No giro", "Keterangan"],
                   riwayat,
                   [11, 20, 12, 34, 16, 11, 10, 15, 12, 12, 20, 14, 14, 50], uang=(8, 9, 10), tgl=(1, 6))
    if riwayat:
        ws.cell(akhir + 1, 4, "TOTAL").font = Font(name=F, bold=True)
        for c in (8, 9, 10):
            L = get_column_letter(c)
            x = ws.cell(akhir + 1, c, "=SUBTOTAL(9,%s5:%s%d)" % (L, L, akhir))
            x.number_format, x.font = rp, Font(name=F, bold=True)

    # RINGKASAN dengan rumus ke sheet cabang
    ws0["A1"] = "REKAP TAGIHAN WA - PT SVARNA DIPA"
    ws0["A1"].font = Font(name=F, bold=True, size=14, color="8E4A55")
    ws0["A2"] = "Diperbarui otomatis %s. Sumber: tombol Sudah terkirim / unduh PDF di tab Tagih via WA + penerimaan Accurate." % datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    ws0["A2"].font = Font(name=F, italic=True, size=9, color="666666")
    ws0["A3"] = "Folder PDF arsip"
    ws0["B3"] = url_folder
    ws0["B3"].hyperlink = url_folder
    ws0["B3"].font = Font(name=F, color="0563C1", underline="single")
    kol = ["Cabang", "Jml nota ditagih", "Toko", "Nilai saat ditagih", "Dibayar sesudah ditagih", "Sisa sekarang", "% tertagih", "Nota lunas"]
    for c, h in enumerate(kol, 1):
        x = ws0.cell(5, c, h)
        x.font, x.fill, x.border = hdr_font, hdr_fill, garis
        x.alignment = Alignment(horizontal="center", wrap_text=True)
        ws0.column_dimensions[get_column_letter(c)].width = [14, 12, 8, 18, 18, 18, 11, 10][c - 1]
    for r, cab in enumerate(ringkas, 6):
        s = "'%s'!" % cab[:31]
        n_toko = len({n["pelanggan"] for n in buku["nota"].values() if (n["cabang"] or "LAIN") == cab})
        isi = [cab, "=COUNTA(%sE5:E5000)" % s, n_toko, "=SUMIFS(%sJ5:J5000,%sE5:E5000,\"<>\")" % (s, s),
               "=SUMIFS(%sK5:K5000,%sE5:E5000,\"<>\")" % (s, s), "=SUMIFS(%sL5:L5000,%sE5:E5000,\"<>\")" % (s, s),
               "=IF(D{0}=0,0,(D{0}-F{0})/D{0})".format(r), "=COUNTIFS(%sM5:M5000,\"LUNAS*\")" % s]
        for c, v in enumerate(isi, 1):
            x = ws0.cell(r, c, v)
            x.font, x.border = Font(name=F, size=10), garis
            x.number_format = rp if c in (4, 5, 6) else ("0.0%" if c == 7 else "#,##0")
    t = 6 + len(ringkas)
    ws0.cell(t, 1, "TOTAL").font = Font(name=F, bold=True)
    for c in (2, 3, 4, 5, 6, 8):
        L = get_column_letter(c)
        x = ws0.cell(t, c, "=SUM(%s6:%s%d)" % (L, L, t - 1))
        x.font, x.number_format = Font(name=F, bold=True), rp if c in (4, 5, 6) else "#,##0"
    x = ws0.cell(t, 7, "=IF(D{0}=0,0,(D{0}-F{0})/D{0})".format(t))
    x.font, x.number_format = Font(name=F, bold=True), "0.0%"
    ws0.cell(t + 2, 1, "Status: LUNAS = sisa Accurate 0; BAYAR SEBAGIAN = ada penerimaan sesudah ditagih, masih bersisa; BELUM BAYAR = belum ada penerimaan sesudah ditagih.").font = Font(name=F, size=9, italic=True)
    wb.save(jalur)


def hitung_ulang(jalur):
    """rumus dihitung lewat Excel COM supaya angka tampil di pratinjau Drive."""
    ps = ("$x=New-Object -ComObject Excel.Application;$x.Visible=$false;$x.DisplayAlerts=$false;"
          "try{$w=$x.Workbooks.Open('%s');$x.CalculateFull();$w.Save();$w.Close($false)}finally{$x.Quit()}" % jalur.replace("'", "''"))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=180, creationflags=PT.NO_WIN)


def id_folder(nama):
    for akun in os.listdir(PT.DRIVEFS):
        db = os.path.join(PT.DRIVEFS, akun, "metadata_sqlite_db")
        if os.path.exists(db):
            c = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
            try:
                for (i,) in c.execute("select id from items where trashed=0 and is_folder=1 and local_title=?", (nama,)):
                    if i and not str(i).startswith("local"):
                        return str(i)
            finally:
                c.close()
    return None


# ------------------------------------------------------------------ utama
def main():
    if not os.path.isdir(os.path.dirname(ARSIP)):
        catat("G: / Shared Drive 'OTOMATISASI tidak terbaca - berhenti")
        return 1
    os.makedirs(ARSIP, exist_ok=True)
    os.makedirs(os.path.dirname(BUKU), exist_ok=True)
    buku = baca_json(BUKU, {}) or {}
    buku.setdefault("nota", {})
    buku.setdefault("kiriman", {})
    docs = PT.apps({"aksi": "daftar", "sejak": 0}).get("docs") or []
    piutang = peta_piutang(docs)
    sales = {s["sales_id"]: s["nama"] for s in baca_json(os.path.join(DATA, "sales.json"), [])}
    kir = kiriman_dari_penyimpan(docs)
    tambahan = info_nota(sorted({no for _k, _x, _w, ns in kir for no in ns if no not in buku["nota"]}), piutang)
    baru = 0
    for kunci, x, w, nota in kir:
        if kunci in buku["kiriman"]:
            continue
        waktu = wib(w)
        rinci = []
        for no in nota:
            p = piutang.get(no) or tambahan.get(no) or {"nomor": no}
            jt = p.get("jatuh_tempo")
            lewat = (waktu.date() - datetime.date.fromisoformat(jt)).days if jt else 0
            rinci.append({"nomor": no, "tgl": p.get("tgl"), "jatuh_tempo": jt, "total": p.get("total") or 0,
                          "sisa_saat_ditagih": p.get("sisa") or 0, "hari_lewat_saat_ditagih": max(lewat, 0)})
        buku["kiriman"][kunci] = {"pelanggan": x.get("pelanggan"), "cabang": x.get("cabang") or "", "sales": sales.get(x.get("sales_id"), ""),
                                  "waktu": w, "nota": nota, "rincian": rinci, "lewat": x.get("lewat") or "", "template": x.get("template") or "",
                                  "oleh": x.get("oleh") or "", "pdf_nama": "", "pdf_url": ""}
        for r in rinci:
            n = buku["nota"].get(r["nomor"])
            if not n:
                n = buku["nota"][r["nomor"]] = {**r, "pelanggan": x.get("pelanggan"), "cabang": x.get("cabang") or "",
                                                "sales": sales.get(x.get("sales_id"), ""), "ditagih": [], "ditagih_pertama": w,
                                                "lewat": x.get("lewat") or "", "pdf_url": ""}
            if w not in n["ditagih"]:
                n["ditagih"].append(w)
                n["ditagih"].sort()
                n["ditagih_pertama"] = n["ditagih"][0]
        baru += 1
    catat("kiriman tercatat %d (baru %d), nota %d" % (len(buku["kiriman"]), baru, len(buku["nota"])))
    json.dump(buku, open(BUKU, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # PDF arsip untuk kiriman yang belum punya
    if "--tanpa-pdf" not in sys.argv:
        foto = foto_nota()
        for kunci, k in sorted(buku["kiriman"].items(), key=lambda kv: kv[1]["waktu"]):
            if k.get("pdf_url"):
                continue
            try:
                if not k.get("pdf_nama"):
                    jalur, nama = buat_pdf(k, foto, k.get("sales"))
                    k["pdf_nama"] = nama
                    json.dump(buku, open(BUKU, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                    catat("  PDF", nama)
            except Exception as e:  # noqa: BLE001
                catat("  PDF gagal", kunci, e)
        # id Drive: tunggu sekali untuk semua (Drive for Desktop mengunggah di latar); yang belum dapat dicoba lagi nanti
        batas = time.time() + 180
        for kunci, k in sorted(buku["kiriman"].items(), key=lambda kv: kv[1]["waktu"]):
            if k.get("pdf_url") or not k.get("pdf_nama"):
                continue
            try:
                i = PT.id_drive(k["pdf_nama"], tunggu=max(5, batas - time.time()))
                if i:
                    k["pdf_url"] = "https://drive.google.com/file/d/%s/view" % i
                    for no in k["nota"]:
                        if no in buku["nota"] and not buku["nota"][no].get("pdf_url"):
                            buku["nota"][no]["pdf_url"] = k["pdf_url"]
                json.dump(buku, open(BUKU, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            except Exception as e:  # noqa: BLE001
                catat("  PDF gagal", kunci, e)

    # pembayaran
    if buku["nota"]:
        mulai = min(wib(n["ditagih_pertama"]).date() for n in buku["nota"].values())
        if buku.get("bayar_dipindai"):                     # inkremental: mundur 5 hari dari pindaian terakhir
            mulai = max(mulai, datetime.date.fromisoformat(buku["bayar_dipindai"]) - datetime.timedelta(days=5))
        try:
            catat("penerimaan memuat nota tertagih: %d" % tarik_bayar(buku, set(buku["nota"]), mulai))
            buku["bayar_dipindai"] = datetime.date.today().isoformat()
        except Exception as e:  # noqa: BLE001
            catat("  pembayaran gagal dibaca:", e)
        json.dump(buku, open(BUKU, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # Excel
    fid = id_folder("11. ARSIP TAGIHAN WA")
    url_folder = "https://drive.google.com/drive/folders/%s" % fid if fid else "https://drive.google.com/drive/folders/112pJ9mB-F2Kt8MoyrP-1qrg1VZGLfxtv"
    tmp = os.path.join(tempfile.gettempdir(), "gio_" + EXCEL)
    tulis_excel(buku, piutang, tmp, url_folder)
    hitung_ulang(tmp)
    tujuan = os.path.join(ARSIP, EXCEL)
    try:
        shutil.copyfile(tmp, tujuan)
        catat("Excel tersimpan:", tujuan)
    except PermissionError:
        catat("  Excel sedang dibuka orang lain - dicoba lagi tarikan berikutnya")
    return 0


if __name__ == "__main__":
    sys.exit(main())
