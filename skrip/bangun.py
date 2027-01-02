"""Bangun halaman GitHub Pages PENGAJUAN SALES (uji coba Kak Intan, 13 Nov 2026) - repo winros-web/Pengajuan-Sales.

Halaman = kerangka sandi dashboard penjualan web + index.html dashboard (sama persis, hanya tab Pengajuan sales
yang tampil) + shim.js (window.claude -> penyimpan Apps Script). Data tiap halaman (berkas data/*.json dashboard,
tanpa gaji & stok) + alamat penyimpan + kunci halaman dikunci AES-GCM dengan sandi halaman itu - sandi yang SAMA
dengan Dashboard-Svarna (berkas DPAPI %LOCALAPPDATA%\\Gio\\sandi_web_penjualan*.dpapi), tidak pernah polos.

    python -I "D:\\AGEN AI\\AGEN IT (GIO)\\pengajuan_sales_web\\skrip\\bangun.py"           (bangun)
    python -I "D:\\AGEN AI\\AGEN IT (GIO)\\pengajuan_sales_web\\skrip\\bangun.py" --kirim   (bangun + commit + push)

Rahasia di D:\\AGEN AI\\AGEN IT (GIO)\\.env (tidak masuk repo):
    PENGAJUAN_MASTER=   kunci induk (dibuat otomatis kalau belum ada; Kak Intan menyalinnya ke Script Properties MASTER)
    PENGAJUAN_APPS_URL= URL /exec Apps Script penyimpan (diisi Kak Intan sesudah deploy)
"""
import base64, datetime, glob, gzip, hashlib, hmac, html, json, os, re, secrets, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIO = os.path.dirname(REPO)
DASH = os.path.join(GIO, "dashboard")
ENV = os.path.join(GIO, ".env")
sys.path.insert(0, os.path.join(GIO, "skrip"))
import bangun_web_penjualan as W  # noqa: E402  (sandi DPAPI + kunci PBKDF2, satu sumber dengan Dashboard-Svarna)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: E402

BUANG = {"gaji.json", "stok.json"}
# tab Kompensasi pemasok (Kak Intan 26 Nov 2026) - dari skrip/dashboard_kompen.py, hanya halaman pusat
KOMPEN = os.path.join(GIO, "dashboard_kompen", "kompen.json")
# Kak Intan 16 Nov 2026: tab Gaji/Pelunasan/BPJS ikut di halaman PUSAT. Halaman cabang/admin tidak pernah mendapat gaji.json.
# Kak Intan 18 Nov 2026: "dashboard yg gaji di kasih password ya ... lainnya gak usah" -> gaji.json dikunci AES-GCM
# tersendiri (paket["gaji"]) dengan sandi halaman pusat (DPAPI sandi_web_penjualan_pusat), dibuka saat tab gaji dibuka.
GAJI_DI_PUSAT = True
# Kak Intan 16 Nov 2026: "semuanya jangan di passwordin dulu, aku masih testing" - sudah diberi tahu bahwa data
# (laba, HPP, piutang, toko) dan tombol ACC -> bot Accurate jadi terbuka untuk siapa pun yang tahu alamatnya, dan
# memilih tetap tanpa sandi. data.json = gzip polos (base64). Kembalikan ke False begitu uji coba selesai.
TANPA_SANDI = False   # Kak Intan 24 Nov 2026: "semuanya di kasih kunci yaa" - sandi per halaman (DPAPI, atur_sandi.py)
HALAMAN = {"pusat": (None, "PENGAJUAN", "Pengajuan Sales Pusat")}
for web, (nama, merek) in W.CABANG.items():
    HALAMAN[web] = (nama, merek, "Sales " + nama.title())   # 1 Des 2026: halaman sales   # Kak Intan 24 Nov 2026: nama cabangnya saja
# halaman admin cabang (Kak Intan 14 Nov 2026): revisi harga pemindahan, sandi SENDIRI (bukan sandi sales)
for web, (nama, merek) in W.CABANG.items():
    HALAMAN["admin-" + web] = (nama, "ADMIN " + merek, "Admin " + nama.title())   # 1 Des 2026: dashboard cabang lengkap
# Kak Intan 24 Nov 2026: "pelanggan pasif seluruh cabang biar bisa dipakai timku follow up" - satu halaman, semua
# cabang, SATU sandi tim sendiri (dipilih Kak Intan, bukan tanpa sandi). Hanya tab Pelanggan pasif & Toko kembali order.
# Penyimpan dengan kunci halaman "pasif" sendiri: Kode.gs hanya mengizinkan membaca & menulis catatan WA (sapa_toko).
# Template WA disalin dari pusat saat halaman dibangun.
HALAMAN_TIM = {"pasif"}
HALAMAN["pasif"] = (None, "FOLLOW UP", "Pelanggan Pasif Semua Cabang")
# Kak Intan 27 Nov 2026 (permintaan admin: "admin bisa kayak punya ibu tapi khusus pengajuan sales aja"): halaman
# admin pengajuan = data & WEWENANG PUSAT (ACC, tolak, kembalikan, tandai selesai - dipilih Kak Intan "Sama seperti
# Ibu"), hanya tab Pengajuan sales, semua cabang, sandi SENDIRI. Menulis ke penyimpan dengan kunci halaman pusat
# (Kode.gs tidak perlu diubah). Tanpa gaji & kompensasi pemasok.
HALAMAN_AJU = {"pengajuan-admin"}
HALAMAN["pengajuan-admin"] = (None, "ADMIN PENGAJUAN", "Pengajuan Sales - Admin")
# Kak Intan 1 Des 2026 (screenshot): halaman SALES (cabang) hanya 8 tab ini
TAB_SALES = ["jualslow", "pengajuan", "piutang_all", "umur", "harian", "cod", "pasif", "telat"]
BERKAS_TIM = {"meta", "penjualan", "sales", "aturan_bonus", "items", "sinkron", "pelanggan_pasif", "kembali_order",
              "pelanggan_kanal", "bonus_polytron"}


def tambah_data_toko(berkas, cabang):
    """2 Des 2026 (Kak Intan): tampilan sales di dashboard admin = dashboard sales, bedanya hanya semua cabang.
    Halaman cabang ikut membawa omset per toko (pelanggan-<bulan>.json) dan limit/umur/rata-rata bayar
    (pelanggan_kredit.json), dua-duanya disaring ke pelanggan cabang itu saja."""
    pusat = os.path.join(DASH, "data")
    cabs = {cabang.upper()} | ({"TANGERANG"} if cabang.upper() == "JAKARTA" else set())
    nama = set()
    for f in sorted(glob.glob(os.path.join(pusat, "pelanggan-20*.json"))):
        rs = [r for r in json.load(open(f, encoding="utf-8")) if str(r.get("cabang") or "").upper() in cabs]
        nama.update(r.get("pelanggan") for r in rs)
        berkas["data/" + os.path.basename(f)] = json.dumps(rs, ensure_ascii=False, separators=(",", ":"))
    for k in ("data/piutang.json", "data/pelanggan_pasif.json"):
        try:
            d = json.loads(berkas.get(k) or "[]")
        except ValueError:
            d = []
        if isinstance(d, dict):
            d = d.get("pelanggan") or []
        nama.update(r.get("pelanggan") for r in d if isinstance(r, dict))
    f = os.path.join(pusat, "pelanggan_kredit.json")
    if os.path.exists(f):
        # 17 Des 2026 (Kak Intan): toko limit Rp 1 (terblokir) cabang ini ikut walau tahun ini tidak ada transaksi -
        # supaya bisa dipilih di pengajuan buka blokir. Akun mati bernama "#..." tidak ikut.
        # Akun bertanda "[Semua Cabang]" ikut ke semua halaman; akun beberapa cabang ("JAKARTA, LAMPUNG") ikut ke masing-masing.
        alias = cabs | ({"KALIMANTAN TIMUR"} if cabang.upper() == "KALTIM" else set())

        def cab_cocok(v):
            isi = {x.strip().upper() for x in str(v or "").split(",") if x.strip()}
            return "[SEMUA CABANG]" in isi or bool(isi & alias)
        # 29 Des 2026 (admin Jakarta: akun baru ADI ELEKTRONIK / PUTERA LABUAN 11 belum muncul di aju harga sales): akun cabang
        # ini yang BELUM punya transaksi (akun baru, ganti KTP) ikut juga - kecuali catatannya TIDAK AKTIF / NON AKTIF.
        def akun_cabang(r):
            if not cab_cocok(r.get("cab")) or str(r.get("pelanggan") or "").lstrip().startswith("#"):
                return False
            return r.get("limit") == 1 or not re.search(r"TIDAK AKTIF|NON ?AKTIF", str(r.get("catatan") or ""), re.I)
        kr = [r for r in json.load(open(f, encoding="utf-8")) if r.get("pelanggan") in nama or akun_cabang(r)]
        berkas["data/pelanggan_kredit.json"] = json.dumps(kr, ensure_ascii=False, separators=(",", ":"))


# 18 Des 2026 (Kak Intan): satu login Gresik - Erna, Wina, Welly juga mengajukan untuk cabang lain dari halaman Sales Gresik.
# sales_id halaman ini -> {cabang lain: sales_id di cabang itu}. Harus sama dengan LINTAS_HAL di apps_script/Kode.gs.
LINTAS = {"gresik": {2155: {"BANDUNG": 4800}, 2401: {"BANDUNG": 4701}, 400: {"JAKARTA": 400, "LAMPUNG": 4900}}}
# 29 Des 2026 (Kak Intan: "namanya Sales Multi Cabang, khusus nama nama sales ini, dia bisa filter cabangnya"): halaman sendiri
# untuk Erna (SOS sby / BDG), Winarti (sby / WINA BDG), Welly (PURNOMO jkt+sby / WELLY' lpg). Isinya = halaman Sales induknya
# (data GRESIK + lintas_cabang.json), hanya tiga sales itu, tab Pengajuan bisa disaring per cabang. Menulis ke penyimpan dengan
# kunci halaman induk ("gresik") supaya Kode.gs (LINTAS_HAL) tidak perlu diubah. Sandi SENDIRI wajib (atur_sandi.py multi).
HALAMAN_MULTI = {"multi": "gresik"}
for _w, _induk in HALAMAN_MULTI.items():
    HALAMAN[_w] = (HALAMAN[_induk][0], "MULTI CABANG", "Sales Multi Cabang")


