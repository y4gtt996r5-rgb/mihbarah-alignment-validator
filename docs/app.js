// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Ahmad Fauzan
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const select = selector => document.querySelector(selector);
  const fields = [$("arabic"), $("indonesian")];
  const modes = [$("fileTab"), $("pasteTab")];
  const checks = [$("shift"), $("numbers"), $("terms")];
  const lang = $("language");
  const t = (id, en) => lang.value === "en" ? en : id;
  const pageLength = 12;
  const limit = 10000000;
  let pasting = false;
  let file = null, example = null;
  let worker = null, revision = 0, busy = false;
  let result = null, findings = [], records = new Map();
  let filter = "all", page = 0, error = "";
  const staticLabels = Array.from(document.querySelectorAll("[data-en]"),
    el => [el, el.textContent, el.dataset.en]);

  function node(tag, content, className) {
    const item = document.createElement(tag);
    if (content !== undefined) item.textContent = content;
    if (className) item.className = className;
    return item;
  }

  function lines(value) {
    if (!value) return [];
    return value.replace(/\n+$/, "").split("\n");
  }

  // A user may be editing a draft in one tab while trying an example in the other.
  function active() {
    return pasting ? fields.some(input => input.value) : !!file;
  }

  function updateInput() {
    $("filePanel").hidden = pasting;
    $("pastePanel").hidden = !pasting;
    $("template").hidden = pasting;
    modes.forEach((tab, i) => {
      const selected = Boolean(i) === pasting;
      tab.tabIndex = selected ? 0 : -1;
      tab.setAttribute("aria-selected", String(selected));
    });
    $("fileIcon").setAttribute("href", file ? "#sheet" : "#upload");
    $("fileTitle").textContent = file ? file.name : t("Seret berkas ke sini", "Drop your file here");
    $("fileInfo").textContent = file
      ? file.size < 1000 ? file.size + " B" : (file.size / 1000).toFixed(1) + " KB"
      : t("CSV atau TSV · Maks. 10 MB", "CSV or TSV · Up to 10 MB");
    select("#pick span").textContent = file ? t("Ganti berkas", "Replace file") : t("Pilih berkas", "Choose file");
    $("clear").hidden = !active();
    $("sampleHint").hidden = active();
    $("sampleHint").textContent = pasting ? t("Belum punya teks?", "No text yet?") : t("Belum punya berkas?", "No file yet?");
    $("sample").hidden = pasting && active();
    fields.forEach(input => {
      const count = lines(input.value).length;
      input.nextElementSibling.textContent = count + t(" baris", count === 1 ? " line" : " lines");
    });
    $("run").disabled = busy;
    select("#run span").textContent = busy ? t("Memeriksa…", "Checking…") : t("Periksa terjemahan", "Check translation");
    showError();
  }

  function translate() {
    document.documentElement.lang = lang.value;
    document.title = "Mihbarah · " + t("Validator terjemahan Arab–Indonesia", "Arabic–Indonesian translation checker");
    staticLabels.forEach(([el, id, en]) => { el.textContent = t(id, en); });
    document.querySelectorAll("#guide section").forEach(view => { view.hidden = view.lang !== lang.value; });
    const title = t("Masukan untuk validator web", "Browser validator feedback");
    const body = t("Gunakan contoh buatan. Jangan kirim naskah atau laporan pribadi.\n\nLangkah yang dicoba\n\nHasil yang diharapkan\n\nHasil yang muncul\n\nPeramban dan sistem operasi",
      "Only use invented examples. Keep manuscripts and reports private.\n\nSteps to reproduce\n\nExpected result\n\nActual result\n\nBrowser and operating system");
    // Deliberately never include input, file names, settings or findings in the link.
    $("feedback").href = "https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/issues/new?" +
      new URLSearchParams({title, body});
    updateInput();
    if (result) renderResults();
  }

  function message(raw) {
    const errors = {
      "file": ["Pilih satu berkas CSV atau TSV.", "Choose one CSV or TSV file."],
      "empty": ["Isi teks Arab dan terjemahan Indonesia.", "Enter both Arabic and Indonesian text."],
      "length": ["Jumlah baris berbeda. Sejajarkan kedua teks sebelum memeriksa.", "Line counts differ. Align the two texts before checking."],
      "checks": ["Pilih setidaknya satu jenis pemeriksaan.", "Choose at least one check."],
      "size": ["Ukuran melebihi 10 MB. Bagi teks menjadi beberapa bagian.", "Input exceeds 10 MB. Split the text into smaller parts."],
      "limit": ["Maksimal 25.000 baris data.", "The maximum is 25,000 rows."],
      "read": ["Tidak dapat membaca berkas. Pilih ulang berkas.", "Could not read the file. Select it again."],
      "utf": ["Simpan ulang berkas sebagai CSV atau TSV dalam UTF-8.", "Save the file as UTF-8 CSV or TSV."],
      "jumlah kolom tidak sesuai": ["Jumlah kolom tidak sesuai dengan judul tabel.", "The column count differs from the header."],
      "id kosong atau duplikat": ["ID kosong atau digunakan lebih dari sekali.", "The ID is blank or duplicated."],
      "teks arabic atau indonesian kosong": ["Teks Arab atau Indonesia kosong.", "The Arabic or Indonesian text is empty."],
      "kolom arabic dan indonesian diperlukan": ["Gunakan kolom arabic dan indonesian. Unduh templat CSV untuk melihat contoh.", "Use arabic and indonesian as column names. Download the template for an example."],
      "nama kolom kosong atau duplikat": ["Nama kolom kosong atau berulang.", "Empty or duplicate column name."],
      "tabel tidak memuat baris data": ["Tambahkan baris data di bawah nama kolom.", "Add data rows below the column names."]
    };
    if (Object.hasOwn(errors, raw)) return t(...errors[raw]);
    if (raw.includes("10 MB")) return message("size");
    if (raw.includes("25.000")) return message("limit");
    if (raw.includes("UTF-8")) return message("utf");
    if (raw.includes(".csv")) return message("file");
    if (raw.includes("field larger")) return t("Satu sel melebihi 131.072 karakter.", "A cell exceeds 131,072 characters.");
    const line = raw.match(/^format tabel salah di baris (\d+)/);
    if (line) return t("Periksa tanda kutip dan pemisah pada baris ", "Check the quotation marks and separators at line ") + line[1] + ".";
    return message("read");
  }

  function showError() {
    $("alert").hidden = !error;
    $("alert").textContent = error ? message(error) : "";
  }

  function invalidate() {
    revision++;
    if (worker) worker.terminate();
    worker = null;
    busy = false;
    error = "";
    result = null;
    records.clear();
    findings = [];
    $("results").hidden = true;
    $("findings").replaceChildren();
    updateInput();
  }

  function switchTab(index) {
    if (pasting === Boolean(index)) return;
    pasting = Boolean(index);
    example = null;
    invalidate();
  }
  modes.forEach((tab, i) => {
    tab.onclick = () => switchTab(i);
    tab.onkeydown = event => {
      if (["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) {
        event.preventDefault();
        const index = event.key === "Home" ? 0 : event.key === "End" ? 1 : 1 - i;
        switchTab(index);
        modes[index].focus();
      }
    };
  });
  fields.forEach(field => { field.oninput = () => { example = null; invalidate(); }; });
  checks.forEach(check => { check.onchange = invalidate; });
  $("clear").onclick = () => {
    if (pasting) fields.forEach(field => { field.value = ""; });
    else file = null;
    example = null;
    invalidate();
    (pasting ? fields[0] : $("pick")).focus();
  };

  function choose(files) {
    example = null;
    file = null;
    invalidate();
    if (files.length !== 1 || !/\.(csv|tsv)$/i.test(files[0].name)) error = "file";
    else if (files[0].size > limit) error = "size";
    else file = files[0];
    updateInput();
  }
  $("pick").onclick = () => $("file").click();
  $("file").onchange = event => {
    if (event.target.files.length) choose(event.target.files);
    event.target.value = "";
  };
  for (const type of ["dragover", "drop"]) {
    window.addEventListener(type, event => {
      if (event.dataTransfer.types.includes("Files")) event.preventDefault();
    });
  }
  $("drop").ondragover = event => {
    event.preventDefault();
    $("drop").classList.add("over");
  };
  $("drop").ondragleave = () => $("drop").classList.remove("over");
  $("drop").ondrop = event => {
    event.preventDefault();
    $("drop").classList.remove("over");
    choose(event.dataTransfer.files);
  };

  function exampleRows(corrected) {
    return [
      {id: "001-0001", page: "1", arabic: "قرأت مريم ٣ كتب في المكتبة.",
        indonesian: "Maryam membaca 3 buku di perpustakaan." + (corrected ? "" : " Ia menulis 7 catatan")},
      {id: "001-0002", page: "2", arabic: "وكتبت ٧ ملاحظات في دفترها.",
        indonesian: (corrected ? "Ia menulis 7 catatan " : "") + "di buku tulisnya."}
    ];
  }

  function download(name, text, type) {
    const a = node("a");
    const url = URL.createObjectURL(new Blob([text], {type: type + ";charset=UTF-8"}));
    a.href = url;
    a.download = name;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  $("template").onclick = () => download("mihbarah-template.csv", Mihbarah.csv(exampleRows(true)), "text/csv");

  function csvFromEditors() {
    const [ar, id] = fields.map(field => lines(field.value));
    if (!ar.length || !id.length) throw Error("empty");
    if (ar.length !== id.length) throw Error("length");
    if (ar.length > 25000) throw Error("limit");
    // Preserve leading punctuation. Spreadsheet protection applies only on export.
    const quote = value => '"' + value.replace(/"/g, '""') + '"';
    return "arabic,indonesian\n" + ar.map((s,i) => quote(s) + "," + quote(id[i])).join("\n");
  }

  function audit(input) {
    if (location.protocol === "file:" || !window.Worker) return runAudit(input);
    return new Promise((resolve, reject) => {
      try {
        worker = new Worker("audit.js");
        worker.onmessage = ({data}) => data.error ? reject(new Error(data.error)) : resolve(data.result);
        worker.onerror = event => {
          event.preventDefault();
          runAudit(input).then(resolve, reject);
        };
        worker.postMessage(input);
      } catch {
        runAudit(input).then(resolve, reject);
      }
    });
  }

  async function run() {
    invalidate();
    const current = revision;
    try {
      if (!checks.some(check => check.checked)) throw Error("checks");
      if (!pasting && !file) {
        $("file").click();
        error = "file";
        showError();
        return;
      }
      const input = {file: pasting ? null : file, text: pasting ? csvFromEditors() : "",
        shift: $("shift").checked, numbers: $("numbers").checked, terms: $("terms").checked};
      busy = true;
      updateInput();
      const data = await audit(input);
      if (current !== revision) return;
      const {records: all, ...report} = data;
      result = report;
      records = new Map(all.filter(Boolean).map(row => [row.id, row]));
      buildFindings();
      filter = "all";
      page = 0;
      renderResults();
      $("results").focus({preventScroll: true});
      $("results").scrollIntoView({block: "start"});
    } catch (e) {
      if (current !== revision) return;
      error = e.message || "read";
      showError();
      $("alert").scrollIntoView({block: "nearest"});
    } finally {
      if (current === revision) {
        if (worker) worker.terminate();
        worker = null;
        busy = false;
        updateInput();
      }
    }
  }
  $("run").onclick = run;

  function loadExample(corrected) {
    const rows = exampleRows(corrected);
    example = corrected ? "corrected" : "shifted";
    if (pasting) {
      fields.forEach(field => { field.value = rows.map(row => row[field.id]).join("\n"); });
    } else {
      file = new File([Mihbarah.csv(rows)], example + ".csv", {type: "text/csv"});
    }
    run();
  }
  $("sample").onclick = () => loadExample(false);
  select("#compare button").onclick = () => loadExample(example !== "corrected");
  $("help").onclick = () => {
    $("tryGuide").hidden = !!active();
    $("guide").showModal();
  };
  $("dismiss").onclick = () => $("guide").close();
  $("tryGuide").onclick = () => { $("guide").close(); loadExample(false); };
  $("guide").onclick = event => {
    if (event.target !== $("guide")) return;
    const r = event.target.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) event.target.close();
  };

  function buildFindings() {
    findings = result.struktur.map(item => ({
      kind:"structure", index:Number(item.lokasi.slice(4)), signal:item.pesan, ids:[]
    }));
    for (const b of result.batas) {
      if (b.status !== "TINJAU") continue;
      findings.push({kind:"shift", index:records.get(b.kiri).index, signal:b.sinyal, ids:[b.kiri,b.kanan]});
    }
    for (const m of result.makna) {
      findings.push({kind:m.indikasi.startsWith("angka ") ? "numbers" : "terms",
        index:records.get(m.id).index, signal:m.indikasi, ids:[m.id]});
    }
    findings.sort((a,b) => a.index - b.index);
  }

  function explain(signal) {
    const moved = signal.match(/^(angka|kata) (←|→) (.+)$/u);
    if (moved) {
      const kind = moved[1] === "angka" ? t("Angka", "Number") : t("Istilah", "Term");
      const direction = moved[2] === "←" ? t("lebih awal", "early") : t("lebih lambat", "late");
      return kind + " " + moved[3] + t(" muncul satu baris ", " appears one row ") + direction + ".";
    }
    if (signal.startsWith("angka kurang: ")) return t("Angka yang kurang dalam terjemahan", "Missing from the translation") + " · " + signal.slice(14);
    if (signal.startsWith("angka berlebih: ")) return t("Angka tambahan dalam terjemahan", "Extra in the translation") + " · " + signal.slice(16);
    if (signal === "akhir kalimat berbeda") return t("Akhir kalimat mungkin tidak sejajar.", "The sentence endings may not align.");
    if (signal === "batas kutipan") return t("Periksa letak akhir kutipan.", "Check where the quotation ends.");
    if (signal === "markup") return t("Teks mungkin mengandung tag.", "The text may contain markup.");
    const term = signal.replace(/^(nama|makna|padanan) /, "");
    return t("Periksa padanan", "Check this translation") + " · " + term;
  }

  function preview(row, signal) {
    const part = node("div", undefined, "review");
    const info = t("Baris ", "Row ") + row.index + (row.page ? t(" · Halaman ", " · Page ") + row.page : "") + " · ID " + row.id;
    part.append(node("small", info));
    const digits = new Set(signal.split(" | ").filter(s => s.startsWith("angka "))
      .flatMap(s => s.replace(/ \(×\d+\)/g, "").match(/\d+/g) || []));
    for (const [key,language] of [["arabic","ar"],["indonesian","id"]]) {
      const p = node("p", undefined, "excerpt");
      p.dir = language === "ar" ? "rtl" : "ltr";
      p.lang = language;
      const text = row[key];
      let cursor = 0;
      if (digits.size) {
        for (const match of text.matchAll(/[0-9٠-٩۰-۹]+/gu)) {
          const value = match[0].replace(/[٠-٩۰-۹]/gu, d => d.charCodeAt(0) % 16).replace(/^0+(?=\d)/, "");
          if (!digits.has(value)) continue;
          p.append(text.slice(cursor, match.index), node("mark", match[0]));
          cursor = match.index + match[0].length;
          if (p.childElementCount >= 100) break;
        }
      }
      p.append(text.slice(cursor));
      part.append(p);
    }
    return part;
  }

  function showRow(item) {
    const el = node("details");
    const summary = node("summary");
    const label = item.kind === "structure" ? message(item.signal) : item.signal.split(" | ").map(explain).join(" ");
    summary.append(node("span", label));
    const range = item.ids.length === 2 ? item.index + "–" + (item.index + 1) : String(item.index);
    summary.append(node("small", t("Baris ", "Row ") + range + " · " + category(item.kind)));
    el.append(summary);
    if (!item.ids.length) {
      el.append(node("p", t("Perbaiki baris data ini di sumber lalu periksa kembali. Baris judul tidak dihitung.",
        "Fix this data row in the source, then check again. The header does not count as a data row."), "review"));
    }
    item.ids.forEach(id => el.append(preview(records.get(id), item.signal)));
    return el;
  }

  function category(kind) {
    const labels = {all:t("Semua","All"), structure:t("Struktur","Structure"), shift:t("Pergeseran","Shifts"),
      numbers:t("Angka","Numbers"), terms:t("Istilah","Terms")};
    return labels[kind];
  }

  function renderResults() {
    $("results").hidden = false;
    const count = records.size;
    $("totals").textContent = count + t(" pasangan valid", count === 1 ? " valid pair" : " valid pairs") +
      " · " + findings.length + t(" temuan", findings.length === 1 ? " finding" : " findings");
    $("compare").hidden = !example;
    const corrected = example === "corrected";
    select("#compare span").textContent = corrected ? t("Contoh setelah diperbaiki", "Corrected example") : t("Contoh dengan pergeseran", "Shifted example");
    select("#compare button").textContent = corrected ? t("Lihat contoh awal", "View original") : t("Lihat setelah diperbaiki", "View correction");
    $("filters").replaceChildren();
    for (const kind of ["all","structure","shift","numbers","terms"]) {
      const n = kind === "all" ? findings.length : findings.filter(item => item.kind === kind).length;
      if (!n) continue;
      const tab = node("button", category(kind) + " · " + n);
      tab.setAttribute("aria-pressed", String(kind === filter));
      tab.onclick = () => { filter = kind; page = 0; renderResults(); select('#filters [aria-pressed="true"]').focus(); };
      $("filters").append(tab);
    }
    $("filters").hidden = !findings.length;
    const visible = findings.filter(item => filter === "all" || item.kind === filter);
    const entries = visible.slice(page * pageLength, (page + 1) * pageLength).map(showRow);
    if (!entries.length) {
      entries.push(node("p", t("Tidak ada temuan pada pemeriksaan yang dipilih.", "No findings for the selected checks."), "empty"));
      if (corrected) {
        for (const row of records.values()) entries.push(preview(row, "angka 7"));
      }
    } else if (example || entries.length === 1) entries[0].open = true;
    if (!result.batas.length && $("shift").checked) {
      entries.unshift(node("small", t("Perbandingan antarbaris memerlukan dua baris valid yang bersebelahan.",
        "Shift checks need at least two adjacent valid rows.")));
    }
    $("findings").replaceChildren(...entries);
    const total = Math.ceil(visible.length / pageLength);
    $("pagination").hidden = total < 2;
    $("prev").disabled = !page;
    $("next").disabled = page + 1 >= total;
    select("#pagination span").textContent = (page + 1) + " / " + total;
  }
  function step(delta) {
    page += delta;
    renderResults();
    $("filters").scrollIntoView({block:"start"});
  }
  $("prev").onclick = () => step(-1);
  $("next").onclick = () => step(1);

  $("exportCsv").onclick = () => {
    const groups = {structure:"struktur",shift:"pergeseran",numbers:"angka",terms:"istilah"};
    const rows = findings.map(item => ({
      baris: item.index, id: item.ids[0] || "", id_berikutnya: item.ids[1] || "",
      jenis: groups[item.kind], status: item.kind === "structure" ? "ERROR" : "TINJAU", sinyal: item.signal
    }));
    if (!rows.length) rows.push({baris:"",id:"",id_berikutnya:"",jenis:"",status:"TANPA_SINYAL",sinyal:""});
    download("mihbarah-temuan.csv", Mihbarah.csv(rows), "text/csv");
  };
  $("exportJson").onclick = () => download("mihbarah-hasil.json", JSON.stringify(result, null, 2), "application/json");
  lang.onchange = translate;
  translate();
})();
