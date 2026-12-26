# Contributing

## Report a missed shift or a false alarm

Open an issue in English or Indonesian. Include your Python version, the command you ran, the expected result and the observed result. For a shift between rows, two invented text pairs like [shifted.csv](examples/shifted.csv) are usually enough. If the problem involves Mihbarah page metadata, start with the [synthetic JSON chapter](examples/corrected/001.json).

Keep book excerpts, private links, account details, real IDs and generated reports out of public issues and commits.

## Test a change

Add a regression test for the problem and a nearby example that should pass. Use synthetic data in a temporary directory. Run the full suite from the repository root with `python3 -m unittest -v` on macOS or Linux, or `py -3 -m unittest -v` in Windows PowerShell.

For changes to the command line or report format, update both [English](README.md) and [Indonesian](README.id.md) instructions. Mention any cases that still require human review in your pull request.
