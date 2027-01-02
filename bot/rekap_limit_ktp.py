"""Rekap Limit Ganti KTP/NPWP - "Konfirmasi Pindahkan Limit" (Kak Intan 18 Des 2026) - dipanggil eksekutor_pengajuan.py.

Halaman Admin Pusat (tampilan Admin) menulis perbarui/pindahlimit_<acak>:
  pindah_limit {id, limit_asli, setuju {seharusnya, kini, jatem[]}, rencana {nomor: yyyy-mm-dd}, admin}

Yang dikerjakan di sini, semuanya dibaca LANGSUNG dari Accurate saat itu juga:
  1. rantai akun dari ID pelanggan (DILA, DILA 2, DILA 3) - yang diubah HANYA akun terakhir
  2. per akun: saldo faktur belum lunas (minus dipakai Rp 0), giro mundur, pesanan terbuka, DO belum terfaktur
        limit seharusnya = limit asli - pemakaian seluruh akun lama
  3. jatem: nota belum lunas yang umurnya (sejak tanggal faktur) lebih dari batas umur akun itu; selain Palembang juga
     nota termin COD yang jatuh temponya sudah lewat. Tiap nota jatem wajib punya tanggal rencana bayar yang belum lewat.
  4. kalau angka / jatem berbeda dengan yang dilihat admin -> TIDAK menulis, rincian terbaru dikembalikan untuk dikonfirmasi ulang
  5. limit disimpan, dibaca ulang, dicatat di skrip/log/pindah_limit_ktp.jsonl (akun, sebelum, sesudah, waktu, admin)
Catatan akun terakhir hanya ditambah "dd/mm piutang akun lama lunas" kalau semua akun lama bersih (tanpa nota positif,
giro mundur, pesanan terbuka, DO belum terfaktur); catatan terdahulu dipertahankan.
"""
import datetime
import json
import os
import re
import time

GIO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
JEJAK = os.path.join(GIO, "skrip", "log", "pindah_limit_ktp.jsonl")
HALAMAN = ("pusat", "pengajuan-admin")
_baru = {}   # id akun -> (waktu, limit): tombol ditekan dua kali tidak menyimpan dua kali


class Gagal(RuntimeError):
    """pesan untuk admin"""


def _nota(B, cid):
    rows = []
    for hal in range(1, 31):
        r = B.acc("sales-invoice/list.do", {"fields": "id,number,transDate,dueDate,primeOwing,paymentTerm,branch",
                                            "filter.customerId": str(cid), "filter.outstanding": "true",
                                            "sp.page": str(hal), "sp.pageSize": "100"})["d"]
        rows += r
        if len(r) < 100:
            break
    return rows


def _iso(d):
    return d.isoformat() if d else ""


