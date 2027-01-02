import re
"""Unggah foto pengajuan (toko baru, buka blokir, ganti KTP) ke lampiran PELANGGAN di Accurate - Kak Intan 9 Des 2026.

"attachment foto-foto toko baru, buka blokir, ganti ktp ke accurate bisa engga ya mba. habis kesimpen di drive,
upload remote pilih dari drive". API Accurate tidak menyediakan unggah lampiran, jadi dikerjakan lewat layar Accurate
(Playwright + Chrome terpasang, profil KHUSUS bot di %LOCALAPPDATA%\\Gio\\chrome_accurate_lampiran). Berkasnya diambil
dari Drive FOTO TOKO yang tersinkron di G: (hasil arsip_lampiran di eksekutor_pengajuan.py).

Alur layar (dipetakan 9 Des 2026): account.accurate.id/manage -> kartu "SVARNA DIPA" -> ikon cari (search_menu.svg)
-> ubin "Pelanggan" -> tombol daftar (button.module-list-button) -> kotak "Ketik dan [Enter]" -> klik ganda baris
pelanggan -> ikon klip (.icn-navigation-attachment) -> "Dokumen" -> "Nama Dokumen" + "Unggah Dokumen" (kotak pilih
berkas) -> tutup dialog -> simpan (.icn-navigation-save).

Antrean: skrip\\log\\antre_lampiran_acc.json (ditulis eksekutor sesudah pengajuan toko/buka/ktp selesai).
Bot TIDAK pernah mengetik password: kalau sesi profil bot habis, antrean berhenti "menunggu login" dan Kak Intan
menjalankan --login lalu login sendiri.

    pythonw -I bot\\lampiran_accurate.py --login                       buka Chrome bot, Kak Intan login sendiri, tutup jendela
    python  -I bot\\lampiran_accurate.py --uji "NAMA PELANGGAN" berkas... [--kering]
                                                                       satu pelanggan (--kering: berhenti sebelum unggah)
    pythonw -I bot\\lampiran_accurate.py --antre                       kerjakan antrean (dipanggil eksekutor)
Log: skrip\\log\\lampiran-accurate.log
"""
import datetime, json, os, re, sys, time

BOT = os.path.dirname(os.path.abspath(__file__))
GIO = os.path.dirname(os.path.dirname(BOT))
LOG = os.path.join(GIO, "skrip", "log", "lampiran-accurate.log")
ANTRE = os.path.join(GIO, "skrip", "log", "antre_lampiran_acc.json")
KUNCI = os.path.join(GIO, "skrip", "log", "lampiran-accurate.kunci")
PROFIL = os.path.join(os.environ.get("LOCALAPPDATA", r"C:\Users\ai\AppData\Local"), "Gio", "chrome_accurate_lampiran")
FOTO_TOKO = r"G:\Shared drives\AI BERSAMA\MIMINRAN\PENGAJUAN SALES\FOTO TOKO"
DATABASE = "SVARNA DIPA"
MAKS_COBA = 3
BATAS_MB = 10


class BelumLogin(Exception):
    pass


