# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
"""Read a single table of parallel Arabic and Indonesian text."""

import csv
import hashlib
import io


def _records(path, data):
    delimiter = {".csv": ",", ".tsv": "\t"}.get(path.suffix.lower())
    if delimiter is None:
        raise ValueError("gunakan berkas .csv atau .tsv")
    with io.TextIOWrapper(io.BytesIO(data), encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        try:
            header = [name.strip() for name in next(reader, [])]
            if not {"arabic", "indonesian"}.issubset(header):
                raise ValueError("kolom arabic dan indonesian diperlukan")
            if "" in header or len(set(header)) != len(header):
                raise ValueError("nama kolom kosong atau duplikat")
            for fields in reader:
                # Preserve the gap so we never compare across a broken record.
                yield dict(zip(header, fields)) if len(fields) == len(header) else None
        except csv.Error as error:
            raise ValueError(f"format tabel salah di baris {reader.line_num}: {error}") from error


def audit_pairs(path, boundary, meaning):
    """Apply the same checks as JSON mode to consecutive valid table rows."""
    data = path.read_bytes()
    issues = []
    rows = []
    extra = []
    seen = set()
    previous = None
    count = 0
    for count, record in enumerate(_records(path, data), start=1):
        location = f"row-{count:04}"
        error = None
        if record is None:
            error = "jumlah kolom tidak sesuai"
        else:
            sid = record.get("id", location).strip()
            if not sid or sid in seen:
                error = "id kosong atau duplikat"
            elif not record["arabic"].strip() or not record["indonesian"].strip():
                error = "teks arabic atau indonesian kosong"
            seen.add(sid)
        if error:
            issues.append(dict(lokasi=location, tingkat="ERROR", pesan=error))
            previous = None
            continue

        record["id"] = sid
        record["page"] = record.get("page", "").strip()
        for flag in meaning(record):
            extra.append(dict(id=sid, indikasi=flag))
        if previous is not None:
            flags = boundary(previous, record)
            rows.append(dict(
                bab=1, kiri=previous["id"], kanan=sid,
                hal_kiri=previous["page"], hal_kanan=record["page"],
                status="TINJAU" if flags else "TANPA_SINYAL", sinyal=" | ".join(flags),
            ))
        previous = record

    if not count:
        raise ValueError("tabel tidak memuat baris data")
    summary = dict(bab=1, bagian=count, laporan=0, batas=len(rows),
                   sha256=hashlib.sha256(data).hexdigest())
    return dict(bab=[summary], batas=rows, struktur=issues, makna=extra, antarbab=[])
