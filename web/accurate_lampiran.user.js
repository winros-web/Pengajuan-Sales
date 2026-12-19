// ==UserScript==
// @name         Gio - Foto pengajuan ke Accurate
// @namespace    svarnadipa-gio
// @version      1.0
// @description  Mengunggah foto pengajuan (toko baru, buka blokir, ganti KTP) ke lampiran pelanggan lewat tab Accurate SVARNA DIPA yang sedang terbuka.
// @match        https://*.accurate.id/accurate/*
// @run-at       document-idle
// @noframes
// @grant        GM_xmlhttpRequest
// @grant        unsafeWindow
// @connect      127.0.0.1
// ==/UserScript==
// Dibuat Gio 17 Des 2026 (permintaan Kak Intan). Antrean & fotonya dari bot di PC ini (127.0.0.1:8771, bot\lampiran_browser.py).
// Hanya MENAMBAH lampiran pelanggan; foto yang namanya sudah ada dilewati. Tidak menyentuh layar yang sedang dikerjakan.
(function () {
  "use strict";
  const BOT = "http://127.0.0.1:8771", DATABASE = "SVARNA DIPA", JEDA = 30000;
  const W = typeof unsafeWindow === "undefined" ? window : unsafeWindow;
  class SesiHabis extends Error {}

  const bot = (cara, jalur, isi, tipe) => new Promise((ya, tidak) => GM_xmlhttpRequest({
    method: cara, url: BOT + jalur, data: isi ? JSON.stringify(isi) : undefined, responseType: tipe || "json", timeout: 60000,
    headers: { "X-Gio": "lampiran", "Content-Type": "application/json" },
    onload: (r) => r.status === 200 ? ya(r.response) : tidak(new Error("bot menjawab " + r.status)),
    onerror: () => tidak(new Error("bot tidak menyala")), ontimeout: () => tidak(new Error("bot tidak menjawab")) }));

  function tanda(teks, warna) {
    let k = document.getElementById("gio-lampiran");
    if (!k) {
      k = document.createElement("div"); k.id = "gio-lampiran";
      k.style.cssText = "position:fixed;left:8px;bottom:8px;z-index:99999;padding:6px 10px;border-radius:6px;color:#fff;font:13px sans-serif;pointer-events:none";
      document.body.appendChild(k);
    }
    k.style.background = warna; k.textContent = teks; k.style.display = "block";
    clearTimeout(tanda.t); tanda.t = setTimeout(() => { k.style.display = "none"; }, 15000);
  }

  const rapi = (t) => String(t || "").replace(/\s+/g, " ").trim().toUpperCase();
  const namaLamp = (t) => rapi(String(t || "").trim().replace(/\.(jpe?g|png|pdf|webp|heic|gif)$/i, "")).slice(0, 90);

  async function acc(jalur, isi) {
    const r = await fetch("/accurate/" + jalur, { method: "POST", credentials: "include", redirect: "error",
      headers: { "X-Requested-With": "XMLHttpRequest" }, body: isi }).catch(() => null);
    if (!r) throw new SesiHabis("sesi Accurate habis");
    const t = await r.text();
    if (/document\.forms\[0\]\.submit|SAMLRequest/i.test(t)) throw new SesiHabis("sesi Accurate habis");
    if (!r.ok) throw new Error("Accurate menjawab " + r.status);
    return t;
  }
  const json = (t) => { try { return JSON.parse(t); } catch (e) { throw new Error("jawaban Accurate tidak terbaca"); } };

  async function cariPelanggan(nama) {
    const j = json(await acc("customer/search-customer.do", new URLSearchParams({ _dsi: W.acc._dsi, keywords: nama, resetFilter: "false",
      "sp.pageSize": "100", "sp.start": "0", "sp.limit": "100" })));
    if (!j.s) throw new Error("pencarian pelanggan ditolak Accurate");
    const cocok = (j.d || []).filter((x) => rapi(x.name) === rapi(nama));
    if (cocok.length !== 1) throw new Error(cocok.length ? "ada " + cocok.length + " pelanggan bernama " + nama : "pelanggan " + nama + " tidak ketemu");
    return cocok[0].id;
  }

  async function daftarLampiran(id) {
    const t = await acc("company/attachment.do", new URLSearchParams({ "param.transactionId": id, "param.transactionType": "CST", "param.canPostAttachment": "true", _dsi: W.acc._dsi }));
    const m = t.match(/searchResult:\s*(\[[\s\S]*?\])\s*,\s*theModule:/);
    if (!m) throw new Error("daftar lampiran tidak terbaca");   // jangan menebak kosong: bisa dobel
    return json(m[1]);
  }

  async function unggah(id, nama, blob) {
    const f = new FormData();
    f.append("param.description", nama.replace(/\.[^.]+$/, "").slice(0, 90));
    f.append("param.transactionType", "CST"); f.append("param.transactionId", id); f.append("param.transactionNumber", "");
    f.append("param.theFile", new File([blob], nama, { type: blob.type }));
    const j = json(await acc("company/upload.do?_dsi=" + encodeURIComponent(W.acc._dsi), f));
    if (!j.s) throw new Error("unggahan ditolak: " + JSON.stringify(j.d).slice(0, 150));
  }

  async function kerjakan(k) {
    const id = await cariPelanggan(k.pelanggan);
    const ada = new Set((await daftarLampiran(id)).flatMap((x) => [namaLamp(x.description), namaLamp(x.name)]));
    let n = 0, lewat = 0;
    for (let i = 0; i < k.berkas.length; i++) {
      if (ada.has(namaLamp(k.berkas[i]))) { lewat++; continue; }
      await unggah(id, k.berkas[i], await bot("GET", "/berkas?id=" + encodeURIComponent(k.id) + "&n=" + i, null, "blob"));
      n++;
    }
    if (n) {   // pastikan benar-benar masuk
      const kini = new Set((await daftarLampiran(id)).flatMap((x) => [namaLamp(x.description), namaLamp(x.name)]));
      const kurang = k.berkas.filter((b) => !kini.has(namaLamp(b)));
      if (kurang.length) throw new Error("belum terlihat di Accurate: " + kurang.join(", "));
    }
    return { terunggah: n, dilewati: lewat };
  }

  async function putaran() {
    if (!W.acc || !W.acc._dsi || !document.title.trim().toUpperCase().startsWith(DATABASE)) return;
    let k = null;
    try { k = ((await bot("GET", "/antre")) || {}).kerja; } catch (e) { return; }   // bot mati: diam saja
    if (!k) return;
    try {
      const h = await kerjakan(k);
      await bot("POST", "/hasil", { id: k.id, ok: true, ...h });
      tanda("Gio: foto " + k.pelanggan + " masuk (" + h.terunggah + " baru, " + h.dilewati + " sudah ada)", "#1e7d34");
    } catch (e) {
      await bot("POST", "/hasil", { id: k.id, ok: false, login: e instanceof SesiHabis, galat: e.message }).catch(() => {});
      tanda(e instanceof SesiHabis ? "Gio: login Accurate habis, foto menunggu login" : "Gio: foto " + k.pelanggan + " gagal - " + e.message, "#b3261e");
      if (e instanceof SesiHabis) return "habis";
    }
  }
  (async function ulang() {
    let h; try { h = await putaran(); } catch (e) { console.warn("[gio lampiran]", e); }
    setTimeout(ulang, h === "habis" ? 300000 : W.__gioJeda || JEDA);
  })();
})();