def catat(*a):
    t = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " " + " ".join(str(x) for x in a)
    print(t, flush=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(t + "\n")


def baca_antre():
    try:
        return json.load(open(ANTRE, encoding="utf-8"))
    except (OSError, ValueError):
        return []


def tulis_antre(daftar):
    os.makedirs(os.path.dirname(ANTRE), exist_ok=True)
    with open(ANTRE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(daftar, f, ensure_ascii=False, indent=1)
    os.replace(ANTRE + ".tmp", ANTRE)


def tambah_antre(pid, jenis, pelanggan, berkas):
    """dipanggil eksekutor_pengajuan.py; satu baris per pengajuan (pengajuan yang sama tidak dobel)"""
    berkas = [b for b in berkas if b]
    if not berkas or not pelanggan:
        return False
    daftar = baca_antre()
    if any(x.get("id") == pid for x in daftar):
        return False
    daftar.append({"id": pid, "jenis": jenis, "pelanggan": pelanggan, "berkas": berkas, "status": "antre", "coba": 0,
                   "dibuat": datetime.datetime.now().astimezone().isoformat(timespec="seconds")})
    tulis_antre(daftar)
    return True


# ---------------- layar Accurate ----------------
# 9 Des 2026: Chrome bot dinyalakan TERPISAH dari Python (port debug hanya 127.0.0.1) lalu Python menyambung lewat CDP.
# Dengan begitu bot bisa di-restart/diperbarui tanpa menutup Chrome - sesi login Accurate (cookie sesi) tidak hilang.
PORT = 9333
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def chrome_hidup():
    import urllib.request
    try:
        urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT, timeout=2).read()
        return True
    except Exception:  # noqa: BLE001
        return False


def buka_konteks(pw, tampil=False):
    if not chrome_hidup():
        import subprocess
        os.makedirs(PROFIL, exist_ok=True)
        subprocess.Popen([CHROME, "--remote-debugging-port=%d" % PORT, "--remote-debugging-address=127.0.0.1",
                          "--user-data-dir=" + PROFIL, "--no-first-run", "--no-default-browser-check",
                          "https://account.accurate.id/manage"] + ([] if tampil else ["--window-position=-32000,-32000", "--start-minimized"]),
                         creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        for _ in range(30):
            time.sleep(1)
            if chrome_hidup():
                break
        else:
            raise RuntimeError("Chrome bot tidak menyala")
    return pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % PORT).contexts[0]


def atur_jendela(ctx, tampil):
    """10 Des 2026 (Kak Intan: "kenapa buka chrome baru terus"): sesudah login, jendela Chrome bot dipindah ke luar layar
    (tetap hidup - sesi Accurate hilang kalau Chrome ditutup); sesi habis -> jendela dimunculkan lagi untuk login."""
    try:
        pg = ctx.pages[0] if ctx.pages else None
        if pg is None:
            return
        s = ctx.new_cdp_session(pg)
        wid = s.send("Browser.getWindowForTarget")["windowId"]
        s.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "normal"}})
        if tampil:
            s.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"left": 80, "top": 60, "width": 1280, "height": 860}})
        else:
            s.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"left": -32000, "top": -32000}})
        s.detach()
    except Exception as e:  # noqa: BLE001
        catat("atur jendela:", repr(e)[:200])


def tab_accurate(ctx):
    """tab database Accurate yang masih hidup (mode --layan menjaga satu tab tetap terbuka).
    17 Des 2026: hanya tab database DATABASE - di jendela yang sama pernah terbuka juga tab GEMA SARANA TRANSPORTASI."""
    for t in ctx.pages:
        try:
            if re.search(r"\.accurate\.id/accurate", t.url) and t.title().strip().upper().startswith(DATABASE.upper()) and t.locator("a.element.brand img[src*='search_menu']").count():
                return t
        except Exception:  # noqa: BLE001
            pass
    return None


def sesi_habis(t):
    """17 Des 2026: sesi habis TIDAK terlihat di layar (menu masih tampil), server cuma membalas formulir login SAML ->
    daftar pelanggan kosong dan foto TUNI / TB POJOK HIJAU / CENTRAL ELECTRONIK dianggap "tidak ketemu"."""
    return bool(t.evaluate("""() => fetch(location.origin + '/accurate/', {credentials: 'include'}).then(r => r.text())
      .then(x => /document\\.forms\\[0\\]\\.submit|SAMLRequest/i.test(x)).catch(() => false)"""))


