# Mihbarah Alignment Validator

English · [Bahasa Indonesia](README.id.md)

[![Validator tests](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/actions/workflows/tests.yml)

**[Open the browser validator](https://y4gtt996r5-rgb.github.io/mihbarah-alignment-validator/)** to check Arabic–Indonesian translations on your device without installing anything, creating an account or uploading your text.

## In your browser

1. Switch between Indonesian and English with **ID / EN**. Select **Try example**, choose a UTF-8 CSV or TSV file, or use **Paste text** with one matching pair per line.
2. Select **Check translation** and review the flagged text, numbers and terms. You can download the findings as CSV or the report as JSON. Both exports use Indonesian labels.

Browser limits are 10 MB, 25,000 data rows and 131,072 characters per cell. For Mihbarah chapter folders, use the Python commands below.

To work offline, [download the main branch](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/archive/refs/heads/main.zip), unzip it and open `docs/index.html`. If your browser restricts local files, run `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs` from the extracted project folder and open [localhost](http://127.0.0.1:8000/). On Windows, replace `python3` with `py -3`.

## A sentence one page early

In this invented example, Maryam reads three books on page 1 and writes seven notes on page 2. The Indonesian phrase *Ia menulis 7 catatan* appears one page early. A reader checking the citation on page 2 would find only the end of the sentence.

| Page | Arabic source | Indonesian translation |
| --- | --- | --- |
| 1 | قرأت مريم ٣ كتب في المكتبة. | Maryam membaca 3 buku di perpustakaan. Ia menulis 7 catatan |
| 2 | وكتبت ٧ ملاحظات في دفترها. | di buku tulisnya. |

Both pages in the [JSON version](examples/shifted/001.json) carry `PASS` labels. The validator compares the texts directly and flags the misplaced number.

## Try it locally

**[Download the v0.2.0 command-line tool (ZIP)](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/archive/refs/tags/v0.2.0.zip)** and unzip it. It runs offline with Python 3.10+ and the standard library.

Open a terminal in the folder containing `validasi.py`. Use a new output folder for each run. The first command intentionally returns exit code 1 so you can see how `--strict` reports a possible shift.

### Windows PowerShell

```powershell
py -3 validasi.py examples/shifted.csv --out review-shifted-csv --strict
py -3 validasi.py examples/corrected.csv --out review-corrected-csv --strict
```

### macOS or Linux

```sh
python3 validasi.py examples/shifted.csv --out review-shifted-csv --strict
python3 validasi.py examples/corrected.csv --out review-corrected-csv --strict
```

Open `batas.csv` in each output folder and compare the results.

| Input | Expected result | Exit code |
| --- | --- | --- |
| [shifted.csv](examples/shifted.csv) | `TINJAU` with `angka ← 7` means the translated 7 appears one row early. | 1 |
| [corrected.csv](examples/corrected.csv) | `TANPA_SINYAL` means the checks found no sign of a shift. | 0 |

## Use your own data

### CSV or TSV

Put one pair of texts in each row, in reading order. Export as UTF-8 with or without a BOM. Use commas for `.csv` or tabs for `.tsv`. Quote cells containing a delimiter or a line break. Use these header names in any order.

| Header | What to enter |
| --- | --- |
| `arabic` | Required Arabic source text |
| `indonesian` | Required Indonesian translation |
| `id` | Optional unique, nonempty identifier. Omit the column to generate `row-0001`, `row-0002`, and so on. |
| `page` | Optional page label for the report |

Other columns are ignored. Replace the example path above with your file path. The validator compares neighboring rows in file order, so keep unrelated texts in separate files.

### Mihbarah JSON

Use [the corrected chapter](examples/corrected/001.json) as a template. Name the files `001.json`, `002.json`, and so on. Choose an output folder outside the input folder. On Windows, replace `python3` with `py -3`.

```sh
python3 validasi.py examples/shifted --book 101 --akhir 1 --out review-shifted
python3 validasi.py examples/corrected --book 101 --akhir 1 --out review-corrected
```

Only JSON folders accept `--book` (integer book ID, default 8565), `--awal` and `--akhir` (inclusive chapter range, default 1–67), and `--katalog` (optional review catalogue). The validator also checks section IDs, page metadata and gaps in paragraph ranges. It checks bilingual headings separately at chapter transitions.

## Read the command-line reports

For either format, `--check-numbers` flags missing or extra occurrences of digit sequences within each row or section in `makna.csv`. It matches Arabic, Persian and Western digits (٧, ۷, 7). Spelled-out numbers and formatting differences can trigger false alarms.

The validator leaves your inputs unchanged. It writes `hasil.json` and a CSV for each nonempty group. Command-line messages and report keys are in Indonesian.

| Report | Contents |
| --- | --- |
| `bab.csv` | File or chapter summary and SHA-256 checksum |
| `batas.csv` | Adjacent rows or sections and any signs of a shift |
| `struktur.csv` | Structural errors and items needing review |
| `makna.csv` | Selected terminology, markup and optional number warnings |
| `antarbab.csv` | Chapter transitions with short source excerpts, for JSON only |

By default, review flags allow exit code 0. Add `--strict` to return 1 when review is needed. Invalid input, fatal structural errors or incorrect usage return 2.

## Evidence and limits

The original Mihbarah audit covered 67 chapters and 694 sections in one book. It checked 627 within-chapter boundaries and recorded 66 chapter transitions. This is one internal use case. We have no independent accuracy estimate for other books.

The checks look for numbers, selected Arabic–Indonesian word pairs, punctuation and quotation breaks in neighboring rows or sections within a chapter. Repeated numbers and paraphrases can trigger false alarms. A clean result can miss errors. Review the texts yourself and check the subject-specific vocabulary in `LEX` and `meaning()` before using it in another field.

## Privacy and contributions

Reports can include identifiers, page labels and source excerpts. Keep real data, generated reports and private catalogues out of public issues and commits. See [CONTRIBUTING.md](CONTRIBUTING.md) for testing and reporting guidance.

## Maintainer and license

Maintained by Ahmad Fauzan. Released under the [Apache License 2.0](LICENSE).