def data_lintas(web):
    """data/lintas_cabang.json: toko milik sales lintas di cabang lain (omset, piutang, limit/umur/catatan) - hanya toko
    yang tahun ini bertransaksi / punya piutang atas nama sales itu, bukan seluruh pelanggan cabang lain."""
    peta = LINTAS.get(web)
    if not peta:
        return None
    pusat = os.path.join(DASH, "data")
    pasangan = {(sid, cab) for m in peta.values() for cab, sid in m.items()}
    cocok = lambda r: (r.get("sales_id"), str(r.get("cabang") or "").upper()) in pasangan  # noqa: E731
    omset = {}
    for f in sorted(glob.glob(os.path.join(pusat, "pelanggan-20*.json"))):
        for r in json.load(open(f, encoding="utf-8")):
            if cocok(r) and r.get("pelanggan"):
                k = (r["pelanggan"], str(r["cabang"]).upper(), r["sales_id"])
                omset[k] = omset.get(k, 0) + (r.get("omset_ppn") or 0)
    fp = os.path.join(pusat, "piutang.json")
    piutang = [r for r in json.load(open(fp, encoding="utf-8")) if cocok(r)] if os.path.exists(fp) else []
    pel = [{"pelanggan": n, "cabang": c, "sales_id": s, "omset_ppn": round(v)} for (n, c, s), v in sorted(omset.items())]
    ada = {(p["pelanggan"], p["cabang"]) for p in pel}
    for r in piutang:   # toko yang hanya punya piutang (tanpa penjualan tahun ini) tetap bisa dipilih
        k = (r["pelanggan"], str(r["cabang"]).upper())
        if r.get("pelanggan") and k not in ada:
            ada.add(k); pel.append({"pelanggan": k[0], "cabang": k[1], "sales_id": r.get("sales_id"), "omset_ppn": 0})
    nama = {p["pelanggan"] for p in pel}
    fk = os.path.join(pusat, "pelanggan_kredit.json")
    kredit = [r for r in json.load(open(fk, encoding="utf-8")) if r.get("pelanggan") in nama] if os.path.exists(fk) else []
    fs = os.path.join(pusat, "sales.json")
    ids = {sid for sid, _ in pasangan}
    sales = [s for s in json.load(open(fs, encoding="utf-8")) if s.get("sales_id") in ids] if os.path.exists(fs) else []
    return {"peta": {str(a): m for a, m in peta.items()}, "sales": sales, "pelanggan": pel, "piutang": piutang, "kredit": kredit}


def armada_cabang(cabang):
    """14 Des 2026 (Kak Intan, servis kendaraan tahap 2): salinan data/armada.json untuk halaman admin-<cabang> -
    hanya mobil cabang itu (Jakarta + Tangerang); transaksi berplat ikut cabang mobilnya, tanpa plat / plat asing ikut
    cabang transaksi. Plafon usulan dibandingkan dengan SEMUA cabang, jadi biaya per tahun tiap mobil (tanpa plat) ikut
    sebagai "pembanding" = [cabang, jenis, biaya per tahun] - rumusnya sama dengan armadaTahunan di dashboard/index.html."""
    f = os.path.join(DASH, "data", "armada.json")
    if not os.path.exists(f):
        return None
    a = json.load(open(f, encoding="utf-8"))
    cabs = {cabang.upper()} | ({"TANGERANG"} if cabang.upper() == "JAKARTA" else set())
    mobil = a.get("mobil") or []
    peta = {m["nopol"]: str(m.get("cabang") or "").upper() for m in mobil}

    def milik(x):
        cm = [peta[p] for p in x.get("p") or [] if p in peta]
        return any(c in cabs for c in cm) if cm else str(x.get("c") or "").upper() in cabs

    hari = lambda t: datetime.date.fromisoformat(t[:10]).toordinal()  # noqa: E731
    meta = a.get("meta") or {}
    dari, sampai = meta.get("dari"), meta.get("sampai")
    biaya, awal = {}, {}
    for x in a.get("trx") or []:
        ps = x.get("p") or []
        for p in ps:
            if p not in peta:
                continue
            pb = x.get("pb")
            w = (pb.get(p) or 0) if pb is not None else 1.0 / len(ps)
            biaya[p] = biaya.get(p, 0) + (x.get("v") or 0) * w
            if p not in awal or x["t"] < awal[p]:
                awal[p] = x["t"]
    pembanding = []
    for m in mobil:
        p = m["nopol"]
        if p not in biaya or not dari or not sampai:
            continue
        mulai = awal[p] if awal[p] > dari else dari
        tahun = max(1.0, (hari(sampai) - hari(mulai)) / 30.44 / 12)
        pembanding.append([m.get("cabang") or "", m.get("jenis") or "", round(biaya[p] / tahun, 2)])
    hasil = {"meta": dict(meta, halaman_cabang=sorted(cabs)), "pembanding": pembanding,
             "mobil": [m for m in mobil if str(m.get("cabang") or "").upper() in cabs],
             "trx": [x for x in a.get("trx") or [] if milik(x)]}
    # 23 Des 2026 (Kak Intan): servis Jakarta dibandingkan umur sparepart Bandung -> halaman Jakarta ikut membawa
    # mobil & transaksi berplat Bandung (patokan dihitung di halaman, ARMADA_PATOKAN di dashboard/index.html)
    if cabang.upper() == "JAKARTA":
        bdg = {m["nopol"] for m in mobil if str(m.get("cabang") or "").upper() == "BANDUNG"}
        hasil["patokan"] = {"cabang": "BANDUNG", "mobil": [m for m in mobil if m["nopol"] in bdg],
                            "trx": [x for x in a.get("trx") or [] if any(p in bdg for p in x.get("p") or [])]}
    return json.dumps(hasil, ensure_ascii=False, separators=(",", ":"))


def template_pusat():
    """template WA (perbarui/template_wa) halaman pusat dari penyimpan, lewat jalur bot (hanya baca)."""
    try:
        sys.path.insert(0, os.path.join(REPO, "bot"))
        import eksekutor_pengajuan as EK  # noqa: E402
        for d in EK.apps({"aksi": "daftar", "sejak": 0}).get("docs") or []:
            if d.get("koleksi") == "perbarui" and str(d.get("id")) == "template_wa" and d.get("halaman") == "pusat" and not d.get("dihapus"):
                return (d.get("data") or {}).get("daftar") or None
    except Exception as e:  # noqa: BLE001
        print("template WA pusat tidak terbaca (dipakai bawaan):", e)
    return None


def env():
    isi = {}
    if os.path.exists(ENV):
        for b in open(ENV, encoding="utf-8"):
            if "=" in b and not b.lstrip().startswith("#"):
                k, v = b.split("=", 1)
                isi[k.strip()] = v.strip().strip('"')
    if not isi.get("PENGAJUAN_MASTER"):
        isi["PENGAJUAN_MASTER"] = secrets.token_hex(32)
        with open(ENV, "a", encoding="utf-8") as f:
            f.write("\n# Pengajuan Sales web: kunci induk - salin ke Apps Script > Script Properties > MASTER\n"
                    "PENGAJUAN_MASTER=" + isi["PENGAJUAN_MASTER"] + "\n"
                    "# URL /exec Apps Script penyimpan pengajuan (isi sesudah deploy)\nPENGAJUAN_APPS_URL=\n")
        print("PENGAJUAN_MASTER baru dibuat di .env")
    return isi


def kunci_hal(master, halaman):
    return hmac.new(master.encode(), halaman.encode(), hashlib.sha256).hexdigest()


