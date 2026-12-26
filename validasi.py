#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
"""Audit teks Arab–Indonesia dari tabel CSV/TSV atau folder JSON Mihbarah.
Python 3.10+, tanpa jaringan. Berkas sumber tidak diubah.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from functools import partial
from pathlib import Path

from parallel_text import audit_pairs

AR, ID = "arabic", "indonesian"
ROOT = Path(__file__).resolve().parent


def normal(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ' '.join(''.join(c for c in s if not unicodedata.combining(c)
                            and c != 'ـ').translate(str.maketrans('ٱى','اي')).split())


def digits(s):
    """Count digit sequences across scripts without parsing arbitrary-size integers."""
    def decimal(token):
        value = ''.join(str(unicodedata.decimal(c)) for c in token)
        return value.lstrip('0') or '0'

    return Counter(decimal(token) for token in re.findall(r'\d+', s))


def number_flags(s):
    """Report unmatched occurrences on either side of one translation pair."""
    source, translation = digits(s[AR]), digits(s[ID])
    flags = []
    for counts, label in ((source - translation, 'angka kurang'),
                          (translation - source, 'angka berlebih')):
        if counts:
            values = [n if count == 1 else f'{n} (×{count})'
                      for n, count in counts.items()]
            flags.append(label + ': ' + ', '.join(values))
    return flags


def fingerprint(*texts):
    return hashlib.sha256(json.dumps(texts, ensure_ascii=False).encode()).hexdigest()


def page(s):
    ps = s.get('printed_pages') or [s.get('printed_page')]
    return str(s.get('volume') or '?') + '/' + '–'.join(map(str, ps)) if ps[0] else 'PREFIX'


def quoted(s):
    return s[AR].split('ــ\n')[-1].strip()

# Pencocokan lokal. Padanan berupa alternatif, bukan daftar istilah wajib.
LEX = [
 ('الجن',r'jin\b'),('القيامة','kiamat'),('الشرك','syirik|kesyirikan|persekutukan'),
 ('الجنة','surga|jannah'),('النار','neraka|api'),('الموت','kematian|mati'),
 ('شفاعة','syafaat|syafa.at'),('العدل','keadilan|adil'),('العبادة','ibadah|sembah'),
 ('الخالق','pencipta'),('صفات','sifat'),('الرحمة','rahmat|kasih sayang'),
 ('الغلو','berlebih|ghulu|melampaui batas'),('البدع','bid.ah|bidah'),
 ('الحساب','hisab|perhitungan'),('الربوبية','rububiy'),('الالوهية','uluhiy'),
 ('التوحيد','tauhid'),('الاسلام','islam'),('الرسول','rasul|utusan'),
 ('الكفر','kekafiran|kufur|kafir'),('الايمان','iman'),('الظلم','zalim'),
 ('الملائكة','malaikat'),('القبور','kubur'),('الارض','bumi'),
 ('المطر','hujan'),('الريح','angin'),('الشمس','matahari'),('القمر','bulan'),
 ('النجوم','bintang'),('المشركين','musyrik'),
 ('الصدقة','sedekah'),('الزكاة','zakat'),('الصلاة','salat|shalat|sholat'),
 ('المنافقين','munafik'),('الشيطان','setan|syaitan'),('موسي','musa'),
 ('ابراهيم','ibrahim'),('القران','qur.an|quran'),('عيسي','isa'),
 ('الانبياء','nabi'),('المال','harta'),('الشياطين','setan'),('الذهب','emas'),
 ('المعصية','maksiat'),('المغفرة','ampunan'),('الذنوب','dosa'),
 ('السحر','sihir'),('الساحر','penyihir|tukang sihir'),('الحديث','hadis|hadits'),
 ('السنة','sunnah|sunah|tahun'),('العلماء','ulama'),('النصارى','nasrani'),
 ('الملوك','raja'),('الشعر','syair'),('التمور','kurma')]
TERMS = {normal(w):re.compile(r'\b(?:'+p+r')') for w,p in LEX}
WORDS = re.compile(r'(?<![ء-ي])[وفبك]?('+'|'.join(sorted(TERMS,key=len,reverse=True))+r')(?![ء-ي])')


def boundary(s,t):
    """Petunjuk baru, tidak bergantung pada ID atau daftar temuan lama."""
    a,b,c,d=map(normal,[s[AR],s[ID],t[AR],t[ID]])
    body=normal(quoted(t))
    flags=[]
    na, nb, nc, nd = map(digits, (a, b, c, d))
    for u,v,x,y,arrow in [(na,nb,nc,nd,'→'),(nc,nd,na,nb,'←')]:
        # Nilai sama, selisih berlawanan pada kedua bagian.
        nums = (u - v) & (y - x)
        if nums:
            ordered = sorted(nums, key=lambda n: (len(n), n))
            flags.append('angka ' + arrow + ' ' + ','.join(ordered))

    def clues(src,other,target,own):
        candidates = set(WORDS.findall(src)) - set(WORDS.findall(other))
        return sorted(w for w in candidates
                      if TERMS[w].search(target) and not TERMS[w].search(own))

    back=clues(body[:280],a,b[-520:],d)
    fwd=clues(a[-280:],c,d[:520],b)
    if back:flags.append('kata ← '+' '.join(back))
    if fwd:flags.append('kata → '+' '.join(fwd))
    closing = '”’"»)]} '
    if (not a.rstrip(closing).endswith(tuple('.؟?!،:؛…﴾'))
            and b.rstrip(closing).endswith(tuple('.:!?'))
            and re.match('[A-Z“«﴿]', t[ID].lstrip())):
        flags.append('akhir kalimat berbeda')
    if a.count('﴿')>a.count('﴾') and b.count('﴿')==b.count('﴾') and re.search(r'﴾|[”’]',b[-12:]):
        flags.append('batas kutipan')
    return flags


def meaning(s, *, check_numbers=False):
    a,b=normal(s[AR]),normal(s[ID])
    flags = number_flags(s) if check_numbers else []
    for src,dst,title in [
       ('شراحيل','syurahbil','nama شراحيل / Syurahbil'),
       ('تزكية النفس|يزكي نفسه|نزكي انفسنا','penyucian diri|menyucikan diri','makna تزكية النفس'),
       ('الشرك الاصغر','syirik besar','syirik kecil / besar'),
       ('الشرك الاكبر','syirik kecil','syirik besar / kecil')]:
        if re.search(src,a) and re.search(dst,b):
            if src.startswith('الشرك') and (('اصغر' in a and 'اكبر' in a) or
                ('syirik kecil' in b and 'syirik besar' in b)):continue
            flags.append(title)
    if ('الغلو' in a and not re.search('berlebih|melampaui|ghulu|guluw|ekstrem',b)) or (a.lstrip(' "“').startswith('والغلو') and not re.search('berlebih|melampaui|ghulu|guluw|ekstrem',b[:94])):
        flags.append('padanan الغلو')
    if re.search(r'<[a-zA-Z]+\b',s[AR]+s[ID]):flags.append('markup')
    return flags


def _matches(value, expected):
    """JSON booleans and floats must not pass integer ID or count checks."""
    return type(value) is type(expected) and value == expected


def audit(folder, chapters, book, known=None, *, check_numbers=False):
    """Check chapter structure and page boundaries, keeping the input untouched."""
    rows = []
    issues = []
    summary = []
    extra = []
    seen = set()
    last_api = 0
    transitions = []
    previous = None

    def add(which, msg, level='ERROR'):
        issues.append(dict(lokasi=which, tingkat=level, pesan=msg))
    for n in chapters:
        key = f'{n:03}'
        f = folder / (key + '.json')
        try:
            data = f.read_bytes()
            obj = json.loads(data.decode('utf-8-sig'))
            if not isinstance(obj, dict):
                raise ValueError('objek bab diperlukan')
        except (OSError, ValueError) as e:
            add(key, str(e))
            continue
        if not _matches(obj.get('chapter'), n) or not _matches(obj.get('book_id'), book):
            add(key, 'chapter/book_id tidak sesuai')
        z = obj.get('sections')
        if not isinstance(z, list) or not z:
            add(key, 'sections kosong atau salah tipe')
            continue
        if not _matches(obj.get('section_count'), len(z)):
            add(key, 'section_count tidak sesuai')
        for k in ['translation_qc', 'alignment_status']:
            if obj.get(k) != 'PASS':
                add(key, k + ' bukan PASS')
        for k in ['empty_arabic_sections', 'empty_indonesian_sections', 'check_sections']:
            if obj.get(k):
                add(key, k + ' berisi entri')
        reports = obj.get('page_reports')
        if not isinstance(reports, list):
            add(key, 'page_reports tidak tersedia', 'REVIEW')
            reports = []
        else:
            if len(reports) != len(z) or not _matches(obj.get('arabic_page_units'), len(z)):
                add(key, 'jumlah unit tidak sesuai')
            consumed = obj.get('indonesian_consumed')
            if (type(consumed) is not int or not _matches(obj.get('indonesian_remaining'), 0)
                    or not _matches(obj.get('indonesian_paragraphs'), consumed)):
                add(key, 'cakupan paragraf tidak tuntas')
        start = 1
        valid = {}
        missing_qc = missing_vol = 0
        chapter_page = None
        for i, s in enumerate(z):
            sid = f'{key}-{i + 1:04}'
            if not isinstance(s, dict) or any((not isinstance(s.get(k), str) or not s[k].strip() for k in [AR, ID])):
                add(sid, 'bagian tidak valid atau teks kosong')
                continue
            if s.get('id') != sid or str(s.get('id')) in seen:
                add(sid, 'ID tidak unik atau tidak urut')
            seen.add(str(s.get('id')))
            if s.get('translation_qc') != 'PASS':
                add(sid, 'translation_qc bukan PASS')
            qc = s.get('alignment_qc')
            if qc is None:
                missing_qc += 1
            elif qc == 'MERGED_PAGE_CONTINUATION':
                add(sid, 'gabungan halaman, periksa pemetaan', 'REVIEW')
                if not isinstance(s.get('api_pages'), list) or len(s['api_pages']) < 2:
                    add(sid, 'api_pages tidak sah')
            elif qc != 'PASS':
                add(sid, 'alignment_qc bukan PASS')
            if 'volume' not in s:
                missing_vol += 1
            pages = s.get('api_pages', [s.get('api_page')])
            if not isinstance(pages, list) or not pages or not _matches(pages[0], s.get('api_page')):
                add(sid, 'api_pages tidak konsisten')
                continue
            # Numbered pages are sequential inside a chapter. A prefix has no number.
            printed = s.get('printed_pages')
            if printed is not None or len(pages) > 1:
                if not isinstance(printed, list) or len(printed) != len(pages) or printed[0] != s.get('printed_page'):
                    add(sid, 'printed_pages tidak konsisten')
                    continue
            for offset, number in enumerate(pages):
                if number is None and i == 0 and (offset == 0):
                    continue
                if type(number) is not int or number <= last_api:
                    add(sid, 'nomor sumber tidak naik')
                    continue
                if chapter_page is not None and number != chapter_page + 1:
                    add(sid, 'lompatan halaman dalam bab', 'REVIEW')
                last_api = chapter_page = number
            if i < len(reports):
                r = reports[i]
                if not isinstance(r, dict):
                    add(sid, 'format laporan')
                    continue
                pv = r.get('pair_validation')
                if r.get('status') != 'PASS' or not isinstance(pv, dict) or any((pv.get(k) != [] for k in ['missing_arabic', 'missing_indonesian', 'duplicate_arabic', 'duplicate_indonesian'])):
                    add(sid, 'status/pair_validation bermasalah')
                if not _matches(r.get('page'), s.get('api_page') or 'PREFIX'):
                    add(sid, 'nomor page_reports berbeda')
                end = r.get('indonesian_end')
                if not _matches(r.get('indonesian_start'), start) or type(end) is not int or end < start:
                    add(sid, 'celah atau tumpang tindih indeks')
                if type(end) == int:
                    start = end + 1
            if i == 0 and previous and (previous[0] == n - 1):
                last = previous[1]
                heading = 'باب' in normal(s[AR][:55]) and 'bab' in normal(s[ID][:55])
                transitions.append(dict(dari=last.get('id'), ke=sid, judul_dua_bahasa=heading, akhir_ar=last[AR][-90:], akhir_id=last[ID][-140:]))
                if not heading:
                    add(sid, 'periksa judul bab', 'REVIEW')
            if i == len(z) - 1:
                previous = (n, s)
            valid[i] = s
            for flag in meaning(s, check_numbers=check_numbers):
                extra.append(dict(id=sid, indikasi=flag))
        if reports and start - 1 != obj.get('indonesian_consumed'):
            add(key, 'akhir rentang paragraf salah')
        if missing_qc:
            add(key, f'{missing_qc} bagian tanpa alignment_qc', 'REVIEW')
        if missing_vol:
            add(key, f'{missing_vol} bagian tanpa atribut volume', 'REVIEW')
        before = len(rows)
        for i, s in valid.items():
            if i + 1 not in valid:
                continue
            t = valid[i + 1]
            sid = s.get('id')
            flags = boundary(s, t)
            hit = (known or {}).get(str(sid))
            state = 'TINJAU' if flags else 'TANPA_SINYAL'
            if hit:
                if hit['hash'] == fingerprint(s[AR], s[ID], t[AR], t[ID]):
                    state = hit['status']
                else:
                    state = 'BERUBAH_TINJAU'
            rows.append(dict(bab=n, kiri=sid, kanan=t.get('id'), hal_kiri=page(s), hal_kanan=page(t), status=state, sinyal=' | '.join(flags)))
        summary.append(dict(bab=n, bagian=len(z), laporan=len(reports),
                            batas=len(rows) - before, sha256=hashlib.sha256(data).hexdigest()))
    return dict(bab=summary, batas=rows, struktur=issues, makna=extra, antarbab=transitions)


def load_catalogue(path, book_id):
    """Validasi katalog sebelum mencocokkan catatan dengan berkas sumber."""
    if path is None:
        return {}
    cat = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(cat, dict) or not _matches(cat.get("book_id"), book_id):
        raise ValueError("katalog berbeda buku atau book_id tidak ada")
    if not isinstance(cat.get("batas"), dict):
        raise ValueError("katalog harus memuat objek batas")
    if not isinstance(cat.get("sha256"), dict) or not isinstance(cat.get("kajian"), list):
        raise ValueError("katalog harus memuat sha256 dan kajian")
    for key, record in cat["batas"].items():
        if (not isinstance(record, dict)
                or not isinstance(record.get("hash"), str)
                or not isinstance(record.get("status"), str)):
            raise ValueError(f"entri batas tidak sah: {key}")
    for entry in cat["kajian"]:
        if (not isinstance(entry, dict)
                or not isinstance(entry.get("bab"), list)
                or not entry["bab"]
                or not all(type(n) is int and str(n) in cat["sha256"] for n in entry["bab"])
                or "id" not in entry or not isinstance(entry.get("judul"), str)):
            raise ValueError("entri kajian tidak lengkap")
    return cat


def write_results(out, result):
    """Tulis laporan ke folder baru tanpa mengubah berkas sumber."""
    out.mkdir(parents=True, exist_ok=False)
    (out / "hasil.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for name, rows in result.items():
        if not rows:
            continue
        with (out / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                writer.writerow({
                    key: "'" + value
                    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@"))
                    else value
                    for key, value in row.items()
                })


def audit_chapters(args):
    book = 8565 if args.book is None else args.book
    first = 1 if args.awal is None else args.awal
    last = 67 if args.akhir is None else args.akhir
    if first < 1 or last < first:
        raise ValueError("rentang bab tidak sah")
    cat = load_catalogue(args.katalog, book)
    result = audit(args.input, range(first, last + 1), book, cat.get("batas"),
                   check_numbers=args.check_numbers)
    if cat:
        digest = {d["bab"]: d["sha256"] for d in result["bab"]}
        notes = []
        for entry in cat["kajian"]:
            if not any(n in digest for n in entry["bab"]):
                continue
            same = all(digest.get(n) == cat["sha256"][str(n)] for n in entry["bab"])
            notes.append({
                "id": entry["id"],
                "status": "ACUAN" if same else "PERIKSA_ULANG",
                "temuan": entry["judul"],
            })
        result["kajian"] = notes
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="folder JSON atau tabel .csv/.tsv dengan kolom arabic dan indonesian")
    parser.add_argument("--out", type=Path, required=True, help="folder BARU di luar input")
    parser.add_argument("--strict", action="store_true", help="kode 1 bila ada temuan atau sinyal")
    parser.add_argument("--check-numbers", action="store_true",
                        help="tandai angka yang kurang atau berlebih dalam tiap pasangan teks")
    group = parser.add_argument_group("khusus folder JSON Mihbarah")
    group.add_argument("--awal", type=int, help="bab pertama (1)")
    group.add_argument("--akhir", type=int, help="bab terakhir (67)")
    group.add_argument("--book", type=int, help="nomor buku (8565)")
    group.add_argument("--katalog", type=Path, help="katalog kasus dan hash acuan opsional")
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(args.input.resolve()) or args.out.exists():
        parser.error("gunakan folder baru di luar input")
    try:
        if args.input.is_dir():
            result = audit_chapters(args)
        elif args.input.is_file():
            if any(x is not None for x in (args.book, args.awal, args.akhir, args.katalog)):
                parser.error("--book, --awal, --akhir dan --katalog hanya untuk folder JSON")
            check = partial(meaning, check_numbers=args.check_numbers)
            result = audit_pairs(args.input, boundary, check)
        else:
            parser.error("input tidak ditemukan")
        write_results(args.out, result)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print({k: len(v) for k, v in result.items()}, dict(Counter(r["status"] for r in result["batas"])))
    if any(x["tingkat"] == "ERROR" for x in result["struktur"]):
        return 2
    if args.strict and (result["struktur"] or result["makna"] or result.get("kajian")
                        or any(r["status"] != "TANPA_SINYAL" for r in result["batas"])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
