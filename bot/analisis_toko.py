"""Analisis Toko (admin lewat Kak Intan, 23 Des 2026) - dipanggil eksekutor_pengajuan.py. HANYA MEMBACA Accurate.

Halaman Admin Pusat menulis perbarui/surat_<acak> {minta: "analisis_toko", cabang, id}; jawabannya rincian SATU toko:
nama, penjual default, limit umur & piutang, catatan, faktur pertama, penerimaan 1 tahun, omzet tahun berjalan,
rata-rata lama bayar COD & tempo, piutang SO / DO / faktur, giro belum cair, COD & faktur tempo yang lewat jatuh tempo.
Toko dengan ID pelanggan lebih dari satu (rantai DILA, DILA 2, ...) dan catatan "ganti KTP": akun lamanya ikut dibaca.
Hanya halaman pusat ("pusat", "pengajuan-admin"); cabang dicek dari branch akun, bukan dari isian saja.
"""
import collections
import datetime
import re

PUSAT = ("pusat", "pengajuan-admin")
POLA_KTP = re.compile(r"ganti\s*(ktp|npwp|nik)", re.I)
POLA_RIWAYAT = re.compile(r"ganti\s*(ktp|npwp|nik)|blokir|pindah\s*(limit|akun)|ke\s*akun\s*baru|nama\s*asli|limit\s*asli|akun\s*(lama|baru)", re.I)
MAKS_BARIS = 120


def _iso(B, v):
    try:
        d = B.tgl(v)
    except Exception:  # noqa: BLE001
        return None
    return d.isoformat() if d else None


def _cod(termin):
    return "COD" in str(termin or "").upper().replace(".", "").replace(" ", "")


def _belum_lunas(B, cid, hari):
    """faktur belum lunas satu akun -> baris ringkas, urut tanggal"""
    out = []
    for f in B._list_semua("sales-invoice/list.do", {"fields": "id,number,transDate,dueDate,primeOwing,totalAmount,paymentTerm",
                                                     "filter.customerId": str(cid), "filter.outstanding": "true", "sp.sort": "id|asc"}):
        sisa = float(f.get("primeOwing") or 0)
        if sisa <= 0:
            continue
        t, j = _iso(B, f.get("transDate")), _iso(B, f.get("dueDate"))
        termin = ((f.get("paymentTerm") or {}).get("name") or "").strip()
        lewat = (hari - datetime.date.fromisoformat(j)).days if j else 0
        out.append({"nomor": f.get("number"), "tgl": t, "jt": j, "sisa": round(sisa), "total": round(float(f.get("totalAmount") or 0)),
                    "termin": termin, "cod": _cod(termin), "telat": max(lewat, 0)})
    out.sort(key=lambda r: r["tgl"] or "")
    return out


def _so_do(B, cid):
    """SO menunggu diproses + DO terkirim belum difaktur (sama dengan tombol Update toko)"""
    cid = str(cid)
    so_ids, so, so_n = set(), 0.0, 0
    for st in ("QUEUE", "WAITING"):
        for r in B._list_semua("sales-order/list.do", {"fields": "id,status,totalAmount,customer", "filter.customerId": cid,
                                                       "filter.status.op": "EQUAL", "filter.status.val": st}):
            if r.get("status") == st and str((r.get("customer") or {}).get("id")) == cid and r["id"] not in so_ids:
                so_ids.add(r["id"]); so += r.get("totalAmount") or 0; so_n += 1
    do, do_n = 0.0, 0
    for r in B._list_semua("delivery-order/list.do", {"fields": "id,status,customer", "filter.customerId": cid, "filter.status.val": "SENT"}):
        if r.get("status") != "SENT" or str((r.get("customer") or {}).get("id")) != cid:
            continue
        d = B.acc("delivery-order/detail.do", {"id": str(r["id"])})["d"]
        v = sum(x.get("availableTotalPrice") or x.get("totalPrice") or 0 for x in d.get("detailItem") or []
                if (x.get("salesOrderId") or (x.get("salesOrder") or {}).get("id")) not in so_ids)
        if v:
            do += v; do_n += 1
    return {"so": round(so), "so_n": so_n, "do": round(do), "do_n": do_n}


def _limit(c):
    return (float(c.get("customerLimitAmountValue") or 0) if c.get("customerLimitAmount") else None,
            int(float(c.get("customerLimitAgeValue") or 0)) if c.get("customerLimitAge") else None)