def hitung(B, cid, asli):
    """Semua angka rekap satu rantai, dibaca dari Accurate. Gagal baca = exception (tidak pernah dianggap Rp 0)."""
    c = B.acc("customer/detail.do", {"id": str(cid)})["d"]
    if B.no_dasar(c.get("customerNo"))[1] <= 1:
        raise Gagal("ID pelanggan %s bukan akun bernomor lebih dari 1." % c.get("customerNo"))
    _dasar, rantai = B.rantai_akun(c)
    if rantai[-1]["id"] != c["id"]:
        raise Gagal("%s bukan akun terakhir rantainya (akun terakhir: %s). Limit hanya dipindahkan ke akun terakhir."
                    % (c.get("customerNo"), rantai[-1].get("customerNo")))
    if not c.get("customerLimitAmount"):
        raise Gagal("Pengaturan limit piutang akun %s tidak aktif di Accurate." % c.get("customerNo"))
    hari = datetime.date.today()
    akun, jatem = [], []
    for a in rantai:
        d = c if a["id"] == c["id"] else B.acc("customer/detail.do", {"id": str(a["id"])})["d"]
        umur = int(float(d.get("customerLimitAgeValue") or 0)) if d.get("customerLimitAge") else 0
        nota = _nota(B, a["id"])
        saldo = sum(float(f.get("primeOwing") or 0) for f in nota)
        belum, _rinci = B.belum_terfaktur(a["id"])
        giro, _n = B.giro_belum_cair(a["id"])
        for f in nota:
            sisa = float(f.get("primeOwing") or 0)
            if sisa <= 0:
                continue
            t, jt = B.tgl(f.get("transDate")), B.tgl(f.get("dueDate"))
            termin = ((f.get("paymentTerm") or {}).get("name") or "").strip()
            cab = ((f.get("branch") or {}).get("name") or "").upper()
            un = (hari - t).days if t else None
            lewat_jt = bool(jt and jt < hari)
            kena = (un is not None and un > umur) if umur > 0 else lewat_jt
            cod = "COD" in termin.upper().replace(".", "").replace(" ", "")
            if kena or (cab != "PALEMBANG" and cod and lewat_jt):
                jatem.append({"nama": d.get("name"), "no": d.get("customerNo"), "nomor": f.get("number"), "tgl": _iso(t),
                              "umur": un, "batas": umur, "termin": termin, "jt": _iso(jt), "sisa": round(sisa, 2),
                              "sebab": ("umur lewat batas" if umur > 0 else "lewat jatuh tempo") if kena else "COD lewat jatuh tempo"})
        akun.append({"id": a["id"], "no": d.get("customerNo"), "nama": d.get("name"),
                     "limit": float(d.get("customerLimitAmountValue") or 0) if d.get("customerLimitAmount") else None,
                     "umur": umur, "saldo": round(saldo, 2), "positif": any(float(f.get("primeOwing") or 0) > 0 for f in nota),
                     "giro": round(giro, 2), "belum": round(belum, 2), "pakai": round(max(0.0, saldo) + giro + belum, 2),
                     "terakhir": a["id"] == c["id"]})
    lama = [a for a in akun if not a["terakhir"]]
    kini = float(c.get("customerLimitAmountValue") or 0)
    seharusnya = int(round(asli - sum(a["pakai"] for a in lama)))
    return {"c": c, "akun": akun, "jatem": jatem, "asli": asli, "kini": kini, "seharusnya": seharusnya,
            "selisih": seharusnya - kini, "sisaPindah": seharusnya - akun[-1]["pakai"],
            "bersih_lama": bool(lama) and all(not a["positif"] and a["giro"] == 0 and a["belum"] == 0 for a in lama),
            "jam": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")}


def _tulis_jejak(isi):
    os.makedirs(os.path.dirname(JEJAK), exist_ok=True)
    with open(JEJAK, "a", encoding="utf-8") as f:
        f.write(json.dumps(isi, ensure_ascii=False) + "\n")


def _pindah(B, q, hal):
    if hal not in HALAMAN:
        raise Gagal("Pindah limit hanya untuk Admin Pusat.")
    admin = str(q.get("admin") or "").strip()
    if not admin:
        raise Gagal("Nama Admin Pusat yang mengonfirmasi wajib diisi.")
    try:
        cid, asli = int(q.get("id")), float(q.get("limit_asli") or 0)
    except (TypeError, ValueError):
        raise Gagal("Permintaan tidak lengkap (id / limit asli).")
    if asli <= 1:
        raise Gagal("Limit asli belum dipastikan.")
    h = hitung(B, cid, asli)
    c = h.pop("c")
    hari = datetime.date.today().isoformat()
    rencana = q.get("rencana") or {}
    setuju = q.get("setuju") or {}
    kurang = [j["nomor"] for j in h["jatem"] if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(rencana.get(j["nomor"]) or ""))
              or str(rencana.get(j["nomor"])) < hari]
    beda = []
    if int(round(float(setuju.get("seharusnya") or 0))) != h["seharusnya"]:
        beda.append("limit seharusnya sekarang %s" % "Rp " + B.rp(h["seharusnya"]))
    if int(round(float(setuju.get("kini") or 0))) != int(round(h["kini"])):
        beda.append("limit di Accurate sekarang %s" % "Rp " + B.rp(h["kini"]))
    baru = sorted(set(j["nomor"] for j in h["jatem"]) - set(setuju.get("jatem") or []))
    if baru:
        beda.append("ada jatem baru: " + ", ".join(baru[:6]))
    if beda:
        return {"ok": True, "berubah": True, "data": h, "pesan": "Data di Accurate sudah berubah (" + "; ".join(beda) + "). Periksa rincian terbaru lalu konfirmasi ulang."}
    if kurang:
        return {"ok": True, "berubah": True, "data": h, "pesan": "Rencana bayar belum terisi / sudah lewat untuk nota: " + ", ".join(kurang[:8]) + ". Minta konfirmasi rencana bayar terbaru ke sales."}
    if h["seharusnya"] <= 0 or h["selisih"] <= 0:
        raise Gagal("Limit seharusnya %s, limit sekarang %s - tidak ada yang bisa dipindahkan (perlu tinjauan admin)." % ("Rp " + B.rp(h["seharusnya"]), "Rp " + B.rp(h["kini"])))
    t = _baru.get(cid)
    if t and time.time() - t[0] < 180 and t[1] == h["seharusnya"]:
        raise Gagal("Permintaan yang sama baru saja dikerjakan. Muat ulang halaman untuk melihat limit terbaru.")
    notes = c.get("notes") or ""
    simpan = {"id": c["id"], "customerLimitAmount": "true", "customerLimitAmountValue": str(h["seharusnya"])}
    catatan = ""
    if h["bersih_lama"] and not re.search(r"piutang akun lama lunas", notes, re.I):
        catatan = datetime.date.today().strftime("%d/%m") + " piutang akun lama lunas"
        if len(notes.rstrip()) + len(catatan) + 1 > 2000:
            catatan = ""   # catatan terdahulu tidak boleh terpotong
        else:
            simpan["notes"] = (notes.rstrip() + "\n" + catatan).strip()
    entri = {"jam": h["jam"], "id": c["id"], "akun": c.get("customerNo"), "nama": c.get("name"), "sebelum": h["kini"],
             "sesudah": h["seharusnya"], "limit_asli": asli, "admin": admin, "halaman": hal, "catatan": catatan,
             "akun_lama": [{"no": a["no"], "pakai": a["pakai"]} for a in h["akun"] if not a["terakhir"]]}
    if B.UJI:
        B.catat("  [uji] pindah limit", json.dumps(simpan, ensure_ascii=False)[:400])
        return {"ok": True, "uji": True, "data": h, "pesan": "Mode uji: tidak ada yang ditulis ke Accurate."}
    _baru[cid] = (time.time(), h["seharusnya"])
    galat_simpan = None
    try:
        B.acc("customer/save.do", simpan, tulis=True)
    except Exception as e:  # noqa: BLE001 - bisa jadi sudah tersimpan: dibaca ulang dulu
        galat_simpan = e
    terbaca = None
    for _ in range(3):
        try:
            c2 = B.acc("customer/detail.do", {"id": str(c["id"])})["d"]
            terbaca = float(c2.get("customerLimitAmountValue") or 0)
            break
        except Exception:  # noqa: BLE001
            time.sleep(3)
    entri["terbaca"] = terbaca
    entri["hasil"] = "ok" if terbaca == h["seharusnya"] else "perlu dicek"
    _tulis_jejak(entri)
    if terbaca is None:
        raise Gagal("Limit sudah dikirim ke Accurate tetapi belum bisa dibaca ulang%s. Cek akun %s di Accurate sebelum mencoba lagi."
                    % ((" (" + str(galat_simpan)[:80] + ")") if galat_simpan else "", c.get("customerNo")))
    if terbaca != h["seharusnya"]:
        _baru.pop(cid, None)
        raise Gagal("Limit di Accurate terbaca %s, bukan %s%s." % ("Rp " + B.rp(terbaca), "Rp " + B.rp(h["seharusnya"]),
                                                              (" - " + str(galat_simpan)[:120]) if galat_simpan else ""))
    return {"ok": True, "selesai": True, "riwayat": {k: entri[k] for k in ("jam", "akun", "sebelum", "sesudah", "admin", "catatan")},
            "data": h}


def jawab(B, q, hal):
    try:
        return _pindah(B, q, hal)
    except Gagal as e:
        return {"ok": False, "galat": str(e)}
    except B.Sibuk:
        return {"ok": False, "galat": "Data belum lengkap: Accurate sedang sibuk, belum ada yang diubah. Tekan Konfirmasi lagi sebentar lagi."}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "galat": "Data belum lengkap, belum ada yang diubah (%s)." % str(e)[:160]}
