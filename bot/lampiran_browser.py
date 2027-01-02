"""Antrean foto lampiran pelanggan untuk Chrome BIASA Kak Intan (17 Des 2026: "jangan accurate bot, accurate yg udah
login di browser aja"). Skrip Tampermonkey web\\accurate_lampiran.user.js di tab Accurate SVARNA DIPA mengambil antrean
dari sini, mengunggah lewat sesi tab itu sendiri, lalu melapor. Tidak ada cookie / kunci sesi yang lewat atau disimpan.

Dijalankan sebagai thread di eksekutor_pengajuan.py, hanya 127.0.0.1:8771. Halaman web lain tidak bisa memakainya:
tiap permintaan wajib header X-Gio (tanpa jawaban CORS, browser menolak mengirimnya dari situs lain) dan Host lokal.
Bot Chrome lama (lampiran_accurate.py) tetap cadangan; status "browser" = sedang dikerjakan Chrome biasa.

30 Des 2026 (Kak Intan: "untuk naik limit jika lampiran tidak ada di drive foto toko, maka unduh dari document pelanggan
accurate dan masukkan ke dashboard"): antrean kedua skrip\\log\\antre_ambil_acc.json - tab Accurate MENGUNDUH lampiran
pelanggan (hanya baca) lalu mengirim fotonya ke sini (POST /foto, disimpan di skrip\\log\\ambil_acc\\<id>\\). Hanya diberikan
ke skrip versi 1.1+ (GET /antre?v=2); eksekutor yang meneruskan ke Drive FOTO TOKO + pengajuan (foto_acc).
"""
import datetime, json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import lampiran_accurate as LA

PORT = 8771
DETAK = os.path.join(LA.GIO, "skrip", "log", "lampiran-browser.detak")
BASI = 600          # detik; tab ditutup di tengah jalan -> antrean dilepas lagi
_kunci = threading.Lock()
ANTRE_AMBIL = os.path.join(LA.GIO, "skrip", "log", "antre_ambil_acc.json")
FOLDER_AMBIL = os.path.join(LA.GIO, "skrip", "log", "ambil_acc")
BATAS_AMBIL = 15 * 1024 * 1024


def _kini():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def ambil():
    """satu pekerjaan berikutnya, langsung ditandai supaya tab lain / bot lama tidak mengerjakannya juga"""
    with _kunci:
        daftar, ubah, hasil = LA.baca_antre(), False, None
        for x in daftar:
            if x.get("status") == "browser" and time.time() - x.get("sejak_browser", 0) > BASI:
                x["status"], ubah = "antre", True
        for x in daftar:
            if x.get("status") not in ("antre", "menunggu login") or x.get("coba", 0) >= LA.MAKS_COBA:
                continue
            ubah = True
            try:
                nama = [os.path.basename(LA.path_berkas(b)) for b in x["berkas"]]
            except RuntimeError as e:
                x["coba"] = x.get("coba", 0) + 1
                x.update(status="antre" if x["coba"] < LA.MAKS_COBA else "gagal", galat=str(e)[:300])
                continue
            x.update(status="browser", sejak_browser=time.time())
            hasil = {"id": x["id"], "pelanggan": x["pelanggan"], "berkas": nama}
            break
        if ubah:
            LA.tulis_antre(daftar)
        return hasil