def buka_database(ctx):
    ada = tab_accurate(ctx)
    if ada and sesi_habis(ada):
        catat("sesi Accurate habis (layar masih tampak normal) - perlu login ulang")
        ada.goto("https://account.accurate.id/manage", wait_until="domcontentloaded", timeout=60000)
        ada.wait_for_timeout(3000)
        ada = None
    if ada:
        ada.bring_to_front()
        ada.wait_for_timeout(1000)
        return ada
    # 15 Des 2026: login Accurate menempel per tab -> pakai tab yang daftar usahanya sudah tampil, jangan dimuat ulang
    pg = next((t for t in ctx.pages if "account.accurate.id/manage" in t.url and t.locator("h3.title").count()), None)
    if pg is None:
        pg = next((t for t in ctx.pages if "account.accurate.id" in t.url), None) or (ctx.pages[0] if ctx.pages else ctx.new_page())
        pg.goto("https://account.accurate.id/manage", wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_timeout(3000)
    if "/manage" not in pg.url or pg.locator("input[type=password]:visible").count():
        raise BelumLogin("profil bot belum login Accurate (jalankan --login, Kak Intan login sendiri) - halaman: %s" % pg.url.split("?")[0])
    kartu = pg.locator("h3.title").filter(has_text=re.compile(r"^\s*%s\s*$" % re.escape(DATABASE))).first
    kartu.wait_for(timeout=30000)
    pg.bring_to_front()   # 15 Des 2026: tab di belakang tidak digambar Chrome -> klik menggantung
    try:
        with ctx.expect_page(timeout=15000) as baru:
            kartu.click()
        acc = baru.value
    except Exception:  # noqa: BLE001  (kadang terbuka di tab yang sama)
        acc = pg
    # 15 Des 2026: daftar usaha bisa masih tampil padahal sesi di server sudah habis -> database dilempar ke halaman login
    for _ in range(90):
        if acc.locator("a.element.brand img[src*='search_menu']:visible").count():
            break
        if any(t.locator("input[type=password]:visible").count() for t in ctx.pages if "account.accurate.id" in t.url):
            for t in list(ctx.pages):   # sisakan satu tab login yang bersih
                if t is not pg and "account.accurate.id" in t.url:
                    t.close()
            pg.goto("https://account.accurate.id/", wait_until="domcontentloaded", timeout=60000)
            raise BelumLogin("sesi Accurate habis saat membuka database")
        acc.wait_for_timeout(1000)
    else:
        raise RuntimeError("database %s tidak terbuka dalam 90 detik" % DATABASE)
    acc.wait_for_timeout(2000)
    return acc


def tutup_jendela_lain(acc):
    """tutup kotak cari / dialog yang masih terbuka"""
    for _ in range(3):
        x = acc.locator(".btn-close:visible")
        if not x.count():
            break
        x.first.click()
        acc.wait_for_timeout(500)


def buka_pelanggan(acc, nama):
    tutup_jendela_lain(acc)
    acc.locator("a.element.brand:has(img[src*='search_menu'])").first.click()
    acc.locator("input.input-search-global:visible").first.wait_for(timeout=15000)
    acc.locator(".tile-status span", has_text=re.compile(r"^\s*Pelanggan\s*$")).locator("visible=true").first.click()
    acc.wait_for_timeout(3000)
    cari = acc.locator("input[placeholder='Ketik dan [Enter]']:visible").first
    # 10 Des 2026: tab Pelanggan yang sudah terbuka menampilkan daftar -> tombol daftar justru membuka "Data Baru".
    # Tombol daftar hanya ditekan kalau kotak cari daftar belum kelihatan.
    for _ in range(2):
        if cari.count():
            break
        acc.locator("button.module-list-button:visible").first.click()
        acc.wait_for_timeout(2500)
    cari.wait_for(timeout=30000)
    cari.click()
    cari.fill("")
    cari.press_sequentially(nama, delay=25)
    cari.press("Enter")
    # 10 Des 2026: jendela bot disembunyikan -> Enter kadang tidak menyaring daftar; tombol cari di form yang sama ditekan juga
    try:
        acc.wait_for_timeout(1500)
        cari.locator("xpath=ancestor::form[1]//button[contains(@class,'btn-search')]").first.click(timeout=5000)
    except Exception:  # noqa: BLE001
        pass
    # tunggu grid tersaring: ada sel yang teksnya persis nama pelanggan
    sel = None
    for _ in range(45):
        acc.wait_for_timeout(1000)
        i = acc.evaluate("""(n) => { const c = [...document.querySelectorAll('.slick-cell.l0')].filter(e => e.offsetParent);
            return c.findIndex(e => e.textContent.replace(/\\s+/g, ' ').trim().toUpperCase() === n.toUpperCase()); }""", nama)
        if i >= 0:
            sel = acc.locator(".slick-cell.l0:visible").nth(i)
            break
    if sel is None:
        raise RuntimeError("pelanggan '%s' tidak ketemu di daftar Accurate" % nama)
    sel.dblclick()
    acc.wait_for_timeout(3500)
    # form terbuka: kotak Nama berisi nama pelanggan itu
    ok = acc.evaluate("(n) => [...document.querySelectorAll('input')].some(i => i.offsetParent && i.value.trim().toUpperCase() === n.toUpperCase())", nama)
    if not ok:
        raise RuntimeError("form pelanggan '%s' tidak terbuka" % nama)


def jumlah_lampiran(acc):
    """jumlah baris lampiran di dialog Dokumen Transaksi (tiap baris memuat teks ukuran, mis. "6 KB JPEG File")"""
    return acc.evaluate("""() => { if (![...document.querySelectorAll('.title')].some(x => x.offsetParent && x.textContent.trim() === 'Dokumen Transaksi')) return -1;
      return [...document.querySelectorAll('*')].filter(e => e.offsetParent && e.tagName === 'SPAN' && e.children.length === 0
        && /^\\d+([.,]\\d+)?\\s*(B|KB|MB)$/i.test(e.textContent.trim())).length; }""")


def _nama_lamp(t):
    """nama lampiran tanpa ekstensi, huruf besar, spasi tunggal (admin: "X - TOKO.jpeg", bot: "X - TOKO")"""
    return re.sub(r"\s+", " ", re.sub(r"\.(jpe?g|png|pdf|webp|heic|gif)$", "", str(t or "").strip(), flags=re.I)).upper()[:90]


def nama_lampiran(acc):
    """kumpulan nama lampiran yang sudah ada di dialog Dokumen Transaksi"""
    teks = acc.evaluate("""() => { const x = [...document.querySelectorAll('.title')].find(x => x.offsetParent && x.textContent.trim() === 'Dokumen Transaksi');
      if (!x) return ''; const w = x.closest('.window') || x.parentElement.parentElement; return w.innerText; }""")
    return {_nama_lamp(b) for b in teks.split("\n") if b.strip()}


def unggah(acc, berkas, kering=False):
    acc.locator(".icn-navigation-attachment:visible").first.click()
    acc.wait_for_timeout(800)
    acc.get_by_text(re.compile(r"^\s*Dokumen\s*\*?\s*$")).locator("visible=true").first.click()
    acc.locator(".title", has_text=re.compile(r"^\s*Dokumen Transaksi\s*$")).first.wait_for(timeout=15000)
    acc.wait_for_timeout(2500)   # daftar lampiran selesai dimuat
    awal = jumlah_lampiran(acc)
    catat("  dialog lampiran terbuka, lampiran sekarang:", awal)
    # 15 Des 2026: foto yang sudah diunggah manual oleh admin tidak diunggah lagi (MORAL RENALDI & TOKO AS sempat dobel)
    ada = nama_lampiran(acc)
    if awal > 0 and len(ada) <= 1:
        raise RuntimeError("daftar nama lampiran tidak terbaca - tidak diunggah supaya tidak dobel")
    lewati = [b for b in berkas if _nama_lamp(os.path.basename(b)) in ada]
    if lewati:
        catat("  sudah ada di Accurate, dilewati:", "; ".join(os.path.basename(b) for b in lewati))
        berkas = [b for b in berkas if b not in lewati]
    if not berkas:
        tutup_jendela_lain(acc)
        return 0
    if kering:
        tutup_jendela_lain(acc)
        return 0
    n = 0
    for path in berkas:
        acc.locator("input[placeholder^='Deskripsi Dokumen']:visible").first.fill(os.path.splitext(os.path.basename(path))[0][:90])
        with acc.expect_file_chooser(timeout=15000) as fc:
            acc.locator("button.droparea:visible", has_text="Unggah Dokumen").first.click()
        fc.value.set_files(path)
        # tunggu sampai daftar lampiran bertambah (unggahan selesai)
        for _ in range(60):
            acc.wait_for_timeout(1000)
            if jumlah_lampiran(acc) > awal + n:
                break
        else:
            raise RuntimeError("unggahan %s tidak muncul di daftar lampiran sesudah 60 detik" % os.path.basename(path))
        n += 1
        catat("  terunggah:", os.path.basename(path))
    tutup_jendela_lain(acc)
    simpan = acc.locator(".icn-navigation-save:visible").first
    if "disabled" not in (simpan.get_attribute("class") or ""):
        simpan.click()
        acc.wait_for_timeout(4000)
        galat = acc.locator(".window:visible", has_text=re.compile("gagal|error|tidak dapat", re.I))
        if galat.count():
            raise RuntimeError("Accurate menolak simpan: " + galat.first.inner_text()[:200])
        catat("  pelanggan disimpan")
    else:
        catat("  tombol simpan tidak aktif - lampiran tersimpan langsung oleh dialog")
    return n


def path_berkas(nama):
    p = nama if os.path.isabs(nama) else os.path.join(FOTO_TOKO, nama)
    if not os.path.isfile(p):
        raise RuntimeError("berkas tidak ada: %s" % p)
    if os.path.getsize(p) > BATAS_MB * 1024 * 1024:
        raise RuntimeError("berkas lebih dari %d MB: %s" % (BATAS_MB, os.path.basename(p)))
    return p


# ---------------- mode ----------------
def mode_login():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx = buka_konteks(pw, tampil=True)
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        pg.goto("https://account.accurate.id/manage")
        catat("LOGIN: jendela Chrome bot terbuka - login Accurate, lalu TUTUP jendelanya")
        try:
            while ctx.pages:
                time.sleep(1)
                if not any(not x.is_closed() for x in ctx.pages):
                    break
        except Exception:  # noqa: BLE001
            pass
        try:
            None  # Chrome bot dibiarkan hidup
        except Exception:  # noqa: BLE001
            pass
        catat("LOGIN: jendela ditutup")


def mode_uji(nama, berkas, kering):
    from playwright.sync_api import sync_playwright
    paths = [path_berkas(b) for b in berkas]
    with sync_playwright() as pw:
        ctx = buka_konteks(pw, tampil=True)
        try:
            acc = buka_database(ctx)
            buka_pelanggan(acc, nama)
            n = unggah(acc, paths, kering)
            catat("UJI %s: %s" % (nama, "kering - berhenti sebelum unggah" if kering else "%d berkas terunggah" % n))
        finally:
            None  # Chrome bot dibiarkan hidup


def kerjakan_antre(ctx):
    """kerjakan antrean dengan konteks yang sudah terbuka; BelumLogin diteruskan ke pemanggil"""
    daftar = baca_antre()
    kerja = [x for x in daftar if x.get("status") in ("antre", "menunggu login") and x.get("coba", 0) < MAKS_COBA]
    if not kerja:
        return 0
    try:
        acc = buka_database(ctx)
    except BelumLogin as e:
        ubah = False
        for x in kerja:
            if x.get("status") != "menunggu login":
                x["status"], x["galat"], ubah = "menunggu login", str(e), True
        if ubah:
            tulis_antre(daftar)
            catat("MENUNGGU LOGIN:", e)
        raise
    for x in kerja:
        x["coba"] = x.get("coba", 0) + 1
        try:
            paths = [path_berkas(b) for b in x["berkas"]]
            catat("KERJAKAN", x["id"], x["jenis"], x["pelanggan"], len(paths), "berkas")
            buka_pelanggan(acc, x["pelanggan"])
            n = unggah(acc, paths)
            x.update(status="selesai", galat=None, selesai=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), terunggah=n)
        except Exception as e:  # noqa: BLE001
            x.update(status="antre" if x["coba"] < MAKS_COBA else "gagal", galat=str(e)[:300])
            catat("  GAGAL:", e)
            try:
                tutup_jendela_lain(acc)
            except Exception:  # noqa: BLE001
                pass
        tulis_antre(daftar)
    return len(kerja)


