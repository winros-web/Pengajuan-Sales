// Pencarian barang / toko yang langsung mengikuti ketikan (Kak Intan 14 Nov 2026: datalist bawaan browser
// lambat & tidak ikut berubah - ketik "7bey" yang muncul masih hasil "5bey").
// Semua <input list="..."> diganti otomatis: saran disaring tiap ketikan, cocok di tengah kode ("5bey" -> AHA5BEY),
// kode yang diawali ketikan tampil paling atas. Panah atas/bawah + Enter, Esc menutup. Nilai input tetap teks biasa,
// jadi kode halaman lain tidak berubah.
(function () {
  const MAKS = 40;
  const norm = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9]/g, "");
  const cache = new Map();
  let kotak = null, aktif = null, pilihan = [], idx = -1;

  function opsi(id) {
    const dl = document.getElementById(id);
    if (!dl) return [];
    const c = cache.get(id);
    if (c && c.n === dl.childElementCount && c.dl === dl) return c.isi;
    const isi = [...dl.options].map((o) => { const v = o.value, l = o.label && o.label !== v ? o.label : (o.text && o.text !== v ? o.text : "");
      return { v, l, nv: norm(v), nl: norm(l) }; });
    cache.set(id, { dl, n: dl.childElementCount, isi });
    return isi;
  }
  function saring(id, q) {
    const n = norm(q), semua = opsi(id);
    if (!n) return semua.slice(0, MAKS);
    const a = [], b = [], c = [];
    for (const o of semua) {
      if (o.nv.startsWith(n)) a.push(o); else if (o.nv.includes(n)) b.push(o); else if (o.nl.includes(n)) c.push(o);
      if (a.length >= MAKS) break;
    }
    return a.concat(b, c).slice(0, MAKS);
  }
  // 17 Des 2026 (Kak Intan, edit kode di Kompen Sharp / Aju Harga): kotak yang sudah terisi kode dulu hanya menampilkan
  // kode itu sendiri, dan salah ketik "tidak ada yang cocok". Sekarang kode yang awalannya sama ikut ditampilkan.
  function mirip(id, q, dulu) {
    const n = norm(q), hasil = dulu.slice(), ada = new Set(hasil);
    for (let p = n.length - 1; p >= 2 && hasil.length < 12; p--) {
      const awal = n.slice(0, p);
      for (const o of opsi(id)) { if (hasil.length >= MAKS) break; if (o.nv.startsWith(awal) && !ada.has(o)) { ada.add(o); hasil.push(o); } }
    }
    return hasil;
  }
  function tutup() { if (kotak) kotak.hidden = true; idx = -1; }
  function pakai(o) {
    if (!aktif || !o) return;
    aktif.value = o.v;
    aktif.dispatchEvent(new Event("input", { bubbles: true }));
    aktif.dispatchEvent(new Event("change", { bubbles: true }));
    tutup();
  }
  function tandai() {
    const baris = [...kotak.querySelectorAll("[role=option]")];
    baris.forEach((d, i) => { d.style.background = i === idx ? "rgba(120,170,220,.28)" : ""; });
    if (idx >= 0 && baris[idx]) baris[idx].scrollIntoView({ block: "nearest" });
  }
  function tampil(inp, buka) {
    if (!kotak) {
      kotak = document.createElement("div");
      kotak.setAttribute("role", "listbox");
      kotak.style.cssText = "position:fixed;z-index:9999;max-height:320px;overflow:auto;background:#1b232b;color:#e6ecf1;" +
        "border:1px solid rgba(255,255,255,.18);border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.45);font-size:14px;padding:4px 0";
      kotak.addEventListener("mousedown", (e) => e.preventDefault());
      document.body.appendChild(kotak);
    }
    aktif = inp;
    pilihan = saring(inp.dataset.daftar, inp.value);
    const n0 = norm(inp.value), tepat = pilihan.filter((o) => o.nv === n0);
    if (n0 && buka && tepat.length) pilihan = mirip(inp.dataset.daftar, inp.value, tepat);   // baru diklik, kode sudah terisi
    let ketMirip = "";
    if (n0 && !pilihan.length) { pilihan = mirip(inp.dataset.daftar, inp.value, []); if (pilihan.length) ketMirip = "tidak ada yang persis, yang mirip:"; }
    kotak.replaceChildren(...pilihan.map((o, i) => {
      const d = document.createElement("div");
      d.setAttribute("role", "option");
      d.style.cssText = "padding:6px 12px;cursor:pointer;line-height:1.25";
      const k = document.createElement("div"); k.textContent = o.v; k.style.fontWeight = "600";
      d.appendChild(k);
      if (o.l) { const s = document.createElement("div"); s.textContent = o.l; s.style.cssText = "font-size:12px;opacity:.75"; d.appendChild(s); }
      d.addEventListener("click", () => pakai(o));
      d.addEventListener("mouseenter", () => { idx = i; tandai(); });
      return d;
    }));
    if (ketMirip) { const d = document.createElement("div"); d.textContent = ketMirip; d.style.cssText = "padding:4px 12px;font-size:12px;opacity:.7"; kotak.insertBefore(d, kotak.firstChild); }
    if (!pilihan.length) { const d = document.createElement("div"); d.textContent = "tidak ada yang cocok"; d.style.cssText = "padding:6px 12px;opacity:.6"; kotak.appendChild(d); }
    const r = inp.getBoundingClientRect();
    kotak.style.left = r.left + "px";
    kotak.style.width = Math.max(r.width, 280) + "px";
    const bawah = window.innerHeight - r.bottom;
    if (bawah < 200 && r.top > bawah) { kotak.style.top = ""; kotak.style.bottom = (window.innerHeight - r.top + 4) + "px"; }
    else { kotak.style.bottom = ""; kotak.style.top = (r.bottom + 4) + "px"; }
    kotak.dataset.buka = buka ? "1" : "0";
    kotak.hidden = false; idx = -1;
  }
  function pasang(inp) {
    if (inp.dataset.daftar) return;
    inp.dataset.daftar = inp.getAttribute("list");
    inp.removeAttribute("list");
    inp.setAttribute("autocomplete", "off");
    inp.addEventListener("input", (e) => { if (e.isTrusted) tampil(inp); });
    inp.addEventListener("focus", () => tampil(inp, true));
    inp.addEventListener("click", () => { if (!kotak || kotak.hidden || aktif !== inp) tampil(inp, true); });
    inp.addEventListener("blur", () => setTimeout(() => { if (aktif === inp) tutup(); }, 150));
    inp.addEventListener("keydown", (e) => {
      if (!kotak || kotak.hidden || aktif !== inp) return;
      if (e.key === "ArrowDown") { idx = Math.min(idx + 1, pilihan.length - 1); tandai(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { idx = Math.max(idx - 1, 0); tandai(); e.preventDefault(); }
      else if (e.key === "Enter" && idx >= 0) { pakai(pilihan[idx]); e.preventDefault(); }
      else if (e.key === "Escape") tutup();
    });
  }
  const pindai = (n) => {
    if (n.nodeType !== 1) return;
    if (n.matches && n.matches("input[list]")) pasang(n);
    if (n.querySelectorAll) n.querySelectorAll("input[list]").forEach(pasang);
  };
  new MutationObserver((ms) => { for (const m of ms) m.addedNodes.forEach(pindai); }).observe(document.documentElement, { childList: true, subtree: true });
  window.addEventListener("scroll", (e) => { if (e.target !== kotak && kotak && !kotak.hidden && aktif) tampil(aktif, kotak.dataset.buka === "1"); }, true);
  window.addEventListener("resize", tutup);
  document.addEventListener("DOMContentLoaded", () => pindai(document.body));
})();