# ---------------- ambil lampiran pelanggan dari Accurate (30 Des 2026) ----------------
def baca_ambil():
    try:
        with open(ANTRE_AMBIL, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def tulis_ambil(daftar):
    os.makedirs(os.path.dirname(ANTRE_AMBIL), exist_ok=True)
    with open(ANTRE_AMBIL + ".tmp", "w", encoding="utf-8") as f:
        json.dump(daftar, f, ensure_ascii=False, indent=1)
    os.replace(ANTRE_AMBIL + ".tmp", ANTRE_AMBIL)


def folder_ambil(iden):
    return os.path.join(FOLDER_AMBIL, re.sub(r"[^\w-]", "_", str(iden))[:80])


def tambah_ambil(pid, pelanggan, pelanggan_id=None):
    """dipanggil eksekutor: satu baris per pengajuan naik limit yang tokonya belum punya lampiran di Drive FOTO TOKO"""
    if not pid or not str(pelanggan or "").strip():
        return False
    with _kunci:
        daftar = baca_ambil()
        if any(x.get("id") == pid for x in daftar):
            return False
        daftar.append({"id": pid, "pelanggan": str(pelanggan).strip(), "pelanggan_id": pelanggan_id or None, "status": "antre", "coba": 0,
                       "berkas": [], "dibuat": _kini()})
        tulis_ambil(daftar)
        return True


def ambil_berikut():
    with _kunci:
        daftar, ubah, hasil = baca_ambil(), False, None
        for x in daftar:
            if x.get("status") == "browser" and time.time() - x.get("sejak_browser", 0) > BASI:
                x["status"], ubah = "antre", True
        for x in daftar:
            if x.get("status") not in ("antre", "menunggu login") or x.get("coba", 0) >= LA.MAKS_COBA:
                continue
            x.update(status="browser", sejak_browser=time.time(), berkas=[])
            hasil, ubah = {"id": x["id"], "mode": "ambil", "pelanggan": x["pelanggan"], "pelanggan_id": x.get("pelanggan_id")}, True
            break
        if ubah:
            tulis_ambil(daftar)
        return hasil


def simpan_foto(iden, n, nama, isi):
    """satu lampiran yang diunduh tab Accurate - hanya untuk pekerjaan ambil yang sedang berjalan"""
    with _kunci:
        daftar = baca_ambil()
        x = next((x for x in daftar if x.get("id") == iden and x.get("status") == "browser"), None)
        if x is None or not isi:
            return False
        dasar = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", str(nama or "lampiran")).strip()[:120] or "lampiran"
        d = folder_ambil(iden)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "%02d %s" % (int(n), dasar))
        with open(p, "wb") as f:
            f.write(isi)
        x["berkas"] = [b for b in x.get("berkas") or [] if b.get("path") != p] + [{"nama": dasar, "path": p, "ukuran": len(isi)}]
        tulis_ambil(daftar)
        return True


def lapor_ambil(q):
    with _kunci:
        daftar = baca_ambil()
        x = next((x for x in daftar if x.get("id") == q.get("id") and x.get("status") == "browser"), None)
        if x is None:
            return False
        x.pop("sejak_browser", None)
        if q.get("ok"):
            x.update(status="selesai", galat=None, selesai=_kini(), jumlah=int(q.get("jumlah") or 0), dilewati=int(q.get("dilewati") or 0))
            LA.catat("AMBIL dari Accurate:", x["pelanggan"], len(x.get("berkas") or []), "foto diunduh,", x["dilewati"], "bukan foto / terlalu besar")
        elif q.get("login"):
            x.update(status="menunggu login", galat="sesi Accurate di Chrome biasa habis")
        else:
            x["coba"] = x.get("coba", 0) + 1
            x.update(status="antre" if x["coba"] < LA.MAKS_COBA else "gagal", galat=str(q.get("galat"))[:300])
            LA.catat("AMBIL dari Accurate GAGAL:", x["pelanggan"], x["galat"])
        tulis_ambil(daftar)
        return True


def tandai_ambil(iden, **isi):
    with _kunci:
        daftar = baca_ambil()
        for x in daftar:
            if x.get("id") == iden:
                x.update(isi)
        tulis_ambil(daftar)


