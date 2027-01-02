  // ---------- Kompensasi pemasok - TAMPILAN Pusat Kerja Usopp, ANGKA mesin Gio ----------
  // Kak Intan 10 Des 2026: "yg dashboard kita dibuat persis kaya gitu aja" (http://100.109.22.117:8771/#rekap),
  // pilihan "Tampilan Usopp, angka Gio". Data: data/kompen.json kunci "v2" dari skrip/dashboard_kompen_v2.py
  // (dijalankan bot kompen tiap merek, langkah 6). Hanya melihat - tidak ada tombol tulis.
  // Versi lama (kartu status + audit): web/kompen.js.bak-2026-12-10-usopp.
  const KP_CSS = `
#kp-usopp{color:#45292f;font-size:14px}
#kp-usopp *{box-sizing:border-box}
#kp-usopp .kp-top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:4px 0 14px}
#kp-usopp .kp-eyebrow{letter-spacing:.14em;font-weight:600;color:#8d6a70;font-size:13px;text-transform:uppercase}
#kp-usopp .kp-pill{display:inline-flex;align-items:center;gap:7px;padding:7px 13px;border-radius:999px;background:#e1f6ea;color:#2c9a68;font-size:13px;font-weight:600}
#kp-usopp .kp-pill:before{content:"";width:7px;height:7px;border-radius:50%;background:#b76e79}
#kp-usopp h2.kp-h1{font-size:30px;margin:6px 0 4px;color:#45292f}
#kp-usopp .kp-sub{color:#8d6a70;margin:0 0 16px}
#kp-usopp .pk-module-tabs{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 18px;padding:4px;border:1px solid #f1dcd6;border-radius:12px;background:#fdf4f1}
#kp-usopp .pk-module-tabs button{flex:1 1 150px;min-height:44px;padding:9px 14px;border:0;border-radius:9px;background:transparent;color:#6b4249;font:inherit;font-weight:650;cursor:pointer}
#kp-usopp .pk-module-tabs button[aria-current="page"]{background:#b76e79;color:#fff;box-shadow:0 2px 6px #45292f25}
#kp-usopp .kp-filter{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;margin:0 0 14px}
#kp-usopp .kp-filter>label{flex:1 1 170px}
#kp-usopp .kp-filter label{display:flex;flex-direction:column;gap:6px;font-size:12.5px;color:#8d6a70}
#kp-usopp .kp-filter select,#kp-usopp .kp-filter input{height:42px;padding:0 12px;border:1px solid #f1dcd6;border-radius:9px;background:#fff;color:#45292f;font:inherit}
#kp-usopp .pk-button{display:inline-flex;align-items:center;justify-content:center;gap:6px;padding:10px 15px;border:1px solid #efd2cc;border-radius:9px;background:#fff;color:#a35a66;font:inherit;text-decoration:none;cursor:pointer}
#kp-usopp .pk-button.primary{background:#b76e79;color:#fff;border-color:#b76e79;height:42px}
#kp-usopp .pk-button.mini{padding:6px 10px;font-size:12.5px}
#kp-usopp .pk-note{padding:13px 16px;background:#fdf0ee;color:#6b4249;border-radius:9px;margin:12px 0;font-size:13px;overflow-wrap:anywhere}
#kp-usopp .panel{min-width:0;padding:18px;background:#fff;border:1px solid #f1dcd6;border-radius:16px;margin:0 0 16px}
#kp-usopp .panel>h3{font-size:24px;margin:2px 0 14px;color:#45292f}
#kp-usopp details.panel>summary{cursor:pointer;font-size:16px;font-weight:500;color:#45292f}
#kp-usopp .pk-scroll{max-width:100%;overflow-x:auto}
#kp-usopp .pk-table{width:100%;border-collapse:collapse;font-size:13px;color:#45292f;min-width:650px}
#kp-usopp .pk-table th{text-align:left;background:#fbe6e3;color:#8d6a70;font-weight:500;padding:12px;white-space:nowrap;position:static}
#kp-usopp .pk-table td{padding:13px 12px;border-bottom:1px solid #f6e7e3;max-width:350px;overflow-wrap:anywhere;vertical-align:top;background:#fff}
#kp-usopp .pk-table .num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
#kp-usopp .pk-table tr.kp-total td{font-weight:700}
#kp-usopp .pk-table button.link,#kp-usopp button.kp-prog{border:1px solid #efd2cc;border-radius:9px;background:#fff;font:inherit;text-align:left;color:#a35a66;cursor:pointer;padding:8px 14px}
#kp-usopp .pk-hutang-summary td.num strong{color:#b76e79}
#kp-usopp .pk-hutang-summary button.link{white-space:nowrap}
#kp-usopp .pk-toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0;justify-content:space-between}
#kp-usopp .pk-rekap-column-filters input{width:100%;min-width:110px;height:34px;padding:0 9px;border:1px solid #f1dcd6;border-radius:7px;font:inherit;font-size:12.5px}
#kp-usopp .pk-matrix td{min-width:120px}
#kp-usopp .pk-matrix td:nth-child(4){min-width:240px}
#kp-usopp .pk-rekap-cell summary{cursor:pointer;white-space:nowrap}
#kp-usopp .pk-rekap-cell[open]{min-width:340px;padding:8px 10px;border:1px solid #f1dcd6;border-radius:8px;background:#fffafa}
#kp-usopp .pk-facts{display:grid;grid-template-columns:minmax(110px,1fr) minmax(0,2fr);gap:8px 10px;margin:12px 0}
#kp-usopp .pk-facts dt{color:#8d6a70}
#kp-usopp .pk-facts dd{margin:0;overflow-wrap:anywhere}
#kp-usopp .pk-small{font-size:12px;color:#8d6a70}
#kp-usopp .pk-empty{padding:30px;text-align:center;color:#8d6a70}
#kp-usopp .pk-kompen-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:0 0 18px}
#kp-usopp .pk-kompen-card{display:flex;flex-direction:column;align-items:flex-start;justify-content:space-between;gap:10px;min-height:100px;padding:16px;border:1px solid #f1dcd6;border-radius:12px;background:#fff;color:#6b4249;text-align:left;font:inherit;cursor:pointer}
#kp-usopp .pk-kompen-card strong{font-size:16px;line-height:1.3}
#kp-usopp .pk-kompen-card span{font-size:12px;color:#8d6a70}
#kp-usopp .pk-kompen-card[aria-pressed="true"]{border-color:#b76e79;background:#fbe6e3;box-shadow:inset 0 0 0 1px #b76e79}
#kp-usopp .pk-kompen-status{display:inline-block;margin:2px 4px 2px 0;padding:5px 8px;border-radius:7px;font-size:11px;font-weight:700;line-height:1.3;background:#f6ecea;color:#6b4249;white-space:normal}
#kp-usopp .pk-kompen-status.good{background:#e1f6ea;color:#2c9a68}
#kp-usopp .pk-kompen-status.warning{background:#fff4dd;color:#795713}
#kp-usopp .pk-kompen-status.danger{background:#fff0ee;color:#8b3425}
#kp-usopp .pk-kompen-status-detail{margin-top:7px;max-width:480px;font-size:12px;color:#6b4249}
#kp-usopp .pk-kompen-status-detail summary{cursor:pointer;color:#b76e79;font-weight:650}
#kp-usopp .pk-kompen-status-detail[open]{padding:8px 10px;border:1px solid #f1dcd6;border-radius:8px;background:#fffafa}
#kp-usopp .kp-paging{display:flex;gap:8px;align-items:center;margin:8px 0}
#kp-usopp a{color:#a35a66}
`;
  const kpE = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const kpNf = new Intl.NumberFormat("id-ID", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const kpRp = (v) => v == null || v === "" || isNaN(+v) ? "—" : "Rp " + kpNf.format(+v);
  const kpNum = (v) => `<span class="num">${kpE(kpRp(v))}</span>`;
  const kpBtn = (label, act, val, cls) => `<button type="button" class="${cls || "link"}" data-kp="${kpE(act)}" data-v="${kpE(val ?? "")}">${kpE(label)}</button>`;
  const kpNote = (t) => `<div class="pk-note">${kpE(t)}</div>`;
  const kpFacts = (rows) => `<dl class="pk-facts">${rows.filter((r) => r).map(([k, v]) => `<dt>${kpE(k)}</dt><dd>${v == null ? "—" : v}</dd>`).join("")}</dl>`;
  const kpTable = (head, rows, cls, numCols) => {
    const nc = new Set(numCols || []);
    return `<div class="pk-scroll"><table class="pk-table ${cls || ""}"><thead><tr>${head.map((h, i) => `<th${nc.has(i) ? ' class="num"' : ""}>${kpE(h)}</th>`).join("")}</tr></thead><tbody>${rows.length ? rows.map((r) => `<tr${r._cls ? ` class="${r._cls}"` : ""}>${r.map((c, i) => `<td${nc.has(i) ? ' class="num"' : ""}>${c}</td>`).join("")}</tr>`).join("") : `<tr><td colspan="${head.length}"><div class="pk-empty">Tidak ada data.</div></td></tr>`}</tbody></table></div>`;
  };
  const kpBadge = (label, tone) => `<span class="pk-kompen-status ${tone || "neutral"}">${kpE(label)}</span>`;
  const kpPer = (r) => !r.bulan_awal ? (r.periode || "—") : r.bulan_akhir && r.bulan_akhir !== r.bulan_awal
    ? `${r.bulan_awal.slice(0, 4)} / ${r.bulan_awal.slice(5)}${r.bulan_akhir.slice(0, 4) === r.bulan_awal.slice(0, 4) ? "–" + r.bulan_akhir.slice(5) : " – " + r.bulan_akhir.slice(0, 4) + " / " + r.bulan_akhir.slice(5)}`
    : `${r.bulan_awal.slice(0, 4)} / ${r.bulan_awal.slice(5)}`;
  const kpBulanCocok = (r, b) => {
    if (!b) return true;
    if (!r.bulan_awal) return false;
    const t = String(S.kp.tahun) + "-" + String(b).padStart(2, "0");
    return t >= r.bulan_awal && t <= (r.bulan_akhir || r.bulan_awal);
  };
  const KP_KU = { CAIR: "Cair" };
  const KP_ST = { "COCOK": ["Cocok", "good"], "BELUM TERBIT": ["Belum terbit", "warning"], "HAK > TERIMA (cek tagih)": ["Hak > terima · tagih", "danger"],
    "TERIMA > HAK (cek spek)": ["Terima > hak · cek spek", "warning"], "TIDAK BISA DIHITUNG": ["Menunggu surat / data", "neutral"] };

  function kpSel(id, label, opsi, nilai) {
    return `<label>${kpE(label)}<select data-kpf="${id}">${opsi.map(([v, t]) => `<option value="${kpE(v)}"${String(v) === String(nilai ?? "") ? " selected" : ""}>${kpE(t)}</option>`).join("")}</select></label>`;
  }
  function kpFilter(V, opts) {
    const f = S.kp.draf;
    const tahun = [...new Set(V.baris.map((r) => r.tahun).concat(V.program.map((p) => p.tahun)).filter(Boolean))].sort();
    const sup = [...new Set(V.baris.map((r) => r.supplier))].sort();
    const BL = ["Januari","Februari","Maret","April","Mei","Juni","Juli","Agustus","September","Oktober","November","Desember"];
    return `<div class="kp-filter">` +
      kpSel("tahun", "Tahun", tahun.map((t) => [t, t]), f.tahun) +
      kpSel("bulan", opts.bulanLabel || "Bulan", [["", "Semua bulan"], ...BL.map((b, i) => [String(i + 1), b])], f.bulan) +
      kpSel("sup", "Pemasok", [["", "Semua pemasok"], ...sup.map((s) => [s, s])], f.sup) +
      (opts.nilai ? kpSel("nilai", "Tampilkan nilai", [["belum_cair", "Belum cair"], ["cair", "Cair"]], f.nilai) : `<label>Cari program<input type="search" data-kpf="q" value="${kpE(f.q || "")}" placeholder="Nama atau kode program"></label>`) +
      `<button type="button" class="pk-button primary" data-kp="terapkan">Tampilkan</button></div>`;
  }

  // ---- Rekap Kompen (hutang pemasok) ----
  function kpCell(r, c, cab) {
    if (!c) return "—";
    const mode = S.kp.nilai, key = r.id + "|" + cab;
    const label = c.hak_belum_dihitung ? "Menunggu surat" : mode === "cair" ? (c.cair ? kpRp(c.cair) : "—") : (c.belum_cair > 0 ? kpRp(c.belum_cair) : "—");
    const st = KP_ST[c.status] || [c.status || "—", "neutral"];
    const lj = c.lajur || {};
    return `<details class="pk-rekap-cell" data-kpopen="${kpE(key)}"${S.kp.buka.has(key) ? " open" : ""}><summary><strong>${kpE(label)}</strong></summary>` +
      kpFacts([["Hak", c.hak == null ? "Belum dihitung" : kpE(kpRp(c.hak))], ["Belum cair (A + B + C)", c.belum_cair == null ? "Belum dihitung" : kpE(kpRp(c.belum_cair))],
        ["Cair · dokumen terima Accurate", kpE(kpRp(c.cair))], ["Lebih bayar", kpE(kpRp(c.lebih_bayar || 0))], ["Status mesin", kpBadge(st[0], st[1])],
        ["Periode berjalan", c.periode_berjalan ? "Ya" : "Tidak"], c.cabang_asal && c.cabang_asal.toUpperCase() !== cab ? ["Cabang asal", kpE(c.cabang_asal)] : null,
        ["Penjelasan", kpE(c.penjelasan || "—")], c.hasil_akhir_kak_intan ? ["Hasil akhir Kak Intan", kpE(typeof c.hasil_akhir_kak_intan === "object" ? JSON.stringify(c.hasil_akhir_kak_intan) : c.hasil_akhir_kak_intan)] : null]) +
      kpTable(["Rincian belum cair", "Nilai"], ["A", "B", "C", "D"].map((k) => [kpE(k + " · " + (k === "B" && c.lajur_alasan === "B1" ? "Lewat jadwal" : (S.kpV.label_lajur[k] || k))), kpNum(lj[k] || 0)]), "", [1]) +
      kpTable(["Nomor KU", "Status", "Tanggal", "Neto", "Keterangan"], (c.ku || []).map((k) => [kpE(k.nomor), kpE(KP_KU[k.status] || k.status), kpE(k.tanggal || "—"), kpNum(k.neto), kpE(k.catatan || "")]), "", [3]) +
      `</details>`;
  }
  function kpRingkas(V, rowsTahun) {
    const baru = (s) => ({ supplier: s, belum_cair: 0, A: 0, B: 0, C: 0, D: 0, cair: 0, hak: 0, luar: 0 });
    const per = {};
    rowsTahun.forEach((r) => {
      const x = per[r.supplier] ||= baru(r.supplier);
      if (r.menunggu_surat) { x.D++; return; }
      x.belum_cair += r.total.belum_cair; x.A += r.total.lajur.A; x.B += r.total.lajur.B; x.C += r.total.lajur.C; x.cair += r.total.cair; x.hak += r.total.hak;
    });
    (V.ku_luar_program || []).filter((k) => (!S.kp.sup || k.supplier === S.kp.sup) && (!k.tanggal || String(k.tanggal).slice(-4) === String(S.kp.tahun))).forEach((k) => { (per[k.supplier] ||= baru(k.supplier)).luar += k.neto || 0; });
    const list = Object.values(per).sort((a, b) => a.supplier.localeCompare(b.supplier));
    const all = list.reduce((a, x) => { for (const k of ["belum_cair", "A", "B", "C", "D", "cair", "hak", "luar"]) a[k] += x[k]; return a; }, baru("Semua pemasok"));
    const vals = (x) => [`<strong>${kpE(kpRp(x.belum_cair))}</strong>`, kpE(kpRp(x.A)), kpE(kpRp(x.B)), kpE(kpRp(x.C)), kpE(x.D ? x.D + " program" : "—"), kpE(kpRp(x.cair)), kpE(kpRp(x.luar))];
    const rows = list.map((x) => [kpBtn(x.supplier, "sup", x.supplier, "link"), ...vals(x)]);
    const tot = [kpBtn("Semua pemasok", "sup", "", "link"), ...vals(all)]; tot._cls = "kp-total"; rows.push(tot);
    return `<section class="panel"><h3>Hutang pemasok (belum dicairkan)</h3>` +
      kpTable(["Pemasok", "Belum cair", "Belum waktunya", "Lewat jadwal / selisih", "Siap ditagih", "Menunggu surat (terpisah)", "Sudah cair (Accurate)", "KU di luar program"], rows, "pk-hutang-summary", [1, 2, 3, 4, 5, 6, 7]) +
      kpNote("Ringkasan ini mengikuti tahun dan pemasok saja. Filter bulan dan kolom hanya berlaku pada rincian di bawahnya; Menunggu surat dan KU di luar program tidak ditambahkan ke Belum cair.") + `</section>`;
  }
  const kpCsvSel = (v) => { let s = String(v ?? ""); if (/^[\s]*[=+@\-]/.test(s)) s = "'" + s; return '"' + s.replace(/"/g, '""') + '"'; };
  const kpCsv = (rows) => "﻿" + rows.map((r) => r.map(kpCsvSel).join(",")).join("\r\n");
  function kpPaket(rows) {
    const sup = S.kp.sup;
    if (!sup) return "";
    const g = { "TAGIH ke pemasok": [], "TUNGGU pemasok memotong/membayar": [], "PERIKSA internal": [] };
    for (const r of rows.filter((r) => r.supplier === sup)) for (const [cab, c] of Object.entries(r.cabang)) {
      const lj = c.lajur || {}, add = (k, alasan, nilai) => g[k].push({ r, cab, c, alasan, nilai });
      if (c.hak_belum_dihitung) { add("PERIKSA internal", "D · Menunggu surat / data", null); continue; }
      if (lj.C > 0) add("TAGIH ke pemasok", "C · Kurang bayar (hak > diterima)", lj.C);
      if (lj.B > 0) add("TAGIH ke pemasok", "B · Lewat jadwal, belum terbit", lj.B);
      if (lj.A > 0) add("TUNGGU pemasok memotong/membayar", "A · Belum waktunya", lj.A);
      if (c.lebih_bayar > 0 && /TERIMA > HAK/.test(c.status || "")) add("PERIKSA internal", "Lebih bayar · cek spek", c.lebih_bayar);
    }
    const csv = [["Kelompok", "Pemasok", "Program", "Periode", "Cabang", "Alasan", "Nilai", "Hak", "Cair", "Nomor KU", "Penjelasan"]];
    const html = Object.entries(g).map(([nama, list]) => {
      list.forEach((x) => csv.push([nama, sup, x.r.program, kpPer(x.r), x.cab, x.alasan, x.nilai ?? "", x.c.hak ?? "", x.c.cair ?? "", (x.c.ku || []).map((k) => k.nomor).join(" · "), x.c.penjelasan || ""]));
      const tot = list.reduce((a, x) => a + (x.nilai || 0), 0);
      return `<section class="panel"><h3>${kpE(nama)} <span class="pk-small">${list.length} baris · ${kpE(kpRp(tot))}</span></h3>` + kpTable(["Program / periode", "Cabang", "Nilai / dasar", "Nomor KU", "Penjelasan"],
        list.map((x) => [kpBtn(x.r.program, "prog", x.r.program_id, "kp-prog") + "<br>" + kpE(kpPer(x.r)), kpE(x.cab), (x.nilai == null ? "—" : kpNum(x.nilai)) + "<br>" + kpE(x.alasan),
          kpE((x.c.ku || []).map((k) => k.nomor).join(" · ") || "—"), kpE(x.c.penjelasan || "")]), "", []) + `</section>`;
    }).join("");
    return `<section class="panel"><h3>Paket tagih ${kpE(sup)}</h3>` + kpNote("Mengikuti pemasok, tahun, dan bulan yang dipilih; filter kolom hanya untuk matriks. Nilai memakai basis hak bruto mesin. Baris adalah tindak lanjut dan tidak dijumlahkan menjadi total hutang.") +
      `<a class="pk-button primary" download="${kpE("paket-tagih-" + sup + "-" + S.kp.tahun + (S.kp.bulan ? "-" + S.kp.bulan : "") + ".csv")}" href="${kpE("data:text/csv;charset=utf-8," + encodeURIComponent(kpCsv(csv)))}">Unduh daftar tagih (CSV)</a></section>` + html;
  }
  function kpRekap(V) {
    const F = S.kp;
    const rowsTahun = V.baris.filter((r) => String(r.tahun) === String(F.tahun) && (!F.sup || r.supplier === F.sup));
    const rowsBulan = rowsTahun.filter((r) => kpBulanCocok(r, F.bulan));
    const rows = rowsBulan.filter((r) => F.semua || (F.nilai === "cair" ? r.total.cair > 0 : r.total.belum_cair > 0));
    const cabs = [...new Set(rows.flatMap((r) => Object.keys(r.cabang)))].sort((a, b) => a.localeCompare(b, "id"));
    const cols = ["Pemasok", "Bulan", "Jenis kompen", "Program", ...cabs];
    const head = `<tr>${cols.map((h) => `<th>${kpE(h)}</th>`).join("")}</tr><tr class="pk-rekap-column-filters">${cols.map((h, i) => `<th><input type="search" data-kpcol="${i}" data-kpkey="${kpE(h)}" placeholder="Filter ${kpE(h)}" value="${kpE(F.kol[h] || "")}" autocomplete="off"></th>`).join("")}</tr>`;
    const body = rows.map((r) => `<tr data-kprow>${[kpE(r.supplier), kpE(kpPer(r)), kpE(r.kelompok), kpBtn(r.program, "prog", r.program_id, "kp-prog"), ...cabs.map((c) => kpCell(r, r.cabang[c], c))].map((c) => `<td>${c}</td>`).join("")}</tr>`).join("");
    const luar = (V.ku_luar_program || []).filter((k) => (!F.sup || k.supplier === F.sup) && (!F.bulan || Number(String(k.tanggal || "").slice(3, 5)) === Number(F.bulan)));
    const csv = [["Pemasok", "Periode", "Jenis kompen", "Program", "Kode program", "Cabang", "Hak", "Cair", "Belum cair", "A Belum waktunya", "B Lewat jadwal", "C Siap ditagih", "Lebih bayar", "Status mesin", "Nomor KU", "Penjelasan"]];
    rows.forEach((r) => Object.entries(r.cabang).forEach(([cab, c]) => csv.push([r.supplier, kpPer(r), r.kelompok, r.program, r.program_id, cab, c.hak ?? "", c.cair ?? "", c.belum_cair ?? "", c.lajur.A, c.lajur.B, c.lajur.C, c.lebih_bayar || 0, c.status, (c.ku || []).map((k) => k.nomor).join(" · "), c.penjelasan || ""])));
    const ex = Object.entries(V.excel_merek || {}).map(([b, x]) => [b, kpE(x.nama) + (x.dibuat ? ` <span class="pk-small">· dibuat ${kpE(x.dibuat)}</span>` : "")]);
    return kpNote("Belum cair mencakup A + B + C. Menunggu surat (D) terpisah. Klik angka untuk rincian KU dan Klaim.") +
      kpRingkas(V, rowsTahun) + kpPaket(rowsBulan) +
      `<details class="panel" open><summary>KU terbit, di luar program (belum dipetakan)</summary>${kpNote("Dokumen terima Accurate ini belum terkait program dan tidak masuk angka pada matriks.")}` +
      kpTable(["Pemasok", "Nomor", "Tanggal", "Cabang", "Neto", "Status", "Catatan"], luar.map((x) => [kpE(x.supplier), kpE(x.nomor), kpE(x.tanggal), kpE(x.cabang), kpNum(x.neto), kpE(KP_KU[x.status] || x.status), kpE(x.catatan || "")]), "", [4]) + `</details>` +
      `<section class="panel"><h3>Rekap Kompen</h3>${kpBtn(F.semua ? "Hanya program dengan angka" : "Tampilkan semua program", "semua", "", "pk-button")}` +
      `<div class="pk-toolbar">${kpBtn("Reset filter kolom", "resetkol", "", "pk-button")}<span id="kp-count" role="status" aria-live="polite"></span></div>` +
      kpNote("Filter kolom mencari isi rincian, termasuk nomor KU dan tanggal.") +
      `<div class="pk-scroll"><table id="kp-matrix" class="pk-table pk-matrix"><thead>${head}</thead><tbody>${body}<tr data-kpempty${rows.length ? " hidden" : ""}><td colspan="${cols.length}"><div class="pk-empty">Tidak ada baris yang cocok dengan filter.</div></td></tr></tbody></table></div></section>` +
      `<details class="panel"><summary>Aturan & unduhan</summary>${kpFacts(V.aturan.map(([k, v]) => [k, kpE(v)]))}` +
      `<a class="pk-button" download="${kpE("rekap-kompen-" + F.tahun + (F.sup ? "-" + F.sup : "") + (F.bulan ? "-" + F.bulan : "") + ".csv")}" href="${kpE("data:text/csv;charset=utf-8," + encodeURIComponent(kpCsv(csv)))}">Unduh rekap (CSV)</a>` +
      (ex.length ? `<h4>Excel PERHITUNGAN KOMPENSASI di Drive (KOMPENSASI 2026)</h4>` + kpFacts(ex) : "") +
      kpNote("CSV mengikuti pemasok dan periode; filter kolom hanya menyaring tampilan.") + `</details>`;
  }
  function kpTerapkanKolom(sec) {
    const m = sec.querySelector("#kp-matrix"); if (!m) return;
    const nz = (v) => String(v || "").normalize("NFKC").toLocaleLowerCase("id-ID").replace(/\s+/g, " ").trim();
    const aktif = [...m.querySelectorAll("[data-kpcol]")].map((i) => ({ i: +i.dataset.kpcol, v: nz(i.value) })).filter((x) => x.v);
    const rows = [...m.querySelectorAll("[data-kprow]")]; let n = 0;
    rows.forEach((r) => { r.hidden = !aktif.every((x) => nz(r.cells[x.i]?.textContent).includes(x.v)); if (!r.hidden) n++; });
    const kos = m.querySelector("[data-kpempty]"); if (kos) kos.hidden = n > 0;
    const c = sec.querySelector("#kp-count"); if (c) c.textContent = `${n} dari ${rows.length} baris ditampilkan${aktif.length ? " · " + aktif.length + " filter kolom aktif" : ""}`;
  }

  // ---- Program ----
  function kpProgram(V) {
    const F = S.kp;
    const semua = V.program.filter((p) => (!p.tahun || String(p.tahun) === String(F.tahun)));
    const per = {};
    for (const p of semua) { const x = per[p.supplier] ||= { n: 0, hak: 0, cair: 0 }; x.n++; x.hak += p.hak || 0; x.cair += p.cair || 0; }
    const all = Object.values(per).reduce((a, x) => ({ n: a.n + x.n, hak: a.hak + x.hak, cair: a.cair + x.cair }), { n: 0, hak: 0, cair: 0 });
    const kartuHtml = `<div class="pk-kompen-cards" role="group" aria-label="Pilih pemasok kompen">` + [["", "Semua pemasok", all], ...Object.keys(per).sort().map((s) => [s, s, per[s]])].map(([v, l, x]) =>
      `<button type="button" class="pk-kompen-card" data-kp="sup" data-v="${kpE(v)}" aria-pressed="${String(F.sup) === v}"><strong>${kpE(l)}</strong><span>${String(F.sup) === v ? `${x.n} program · diterima di Accurate ${kpE(kpRp(x.cair))}<br>Hak hitungan mesin ${kpE(kpRp(x.hak))}` : "Pilih untuk melihat"}</span></button>`).join("") + `</div>`;
    const ql = String(F.q || "").toLocaleLowerCase();
    const pilih = semua.filter((p) => (!F.sup || p.supplier === F.sup) && kpBulanCocok(p, F.bulan) && (!ql || [p.program, p.program_id, p.jenis, p.kelompok].join(" ").toLocaleLowerCase().includes(ql)));
    const n = { tercatat: semua.length, hasil: semua.filter((p) => p.ada_hasil).length, tampil: semua.filter((p) => p.tampil).length, belum: semua.filter((p) => p.analisis[0] === "Belum bisa dihitung").length };
    const UK = +(F.baris || 10), hal = Math.min(F.hal || 0, Math.max(0, Math.ceil(pilih.length / UK) - 1)), isi = pilih.slice(hal * UK, hal * UK + UK);
    const rows = isi.map((p) => {
      const st = Object.entries(p.status_hitung || {}).map(([k, v]) => [k, String(v) + " baris"]);
      const det = `<details class="pk-kompen-status-detail"><summary>Rincian status</summary>${kpFacts([["Jenis", kpE(p.jenis || "—")], ["No. dokumen", kpE(p.no_dok || "—")], ["PPh", kpE(p.pph || "—")], ["Cara terima", kpE(p.cara_terima || "—")], ...st.map(([k, v]) => [k, kpE(v)]), p.catatan ? ["Catatan", kpE(p.catatan)] : null])}</details>`;
      const bl = p.bulan_awal ? (() => { const a = p.bulan_awal, b = p.bulan_akhir || a, nb = (+b.slice(0, 4) - +a.slice(0, 4)) * 12 + (+b.slice(5) - +a.slice(5)) + 1; return `${nb} bulan · ${a}${b !== a ? " – " + b : ""}`; })() : (p.ada_hasil ? "Belum terpetakan" : "Belum dihitung");
      const surat = (p.surat || []).map((s) => s.url ? `<a href="${kpE(s.url)}" target="_blank" rel="noopener noreferrer">${kpE(s.nama)}</a>` : `<span class="pk-small">${kpE(s.nama)}</span>`).join("<br>") || "—";
      return [(p.ada_hasil ? kpBtn(p.program, "prog", p.program_id, "kp-prog") : kpE(p.program)) + det, kpE(p.supplier), kpE(bl),
        p.tampil ? kpBadge("Tampil", "good") : p.ada_hasil ? kpBadge("Belum dicocokkan", "warning") : kpBadge("Belum dihitung", "warning"),
        kpBadge(p.analisis[0], p.analisis[1]), p.ada_ku ? kpBadge("Accurate · neto", "good") : kpBadge("Belum ada KU di hasil", "neutral"), surat];
    });
    const jmlHal = Math.ceil(pilih.length / UK);
    const barisSel = `<label class="pk-small" style="display:inline-flex;gap:6px;align-items:center">Baris <select data-kpbaris>${[10, 25, 50, 100].map((n) => `<option${n === UK ? " selected" : ""}>${n}</option>`).join("")}</select></label>`;
    const paging = pilih.length > UK ? `<div class="kp-paging">${hal > 0 ? kpBtn("← Sebelumnya", "hal", hal - 1, "pk-button mini") : ""}<span class="pk-small">Halaman ${hal + 1} dari ${jmlHal} · ${pilih.length} program</span>${(hal + 1) * UK < pilih.length ? kpBtn("Berikutnya →", "hal", hal + 1, "pk-button mini") : ""}${barisSel}</div>` : `<p class="pk-small">${pilih.length} program</p>`;
    return kartuHtml + kpFilter(V, { bulanLabel: "Bulan" }) + kpNote(`Seluruh pemasok ${F.tahun}: ${n.tercatat} program tercatat · ${n.hasil} punya hasil hitung · ${n.tampil} sudah dicocokkan dengan dokumen terima · ${n.belum} belum bisa dihitung (surat/data belum lengkap). Status analisis berasal dari hasil hitung mesin; sumber KU dibaca terpisah dari status analisis.`) +
      `<details class="panel"><summary>Arti tanda</summary>${kpNote("Integrasi: Tampil = program sudah dicocokkan hak vs dokumen terima Accurate dan muncul di Rekap Kompen. Analisis: Teruji = semua baris bisa dihitung mesin; Hitung manual = nilai ditetapkan pabrik; Belum bisa dihitung = surat/data belum lengkap. Sumber KU: Accurate · neto = sudah ada dokumen terima. Pilih Rincian status untuk melihat jenis, dokumen, dan jumlah baris per status.")}</details>` +
      paging + `<section class="panel"><h3>${kpE(F.sup ? "Program " + F.sup : "Semua program kompen")}</h3>` + kpTable(["Program kompen", "Pemasok", "Periode", "Integrasi", "Analisis program", "Sumber KU", "Surat program"], rows, "", []) + `</section>` + paging;
  }

  // ---- Analisis satu program ----
  function kpAnalisis(V, pid) {
    const p = V.program.find((x) => x.program_id === pid) || { program: pid, program_id: pid };
    const br = V.baris.filter((r) => r.program_id === pid);
    const hasil = (V.rinci || {})[pid] || [];
    const surat = (p.surat || []).map((s) => s.url ? `<a href="${kpE(s.url)}" target="_blank" rel="noopener noreferrer">${kpE(s.nama)}</a>` : kpE(s.nama)).join("<br>") || "—";
    const kal = [];
    br.forEach((r) => Object.entries(r.cabang).forEach(([cab, c]) => { const st = KP_ST[c.status] || [c.status, "neutral"]; kal.push([kpE(kpPer(r)), kpE(cab), kpNum(c.hak), kpNum(c.cair), kpNum(c.belum_cair), kpNum(c.lebih_bayar || 0), kpBadge(st[0], st[1]), kpE((c.ku || []).map((k) => k.nomor + (k.neto != null ? " (" + kpRp(k.neto) + ")" : "")).join(" · ") || "—"), kpE(c.penjelasan || "")]); }));
    const rh = hasil.map((h) => [kpE(h.cabang), kpE(h.bulan ?? "—"), kpNum(h.dpp), kpE(h.qty ?? "—"), kpE(h.target ?? "—") + (h.ukur_target ? `<br><span class="pk-small">${kpE(h.ukur_target)}</span>` : ""), kpE(h.tercapai == null ? "—" : h.tercapai ? "Ya" : "Tidak"), kpNum(h.hak), kpE(h.status), kpE(h.catatan || "")]);
    const sumH = hasil.reduce((a, h) => a + (+h.hak || 0), 0);
    return `<p>${kpBtn("← Kembali", "kembali", "", "pk-button")}</p><section class="panel"><h3>${kpE(p.program)}</h3>` +
      kpFacts([["Kode program", kpE(p.program_id)], ["Pemasok", kpE(p.supplier || "—")], ["Jenis", kpE(p.jenis || "—")], ["Jenis kompen", kpE(p.kelompok || "—")],
        ["Periode", kpE(p.bulan_awal ? p.bulan_awal + (p.bulan_akhir && p.bulan_akhir !== p.bulan_awal ? " – " + p.bulan_akhir : "") : "—")], ["No. dokumen", kpE(p.no_dok || "—")],
        ["PPh", kpE(p.pph || "—")], ["Cara terima", kpE(p.cara_terima || "—")], ["Hak hitungan mesin", kpE(kpRp(sumH))], ["Diterima (Accurate)", kpE(kpRp(p.cair))],
        ["Analisis", kpBadge((p.analisis || ["Belum dinilai"])[0], (p.analisis || [])[1])], ["Surat program", surat], p.catatan ? ["Catatan", kpE(p.catatan)] : null]) + `</section>` +
      `<section class="panel"><h3>Hak vs diterima per cabang</h3>` + kpTable(["Periode", "Cabang", "Hak", "Cair", "Belum cair", "Lebih bayar", "Status", "Nomor KU", "Penjelasan"], kal, "", [2, 3, 4, 5]) + `</section>` +
      `<section class="panel"><h3>Rincian hitung mesin</h3>` + kpTable(["Cabang", "Bulan", "DPP", "Qty", "Target", "Tercapai", "Hak", "Status", "Catatan"], rh, "", [2, 6]) + `</section>`;
  }

  // 10 Des 2026 (Kak Intan: "rekap kompen terus program ada dua"): dua menu terpisah di modul Kompensasi
  function pKompenProg(sec) { return pKompen(sec, "program"); }
  async function pKompen(sec, mode) {
    const K = await muatLain("kompen").catch(() => null);
    const V = K && K.v2;
    if (!V) { sec.innerHTML = `<div class="msg">Data kompensasi belum ada - jalankan skrip\\dashboard_kompen_v2.py lalu bangun ulang halaman.</div>`; return; }
    S.kpV = V;
    if (!document.getElementById("kp-usopp-css")) { const st = document.createElement("style"); st.id = "kp-usopp-css"; st.textContent = KP_CSS; document.head.appendChild(st); }
    if (!S.kp) {
      const th = String(new Date().getFullYear());
      const ada = [...new Set(V.baris.map((r) => String(r.tahun)))].sort();
      S.kp = { view: "rekap", tahun: ada.includes(th) ? th : ada[ada.length - 1], bulan: "", sup: "", nilai: "belum_cair", q: "", semua: false, kol: {}, buka: new Set(), prog: null, hal: 0 };
    }
    const F = S.kp;
    const viewBaru = mode === "program" ? "program" : "rekap";
    if (F.view !== viewBaru) { F.view = viewBaru; F.prog = null; F.hal = 0; }
    F.draf = { tahun: F.tahun, bulan: F.bulan, sup: F.sup, nilai: F.nilai, q: F.q };
    const tab = (v, t) => `<button type="button" data-kp="view" data-v="${v}"${F.view === v && !F.prog ? ' aria-current="page"' : ""}>${t}</button>`;
    let isi;
    if (F.prog) isi = kpAnalisis(V, F.prog);
    else if (F.view === "program") isi = kpProgram(V);
    else isi = kpFilter(V, { nilai: true, bulanLabel: "Bulan (hanya rincian, bukan ringkasan)" }) + kpRekap(V);
    sec.innerHTML = `<div id="kp-usopp"><div class="kp-top"><span class="kp-eyebrow">Pusat kerja · Svarna Dipa</span><span class="kp-pill">Data sumber · baca saja</span></div>` +
      `<h2 class="kp-h1">${F.view === "program" && !F.prog ? "Program Kompen" : "Rekap Kompen"}</h2><p class="kp-sub">Telusuri angka dan dokumen pembentuknya.</p>` +
      `<nav class="pk-module-tabs" aria-label="Bagian Kompen">${tab("rekap", "Rekap Kompen")}${tab("program", "Program")}</nav>` + isi +
      `<div class="pk-note">Sumber: ${kpE(V.sumber)} · data Accurate per ${kpE(V.data_accurate_per)} · disusun ${kpE(V.dibuat)}. Tangerang → Jakarta; Gresik → Surabaya; Kaltim → Samarinda. Cabang asal tetap tersedia pada rincian.</div></div>`;
    kpTerapkanKolom(sec);
    if (sec._kpPasang) return;
    sec._kpPasang = true;
    sec.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-kp]"); if (!b || !sec.contains(b)) return;
      const a = b.dataset.kp, v = b.dataset.v, F = S.kp;
      if (a === "view") { F.prog = null; F.hal = 0; S.page = v === "program" ? "kompenprog" : "kompen"; try { history.replaceState(null, "", "#" + S.page); } catch (e) {} }
      else if (a === "terapkan") { Object.assign(F, F.draf); F.hal = 0; }
      else if (a === "sup") { F.sup = v; F.hal = 0; }
      else if (a === "semua") F.semua = !F.semua;
      else if (a === "resetkol") { F.kol = {}; sec.querySelectorAll("[data-kpcol]").forEach((i) => (i.value = "")); kpTerapkanKolom(sec); return; }
      else if (a === "prog") { F.prog = v; window.scrollTo(0, 0); }
      else if (a === "kembali") F.prog = null;
      else if (a === "hal") F.hal = +v;
      else return;
      render();
    });
    sec.addEventListener("change", (ev) => { if (ev.target.matches("[data-kpbaris]")) { S.kp.baris = +ev.target.value; S.kp.hal = 0; render(); return; } const s = ev.target.closest("[data-kpf]"); if (s) S.kp.draf[s.dataset.kpf] = s.value; });
    sec.addEventListener("input", (ev) => {
      const t = ev.target;
      if (t.matches("[data-kpcol]")) { S.kp.kol[t.dataset.kpkey] = t.value; kpTerapkanKolom(sec); }
      else if (t.matches("[data-kpf]")) S.kp.draf[t.dataset.kpf] = t.value;
    });
    sec.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && ev.target.matches("[data-kpf]")) { Object.assign(S.kp, S.kp.draf); render(); } });
    sec.addEventListener("toggle", (ev) => { const d = ev.target; if (d.dataset && d.dataset.kpopen) { if (d.open) S.kp.buka.add(d.dataset.kpopen); else S.kp.buka.delete(d.dataset.kpopen); } }, true);
  }
