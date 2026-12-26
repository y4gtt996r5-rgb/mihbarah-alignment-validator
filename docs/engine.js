// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Ahmad Fauzan
// Standalone browser equivalent of the table checks in parallel_text.py and validasi.py.
(() => {
  "use strict";

  const maxRows = 25000;
  const maxField = 131072; // Python csv.field_size_limit()
  const whitespace = /[\p{White_Space}\x1c-\x1f]/u;

  function strip(s) {
    let start = 0, end = s.length;
    while (start < end && whitespace.test(s[start])) start++;
    while (end > start && whitespace.test(s[end - 1])) end--;
    return s.slice(start, end);
  }

  // Parse records lazily. A quoted cell can include CR, LF or CRLF verbatim.
  function* table(text, delimiter) {
    let pos = text.startsWith("\uFEFF") ? 1 : 0;
    let line = 1;
    function fail(reason) {
      throw new Error("format tabel salah di baris " + line + ": " + reason);
    }
    function newline() {
      if (text[pos++] === "\r" && text[pos] === "\n") pos++;
      if (pos < text.length) line++;
    }

    while (pos < text.length) {
      const fields = [];
      if (text[pos] === "\r" || text[pos] === "\n") {
        newline();
        yield fields;
        continue;
      }
      while (true) {
        const quoted = text[pos] === '"';
        if (quoted) pos++;
        const start = pos;
        while (pos < text.length) {
          const c = text[pos];
          if (quoted && c === '"') {
            if (text[pos + 1] !== '"') break;
            pos += 2;
          } else if (c === "\r" || c === "\n") {
            if (!quoted) break;
            newline();
          } else if (!quoted && c === delimiter) {
            break;
          } else {
            pos++;
          }
        }
        let value = text.slice(start, pos);
        if (quoted) {
          if (pos === text.length) fail("unexpected end of data");
          pos++;
          value = value.replace(/""/g, '"');
        }
        if (value.length > maxField * 2 || (value.length > maxField && Array.from(value).length > maxField)) {
          fail("field larger than field limit (" + maxField + ")");
        }
        fields.push(value);
        if (pos === text.length) break;
        if (text[pos] === "\r" || text[pos] === "\n") {
          newline();
          break;
        }
        if (text[pos] !== delimiter) fail("'" + delimiter + "' expected after '\"'");
        pos++;
      }
      yield fields;
    }
  }

  function normal(text) {
    return text.toLowerCase().normalize("NFD")
      .replace(/[\p{M}ـ]/gu, "").replace(/ٱ/g, "ا").replace(/ى/g, "ي")
      .replace(/[\p{White_Space}\x1c-\x1f]+/gu, " ").replace(/^ | $/g, "");
  }

  // Slice rule windows by Unicode code points, just as Python does. A window
  // of n characters occupies at most 2n UTF-16 units, even with emoji.
  function edge(text, n) {
    if (text.length <= Math.abs(n)) return text;
    const sample = n > 0 ? text.slice(0, 2 * n) : text.slice(2 * n);
    const chars = Array.from(sample);
    return (n > 0 ? chars.slice(0, n) : chars.slice(n)).join("");
  }

  // Unicode decimal digit sets are consecutive blocks of ten. Keep arbitrary
  // length references as strings, including numbers beyond JS integer precision.
  const decimals = new Map();
  function decimal(ch) {
    if (!decimals.has(ch)) {
      const code = ch.codePointAt(0);
      let base = code;
      while (/\p{Nd}/u.test(String.fromCodePoint(base - 1))) base--;
      decimals.set(ch, String((code - base) % 10));
    }
    return decimals.get(ch);
  }

  function digits(text) {
    const counts = new Map();
    for (const [token] of text.matchAll(/\p{Nd}+/gu)) {
      const key = token.replace(/[^0-9]/gu, decimal).replace(/^0+(?=[0-9])/, "");
      counts.set(key, (counts.get(key) || 0) + 1);
    }
    return counts;
  }

  function difference(a, b) {
    const result = new Map();
    for (const [key, count] of a) {
      const extra = count - (b.get(key) || 0);
      if (extra > 0) result.set(key, extra);
    }
    return result;
  }

  // Keep spelling and matching order synchronized with validasi.LEX.
  const lexicon = [
    ["الجن", "jin\\b"], ["القيامة", "kiamat"],
    ["الشرك", "syirik|kesyirikan|persekutukan"], ["الجنة", "surga|jannah"],
    ["النار", "neraka|api"], ["الموت", "kematian|mati"],
    ["شفاعة", "syafaat|syafa.at"], ["العدل", "keadilan|adil"],
    ["العبادة", "ibadah|sembah"], ["الخالق", "pencipta"],
    ["صفات", "sifat"], ["الرحمة", "rahmat|kasih sayang"],
    ["الغلو", "berlebih|ghulu|melampaui batas"], ["البدع", "bid.ah|bidah"],
    ["الحساب", "hisab|perhitungan"], ["الربوبية", "rububiy"],
    ["الالوهية", "uluhiy"], ["التوحيد", "tauhid"],
    ["الاسلام", "islam"], ["الرسول", "rasul|utusan"],
    ["الكفر", "kekafiran|kufur|kafir"], ["الايمان", "iman"],
    ["الظلم", "zalim"], ["الملائكة", "malaikat"],
    ["القبور", "kubur"], ["الارض", "bumi"],
    ["المطر", "hujan"], ["الريح", "angin"],
    ["الشمس", "matahari"], ["القمر", "bulan"],
    ["النجوم", "bintang"], ["المشركين", "musyrik"],
    ["الصدقة", "sedekah"], ["الزكاة", "zakat"],
    ["الصلاة", "salat|shalat|sholat"], ["المنافقين", "munafik"],
    ["الشيطان", "setan|syaitan"], ["موسي", "musa"],
    ["ابراهيم", "ibrahim"], ["القران", "qur.an|quran"],
    ["عيسي", "isa"], ["الانبياء", "nabi"],
    ["المال", "harta"], ["الشياطين", "setan"],
    ["الذهب", "emas"], ["المعصية", "maksiat"],
    ["المغفرة", "ampunan"], ["الذنوب", "dosa"],
    ["السحر", "sihir"], ["الساحر", "penyihir|tukang sihir"],
    ["الحديث", "hadis|hadits"], ["السنة", "sunnah|sunah|tahun"],
    ["العلماء", "ulama"], ["النصارى", "nasrani"],
    ["الملوك", "raja"], ["الشعر", "syair"],
    ["التمور", "kurma"],
  ];

  // JavaScript's built-in word boundary is ASCII-only; use Python's Unicode
  // definition for Indonesian words next to letters from other scripts.
  const terms = new Map(lexicon.map(([word, pattern]) => [
    normal(word),
    new RegExp("(?:^|[^\\p{L}\\p{N}_])(?:" + pattern.replace("\\b", "(?![\\p{L}\\p{N}_])") + ")", "u")
  ]));
  const alternatives = [...terms.keys()].sort((a, b) => b.length - a.length).join("|");
  const words = new RegExp("(?:^|[^ء-ي])[وفبك]?(" + alternatives + ")(?![ء-ي])", "gu");

  function vocabulary(text) {
    return new Set(Array.from(text.matchAll(words), match => match[1]));
  }

  function clues(source, other, target, own) {
    const candidates = vocabulary(source);
    if (!candidates.size) return [];
    const excluded = vocabulary(other);
    return [...candidates].filter(word => !excluded.has(word)
      && terms.get(word).test(target) && !terms.get(word).test(own)).sort();
  }

  function mismatches(ar, id) {
    const a = digits(ar), b = digits(id);
    return {missing: difference(a, b), extra: difference(b, a)};
  }

  function prepare(row) {
    const ar = normal(row.arabic);
    const id = normal(row.indonesian);
    return {row, ar, id, ...mismatches(ar, id)};
  }

  function meaning(pair, checkNumbers) {
    const {ar, id, row} = pair;
    const flags = [];
    if (checkNumbers) {
      // The per-row check uses original digits. Boundary checks use normalized
      // text instead, which may join digits separated by a mark or tatweel.
      const {missing, extra} = mismatches(row.arabic, row.indonesian);
      for (const [counts, label] of [[missing, "angka kurang"], [extra, "angka berlebih"]]) {
        const values = Array.from(counts, ([n, k]) => k === 1 ? n : n + " (×" + k + ")");
        if (values.length) flags.push(label + ": " + values.join(", "));
      }
    }
    if (/شراحيل/.test(ar) && /syurahbil/.test(id)) flags.push("nama شراحيل / Syurahbil");
    if (/تزكية النفس|يزكي نفسه|نزكي انفسنا/.test(ar) && /penyucian diri|menyucikan diri/.test(id)) {
      flags.push("makna تزكية النفس");
    }
    if (!((ar.includes("اصغر") && ar.includes("اكبر")) ||
          (id.includes("syirik kecil") && id.includes("syirik besar")))) {
      if (/الشرك الاصغر/.test(ar) && /syirik besar/.test(id)) flags.push("syirik kecil / besar");
      if (/الشرك الاكبر/.test(ar) && /syirik kecil/.test(id)) flags.push("syirik besar / kecil");
    }
    const excessive = /berlebih|melampaui|ghulu|guluw|ekstrem/;
    if ((ar.includes("الغلو") && !excessive.test(id)) ||
        (/^[ "“]*والغلو/.test(ar) && !excessive.test(edge(id, 94)))) {
      flags.push("padanan الغلو");
    }
    if (/<[a-zA-Z]+(?![\p{L}\p{N}_])/u.test(row.arabic + row.indonesian)) flags.push("markup");
    return flags;
  }

  function boundary(left, right) {
    const flags = [];
    for (const [a, b, arrow] of [[left, right, "→"], [right, left, "←"]]) {
      const moved = [...a.missing.keys()].filter(n => b.extra.has(n));
      moved.sort((x, y) => x.length - y.length || (x < y ? -1 : x > y ? 1 : 0));
      if (moved.length) flags.push("angka " + arrow + " " + moved.join(","));
    }

    const body = normal(right.row.arabic.split("ــ\n").pop());
    const back = clues(edge(body, 280), left.ar, edge(left.id, -520), right.id);
    const forward = clues(edge(left.ar, -280), right.ar, edge(right.id, 520), left.id);
    if (back.length) flags.push("kata ← " + back.join(" "));
    if (forward.length) flags.push("kata → " + forward.join(" "));
    if (!/[.؟?!،:؛…﴾][”’"»)\]} ]*$/u.test(left.ar) &&
        /[.:!?][”’"»)\]} ]*$/u.test(left.id) &&
        /^[A-Z“«﴿]/u.test(strip(right.row.indonesian))) {
      flags.push("akhir kalimat berbeda");
    }
    const balance = text => text.split("﴿").length - text.split("﴾").length;
    if (balance(left.ar) > 0 && balance(left.id) === 0 && /[﴾”’]/.test(edge(left.id, -12))) {
      flags.push("batas kutipan");
    }
    return {
      bab: 1, kiri: left.row.id, kanan: right.row.id,
      hal_kiri: left.row.page, hal_kanan: right.row.page,
      status: flags.length ? "TINJAU" : "TANPA_SINYAL", sinyal: flags.join(" | ")
    };
  }

  function audit(text, delimiter = ",", checkNumbers = false) {
    if (![",", "\t", ";"].includes(delimiter)) throw new Error("gunakan berkas .csv atau .tsv");
    const input = table(text, delimiter);
    const header = (input.next().value || []).map(strip);
    if (!header.includes("arabic") || !header.includes("indonesian")) {
      throw new Error("kolom arabic dan indonesian diperlukan");
    }
    if (header.includes("") || new Set(header).size !== header.length) {
      throw new Error("nama kolom kosong atau duplikat");
    }
    const ar = header.indexOf("arabic"), id = header.indexOf("indonesian");
    const key = header.indexOf("id"), page = header.indexOf("page");
    const records = [], batas = [], makna = [], struktur = [];
    const seen = new Set();
    let previous = null;
    for (const fields of input) {
      if (records.length >= maxRows) throw new Error("Maksimal 25.000 baris data. Bagi tabel menjadi beberapa berkas.");
      const index = records.length + 1;
      const lokasi = "row-" + String(index).padStart(4, "0");
      const sid = key < 0 ? lokasi : strip(fields[key] || "");
      let pesan;
      if (fields.length !== header.length) {
        pesan = "jumlah kolom tidak sesuai";
      } else {
        if (!sid || seen.has(sid)) pesan = "id kosong atau duplikat";
        else if (!strip(fields[ar]) || !strip(fields[id])) pesan = "teks arabic atau indonesian kosong";
        seen.add(sid);
      }
      if (pesan) {
        struktur.push({lokasi, tingkat: "ERROR", pesan});
        records.push(null);
        previous = null; // Never compare across a malformed or missing row.
        continue;
      }
      const row = {id: sid, page: page < 0 ? "" : strip(fields[page]), arabic: fields[ar], indonesian: fields[id], index};
      records.push(row);
      const pair = prepare(row);
      for (const indikasi of meaning(pair, checkNumbers)) makna.push({id: sid, indikasi});
      if (previous) batas.push(boundary(previous, pair));
      previous = pair;
    }
    if (!records.length) throw new Error("tabel tidak memuat baris data");
    const bab = [{bab: 1, bagian: records.length, laporan: 0, batas: batas.length}];
    return {bab, batas, struktur, makna, antarbab: [], records};
  }

  function csv(rows) {
    const headers = Object.keys(rows[0] || {});
    function cell(value) {
      let text = String(value ?? "");
      if (typeof value === "string" && /^[\s\p{White_Space}\x1c-\x1f]*[=+@-]/u.test(text)) text = "'" + text;
      return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
    }
    const lines = rows.map(row => headers.map(key => cell(row[key])).join(","));
    if (headers.length) lines.unshift(headers.map(cell).join(","));
    return "\uFEFF" + (lines.length ? lines.join("\r\n") + "\r\n" : "");
  }

  globalThis.Mihbarah = {audit, csv};
})();