def lapor(q):
    with _kunci:
        daftar = LA.baca_antre()
        x = next((x for x in daftar if x.get("id") == q.get("id") and x.get("status") == "browser"), None)
        if x is None:
            return False
        x.pop("sejak_browser", None)
        if q.get("ok"):
            n = int(q.get("terunggah") or 0)
            x.update(status="selesai", galat=None, selesai=_kini(), terunggah=n, lewat="chrome biasa")
            LA.catat("CHROME BIASA selesai:", x["pelanggan"], n, "terunggah,", int(q.get("dilewati") or 0), "sudah ada")
        elif q.get("login"):
            x.update(status="menunggu login", galat="sesi Accurate di Chrome biasa habis")
            LA.catat("CHROME BIASA: sesi habis -", x["pelanggan"], "menunggu login")
        else:
            x["coba"] = x.get("coba", 0) + 1
            x.update(status="antre" if x["coba"] < LA.MAKS_COBA else "gagal", galat=str(q.get("galat"))[:300])
            LA.catat("CHROME BIASA GAGAL:", x["pelanggan"], x["galat"])
        LA.tulis_antre(daftar)
        return True


class Pelayan(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _kirim(self, kode, isi=b"", tipe="application/json"):
        if not isinstance(isi, bytes):
            isi = json.dumps(isi).encode()
        self.send_response(kode)
        self.send_header("Content-Type", tipe)
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(isi)

    def _sah(self):
        if self.headers.get("X-Gio") == "lampiran" and self.headers.get("Host") == "127.0.0.1:%d" % self.server.server_port:
            return True
        self._kirim(403, {"galat": "ditolak"})
        return False

    def do_GET(self):
        if self.path == "/pasang/accurate_lampiran.user.js":   # halaman pasang Tampermonkey; isinya tidak rahasia
            with open(os.path.join(os.path.dirname(LA.BOT), "web", "accurate_lampiran.user.js"), "rb") as f:
                return self._kirim(200, f.read(), "text/javascript; charset=utf-8")
        if not self._sah():
            return
        u = urlparse(self.path)
        if u.path == "/antre":
            try:   # detak: kapan terakhir tab Accurate Kak Intan tersambung
                with open(DETAK, "w") as f:
                    f.write(_kini())
            except OSError:
                pass
            k = ambil()
            if not k and (parse_qs(u.query).get("v") or [""])[0] >= "2":   # skrip 1.1+: juga mengambil lampiran (30 Des 2026)
                k = ambil_berikut()
            return self._kirim(200, {"kerja": k})
        if u.path == "/berkas":   # hanya berkas milik pekerjaan yang sedang diambil
            q = parse_qs(u.query)
            x = next((x for x in LA.baca_antre() if x.get("id") == q.get("id", [""])[0] and x.get("status") == "browser"), None)
            try:
                p = LA.path_berkas(x["berkas"][int(q["n"][0])])
                tipe = {"png": "image/png", "pdf": "application/pdf", "webp": "image/webp", "heic": "image/heic"}.get(p.rsplit(".", 1)[-1].lower(), "image/jpeg")
                with open(p, "rb") as f:
                    return self._kirim(200, f.read(), tipe)
            except Exception as e:  # noqa: BLE001
                return self._kirim(404, {"galat": str(e)[:200]})
        self._kirim(404, {"galat": "tidak ada"})

    def do_POST(self):
        if not self._sah():
            return
        try:
            u = urlparse(self.path)
            n = int(self.headers.get("Content-Length") or 0)
            if u.path == "/foto":   # 30 Des 2026: lampiran pelanggan yang diunduh tab Accurate (biner)
                if n <= 0 or n > BATAS_AMBIL:
                    return self._kirim(413, {"galat": "ukuran berkas tidak diterima"})
                q = parse_qs(u.query)
                return self._kirim(200, {"ok": simpan_foto(q.get("id", [""])[0], q.get("n", ["0"])[0], q.get("nama", [""])[0], self.rfile.read(n))})
            q = json.loads(self.rfile.read(min(n, 20000)))
            if self.path == "/hasil" and q.get("mode") == "ambil":
                return self._kirim(200, {"ok": lapor_ambil(q)})
            self._kirim(200, {"ok": self.path == "/hasil" and lapor(q)})
        except Exception as e:  # noqa: BLE001
            self._kirim(400, {"galat": str(e)[:200]})


def nyalakan(port=PORT):
    s = ThreadingHTTPServer(("127.0.0.1", port), Pelayan)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s
