# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
"""End-to-end tests using synthetic chapters and parallel text."""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent


class CLITestCase(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def run_cli(self, expected_code, *arguments):
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(ROOT / "validasi.py"), *arguments],
            cwd=self.root, capture_output=True, encoding="utf-8", timeout=30,
        )
        diagnostic = result.stdout + result.stderr
        self.assertNotIn("Traceback", diagnostic)
        self.assertEqual(result.returncode, expected_code, diagnostic)


class ValidatorCLI(CLITestCase):
    def setUp(self):
        super().setUp()
        self.source = self.root / "input" / "001.json"
        self.source.parent.mkdir()
        self.copy_example("corrected")

    def copy_example(self, name):
        self.source.write_bytes((ROOT / "examples" / name / "001.json").read_bytes())

    def invoke(self, output, expected_code, *options):
        before = self.source.read_bytes()
        self.run_cli(expected_code, str(self.source.parent), "--book", "101", "--akhir", "1",
                     "--out", str(output), *options)
        self.assertEqual(list(self.source.parent.iterdir()), [self.source])
        self.assertEqual(self.source.read_bytes(), before)

    def test_number_check_in_json_is_optional(self):
        chapter = json.loads(self.source.read_text(encoding="utf-8"))
        chapter["sections"][0]["indonesian"] = "Maryam membaca buku di perpustakaan."
        self.source.write_text(json.dumps(chapter), encoding="utf-8")
        self.invoke(self.root / "default", 0, "--strict")
        self.invoke(self.root / "numbers", 1, "--strict", "--check-numbers")
        report = json.loads((self.root / "numbers" / "hasil.json").read_text(encoding="utf-8"))
        self.assertEqual(report["makna"], [{"id": "001-0001", "indikasi": "angka kurang: 3"}])

    def test_examples_in_normal_and_strict_modes(self):
        for name in ("corrected", "shifted"):
            self.copy_example(name)
            for strict in (False, True):
                with self.subTest(example=name, strict=strict):
                    output = self.root / f"{name}-{strict}"
                    options = ("--strict",) if strict else ()
                    expected = 1 if strict and name == "shifted" else 0
                    self.invoke(output, expected, *options)
                    report = json.loads((output / "hasil.json").read_text(encoding="utf-8"))
                    self.assertEqual(report["struktur"], [])
                    self.assertEqual(len(report["batas"]), 1)
                    boundary = report["batas"][0]
                    if name == "shifted":
                        self.assertEqual(boundary["status"], "TINJAU")
                        self.assertIn("angka ← 7", boundary["sinyal"])
                    else:
                        self.assertEqual(boundary["status"], "TANPA_SINYAL")
                        self.assertFalse(boundary["sinyal"])

    def test_gap_after_first_page(self):
        chapter = json.loads(self.source.read_text(encoding="utf-8"))
        chapter["sections"][1]["api_page"] = 4
        chapter["page_reports"][1]["page"] = 4
        self.source.write_text(json.dumps(chapter), encoding="utf-8")
        output = self.root / "gap"
        self.invoke(output, 1, "--strict")
        report = json.loads((output / "hasil.json").read_text(encoding="utf-8"))
        self.assertEqual([row["tingkat"] for row in report["struktur"]], ["REVIEW"])

    def test_malformed_printed_pages(self):
        chapter = json.loads(self.source.read_text(encoding="utf-8"))
        chapter["sections"][1]["printed_pages"] = 2
        self.source.write_text(json.dumps(chapter), encoding="utf-8")
        self.invoke(self.root / "bad-pages", 2)

    def test_incomplete_catalogue(self):
        catalogue = self.root / "catalogue.json"
        catalogue.write_text('{"book_id":101}', encoding="utf-8")
        self.invoke(self.root / "bad-catalogue", 2, "--katalog", str(catalogue))

    def test_existing_output_directory_and_file_are_preserved(self):
        output = self.root / "existing"
        output.mkdir()
        marker = output / "hasil.json"
        marker.write_bytes(b"keep this file")
        for target in (output, marker):
            with self.subTest(target=target.name):
                self.invoke(target, 2)
                self.assertEqual(list(output.iterdir()), [marker])
                self.assertEqual(marker.read_bytes(), b"keep this file")


class TableCLI(CLITestCase):
    def test_readme_examples(self):
        for example, expected, signal in [("shifted", 1, "angka ← 7"), ("corrected", 0, "")]:
            with self.subTest(example=example):
                name = example + ".csv"
                original = (ROOT / "examples" / name).read_bytes()
                (self.root / name).write_bytes(original)
                self.run_cli(expected, name, "--out", example, "--strict")
                with (self.root / example / "batas.csv").open(encoding="utf-8-sig", newline="") as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual([row["sinyal"] for row in rows], [signal])
                self.assertEqual((self.root / name).read_bytes(), original)

    def test_tsv_number_check_and_safe_csv_export(self):
        path = self.root / "pairs.tsv"
        path.write_text("id\tarabic\tindonesian\n=1+2\t٧ ۷ ٣ ٣\t7 3 3 9\n", encoding="utf-8")
        self.run_cli(0, path.name, "--out", "regular", "--check-numbers")
        self.run_cli(1, path.name, "--out", "strict", "--check-numbers", "--strict")
        report = json.loads((self.root / "strict" / "hasil.json").read_text(encoding="utf-8"))
        self.assertEqual(report["makna"], [
            {"id": "=1+2", "indikasi": "angka kurang: 7"},
            {"id": "=1+2", "indikasi": "angka berlebih: 9"},
        ])
        with (self.root / "strict" / "makna.csv").open(encoding="utf-8-sig", newline="") as f:
            self.assertEqual([r["id"] for r in csv.DictReader(f)], ["'=1+2", "'=1+2"])

    def test_invalid_row_is_an_error_even_without_strict(self):
        (self.root / "bad.csv").write_text("arabic,indonesian\nنص,\n", encoding="utf-8")
        self.run_cli(2, "bad.csv", "--out", "report")
        report = json.loads((self.root / "report" / "hasil.json").read_text(encoding="utf-8"))
        self.assertEqual(report["struktur"][0]["lokasi"], "row-0001")

    def test_reject_bad_files_and_json_options_before_writing(self):
        source = ROOT / "examples" / "corrected.csv"
        for option in ("--book", "--awal", "--akhir", "--katalog"):
            with self.subTest(option=option):
                self.run_cli(2, str(source), "--out", "unused", option, "1")
        for name, data in [("pairs.csv", b"\xff"), ("pairs.tsv", b"wrong\theader"),
                           ("pairs.txt", b"arabic,indonesian\nA,B\n")]:
            with self.subTest(name=name):
                (self.root / name).write_bytes(data)
                self.run_cli(2, name, "--out", "unused")
        self.assertFalse((self.root / "unused").exists())


if __name__ == "__main__":
    unittest.main()