def kerangka():
    k = open(os.path.join(DASH, "web_kerangka.html"), encoding="utf-8").read()
    shim = open(os.path.join(REPO, "web", "shim.js"), encoding="utf-8").read()
    shim += "\n" + open(os.path.join(REPO, "web", "autolengkap.js"), encoding="utf-8").read()
    ganti = [
        ('<input id="sandi"', '<input id="nama" type="text" autocomplete="name" placeholder="Nama Anda" required '
                              'style="width:100%;height:56px;border-radius:999px;border:1px solid rgba(255,255,255,.14);background:transparent;color:#fff;'
                              'font:600 20px \'Aptos Narrow\',sans-serif;text-align:center">\n    <input id="sandi"'),
        ('Versi web hanya untuk melihat (data <span id="webDibuat"></span>). Isian alasan overdue, target, program, dan ACC pengajuan tetap lewat dashboard Claude.',
         'Pengajuan sales (uji coba) &middot; data Accurate per <span id="webDibuat"></span> &middot; <span id="webSambung">menyambung…</span>'),
        # nama dibaca SEBELUM formulir #masuk dihapus kerangka (bug 13 Nov: halaman kosong)
        ("      const paket = await buka(", "      const nm = document.getElementById('nama').value.trim();\n      const paket = await buka("),
        ('      pasangHalaman(paket);',
         '      try { localStorage.setItem("pengajuan_nama", nm); } catch (e) {}\n'
         '      if (paket.isian && paket.isian.url) pasangClaude(paket.isian, nm);\n'
         '      else document.getElementById("webSambung").textContent = "penyimpan belum dipasang - isian belum bisa disimpan";\n'
         '      if (!location.hash) history.replaceState(null, "", "#pengajuan");\n'
         '      pasangHalaman(paket);'),
        # Kak Intan 16 Nov: pusat = SEMUA tab dashboard pusat (dulu hanya pengajuan/pindah/penagihan);
        # halaman cabang tetap dibatasi kunci.json
        ('<script>', '<script>\n' + shim +
         '\ntry { const n = localStorage.getItem("pengajuan_nama"); if (n) document.getElementById("nama").value = n; } catch (e) {}\n'),
    ]
    # Kak Intan 18 Nov 2026: gaji bersandi walau halaman lain terbuka
    ganti += [
        ("  // halaman dashboard membaca data/<nama>.json lewat fetch: dilayani dari paket yang sudah dibuka\n", '  // Kak Intan 18 Nov 2026: tab Gaji / Pelunasan gaji / BPJS bersandi, tab lain tetap terbuka.\n  // data/gaji.json hanya ada terkunci AES-GCM di paket.gaji; dibuka di browser sesudah sandi benar.\n  const TAB_GAJI = [\'gaji\', \'lunas\', \'bpjs\'];\n  let janjiGaji = null, kotakGaji = null;\n  async function bukaGaji(g, sandi) {\n    const bahan = await crypto.subtle.importKey(\'raw\', new TextEncoder().encode(sandi), \'PBKDF2\', false, [\'deriveKey\']);\n    const kunci = await crypto.subtle.deriveKey({ name: \'PBKDF2\', salt: b64(g.garam), iterations: g.iter, hash: \'SHA-256\' },\n      bahan, { name: \'AES-GCM\', length: 256 }, false, [\'decrypt\']);\n    const polos = await crypto.subtle.decrypt({ name: \'AES-GCM\', iv: b64(g.iv) }, kunci, b64(g.isi));\n    return new Response(new Blob([polos]).stream().pipeThrough(new DecompressionStream(\'gzip\'))).text();\n  }\n  function aturKotakGaji() {\n    if (!kotakGaji) return;\n    const t = document.querySelector(\'.tab[aria-selected="true"]\');\n    kotakGaji.hidden = !TAB_GAJI.includes(t ? t.dataset.p : location.hash.slice(1));\n    if (!kotakGaji.hidden) setTimeout(() => kotakGaji.querySelector(\'input\').focus(), 0);\n  }\n  function mintaGaji(g) {\n    if (!janjiGaji) janjiGaji = new Promise((ok) => {\n      const k = document.createElement(\'div\');\n      k.id = \'kunciGaji\';\n      k.setAttribute(\'style\', \'position:fixed;inset:0;z-index:9999;display:grid;place-items:center;background:rgba(10,14,18,.72);padding:16px\');\n      k.innerHTML = \'<form style="width:min(420px,100%);background:#11171d;color:#e6ecf1;border:1px solid rgba(255,255,255,.14);border-radius:24px;padding:28px;display:grid;gap:14px;font:18px/1.4 \\\'Aptos Narrow\\\',\\\'Arial Narrow\\\',system-ui,sans-serif;text-align:center">\'\n        + \'<b style="font-size:22px;letter-spacing:.12em;text-transform:uppercase">Data gaji</b>\'\n        + \'<span style="color:#9aa8b5;font-size:16px">Tab Gaji, Pelunasan gaji, dan BPJS dikunci. Masukkan sandi untuk membuka.</span>\'\n        + \'<input type="password" autocomplete="current-password" placeholder="Sandi" required style="height:56px;border-radius:999px;border:1px solid rgba(255,255,255,.14);background:#2b6382;color:#fff;font:600 20px \\\'Aptos Narrow\\\',sans-serif;text-align:center">\'\n        + \'<span class="galatGaji" style="color:#ffb4a8;min-height:1.4em;font-size:16px"></span>\'\n        + \'<span style="display:flex;gap:10px;justify-content:center"><button type="submit" style="flex:1;height:48px;border-radius:999px;border:0;background:#e6ecf1;color:#11171d;font:700 17px \\\'Aptos Narrow\\\',sans-serif;cursor:pointer">Buka</button>\'\n        + \'<button type="button" class="batalGaji" style="flex:1;height:48px;border-radius:999px;border:1px solid rgba(255,255,255,.3);background:transparent;color:#e6ecf1;font:700 17px \\\'Aptos Narrow\\\',sans-serif;cursor:pointer">Tab lain</button></span></form>\';\n      document.body.appendChild(k);\n      kotakGaji = k;\n      const f = k.querySelector(\'form\'), inp = k.querySelector(\'input\'), gl = k.querySelector(\'.galatGaji\');\n      k.querySelector(\'.batalGaji\').addEventListener(\'click\', () => {\n        const b = document.querySelector(\'.tab[data-p="pengajuan"]\') || [...document.querySelectorAll(\'.tab\')].find((x) => !TAB_GAJI.includes(x.dataset.p));\n        if (b) b.click(); else kotakGaji.hidden = true;\n      });\n      f.addEventListener(\'submit\', async (ev) => {\n        ev.preventDefault();\n        gl.textContent = \'Sedang membuka...\';\n        try { const t = await bukaGaji(g, inp.value); k.remove(); kotakGaji = null; ok(t); }\n        catch (e) { gl.textContent = \'Sandi salah. Coba lagi.\'; inp.value = \'\'; inp.focus(); }\n      });\n      window.addEventListener(\'hashchange\', aturKotakGaji);\n      // tab dashboard berganti lewat klik (history.replaceState, tanpa hashchange)\n      document.addEventListener(\'click\', () => setTimeout(aturKotakGaji, 0), true);\n      aturKotakGaji();\n    });\n    else aturKotakGaji();\n    return janjiGaji.then((t) => new Response(t, { headers: { \'content-type\': \'application/json\' } }));\n  }\n  // halaman dashboard membaca data/<nama>.json lewat fetch: dilayani dari paket yang sudah dibuka\n'),
        ("      if (p in BERKAS) return Promise.resolve(",
         "      if (p === 'data/gaji.json' && paket.gaji) return mintaGaji(paket.gaji);\n      if (p in BERKAS) return Promise.resolve("),
    ]
    if TANPA_SANDI:
        ganti += [
            ("    const p = await r.json();\n",
             "    const p = await r.json();\n"
             "    if (p.polos) return JSON.parse(await new Response(new Blob([b64(p.polos)]).stream().pipeThrough(new DecompressionStream('gzip'))).text());\n"),
            ('placeholder="Sandi" required>', 'placeholder="Sandi" hidden>'),
            ('<p class="catatan">Isi halaman ini rahasia perusahaan. Jangan bagikan sandi, tangkapan layar, atau isinya kepada pihak lain.</p>', ''),
            ("document.getElementById('webKeluar').addEventListener('click', (e) => { e.preventDefault(); location.reload(); });",
             "document.getElementById('webKeluar').addEventListener('click', (e) => { e.preventDefault(); location.reload(); });\n"
             "  if (document.getElementById('nama').value) document.getElementById('masuk').requestSubmit();"),
        ]
    if not TANPA_SANDI:
        # 17 Des 2026 (Kak Intan): sandi bisa diintip sebelum masuk (sales sering salah ketik)
        isian = '<input id="sandi" type="password" name="password" autocomplete="current-password" placeholder="Sandi" required>'
        ganti.append((isian,
            '<div style="position:relative">' + isian.replace(' required>', ' required style="padding:0 84px 0 16px" autocapitalize="none" autocorrect="off" spellcheck="false">')
            + '<button type="button" id="intip" aria-label="Lihat sandi" aria-pressed="false" title="Lihat sandi" '
            'style="position:absolute;right:8px;top:8px;width:68px;height:48px;padding:0;border:0;border-radius:24px;font-size:14px;letter-spacing:.02em;line-height:1">Lihat</button></div>'))
        ganti.append(("document.getElementById('webKeluar').addEventListener(",
            "{ const s = document.getElementById('sandi'), t = document.getElementById('intip');\n"
            "    const atur = (v) => { s.type = v ? 'text' : 'password'; t.setAttribute('aria-pressed', String(v)); t.textContent = v ? 'Tutup' : 'Lihat'; s.style.letterSpacing = v ? '.03em' : '';\n"
            "      t.title = v ? 'Sembunyikan sandi' : 'Lihat sandi'; t.setAttribute('aria-label', t.title); };\n"
            "    t.addEventListener('click', () => { atur(s.type === 'password'); s.focus(); });\n"
            "    document.getElementById('masuk').addEventListener('submit', () => atur(false), true); }\n"
            "  document.getElementById('webKeluar').addEventListener("))
    for a, b in ganti:
        assert k.count(a) == 1, "kerangka berubah, pola tidak ketemu: " + a[:60]
        k = k.replace(a, b)
    return k


IKON = '<link rel="icon" type="image/png" href="%sfavicon.png"><link rel="apple-touch-icon" href="%slogo.png">\n'


def pasang_ikon():
    """salin logo Svarna Dipa (web/favicon.png + web/logo.png) ke akar repo - ikon tab browser semua halaman"""
    import shutil as _sh
    for n in ("favicon.png", "logo.png"):
        _sh.copy2(os.path.join(REPO, "web", n), os.path.join(REPO, n))


def kunci_paket(s, paket, folder):
    polos = gzip.compress(json.dumps(paket, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0)
    if TANPA_SANDI:
        json.dump({"polos": W.b64(polos)}, open(os.path.join(folder, "data.json"), "w", encoding="utf-8"))
        return len(polos) // 1024
    garam, iv = os.urandom(16), os.urandom(12)
    isi = AESGCM(W.kunci(s, garam)).encrypt(iv, polos, None)
    json.dump({"garam": W.b64(garam), "iter": W.ITER, "iv": W.b64(iv), "isi": W.b64(isi)},
              open(os.path.join(folder, "data.json"), "w", encoding="utf-8"))
    return len(isi) // 1024


def kunci_gaji(teks):
    polos = gzip.compress(teks.encode("utf-8"), mtime=0)
    garam, iv = os.urandom(16), os.urandom(12)
    isi = AESGCM(W.kunci(W.sandi("pusat"), garam)).encrypt(iv, polos, None)
    return {"garam": W.b64(garam), "iter": W.ITER, "iv": W.b64(iv), "isi": W.b64(isi)}


def data_stok_gudang():
    """stok per barang per gudang (semua cabang) + daftar gudang tujuan per cabang, dari slow_moving.json pusat"""
    sm = json.load(open(os.path.join(DASH, "data", "slow_moving.json"), encoding="utf-8"))
    stok, hitung = {}, {}
    for r in sm:
        for g, q in r.get("gudang") or []:
            if q > 0:
                stok.setdefault(r["item"], []).append([g, q, r["cabang"]])
            if not re.search(r"RETUR|SERVICE|FAS", g):
                c = hitung.setdefault(r["cabang"], {})
                c[g] = c.get(g, 0) + 1
    gudang = {cab: [g for g, _ in sorted(n.items(), key=lambda x: -x[1])] for cab, n in hitung.items()}
    dibuat = datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(DASH, "data", "slow_moving.json"))).strftime("%d/%m/%Y %H:%M")
    return {"dibuat": dibuat, "stok": stok, "gudang": gudang}


