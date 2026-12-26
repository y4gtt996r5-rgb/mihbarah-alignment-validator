# Mihbarah Alignment Validator

English · [Bahasa Indonesia](README.id.md) · v0.1.0

Check whether an Indonesian translation lines up with its Arabic source across page breaks. This local Python tool reads Mihbarah-format JSON and writes a review list. It works offline with Python 3.10+ and the standard library. No API key or library account is required.

## Why check a page marked PASS?

A translation can be complete across two pages and still put a sentence on the wrong one. Readers who follow a page citation may then see Arabic and Indonesian text that say different things.

The two examples use invented text. Maryam reads three books on the first page and writes seven notes on the next. In the shifted version, the Indonesian words *Ia menulis 7 catatan* appear one page early. Both pages carry PASS labels. The validator checks the content independently and flags the misplaced number.

| Page | Arabic source | Indonesian in the shifted example |
| --- | --- | --- |
| 1 | قرأت مريم ٣ كتب في المكتبة. | Maryam membaca 3 buku di perpustakaan. Ia menulis 7 catatan |
| 2 | وكتبت ٧ ملاحظات في دفترها. | di buku tulisnya. |

## Try it locally

Run these commands from the folder containing `validasi.py`. Each output directory must be new and outside the input folder. If you repeat the demo, choose new output names.

### Windows PowerShell

```powershell
py -3 -m unittest -v
py -3 validasi.py examples/shifted --book 101 --akhir 1 --out review-shifted
py -3 validasi.py examples/corrected --book 101 --akhir 1 --out review-corrected
```

### macOS or Linux

```sh
python3 -m unittest -v
python3 validasi.py examples/shifted --book 101 --akhir 1 --out review-shifted
python3 validasi.py examples/corrected --book 101 --akhir 1 --out review-corrected
```

Open `batas.csv` in each output folder. The shifted example should show `TINJAU` and `angka ← 7`. The corrected example should show `TANPA_SINYAL`. The arrow points toward the page where the translated number appears. Both source files remain unchanged.

## What the checks cover

- Structure checks include missing text, duplicate or unordered section IDs, page metadata and gaps in paragraph ranges.
- Adjacent sections within a chapter are compared for number mismatches, selected Arabic–Indonesian word pairs, punctuation and quotation breaks.
- Chapter transitions receive a separate heading check. The complete set of within-chapter checks does not run across chapters.
- A small set of domain-specific rules flags some terminology and markup for human review.

## Use your own data

Start with [the corrected example](examples/corrected/001.json) as a schema example. Each input folder contains one file per chapter, named `001.json`, `002.json`, and so on. Set `--book` to the integer book ID in the JSON. Set `--awal` and `--akhir` to the first and last chapter numbers, inclusive. The original defaults are book 8565 and chapters 1 through 67. If you maintain an existing Mihbarah review catalogue, supply it with `--katalog path/to/catalogue.json`. Both examples run without a catalogue.

The tool writes a combined `hasil.json` and a CSV for each nonempty group. The command-line messages and report keys are in Indonesian.

| Report | Contents |
| --- | --- |
| `bab.csv` | Chapter summary and file checksums |
| `batas.csv` | Adjacent sections and signals |
| `struktur.csv` | Errors and metadata needing review |
| `makna.csv` | Selected terminology and markup warnings |
| `antarbab.csv` | Chapter transitions, including short excerpts of the input |

By default a successful structural check returns exit code 0, even if there are review flags. Add `--strict` to return 1 when review is needed. Fatal structure or usage errors return 2. On the two examples, strict mode should return 1 for shifted and 0 for corrected.

## Evidence and limits

The original Mihbarah audit covered 67 chapters and 694 sections in one book. It checked 627 within-chapter boundaries and recorded 66 chapter transitions. This is one internal use case. We have no independent accuracy estimate for other books.

Human review is essential. Repeated numbers, paraphrases and words with several possible translations can cause false alarms. A clean result can miss errors. The vocabulary rules in `LEX` and `meaning()` reflect the original subject matter. Review them before using the tool in another domain.

## Privacy and contributions

Reports may contain source text. Keep real data, generated reports and private reference catalogues out of public issues and commits. See [CONTRIBUTING.md](CONTRIBUTING.md) for a simple way to report an error.

## Maintainer and license

Maintained by Ahmad Fauzan. Released under the [Apache License 2.0](LICENSE).
