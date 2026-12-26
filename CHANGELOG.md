# Release notes

## Unreleased

- [Check translations in your browser](https://y4gtt996r5-rgb.github.io/mihbarah-alignment-validator/) in Indonesian or English. Files and pasted text stay on your device. Review flagged pairs and download CSV findings or a JSON report. The browser app lives in `docs/` on `main`, separate from the v0.2.0 command-line release.

## v0.2.0

- Check Arabic–Indonesian text pairs in UTF-8 CSV or TSV files, with optional IDs and page labels. Try the shifted and corrected examples in the [quick start](README.md#try-it-locally).
- Use `--check-numbers` to compare digit counts in each pair, including repeated values and different numeral scripts.
- Distinguish Arabic words that share a prefix, reduce false alerts around closing quotes and reject booleans and decimals in integer fields.
- Count only the boundaries actually checked and skip comparisons across invalid rows.
- Run the test suite on Linux and Windows for pull requests and pushes to `main` with [GitHub Actions](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/actions/workflows/tests.yml).

## v0.1.0

This first standalone version checks page alignment in Arabic–Indonesian chapter files. It flags possible shifts between adjacent sections, checks metadata and writes CSV and JSON reports for human review.

- Try both synthetic examples to see why a page marked `PASS` can still require a correction.
- Use `--strict` in an automated check to flag items that need review.
- Follow the [English](README.md) or [Indonesian](README.id.md) instructions for Windows, Linux and macOS.

The tool runs offline using the Python 3.10+ standard library. The examples are invented. Original book files and private review records are excluded.