def bangun():
    e = env()
    url = e.get("PENGAJUAN_APPS_URL", "")
    kr = kerangka()
    isi_dash = open(os.path.join(DASH, "index.html"), encoding="utf-8").read()
    # penanda versi bangunan: ditempel di tautan halaman pajak supaya browser tidak menyajikan versi lama
    # (GitHub Pages menyimpan halaman 10 menit; 18 Nov 2026 Kak Intan sempat melihat halaman pajak versi
    # tanpa sandi dari cache, formulir sandinya tersembunyi dan langsung bilang "sandi salah")
    cap = datetime.datetime.now().strftime("%Y%m%d%H%M")
    # Kak Intan 13 Nov: limit diberi titik ribuan saat diketik; tempo terkunci kalau COD -> beri keterangan
    for a, b in [
        # --- Kak Intan 2 Des 2026: angka ikut kategori yang sedang dibuka -------------------
        # Dulu kotak KPI dan tombol "Daftar pengajuan" selalu memakai SELURUH pengajuan, jadi
        # "Selesai 79" sama saja di Isi posting, Revisi nota, maupun Kompen. Sekarang hit() disaring
        # dulu oleh kategori + cabang + aturan tampilan Ibu. hit() baru dipanggil di blok KPI, jadi
        # ibuSaja / lihatSales yang dideklarasikan di bawahnya sudah terisi saat dipakai.
        ("""    const hit = (...st) => semua.filter((p) => st.includes(stAju(p))).length;""",
         """    const dalamKat = (p) => (!ibuSaja || stAju(p) !== "dikembalikan")
      && (!bolehSaringCab() || !S.ajuCab || p.cabang === S.ajuCab)
      && (!S.ajuJenis || (String(S.ajuJenis).startsWith("kat:")
        ? katAju(p.jenis) === String(S.ajuJenis).slice(4) : p.jenis === S.ajuJenis));
    const hit = (...st) => semua.filter((p) => dalamKat(p) && st.includes(stAju(p))).length;"""),
        ("""      tabAju("daftar", "📋 Daftar pengajuan", semua.length)""",
         """      tabAju("daftar", "📋 Daftar pengajuan", semua.filter(dalamKat).length)"""),
        ("""        ibuSaja ? kpi("Selesai", nf0.format(semua.filter(prosesIbu).length), "sudah diputuskan Ibu (ACC / tidak ACC)")""",
         """        ibuSaja ? kpi("Selesai", nf0.format(semua.filter((p) => dalamKat(p) && prosesIbu(p)).length), "sudah diputuskan Ibu (ACC / tidak ACC)")"""),
        # ------------------------------------------------------------------------------------
        ('      ikutAkunLama(); tempo.disabled = caraBayar.disabled || tunai(caraBayar.value);',
         '      ikutAkunLama(); tempo.disabled = caraBayar.disabled || tunai(caraBayar.value);\n'
         '      tempo.placeholder = tunai(caraBayar.value) ? "ganti Pembayaran ke Tempo/Giro" : "hari, mis. 30";\n'
         '      if (tunai(caraBayar.value)) tempo.value = "";'),
        # 20 Nov 2026: keterangan pajak (Digunggung / Faktur Pajak 04) pindah ke dashboard/index.html
        # (labelJenisToko) karena hanya berlaku untuk TOKO BARU - naik limit & naik umur tokonya sudah DPP-4.
        # repo ini satu penyimpanan bersama: pusat langsung melihat, tidak ada agen yang mengirim
        ('text: p.pusat_id ? "sudah diterima pusat" : "menunggu dikirim agen ke pusat" }',
         'text: ["acc", "acc_sementara", "diproses"].includes(st) ? (p.jenis === "revisi_lain" && !syaratSaja(p) ? "sudah disetujui - dikerjakan admin langsung di Accurate" : "sudah ACC pusat - bot memasukkan ke Accurate") : '
         'st === "selesai" ? "sudah masuk Accurate" : "sudah tampil di pusat - menunggu ACC Pak Kok Lik / Bu Diana" }'),
        # Kak Intan 14 Nov: pemindahan barang ikut repo ini - ceklis Hana OK -> bot membuat IT (Kirim Barang) di Accurate
        # status + keterangan bot (antre / sedang menulis / sibuk / masuk Accurate) - web/status_pindah.js
        ('  const statusPindah = (p) => p.terima ? ["Diterima", "ok"] : p.input_acc ? ["Dikirim" + (p.no_it ? " · " + p.no_it : ""), "ok"]\n'
         '    : p.hana ? ["Siap input Accurate", "warn"] : p.cek_stok ? ["Menunggu Hana", "mut"] : ["Menunggu cek stok", "mut"];\n',
         open(os.path.join(REPO, "web", "status_pindah.js"), encoding="utf-8").read()),
        ('          { h: "Status", f: (p) => statusPindah(p)[0], node: (p) => el("span", { class: "pill " + statusPindah(p)[1], text: statusPindah(p)[0] }) },',
         '          { h: "Status", f: (p) => statusPindah(p)[0], node: infoBotPindah },'),
        # 14 Nov: "Sudah input Accurate" dicentang manual -> bot melewati baris itu. Kolom ini sekarang hanya diisi bot.
        ('          { h: "Sudah input Accurate", hn: ceklisSemuaTahap(rows, "input_acc"), f: (p) => p.input_acc ? 1 : 0, node: (p) => el("span", { style: "display:grid;gap:4px;justify-items:center" }, ceklisTahap(p, "input_acc"), inputNoIT(p)) },',
         '          { h: "Sudah input Accurate (bot)", f: (p) => p.input_acc ? 1 : 0, node: (p) => el("span", { style: "display:grid;gap:2px;justify-items:center;font-size:12px" }, '
         'el("span", { class: p.input_acc ? "up" : "muted", text: p.input_acc ? "✓ " + (p.no_it || "") : "belum" }), p.input_acc ? el("span", { class: "muted", text: jamPd(p.input_acc_waktu) }) : null) },'),
    ]:
        assert isi_dash.count(a) == 1, "index.html berubah, pola tidak ketemu: " + a[:60]
        isi_dash = isi_dash.replace(a, b)
    # Kak Intan 14 Nov: formulir pemindahan diganti (stok semua gudang, pilih gudang asal / cabang & gudang tujuan, tanggal)
    a0, a1 = "  function formPindah(saranAwal) {", "  async function pPindah(sec) {"
    i0, i1 = isi_dash.index(a0), isi_dash.index(a1)
    assert i0 < i1 and isi_dash.count(a0) == 1
    isi_dash = isi_dash[:i0] + open(os.path.join(REPO, "web", "form_pindah.js"), encoding="utf-8").read() + isi_dash[i1:]
    # Kartu "Siap input Accurate" dibuang seluruhnya (Kak Intan 18 Nov 2026) - sisa alur lama sebelum ada bot.
    k0, k1 = '      card("Siap input Accurate", ', '      (() => { // IT Accurate'
    j0, j1 = isi_dash.index(k0), isi_dash.index(k1)
    assert j0 < j1 and isi_dash.count(k0) == 1 and isi_dash.count(k1) == 1
    isi_dash = isi_dash[:j0] + isi_dash[j1:]
    for a, b in [
        ('      muatLain("pindah_it").catch(() => (D.pindah_it = null))]);',
         '      muatLain("pindah_it").catch(() => (D.pindah_it = null)), muatLain("stok_gudang").catch(() => (D.stok_gudang = null))]);'),
        ('      for (const r of [...(D.slow_moving || []), ...(D.stok_jkt || [])]) for (const [gd, q] of r.gudang || []) {',
         '      const sgRows = Object.entries((D.stok_gudang || {}).stok || {}).map(([item, gs]) => ({ item, gudang: gs.map(([g, q]) => [g, q]) }));\n'
         '      for (const r of [...(D.slow_moving || []), ...(D.stok_jkt || []), ...sgRows]) for (const [gd, q] of r.gudang || []) {'),
        ('{ h: "Diminta", f: (p) => p.dibuat || "", fmt: (v) => v ? new Date(v).toLocaleString("id-ID", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "" },',
         '{ h: "Tgl pengajuan", f: (p) => p.tgl || p.dibuat || "", fmt: (v) => v ? new Date(v).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" }) : "" },'),
        ('card("Ajukan pemindahan dari JKT", "Cabang / sales menulis tipe yang mau dikirim dari JKT. Stok JKT langsung terlihat saat kode barang diketik. Gudang asal " + PINDAH_ASAL + ", gudang tujuan = gudang utama cabang.", formPindah())',
         'card("Ajukan pemindahan barang", "Ketik kode barang: stok di semua gudang langsung terlihat. Pilih gudang asal, cabang & gudang tujuan, tanggal pengajuan. Sesudah pusat mencentang ACC pusat, bot langsung membuat Pemindahan Barang (Kirim Barang) di Accurate.", formPindah())'),
        # Kak Intan 18 Nov 2026 ("belum ada disini nih gabung kesini aja"): Dashboard Pajak jadi tab di halaman ini.
        # Halaman pajaknya tetap satu-satunya sumber (../pajak/, dari dashboard_pajak) - di sini hanya dibingkai,
        # jadi tidak ada dua salinan kode pajak yang bisa berbeda. Halaman cabang membuang tab ini lewat kunci.json.
        ('    <button class="tab" role="tab" id="t-bpjs" data-p="bpjs">BPJS</button>',
         '    <button class="tab" role="tab" id="t-bpjs" data-p="bpjs">BPJS</button>\n'
         '    <button class="tab" role="tab" id="t-pajak" data-p="pajak">Dashboard pajak</button>'),
        ('<section class="page" id="bpjs" role="tabpanel" hidden></section>',
         '<section class="page" id="bpjs" role="tabpanel" hidden></section>\n'
         '<section class="page" id="pajak" role="tabpanel" hidden></section>'),
        ('gaji: pGaji, lunas: pLunas, bpjs: pBpjs };',
         'gaji: pGaji, lunas: pLunas, bpjs: pBpjs, pajak: pPajak };\n'
         '  function pPajak(sec) {\n'
         '    const bingkai = el("iframe", { src: "../pajak/?v=' + cap + '", title: "Dashboard Pajak", loading: "lazy",\n'
         '      style: "width:100%;height:calc(100vh - 180px);min-height:520px;border:0;border-radius:14px;background:#11171d" });\n'
         # kartu bot hanya untuk tampilan "Bot" di dalam bingkai: halaman pajak mengirim postMessage
         # {pajakView}. Sebelum pesan pertama datang kartunya tetap tampil, supaya tombol bot tidak
         # hilang kalau halaman pajaknya masih versi lama (18 Nov 2026).
         '    const kotakBot = el("div", { class: "kotak-bot", hidden: !!(S.pajakView && S.pajakView !== "bot") },\n'
         '      kartuBotPajak(), kartuBotBeni());\n'
         '    if (!window._pajakViewPasang) {\n'
         '      window._pajakViewPasang = true;\n'
         '      window.addEventListener("message", (ev) => {\n'
         '        const v = ev.data && ev.data.pajakView;\n'
         '        if (!v) return;\n'
         '        S.pajakView = v;\n'
         '        const k = document.querySelector("#pajak .kotak-bot");\n'
         '        if (k) k.hidden = v !== "bot";\n'
         '      });\n'
         '    }\n'
         '    sec.replaceChildren(kotakBot, el("div", { class: "card" },\n'
         '      el("div", { class: "row", style: "gap:10px;align-items:center;justify-content:space-between;margin-bottom:8px" },\n'
         '        el("span", { class: "muted", style: "font-size:12.5px", text: "Dashboard pajak grup Svarna: kepatuhan tiap PT, billing & NTPN, SPT, ekualisasi, laporan keuangan. Laporan keuangan & SPT Tahunan terkunci dengan sandi pajak." }),\n'
         '        el("a", { class: "btn ghost", href: "../pajak/?v=' + cap + '", target: "_blank", rel: "noopener", text: "Buka di tab sendiri" })),\n'
         '      bingkai));\n'
         '  }\n' +
         # Kak Intan 18 Nov 2026: kartu Bot pajak (tombol jalankan bot PPh 23) di atas bingkai - web/bot_pajak.js
         open(os.path.join(REPO, "web", "bot_pajak.js"), encoding="utf-8").read() +
         # Kak Intan 18 Nov 2026: bot kedua BENI (billing & NTPN -> Drive + rekap + ekualisasi) - web/bot_beni.js
         open(os.path.join(REPO, "web", "bot_beni.js"), encoding="utf-8").read()),
        # 14 Des 2026: index.html kini diakhiri grup "Armada" (tab Kesehatan armada)
        ('["Gaji", ["gaji", "lunas", "bpjs"]],',
         '["Gaji", ["gaji", "lunas", "bpjs"]],\n    ["Pajak", ["pajak"]],'),
        # Kak Intan 14 Nov: kolom Hana tidak ditampilkan; ceklis pusat (dulu "Stok JKT dicek") = ACC -> bot input Accurate
        ('          { h: "Hana OK kirim", hn: ceklisSemuaTahap(rows, "hana"), f: (p) => p.hana ? 1 : 0, node: (p) => el("span", { style: "display:grid;gap:4px;justify-items:center" }, ceklisTahap(p, "hana"), inputTglKirim(p)) },\n', ''),
        ('{ h: "Stok JKT dicek", hn: ceklisSemuaTahap(rows, "cek_stok"),', '{ h: "ACC pusat → Accurate", hn: ceklisSemuaTahap(rows, "cek_stok"),'),
        ('        kpi("Menunggu cek stok", nf0.format(aktif.filter((p) => !p.cek_stok).length),', '        kpi("Menunggu ACC pusat", nf0.format(aktif.filter((p) => !p.cek_stok).length),'),
        ('        kpi("Menunggu Hana", nf0.format(aktif.filter((p) => p.cek_stok && !p.hana).length), "konfirmasi kiriman ke cabang"),\n', ''),
        # Kak Intan 18 Nov 2026: "siap input Accurate maksudnya apa, kalo gak butuh hapus aja" - tahap itu sisa alur
        # lama (Hana mencentang, admin mengetik sendiri di Accurate). Sekarang bot yang membuat IT begitu ACC pusat
        # dicentang, jadi kotak KPI, pilihan saringan, dan kartunya dibuang (kartunya dipotong di bawah).
        ('        kpi("Siap input Accurate", nf0.format(siap.length), grupSiap.size + " pemindahan (gudang asal → tujuan)", siap.length ? "warn" : ""),\n', ''),
        ('const KPI_PD = { "Menunggu cek stok": "cek", "Menunggu ACC pusat": "cek", "Menunggu Hana": "hana", "Siap input Accurate": "siap", "Dikirim, belum diterima": "kirim", "Saran pindah dari JKT": "saran" };',
         # Kak Intan 18 Nov 2026 sore: "saran pindah dihapus aja" - kotak KPI & kartunya dibuang
         'const KPI_PD = { "Menunggu ACC pusat": "cek", "Dikirim, belum diterima": "kirim" };'),
        ('        kpi("Saran pindah dari JKT", nf0.format(saran.length), "barang yang cabang perlu pesan dan stok JKT lebih")])),',
         '        ])),'),
        # Kak Intan 18 Nov 2026 sore: kartu "Pemindahan barang di Accurate (IT)" digabung ke Summary (halaman pusat);
        # halaman cabang tidak punya Summary, jadi kartu IT tetap tampil di sana.
        ('      (() => { // IT Accurate', '      S.kunci ? (() => { // IT Accurate'),
        ('[["aktif", "Belum diterima"], ["Menunggu cek stok", "Menunggu cek stok"], ["Menunggu Hana", "Menunggu Hana"], ["Siap input Accurate", "Siap input Accurate"], ["Dikirim", "Dikirim"], ["Diterima", "Diterima"], ["semua", "Semua"]]',
         # pilihannya disamakan dengan status yang benar-benar dipakai status_pindah.js (saringan memakai startsWith)
         '[["aktif", "Belum diterima"], ["Menunggu ACC pusat", "Menunggu ACC pusat"], ["Antre", "Antre bot Accurate"], '
         '["Bot gagal", "Bot gagal - perlu dicek"], ["Sudah masuk Accurate", "Sudah masuk Accurate"], '
         '["Diterima", "Diterima cabang"], ["semua", "Semua"]]'),
        ('"Ceklis per tahap: Stok JKT dicek → Hana OK kirim (isi rencana tanggal kirim) → Sudah input Accurate (isi No. Pemindahan, ceklis ikut tercentang) → Diterima cabang.',
         '"Ceklis per tahap: ACC pusat (bot langsung membuat Pemindahan Barang / Kirim Barang di Accurate) → Sudah input Accurate (No. Pemindahan diisi bot) → Diterima cabang.'),
        # Kak Intan 14 Nov: harga final pricelist + total per baris / per IT / summary bulanan - hanya pusat; cabang tanpa harga
        ('muatLain("stok_gudang").catch(() => (D.stok_gudang = null))]);',
         'muatLain("stok_gudang").catch(() => (D.stok_gudang = null)), S.kunci && !S.adminCab ? null : muatLain("pricelist_pindah").catch(() => (D.pricelist_pindah = null))]);'),
        ('    const hargaPd = (p) => p.harga_modal != null ? +p.harga_modal : ((hm(p.item, p.cabang) || {}).harga || 0);\n',
         open(os.path.join(REPO, "web", "pindah_harga.js"), encoding="utf-8").read() +
         '    const hargaPd = (p) => S.kunci && !S.adminCab ? 0 : p.harga_modal != null ? +p.harga_modal : p.harga_it != null ? +p.harga_it : ((plPd(p) || {}).harga || 0);\n'),
        ('      const h = hm(p.item, p.cabang), harga = hargaPd(p);\n'
         '      const ket = p.harga_modal != null ? "diubah manual" + (h ? " · pricelist " + nf0.format(h.harga) : "") : h ? h.merk + " · " + h.sheet + " · edisi " + h.edisi + " (netto incl PPN)" : "kode ini tidak ada di REKAP HARGA zona cabang ini";',
         '      const h = plPd(p), harga = hargaPd(p);\n'
         '      const ket = p.harga_modal != null ? "diubah pusat" + (h ? " · pricelist " + nf0.format(h.harga) : "") : p.harga_it != null ? "harga di keterangan IT" : h ? h.ket : "kode ini tidak ada di pricelist bulan terbaru - isi manual";'),
        ('placeholder: "harga modal", title: ket, "aria-label": "Harga modal "', 'placeholder: "harga final", title: ket, "aria-label": "Harga final "'),
        ('          { h: "Harga modal", f: hargaPd, num: true, node: inputModalPd },\n'
         '          { h: "Nilai", f: (p) => hargaPd(p) * (+p.qty || 0), num: true, fmt: (v) => v ? nf0.format(v) : "-" },',
         '          ...(S.kunci && !S.adminCab ? [] : [{ h: "Harga final (pricelist)", f: hargaPd, num: true, node: inputModalPd },\n'
         '          { h: "Total (harga × qty)", f: (p) => hargaPd(p) * (+p.qty || 0), num: true, fmt: (v) => v ? nf0.format(v) : "-" },\n'
         '          { h: "Revisi harga", f: (p) => p.revisi_status || "", node: kolomRevisi }]),'),
        ('    const kolHarga = (fItem, fCab, fQty) => [', '    const kolHarga = (fItem, fCab, fQty) => S.kunci ? [] : ['),
        ('      })(),\n      card("Saran pindah dari JKT",',
         '      })() : null,\n      S.kunci ? null : kartuSummaryPindah(),\n      null && card("Saran pindah dari JKT",'),
        # halaman admin cabang (14 Nov): harga terlihat tapi hanya-baca, tab = Revisi harga pemindahan, tanpa formulir ajukan
        ('      if (!bolehPd(p, "modal")) return el("span", { title: ket, text: harga ? nf0.format(harga) : "-" });',
         '      if (S.kunci || !bolehPd(p, "modal")) return el("span", { title: ket, text: harga ? nf0.format(harga) : "-" });'),
        ('card("Ajukan pemindahan barang", "Ketik', 'S.adminCab ? null : card("Ajukan pemindahan barang", "Ketik'),
        ('    if (h) h.textContent = "Dashboard Cabang " + k.cabang;\n    document.title = "Dashboard Cabang " + k.cabang;',
         '    if (h) h.textContent = k.judul || (S.adminCab ? "Admin Cabang " : "Cabang ") + k.cabang;\n    document.title = k.judul || (S.adminCab ? "Admin Cabang " : "Cabang ") + k.cabang;'),   # k.judul: Sales Multi Cabang (29 Des 2026)
        ('    S.kunci = k.cabang;\n',
         '    S.kunci = k.cabang;\n    if (k.peran === "admin") { S.adminCab = true; const tb = document.querySelector(\'.tab[data-p="pindah"]\'); if (tb) tb.textContent = "Revisi harga pemindahan"; }\n'),
        # Kak Intan 18 Nov 2026 (butir 6): saringan cabang bisa dicentang banyak sekaligus + saringan bulan;
        # (butir 8) kolom harga bisa diklik & diisi kalau kodenya tidak ada di pricelist; (butir 9) unduh Excel.
        ('          if ((S.itCabAsal && ca !== S.itCabAsal) || (S.itCabTuj && ct !== S.itCabTuj)) continue;\n',
         '          const kodeIt = new Set((x.baris || []).map(([k]) => String(k).trim().toUpperCase()));\n'
         '          const blnIt = String(x.tgl || "").slice(0, 7);\n'
         '          if (S.itBulan && blnIt !== S.itBulan) continue;\n'
         '          if ((S.itCabAsalM || []).length && !S.itCabAsalM.includes(ca)) continue;\n'
         '          if ((S.itCabTujM || []).length && !S.itCabTujM.includes(ct)) continue;\n'),
        ('            .map(([item, q]) => { const h = bolehHarga ? ((hm(item, ct) || {}).harga || 0) : 0;\n',
         '            .map(([item, q, hket]) => { const hp = !bolehHarga ? { harga: 0, sumber: "" } : hargaPindahBaris(item, ct, ca, hket, kodeIt), h = hp.harga;\n'),
        ('        hapusIt.disabled = !(S.itCabAsal || S.itCabTuj);\n'
         '        hapusIt.addEventListener("click", () => { S.itCabAsal = S.itCabTuj = ""; render(); });',
         '        hapusIt.disabled = !((S.itCabAsalM || []).length || (S.itCabTujM || []).length || S.itBulan);\n'
         '        hapusIt.addEventListener("click", () => { S.itCabAsalM = []; S.itCabTujM = []; S.itBulan = ""; render(); });\n'
         '        const blnItAda = [...new Set((D.pindah_it || []).map((x) => String(x.tgl || "").slice(0, 7)))].filter(Boolean).sort().reverse();\n'
         '        const namaBlnIt = (v) => { const [y, m] = v.split("-"); return ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"][+m - 1] + " " + y; };\n'
         '        const selBlnIt = el("select", { id: "itBulan" }, el("option", { value: "", text: "Semua bulan" }),\n'
         '          blnItAda.map((b) => el("option", { value: b, text: namaBlnIt(b), selected: b === S.itBulan })));\n'
         '        selBlnIt.addEventListener("change", () => { S.itBulan = selBlnIt.value; render(); });\n'
         '        const pesanItX = el("span", { class: "muted", style: "font-size:12px" });\n'
         '        const tombolItX = el("button", { class: "btn ghost", type: "button", text: "Unduh Excel (rekap + surat jalan)" });\n'
         '        tombolItX.addEventListener("click", () => {\n'
         '          const perIt = dok.map((x) => ({ it: x.nomor, tgl: x.tgl, asal: x.asal, tujuan: x.tujuan || "", cab: x.ca + " \u2192 " + x.ct,\n'
         '            cabTuj: x.ct, barang: x.isi.length, qty: x.totQty, total: x.totNilai, terima: x.terima }));\n'
         '          const baris = new Map(dok.map((x) => [x.nomor, x.isi.map((r) => ({ item: r.item, nama: namaItem(r.item), qty: r.q, harga: r.harga, nilai: r.nilai }))]));\n'
         '          unduhPindahExcel("Pemindahan barang Accurate" + (S.itBulan ? " " + namaBlnIt(S.itBulan) : ""), perIt, baris, tombolItX, pesanItX);\n'
         '        });'),
        ('          el("div", { class: "row", style: "gap:12px;flex-wrap:wrap;align-items:end" },\n'
         '            el("label", { class: "ctl", for: "itCabAsal" }, "Cabang asal", pilihCab("itCabAsal", S.itCabAsal, (v) => (S.itCabAsal = v))),\n'
         '            el("label", { class: "ctl", for: "itCabTuj" }, "Cabang tujuan", pilihCab("itCabTuj", S.itCabTuj, (v) => (S.itCabTuj = v))),\n'
         '            el("label", { for: "pdItSemua", style: "display:flex;gap:6px;align-items:center" }, cb, "Tampilkan semua IT (termasuk antar gudang lain)"),\n'
         '            hapusIt),',
         '          el("div", { class: "row", style: "gap:12px;flex-wrap:wrap;align-items:end" },\n'
         '            el("label", { class: "ctl", for: "itBulan" }, "Bulan", selBlnIt),\n'
         '            pilihBanyak("Cabang asal", cabsIt, S.itCabAsalM || [], (v) => (S.itCabAsalM = v)),\n'
         '            pilihBanyak("Cabang tujuan", cabsIt, S.itCabTujM || [], (v) => (S.itCabTujM = v)),\n'
         '            el("label", { for: "pdItSemua", style: "display:flex;gap:6px;align-items:center" }, cb, "Tampilkan semua IT (termasuk antar gudang lain)"),\n'
         '            hapusIt, tombolItX, pesanItX),'),
        ('              return { item, q, harga: h, nilai: h * q, dipakai: pakaiIt.has(String(x.nomor).toUpperCase() + "|" + item) }; });',
         '              return { item, q, ct, harga: h, sumber: hp.sumber, set: !!hp.set, nilai: h * q, dipakai: pakaiIt.has(String(x.nomor).toUpperCase() + "|" + item) }; });'),
        ('            { h: "Harga modal", f: (r) => r.harga, num: true, fmt: (v) => v ? nf0.format(v) : "-" },',
         '            { h: "Harga modal", f: (r) => r.harga, num: true, node: (r) => r.set ? el("span", { class: "muted", title: r.sumber, text: "satu set" }) : inputHargaPd(r.item, r.ct, r.harga, r.sumber) },'),
    ]:
        assert isi_dash.count(a) == 1, "index.html berubah, pola tidak ketemu: " + a[:60]
        isi_dash = isi_dash.replace(a, b)
    # Kak Intan 26 Nov 2026: "aku mau ambil alih yang kompensasi ... dashboard kita yg pusat aja dlu" -> tab
    # Kompensasi (web/kompen.js). Data data/kompen.json HANYA masuk paket pusat (lihat KOMPEN di bawah); halaman
    # cabang/admin/tim tidak mendapat tabnya karena daftar tab mereka dari kunci.json.
    for a, b in [
        ('    <button class="tab" role="tab" id="t-pajak" data-p="pajak">Dashboard pajak</button>',
         '    <button class="tab" role="tab" id="t-pajak" data-p="pajak">Dashboard pajak</button>\n'
         '    <button class="tab" role="tab" id="t-kompen" data-p="kompen">Rekap Kompen</button>\n'
         '    <button class="tab" role="tab" id="t-kompenprog" data-p="kompenprog">Program Kompen</button>'),  # 10 Des 2026: dua menu
        ('<section class="page" id="pajak" role="tabpanel" hidden></section>',
         '<section class="page" id="pajak" role="tabpanel" hidden></section>\n'
         '<section class="page" id="kompen" role="tabpanel" hidden></section>\n'
         '<section class="page" id="kompenprog" role="tabpanel" hidden></section>'),
        ('pajak: pPajak };', 'pajak: pPajak, kompen: pKompen, kompenprog: pKompenProg };\n' + open(os.path.join(REPO, "web", "kompen.js"), encoding="utf-8").read()),
        ('    ["Pajak", ["pajak"]],', '    ["Pajak", ["pajak"]],\n    ["Kompensasi", ["kompen", "kompenprog"]],'),
    ]:
        assert isi_dash.count(a) == 1, "index.html berubah, pola kompen tidak ketemu: " + a[:60]
        isi_dash = isi_dash.replace(a, b)
    stok_gudang = json.dumps(data_stok_gudang(), ensure_ascii=False, separators=(",", ":"))
    hasil = []
    for web, (cabang, merek, judul) in HALAMAN.items():
        sumber = os.path.join(DASH, "data") if not cabang else os.path.join(DASH, "cabang", cabang, "data")
        if not os.path.isdir(sumber):
            print("LEWATI", web, "- tidak ada", sumber); continue
        berkas = {"data/" + os.path.basename(f): open(f, encoding="utf-8").read()
                  for f in sorted(glob.glob(os.path.join(sumber, "*.json"))) if os.path.basename(f) not in BUANG}
        tim = web in HALAMAN_TIM
        aju = web in HALAMAN_AJU
        induk = HALAMAN_MULTI.get(web)   # 29 Des 2026: Sales Multi Cabang
        if induk and not TANPA_SANDI and not os.path.exists(W.berkas_sandi(web)):
            print("LEWATI", web, "- sandi Sales Multi Cabang belum dibuat (Kak Intan: atur_sandi.py %s)" % web); continue
        if aju:
            if not TANPA_SANDI and not os.path.exists(W.berkas_sandi(web)):
                print("LEWATI", web, "- sandi admin pengajuan belum dibuat (Kak Intan: atur_sandi.py %s)" % web); continue
            berkas["data/kunci.json"] = json.dumps({"tab": ["pengajuan"], "tab_saja": True, "judul": judul})
        if tim:
            # sandi SENDIRI wajib (atur_sandi.py) - jangan sampai jatuh ke sandi umum/sales
            if not TANPA_SANDI and not os.path.exists(W.berkas_sandi(web)):
                print("LEWATI", web, "- sandi tim belum dibuat (Kak Intan: atur_sandi.py)"); continue
            # hanya data yang dibutuhkan tab Pelanggan pasif & Toko kembali order (tanpa laba, HPP, piutang, gaji, harga)
            berkas = {k: v for k, v in berkas.items() if k[5:-5] in BERKAS_TIM}
            berkas["data/kunci.json"] = json.dumps({"tab": ["pasif", "kembali"], "tab_saja": True, "judul": judul})
            tw = template_pusat()
            if tw:
                berkas["data/template_wa.json"] = json.dumps(tw, ensure_ascii=False)
        gaji = None
        if not cabang and not tim and not aju and GAJI_DI_PUSAT and os.path.exists(os.path.join(sumber, "gaji.json")):
            gaji = kunci_gaji(open(os.path.join(sumber, "gaji.json"), encoding="utf-8").read())
        if not tim:
            berkas["data/stok_gudang.json"] = stok_gudang
            # 11 Des 2026 (Kak Intan): daftar sales & admin per cabang (skrip\tim_cabang.py) - halaman cabang hanya cabangnya
            ft = os.path.join(DASH, "data", "tim_cabang.json")
            if os.path.exists(ft):
                tc = json.load(open(ft, encoding="utf-8"))
                if cabang:
                    tc["cabang"] = {k: v for k, v in tc.get("cabang", {}).items() if k == cabang.upper()}
                berkas["data/tim_cabang.json"] = json.dumps(tc, ensure_ascii=False, separators=(",", ":"))
        if not cabang and not tim and not aju and os.path.exists(KOMPEN):   # kompensasi pemasok: pusat saja (26 Nov 2026)
            berkas["data/kompen.json"] = open(KOMPEN, encoding="utf-8").read()
        if cabang:
            tambah_data_toko(berkas, cabang)   # 2 Des 2026: halaman sales = tampilan sales dashboard admin
            lt = data_lintas(induk or web)   # 18 Des 2026: satu login Gresik (Erna, Wina, Welly)
            if lt:
                berkas["data/lintas_cabang.json"] = json.dumps(lt, ensure_ascii=False, separators=(",", ":"))
        # online/toko di tab Piutang usaha (24 Nov 2026): daftar pelanggan online pusat juga untuk halaman cabang
        if cabang and "data/pelanggan_kanal.json" not in berkas and os.path.exists(os.path.join(DASH, "data", "pelanggan_kanal.json")):
            berkas["data/pelanggan_kanal.json"] = open(os.path.join(DASH, "data", "pelanggan_kanal.json"), encoding="utf-8").read()
        # 18 Des 2026 (Kak Intan): kode varian dari rekap harga (kolom A) untuk SEMUA halaman - hanya kode, tanpa harga
        try:
            hmj = json.load(open(os.path.join(DASH, "data", "harga_modal.json"), encoding="utf-8"))
            vk = hmj.get("varian") or {}
            if vk:
                berkas["data/varian_kode.json"] = json.dumps(vk, ensure_ascii=False, separators=(",", ":"))
            # 31 Des 2026: kategori barang per kode (kolom Jenis rekap harga) - tanpa harga, untuk semua halaman
            if hmj.get("jenis"):
                berkas["data/jenis_kode.json"] = json.dumps(hmj["jenis"], ensure_ascii=False, separators=(",", ":"))
        except (OSError, ValueError):
            pass
        admin = web.startswith("admin-")
        if tim:
            pass
        elif not cabang or admin:   # harga hanya pusat & admin cabang - sales di halaman cabang tidak boleh tahu harga
            berkas["data/pricelist_pindah.json"] = open(os.path.join(GIO, "skrip", "log", "pricelist_pindah.json"), encoding="utf-8").read()
        else:
            berkas.pop("data/harga_modal.json", None)
        if cabang:
            # Kak Intan 24 Nov 2026: "dashboard pusat bikin salinan untuk masing masing cabang ... bentuknya disamain
            # semua bedanya cuma bisa liat per masing masing cabang" -> semua tab dashboard cabang (daftar tab di
            # dashboard/cabang/<CABANG>/data/kunci.json, datanya sudah per cabang) + pengajuan & pemindahan.
            # Tab khusus pusat (laba, aturan bonus, blokir, penagihan Jakarta, gaji, pajak) tetap tidak ikut.
            try:
                tab = json.loads(berkas.get("data/kunci.json") or "{}").get("tab") or []
            except ValueError:
                tab = []
            for t in ("piutang_usaha", "pengajuan", "pindah"):   # piutang usaha: Kak Intan 24 Nov 2026
                if t not in tab:
                    tab.append(t)
            # Kak Intan 1 Des 2026: dashboard dipisah ADMIN / SALES / PUSAT. Admin cabang = dashboard cabang lengkap
            # (seperti sebelumnya) + revisi harga pemindahan; halaman cabang (sandi sales) hanya tab TAB_SALES.
            if admin:
                # 14 Des 2026 (Kak Intan, servis kendaraan tahap 2): tab Kesehatan armada ikut di admin cabang, data
                # armada cabangnya saja (bukan halaman sales, bukan halaman tim)
                ar = armada_cabang(cabang)
                if ar:
                    berkas["data/armada.json"] = ar
                    if "armada" not in tab:
                        tab.append("armada")
                berkas["data/kunci.json"] = json.dumps({"cabang": cabang, "tab": tab, "peran": "admin"})
            else:
                kj = {"cabang": cabang, "tab": [t for t in TAB_SALES if t in tab]}
                if induk:
                    peta = LINTAS.get(induk) or {}
                    kj.update(judul=judul, sales_saja=sorted(peta), cab_multi=[cabang.upper()] + sorted({c for m in peta.values() for c in m}))
                berkas["data/kunci.json"] = json.dumps(kj)
        paket = {"dibuat": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "berkas": berkas,
                 "isian": {"url": url, "halaman": "pusat" if aju else induk or web,
                           "kunci": kunci_hal(e["PENGAJUAN_MASTER"], "pusat" if aju else induk or web)} if url else None}   # tim: penyimpan hanya menerima catatan WA (Kode.gs, 24 Nov 2026)
        if gaji:
            paket["gaji"] = gaji
        folder = os.path.join(REPO, web)
        os.makedirs(folder, exist_ok=True)
        hal = kr.replace("<!--MEREK-->", html.escape(merek)).replace("<!--JUDUL-->", html.escape(judul)).replace("<!--HALAMAN-->", isi_dash)
        if True:   # 1 Des 2026: admin cabang ikut tampilan cabang (dulu tampilan lama)
            # Kak Intan 21 Nov 2026: halaman pusat bertema rosegold ceria gaya Accurate (menu modul di kiri) - web/tema_rosegold.js.
            # Hanya lapisan tampilan; halaman cabang/admin tetap tampilan lama.
            assert hal.count("</body>") == 1, "kerangka berubah: </body> tidak ketemu"
            # layar pembuka sudah rosegold sejak detik pertama (skrip tema baru jalan sesudah ~860 KB halaman terbaca)
            assert hal.count("</head>") == 1, "kerangka berubah: </head> tidak ketemu"
            hal = hal.replace("</head>", "<style>" + GAYA_MASUK_PINK + "</style>\n</head>", 1)
            tema = pink(open(os.path.join(REPO, "web", "tema_rosegold.js"), encoding="utf-8").read())
            if tim:
                assert tema.count("PUSAT · PENGAJUAN SALES") == 1, "tema berubah: label pusat tidak ketemu"
                tema = tema.replace("PUSAT · PENGAJUAN SALES", "FOLLOW UP · SEMUA CABANG")
                assert hal.count("Pengajuan sales (uji coba) &middot;") == 1, "kerangka berubah: kaki halaman tidak ketemu"
                hal = hal.replace("Pengajuan sales (uji coba) &middot;", "Pelanggan pasif semua cabang &middot;")
            if aju:
                assert tema.count("PUSAT · PENGAJUAN SALES") == 1, "tema berubah: label pusat tidak ketemu"
                tema = tema.replace("PUSAT · PENGAJUAN SALES", "ADMIN · PENGAJUAN SALES")
                assert hal.count("Pengajuan sales (uji coba) &middot;") == 1, "kerangka berubah: kaki halaman tidak ketemu"
                hal = hal.replace("Pengajuan sales (uji coba) &middot;", "Admin pengajuan sales &middot;")
            if cabang:   # Kak Intan 24 Nov 2026: halaman cabang = tampilan pusat, label cabangnya sendiri
                assert tema.count("PUSAT · PENGAJUAN SALES") == 1, "tema berubah: label pusat tidak ketemu"
                tema = tema.replace("PUSAT · PENGAJUAN SALES", "SALES · MULTI CABANG" if induk else ("ADMIN " if admin else "SALES · ") + html.escape(cabang))
                assert hal.count("Pengajuan sales (uji coba) &middot;") == 1, "kerangka berubah: kaki halaman tidak ketemu"
                hal = hal.replace("Pengajuan sales (uji coba) &middot;", ("Sales Multi Cabang" if induk else ("Admin " if admin else "Sales ") + html.escape(cabang.title())) + " &middot;")
            hal = hal.replace("</body>", "<script>\n" + tema + "\n</script>\n</body>")
        else:
            # Kak Intan 23 Nov 2026: "iya semua halaman dibikin pink juga" - cabang & admin: warna pink, tata letak tetap
            assert hal.count("</head>") == 1, "kerangka berubah: </head> tidak ketemu"
            hal = hal.replace("</head>", "<style>" + GAYA_MASUK_PINK + GAYA_CABANG_PINK + "</style>\n</head>", 1)
        hal = hal.replace("</head>", IKON % ("../", "../") + "</head>", 1)
        open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(hal)
        if (admin or aju) and not TANPA_SANDI and not os.path.exists(W.berkas_sandi(web)):
            raise SystemExit("sandi halaman %s belum dibuat (jangan sampai jatuh ke sandi umum/sales)" % web)
        hasil.append((web, judul, len(berkas), kunci_paket(None if TANPA_SANDI else W.sandi(web), paket, folder)))
    # Kak Intan 1 Des 2026: halaman depan dikelompokkan PUSAT / ADMIN / SALES. Dashboard pajak tidak lagi berdiri
    # sendiri di depan - ia tab di halaman pusat (bersama gaji); folder pajak/ tetap ada sebagai isi bingkai tab itu.
    bangun_pajak()
    li = lambda w, j: '    <li><a href="%s/">%s</a></li>' % (w, html.escape(j))  # noqa: E731
    grup = [("PUSAT - gaji & pajak", [li(w, j) for w, j, _, _ in hasil if w == "pusat"]),
            ("ADMIN", [li(w, j) for w, j, _, _ in hasil if w.startswith("admin-") or w in HALAMAN_AJU or w in HALAMAN_TIM]),
            ("SALES", [li(w, j) for w, j, _, _ in hasil if HALAMAN[w][0] and not w.startswith("admin-")])]
    daftar = "\n".join('    <li class="grup">%s</li>\n' % html.escape(g) + "\n".join(x) for g, x in grup if x)
    open(os.path.join(REPO, "index.html"), "w", encoding="utf-8").write(
        '<!doctype html>\n<html lang="id"><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow">\n'
        # Kak Intan 23 Nov 2026: "ini juga yaa di ganti warna pink ... temanya" - halaman depan dulu gelap
        '<title>Pengajuan Sales</title>\n' + IKON % ("", "") +
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@600;700;800&display=swap">\n'
        '<style>:root{color-scheme:light}'
        'body{margin:0;min-height:100vh;color:#5a2236;font:17px/1.5 "Nunito","Segoe UI",system-ui,sans-serif;'
        'background:radial-gradient(900px 480px at 100% -10%,#ffc9dc 0%,transparent 60%),radial-gradient(800px 480px at -10% 110%,#ffe1ec 0%,transparent 55%),#fff0f5}'
        'main{max-width:520px;margin:9vh auto;padding:0 16px 40px}'
        '.logo{width:64px;height:64px;border-radius:20px;margin:0 auto 14px;display:grid;place-items:center;font-size:32px;'
        'background:linear-gradient(135deg,#e5527f,#f78fb3);box-shadow:0 10px 26px -10px rgba(229,82,127,.8)}'
        'h1{font-size:24px;font-weight:800;letter-spacing:.06em;text-align:center;color:#d63e6f;margin:0 0 22px}'
        'ul{list-style:none;padding:0;margin:0}'
        'li a{display:block;padding:14px 20px;margin:10px 0;border-radius:16px;background:#fff;border:1px solid #f8cadb;color:#5a2236;'
        'text-decoration:none;font-weight:700;letter-spacing:.02em;box-shadow:0 4px 14px -8px rgba(214,62,111,.45);transition:transform .12s,background .12s,color .12s}'
        'li.grup{margin:22px 4px 2px;font-size:12.5px;font-weight:800;letter-spacing:.14em;color:#d63e6f}'
        'li a:hover,li a:focus-visible{background:linear-gradient(135deg,#e5527f,#f78fb3);color:#fff;border-color:transparent;transform:translateY(-1px);outline:none}'
        '</style></head>\n<body><main><div class="logo">\U0001f338</div><h1>Pengajuan Sales</h1>\n  <ul>\n' + daftar +
        '\n  </ul></main></body></html>\n')
    open(os.path.join(REPO, ".nojekyll"), "w").close()
    pasang_ikon()
    for w, j, n, kb in hasil:
        print("%-10s %3d berkas %7d KB terkunci" % (w, n, kb))
    if not url:
        print("CATATAN: PENGAJUAN_APPS_URL belum diisi - halaman terbuka tapi isian belum bisa disimpan.")