def analisis(B, q, hal):
    cabs = B.cabang_surat(q, hal)
    try:
        cid = int(q.get("id") or 0)
    except (TypeError, ValueError):
        cid = 0
    if cid <= 0:
        return {"ok": False, "galat": "Toko belum dipilih."}
    c = B.acc("customer/detail.do", {"id": str(cid)})["d"]
    if c.get("branchId") not in [i for i, _ in cabs]:
        return {"ok": False, "galat": "Akun ini bukan milik cabang yang dipilih."}
    hari = datetime.date.today()
    fmt = lambda d: d.strftime("%d/%m/%Y")  # noqa: E731
    limit, umur = _limit(c)

    # --- faktur: pertama, omzet tahun berjalan, termin tiap faktur (untuk memilah lama bayar COD / tempo) ---
    pertama = B.acc("sales-invoice/list.do", {"fields": "id,number,transDate,totalAmount", "filter.customerId": str(cid),
                                              "sp.sort": "transDate|asc", "sp.pageSize": "1"})["d"]
    setahun = hari - datetime.timedelta(days=365)
    awal_baca = min(datetime.date(hari.year, 1, 1), setahun - datetime.timedelta(days=120))   # faktur yang dibayar dalam 1 tahun terakhir bisa terbit sebelumnya
    faktur = B._list_semua("sales-invoice/list.do", {"fields": "id,number,transDate,totalAmount,primeOwing,paymentTerm", "filter.customerId": str(cid),
                                                     "filter.transDate.op": "BETWEEN", "filter.transDate.val[0]": fmt(awal_baca),
                                                     "filter.transDate.val[1]": fmt(hari)}, maks=40)
    termin_no, omzet, omzet_n = {}, 0.0, 0
    for f in faktur:
        termin_no[str(f.get("number") or "")] = ((f.get("paymentTerm") or {}).get("name") or "").strip()
        t = _iso(B, f.get("transDate"))
        if t and t[:4] == str(hari.year):
            omzet += float(f.get("totalAmount") or 0); omzet_n += 1
    retur, retur_n, retur_ok = 0.0, 0, True
    try:   # retur hanya pelengkap: kalau tidak terbaca, omzet ditulis "belum dikurangi retur"
        for r in B._list_semua("sales-return/list.do", {"fields": "id,number,transDate,totalAmount", "filter.customerId": str(cid),
                                                        "filter.transDate.op": "BETWEEN", "filter.transDate.val[0]": fmt(datetime.date(hari.year, 1, 1)),
                                                        "filter.transDate.val[1]": fmt(hari)}, maks=10):
            retur += float(r.get("totalAmount") or 0); retur_n += 1
    except B.Sibuk:
        raise
    except Exception:  # noqa: BLE001
        retur_ok = False

    # --- piutang ---
    pt = _belum_lunas(B, cid, hari)
    belum_no = {str(r["nomor"]) for r in pt}
    belum = _so_do(B, cid)
    giro, giro_n = B.giro_belum_cair(cid)

    # --- penerimaan 1 tahun terakhir + lama bayar per nota (tanggal faktur -> penerimaan terakhir nota itu) ---
    terima, terima_n, per = 0.0, 0, {}
    for r in B._list_semua("sales-receipt/list.do", {"fields": "id,number,transDate,totalPayment,detailInvoice", "filter.customerId": str(cid),
                                                     "filter.transDate.op": "BETWEEN", "filter.transDate.val[0]": fmt(setahun),
                                                     "filter.transDate.val[1]": fmt(hari)}, maks=40):
        t = _iso(B, r.get("transDate"))
        if not t:
            continue
        terima += float(r.get("totalPayment") or 0); terima_n += 1
        for f in r.get("detailInvoice") or []:
            no, tf = str(f.get("number") or ""), _iso(B, f.get("date"))
            if not no or not tf or no in belum_no:
                continue
            if no not in per or t > per[no][1]:
                per[no] = (tf, t)

    def rata(kelompok):
        """23 Des 2026 (Kak Intan: "pakai 10 nota terakhir aja, nota 10 cod, 10 nota tempo"): rumus dashboard
        (B.histori_bayar) - 10 nota lunas TERAKHIR kelompok itu, lama bayar = tgl faktur -> penerimaan terakhir, diambil modusnya"""
        ps = sorted((v for no, v in per.items() if no in termin_no and _cod(termin_no[no]) == kelompok), reverse=True)[:10]
        xs = [max((datetime.date.fromisoformat(t) - datetime.date.fromisoformat(tf)).days, 0) for tf, t in ps]
        if not xs:
            return None
        urut = collections.Counter(xs).most_common()
        seri = sorted(v for v, c in urut if c == urut[0][1])
        return {"rata": seri[0], "seri": seri if len(seri) > 1 else None, "nota": len(xs), "tercepat": min(xs), "terlama": max(xs),
                "rerata": round(sum(xs) / len(xs), 1)}
    tak_dikenal = sum(1 for no in per if no not in termin_no)

    # --- rantai ganti KTP: ID pelanggan lebih dari satu + ada catatan "ganti KTP" ---
    ktp = None
    try:
        dasar, akun = B.rantai_akun(c)
    except B.Sibuk:
        raise
    except Exception:  # noqa: BLE001
        dasar, akun = "", []
    if len(akun) > 1 and any(POLA_KTP.search(a.get("notes") or "") for a in akun):
        lama = []
        for a in akun:
            if a["id"] == c["id"]:
                continue
            d = B.acc("customer/detail.do", {"id": str(a["id"])})["d"]
            l, u = _limit(d)
            p_a = _belum_lunas(B, a["id"], hari)
            g_a, gn_a = B.giro_belum_cair(a["id"])
            b_a = _so_do(B, a["id"])
            lama.append({"id": a["id"], "nama": d.get("name") or "", "no": d.get("customerNo") or "", "nonaktif": bool(d.get("suspended")),
                         "limit": l, "umur": u, "wp_nama": re.sub(r"\s+", " ", d.get("wpName") or "").strip(), "wp_tipe": d.get("wpType") or "",
                         "piutang": round(sum(r["sisa"] for r in p_a)), "piutang_n": len(p_a), "telat_n": sum(1 for r in p_a if r["telat"] > 0),
                         "telat_maks": max([r["telat"] for r in p_a] or [0]), "giro": round(g_a), "giro_n": gn_a, "belum": b_a,
                         "riwayat": [b.strip()[:260] for b in (d.get("notes") or "").splitlines() if POLA_RIWAYAT.search(b)][-12:],
                         "catatan": (d.get("notes") or "")[-1500:]})
        asli, asal = B.limit_asli_rantai(akun)
        ktp = {"dasar": dasar, "akun_n": len(akun), "urutan": [a.get("customerNo") or "" for a in akun], "limit_asli": round(asli), "asal_limit": asal,
               "riwayat_ini": [b.strip()[:260] for b in (c.get("notes") or "").splitlines() if POLA_RIWAYAT.search(b)][-12:], "lama": lama}

    jt = [r for r in pt if r["telat"] > 0]
    return {"ok": True, "id": c["id"], "nama": re.sub(r"\s+", " ", c.get("name") or "").strip(), "no": c.get("customerNo") or "",
            "cabang": c.get("customerBranchName") or "", "nonaktif": bool(c.get("suspended")),
            "penjual": ((c.get("defaultSalesman") or {}).get("name") or "") if isinstance(c.get("defaultSalesman"), dict) else "",
            "wp_nama": re.sub(r"\s+", " ", c.get("wpName") or "").strip(), "wp_tipe": c.get("wpType") or "",
            "limit": limit, "umur": umur, "catatan": (c.get("notes") or "")[-4000:],
            "pertama": ({"nomor": pertama[0].get("number"), "tgl": _iso(B, pertama[0].get("transDate"))} if pertama else None),
            "terima": {"total": round(terima), "n": terima_n, "dari": setahun.isoformat(), "sampai": hari.isoformat()},
            "omzet": {"tahun": hari.year, "total": round(omzet), "n": omzet_n, "retur": round(retur), "retur_n": retur_n, "retur_terbaca": retur_ok},
            "bayar": {"cod": rata(True), "tempo": rata(False), "tanpa_termin": tak_dikenal},
            "piutang": {"faktur": round(sum(r["sisa"] for r in pt)), "faktur_n": len(pt), **belum},
            "giro": {"total": round(giro), "n": giro_n},
            "cod_jt": [r for r in jt if r["cod"]][:MAKS_BARIS], "tempo_jt": [r for r in jt if not r["cod"]][:MAKS_BARIS],
            "jt_n": len(jt), "ktp": ktp, "akun_serantai": len(akun),
            "dibaca": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}


def jawab(B, q, hal):
    if hal not in PUSAT:
        return {"ok": False, "galat": "Analisis Toko hanya untuk halaman Admin Pusat."}
    try:
        return analisis(B, q, hal)
    except B.Sibuk:
        return {"ok": False, "galat": "Accurate sedang sibuk. Tekan Coba Lagi sebentar lagi."}
    except B.PerluTanya as e:
        return {"ok": False, "galat": str(e)}
