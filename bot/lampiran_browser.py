"""Antrean foto lampiran pelanggan untuk Chrome BIASA Kak Intan (17 Des 2026: "jangan accurate bot, accurate yg udah
login di browser aja"). Skrip Tampermonkey web\\accurate_lampiran.user.js di tab Accurate SVARNA DIPA mengambil antrean
dari sini, mengunggah lewat sesi tab itu sendiri, lalu melapor. Tidak ada cookie / kunci sesi yang lewat atau disimpan.

Dijalankan sebagai thread di eksekutor_pengajuan.py, hanya 127.0.0.1:8771. Halaman web lain tidak bisa memakainya:
tiap permintaan wajib header X-Gio (tanpa jawaban CORS, browser menolak mengirimnya dari situs lain) dan Host lokal.
Bot Chrome lama (lampiran_accurate.py) tetap cadangan; status "browser" = sedang dikerjakan Chrome biasa.
"""
import datetime, json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import lampiran_accurate as LA

PORT = 8771
DETAK = os.path.join(LA.GIO, "skrip", "log", "lampiran-browser.detak")
BASI = 600          # detik; tab ditutup di tengah jalan -> antrean dilepas lagi
_kunci = threading.Lock()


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
            return self._kirim(200, {"kerja": ambil()})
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
            q = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 20000)))
            self._kirim(200, {"ok": self.path == "/hasil" and lapor(q)})
        except Exception as e:  # noqa: BLE001
            self._kirim(400, {"galat": str(e)[:200]})


def nyalakan(port=PORT):
    s = ThreadingHTTPServer(("127.0.0.1", port), Pelayan)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s