# Kak Intan 23 Nov 2026: "iya semua halaman dibikin pink juga" - warna rosegold di tema pusat/pajak dipetakan ke pink
# saat dirakit (berkas tema sumbernya tetap). Warna modul (oranye, ungu, biru, hijau) & status (ok/warn) tidak diubah.
PINK = {
    "b76e79": "d63e6f", "d8a39a": "f48fb1", "efc6b5": "fbc4d6", "f3d1c4": "fcd3e1", "e6a9a0": "f29bb8", "e3b9b1": "f0b5c9",
    "e3a6b4": "ee9fbc", "e3b4ab": "efb1c6", "fdf4f1": "fff0f5", "fbe6e3": "ffe3ee", "f1dcd6": "f8d3e0", "f4c1bd": "f7b3cb",
    "fff7f4": "fff5f9", "fdebe6": "ffe6ef", "fff7f5": "fff5f9", "fff6f2": "fff4f8", "fdeae6": "ffe4ee", "fbe4e0": "fde0ea",
    "f9d0cc": "fbcadb", "f7d6c4": "fbd5e3", "f6e6e2": "fbe6ee", "f0c7c0": "f6c2d4", "efcfc8": "f6cddb", "efcdc6": "f5cbda",
    "ecc9c2": "f3c6d6", "e9cbc4": "f6c5d6", "f6e9e6": "fbe9f0", "f6e3df": "fae2eb", "45292f": "5a2236", "3f2228": "4f1d30",
    "4a2b31": "5c2439", "5b3a40": "6b2a44", "6b3f47": "7a3352", "6e4c52": "7d4a60", "7a4f57": "874c66", "8d6a70": "9a5a72",
    "8d5560": "9b4a68", "a85d69": "c23a68", "c79a9f": "d891ac", "b8959a": "c48aa1", "c77f8a": "ec6d97", "b06571": "d94a7a",
}
PINK_RGB = {"183,110,121": "214,62,111", "176,101,113": "217,74,122", "120,60,70": "140,40,80", "69,41,47": "90,34,54"}


