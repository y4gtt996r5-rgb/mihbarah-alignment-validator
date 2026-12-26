# Release notes

## v0.1.0

This first standalone version checks page alignment in Arabic–Indonesian chapter files. It flags possible shifts between adjacent sections, checks metadata and writes CSV and JSON reports for human review.

- Try both synthetic examples to see why a page marked `PASS` can still require a correction.
- Use `--strict` in an automated check to flag items that need review.
- Follow the [English](README.md) or [Indonesian](README.id.md) instructions for Windows, Linux and macOS.

The tool runs offline using the Python 3.10+ standard library. The examples are invented. Original book files and private review records are excluded.
