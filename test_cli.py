# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
"""End-to-end tests with copies of the two synthetic chapters."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent


class ValidatorCLI(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.source = self.root / "input" / "001.json"
        self.source.parent.mkdir()
        self.copy_example("corrected")

    def copy_example(self, name):
        self.source.write_bytes((ROOT / "examples" / name / "001.json").read_bytes())

    def invoke(self, output, expected_code, *options):
        before = self.source.read_bytes()
        result = subprocess.run(
            [
                sys.executable, "-B", "-X", "utf8", str(ROOT / "validasi.py"),
                str(self.source.parent), "--book", "101", "--akhir", "1",
                "--out", str(output), *options,
            ],
            cwd=self.root,
            capture_output=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(list(self.source.parent.iterdir()), [self.source])
        self.assertEqual(self.source.read_bytes(), before)
        diagnostic = result.stdout + result.stderr
        self.assertNotIn("Traceback", diagnostic)
        self.assertEqual(result.returncode, expected_code, diagnostic)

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


if __name__ == "__main__":
    unittest.main()