def pink(t):
    for a, b in PINK.items():
        t = re.sub(r"(#|%23)" + a + r"\b", lambda m, b=b: m.group(1) + b, t, flags=re.I)
    for a, b in PINK_RGB.items():
        t = t.replace("rgba(" + a + ",", "rgba(" + b + ",").replace("rgb(" + a + ")", "rgb(" + b + ")")
    return t


# layar masuk pink (semua halaman) + token warna dashboard untuk halaman cabang/admin (tanpa menu modul pusat)
GAYA_MASUK_PINK = ("body{background:#fff0f5!important;color:#5a2236!important}"
                   "#masuk .raksasa{color:#f48fb1;opacity:.6}#masuk h1{color:#d63e6f}#galat{color:#d4405f}#masuk .catatan{color:#9a5a72}"
                   "#masuk button{background:linear-gradient(180deg,#ec6d97,#d94a7a)!important;color:#fff!important;border:0!important;"
                   "box-shadow:0 6px 16px -6px rgba(217,74,122,.7)}"
                   "#masuk input{background:#fff!important;color:#5a2236!important;border:1px solid #f6c5d6!important}"
                   "#masuk input::placeholder{color:#c48aa1!important}#webKaki{color:#9a5a72!important}#webKaki a{color:#d63e6f!important}")