def layan_hidup():
    """pekerja --layan dianggap hidup kalau berkas detaknya diperbarui < 5 menit lalu"""
    if not (os.path.exists(KUNCI) and time.time() - os.path.getmtime(KUNCI) < 300):
        return False
    try:   # kunci basi dari proses yang sudah mati tidak dihitung
        import subprocess
        pid = open(KUNCI).read().strip()
        out = subprocess.run(["tasklist", "/FI", "PID eq %s" % pid, "/NH"], capture_output=True, text=True,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return pid.isdigit() and pid in out
    except Exception:  # noqa: BLE001
        return True


def tunggu(ctx, detik):
    """15 Des 2026: time.sleep membuat Playwright tidak memproses kejadian, jadi alamat tab tetap yang lama dan login
    Kak Intan tidak pernah terbaca. wait_for_timeout tetap memproses kejadian."""
    akhir = time.time() + detik
    try:
        ctx.pages[0].wait_for_timeout(detik * 1000)
    except Exception:  # noqa: BLE001  (tab ditutup selagi menunggu)
        time.sleep(max(0, min(5, akhir - time.time())))


def mode_layan(tampil):
    """9 Des 2026: sesi Accurate hilang kalau Chrome ditutup (cookie sesi) -> Chrome bot dibiarkan TERBUKA (diminimalkan),
    antrean diperiksa tiap menit, tab Accurate disegarkan tiap 20 menit supaya sesinya tidak habis. Sesi habis ->
    jendela yang sama menunggu Kak Intan login lagi."""
    if layan_hidup():
        catat("LAYAN: pekerja lain masih jalan - keluar"); return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx = buka_konteks(pw, tampil=tampil)
        catat("LAYAN mulai (Chrome bot terbuka - JANGAN ditutup; kalau diminta login, login di jendela ini)")
        segar = 0
        tersembunyi = None
        try:
            while True:
                open(KUNCI, "w").write(str(os.getpid()))
                if not ctx.pages:
                    catat("LAYAN: jendela Chrome bot ditutup - berhenti"); break
                try:
                    if tersembunyi is False and not any(re.search(r"account\.accurate\.id/manage|\.accurate\.id/accurate", t.url) for t in ctx.pages):
                        tunggu(ctx, 15); continue    # masih di halaman login - jangan dipindah halaman selagi Kak Intan mengetik
                    if tersembunyi is not True and tab_accurate(ctx) is None:
                        buka_database(ctx)          # BelumLogin -> jendela dimunculkan di bawah
                    if tersembunyi is not True:
                        atur_jendela(ctx, tampil=False); tersembunyi = True
                        catat("LAYAN: sudah login - jendela Chrome bot disembunyikan")
                    kerjakan_antre(ctx)
                    if time.time() - segar > 1200:
                        buka_database(ctx)   # menyegarkan sekaligus memastikan sesi masih ada; habis -> BelumLogin
                        segar = time.time()
                except BelumLogin:
                    pg = next((t for t in ctx.pages if "account.accurate.id" in t.url), None)
                    if pg is None:
                        (ctx.pages[0] if ctx.pages else ctx.new_page()).goto("https://account.accurate.id/")
                    if tersembunyi is not False:
                        atur_jendela(ctx, tampil=True); tersembunyi = False
                        catat("LAYAN: sesi Accurate habis - jendela Chrome bot dimunculkan untuk login")
                except Exception as e:  # noqa: BLE001
                    catat("LAYAN galat:", repr(e)[:300])
                tunggu(ctx, 60)
        finally:
            try:
                None  # Chrome bot dibiarkan hidup
            except Exception:  # noqa: BLE001
                pass
            try:
                os.remove(KUNCI)
            except OSError:
                pass


def mode_antre():
    if os.path.exists(KUNCI) and time.time() - os.path.getmtime(KUNCI) < 3600:
        return   # pekerja lain masih jalan
    open(KUNCI, "w").write(str(os.getpid()))
    try:
        daftar = baca_antre()
        kerja = [x for x in daftar if x.get("status") in ("antre", "menunggu login") and x.get("coba", 0) < MAKS_COBA]
        if not kerja:
            return
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            ctx = buka_konteks(pw)
            try:
                try:
                    acc = buka_database(ctx)
                except BelumLogin as e:
                    for x in kerja:
                        x["status"], x["galat"] = "menunggu login", str(e)
                    tulis_antre(daftar)
                    catat("MENUNGGU LOGIN:", e)
                    return
                for x in kerja:
                    x["coba"] = x.get("coba", 0) + 1
                    try:
                        paths = [path_berkas(b) for b in x["berkas"]]
                        catat("KERJAKAN", x["id"], x["jenis"], x["pelanggan"], len(paths), "berkas")
                        buka_pelanggan(acc, x["pelanggan"])
                        n = unggah(acc, paths)
                        x.update(status="selesai", galat=None, selesai=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), terunggah=n)
                    except Exception as e:  # noqa: BLE001
                        x.update(status="antre" if x["coba"] < MAKS_COBA else "gagal", galat=str(e)[:300])
                        catat("  GAGAL:", e)
                        try:
                            tutup_jendela_lain(acc)
                        except Exception:  # noqa: BLE001
                            pass
                    tulis_antre(daftar)
            finally:
                None  # Chrome bot dibiarkan hidup
    finally:
        try:
            os.remove(KUNCI)
        except OSError:
            pass


if __name__ == "__main__":
    try:
        if "--login" in sys.argv or "--layan" in sys.argv:
            mode_layan(tampil="--login" in sys.argv)
        elif "--uji" in sys.argv:
            i = sys.argv.index("--uji")
            a = [x for x in sys.argv[i + 1:] if not x.startswith("--")]
            mode_uji(a[0], a[1:], "--kering" in sys.argv)
        elif "--antre" in sys.argv:
            mode_antre()
        else:
            print(__doc__)
    except Exception as e:  # noqa: BLE001
        catat("GALAT:", repr(e))
        raise
