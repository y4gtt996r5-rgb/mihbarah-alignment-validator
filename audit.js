// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Ahmad Fauzan
(() => {
  "use strict";

  // The first unquoted separator identifies comma or semicolon CSV exports.
  function separator(text) {
    let quoted = false;
    for (const c of text) {
      if (c === '"') quoted = !quoted;
      if (quoted) continue;
      if (c === "," || c === ";") return c;
      if (c === "\r" || c === "\n") break;
    }
    return ",";
  }

  globalThis.runAudit = async ({file, text = "", shift = true, numbers = false, terms = true}) => {
    const limit = 10000000;
    const tooLarge = "Ukuran berkas melebihi 10 MB. Bagi tabel menjadi beberapa berkas.";
    if (file && !/\.(csv|tsv)$/i.test(file.name)) throw new Error("gunakan berkas .csv atau .tsv");
    if ((file ? file.size : text.length) > limit) throw new Error(tooLarge);

    let bytes;
    try {
      bytes = file ? await file.arrayBuffer() : new TextEncoder().encode(text);
    } catch {
      throw new Error("Berkas tidak dapat dibaca. Pilih ulang berkas.");
    }
    if (bytes.byteLength > limit) throw new Error(tooLarge);
    try {
      text = new TextDecoder("utf-8", {fatal: true}).decode(bytes);
      if (text.includes("\0")) throw new Error();
    } catch {
      throw new Error("Simpan ulang berkas sebagai CSV atau TSV dengan pengodean UTF-8.");
    }

    const delimiter = file && /\.tsv$/i.test(file.name) ? "\t" : separator(text);
    const result = globalThis.Mihbarah.audit(text, delimiter, numbers);
    if (!terms) result.makna = result.makna.filter(item => item.indikasi.startsWith("angka "));
    if (!shift) {
      result.batas = [];
      result.bab[0].batas = 0;
    }
    if (globalThis.crypto?.subtle) {
      const hash = await crypto.subtle.digest("SHA-256", bytes);
      result.bab[0].sha256 = Array.from(new Uint8Array(hash), n => n.toString(16).padStart(2, "0")).join("");
    }
    return result;
  };

  if (typeof importScripts === "function") {
    importScripts("engine.js");
    self.onmessage = async ({data}) => {
      try {
        self.postMessage({result: await globalThis.runAudit(data)});
      } catch (error) {
        self.postMessage({error: error.message});
      }
    };
  }
})();