GAYA_CABANG_PINK = (
    ':root,:root[data-theme],:root:not([data-theme="light"]){--bg:#fff0f5!important;--panel:#ffffff!important;'
    "--fg:#5a2236!important;--muted:#9a5a72!important;--line:#f8d3e0!important;--accent:#d63e6f!important;"
    "--accent-soft:#ffe3ee!important;--ok:#2c9a68!important;--warn:#c27a12!important;--bad:#d4405f!important;"
    "--ok-soft:#e1f6ea!important;--warn-soft:#fff1d9!important;--bad-soft:#fde4ea!important;--bar:#f7b3cb!important;"
    "color-scheme:light!important}"
    "body{background:radial-gradient(1100px 480px at 100% -10%,#ffc9dc 0%,transparent 60%),"
    "radial-gradient(900px 480px at -10% 110%,#ffe1ec 0%,transparent 55%),#fff0f5!important;background-attachment:fixed!important}")


# Dashboard Pajak ikut repo ini (Kak Intan 18 Nov 2026: "yang dashboard pajak di tarik ya aku mau edit edit
# digabung sama punya kita"). Sumber halaman & datanya tetap satu: AGEN IT (GIO)\dashboard_pajak, dirakit
# skrip\bangun_web_pajak.py. Yang beda hanya pembungkusnya - sandinya ikut TANPA_SANDI repo ini.
def bangun_pajak():
    sys.path.insert(0, os.path.join(GIO, "skrip"))
    import bangun_web_pajak as P  # noqa: E402
    if not os.path.exists(os.path.join(P.SUMBER, "index.html")):
        print("LEWATI pajak - dashboard_pajak\\index.html tidak ada")
        return False
    kr = P.halaman()
    folder = os.path.join(REPO, "pajak")
    os.makedirs(folder, exist_ok=True)
    # Kak Intan 18 Nov 2026 (siang, menggantikan "kunci semua" pagi itu): tampilan 1, 2, 4 TERBUKA, tampilan 3
    # (SPT Tahunan & laporan keuangan) BERSANDI = sandi tab Gaji (sandi halaman pusat, DPAPI). Kak Intan sudah diberi
    # tahu kepatuhan tiap PT, billing & NTPN, rekap SPT masa jadi terbuka ("iyaa"). data.json = P.data_json:
    # {dibuat, polos: dataset terbuka + status bot, kunci: AES-GCM dataset lk_* & spt_tahunan}.
    # Kak Intan 24 Des 2026: "sandi pusat yg khusus pajak aja" - bagian terkunci tab Pajak punya sandi SENDIRI
    # (DPAPI sandi_web_penjualan_pajak, atur_sandi.py pajak). Selama berkas itu belum ada, tetap sandi halaman pusat.
    khusus = os.path.exists(W.berkas_sandi("pajak"))
    sandi_pajak = W._dpapi(open(W.berkas_sandi("pajak"), "rb").read(), False).decode("utf-8") if khusus else W.sandi("pusat")
    isi = P.data_json(lambda g: W.kunci(sandi_pajak, g), W.ITER)
    json.dump(isi, open(os.path.join(folder, "data.json"), "w", encoding="utf-8"))
    kr = kr.replace("Khusus untuk tim pajak dan pihak yang diberi sandi.",
                    "Laporan keuangan & SPT Tahunan terkunci - " + ("pakai sandi khusus pajak." if khusus else "sandinya sama dengan tab Gaji."), 1)
    if khusus:
        kr = kr.replace("sandi tab Gaji", "sandi khusus pajak")
    # Kak Intan 21 Nov 2026 ("kok yang pajak belum yaa"): halaman pajak ikut tema rosegold pusat - web/tema_rosegold_pajak.css
    assert kr.count("</head>") == 1, "kerangka pajak berubah: </head> tidak ketemu"
    # 22 Des 2026: tata letak gaya dashboard NDS (dashboard_pajak\nds.css + nds.js) TETAP berwarna pink - Kak Intan:
    # "WARNANYA TETEP PINK YAA TEMANYA". Lapisan rosegold->pink di bawah tetap dipakai untuk kartu-kartu lama.
    kr = kr.replace("</head>", '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@500;600;700;800&display=swap">\n<style>\n'
                    + pink(open(os.path.join(REPO, "web", "tema_rosegold_pajak.css"), encoding="utf-8").read()) + "</style>\n</head>", 1)
    kr = kr.replace("</head>", IKON % ("../", "../") + "</head>", 1)
    open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(kr)
    print("%-10s terbuka %d KB, terkunci %d KB" % ("pajak", len(isi["polos"]) // 1024, len(isi["kunci"]["isi"]) // 1024))
    return True


def kirim():
    # satu commit tanpa riwayat + force push (data terkunci ~10 MB per halaman; riwayat tidak dibiarkan membengkak)
    g = lambda *a: subprocess.run(["git", "-C", REPO, *a], check=True)  # noqa: E731
    g("checkout", "-q", "--orphan", "terbit-baru")
    g("add", "-A")
    g("commit", "-q", "-m", "Pengajuan sales web " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    subprocess.run(["git", "-C", REPO, "branch", "-q", "-D", "main"], capture_output=True)
    g("branch", "-q", "-m", "main")
    g("push", "-q", "-f", "origin", "main")
    print("Terkirim ke GitHub.")


if __name__ == "__main__":
    bangun()
    if "--kirim" in sys.argv:
        kirim()
