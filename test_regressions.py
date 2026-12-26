# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
"""Regression cases for Mihbarah JSON types and Arabic page boundaries."""

import json
import tempfile
import unittest
from pathlib import Path

from validasi import audit, boundary, load_catalogue, number_flags


EXAMPLE = Path(__file__).resolve().parent / "examples" / "corrected" / "001.json"


class NumericFields(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.chapter = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def check_invalid(self, record, field, value):
        # JSON booleans and integral-valued floats can compare equal to integers.
        original = record[field]
        record[field] = value
        try:
            (self.folder / "001.json").write_text(json.dumps(self.chapter), encoding="utf-8")
            issues = audit(self.folder, [1], 101)["struktur"]
            self.assertIn("ERROR", [row["tingkat"] for row in issues], issues)
        finally:
            record[field] = original

    def test_chapter_and_book_ids(self):
        for key, value in (("chapter", True), ("book_id", 101.0)):
            with self.subTest(field=key):
                self.check_invalid(self.chapter, key, value)

    def test_catalogue_rejects_non_integer_book_id(self):
        path = self.folder / "catalogue.json"
        path.write_text('{"book_id": 101.0, "batas": {}, "sha256": {}, "kajian": []}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "book_id"):
            load_catalogue(path, 101)

    def test_invalid_section_does_not_count_as_checked_boundary(self):
        self.chapter["sections"][0]["arabic"] = " "
        (self.folder / "001.json").write_text(json.dumps(self.chapter), encoding="utf-8")
        report = audit(self.folder, [1], 101)
        self.assertEqual(report["bab"][0]["batas"], 0)
        self.assertEqual(report["batas"], [])

    def test_counts_must_be_integers(self):
        for key, value in (
            ("section_count", 2.0),
            ("arabic_page_units", 2.0),
            ("indonesian_consumed", 2.0),
            ("indonesian_paragraphs", 2.0),
            ("indonesian_remaining", False),
        ):
            with self.subTest(field=key):
                self.check_invalid(self.chapter, key, value)

    def test_numbered_page_and_paragraph_range(self):
        section = self.chapter["sections"][0]
        section["api_pages"] = [1]
        self.check_invalid(section, "api_page", True)
        for key in ("page", "indonesian_start", "indonesian_end"):
            with self.subTest(field=key):
                self.check_invalid(self.chapter["page_reports"][0], key, True)


class NumberSignals(unittest.TestCase):
    def test_compatible_numeral_scripts_and_leading_zeroes(self):
        self.assertEqual(number_flags({"arabic": "١٩ ۰۷ ۰", "indonesian": "7 19 0"}), [])

    def test_repeated_omissions_are_counted(self):
        self.assertEqual(number_flags({"arabic": "٧ ۷ 7 ٢", "indonesian": "7 2"}),
                         ["angka kurang: 7 (×2)"])

    def test_boundary_numbers_in_numeric_order(self):
        left = {"arabic": "٢ ۱۰.", "indonesian": "Teks."}
        right = {"arabic": "نص.", "indonesian": "10 2."}
        self.assertEqual(boundary(left, right), ["angka → 2,10"])


class BoundarySignals(unittest.TestCase):
    def test_matching_sentence_endings(self):
        following = {"arabic": "الكتاب هنا.", "indonesian": "Buku itu ada di sini."}
        for source, translation in (
            ("قالت مريم: «نعم.»", "Maryam berkata, “Ya.”"),
            ("قالت مريم: «أين الكتاب؟»", "Maryam bertanya, “Di mana buku itu?”"),
            ("أين الكتاب?", "Di mana buku itu?"),
        ):
            with self.subTest(source=source):
                current = {"arabic": source, "indonesian": translation}
                self.assertEqual(boundary(current, following), [])

    def test_translation_finishes_a_question_too_early(self):
        first = {"arabic": "أين", "indonesian": "Di mana buku itu?"}
        second = {"arabic": "الكتاب؟ إنه هنا.", "indonesian": "Buku itu ada di sini."}
        self.assertIn("akhir kalimat berbeda", boundary(first, second))

    def test_jinak_is_not_jin(self):
        first = {"arabic": "تحدثا عن الجن.", "indonesian": "Mereka membicarakan makhluk halus."}
        second = {"arabic": "هذا الطائر أليف.", "indonesian": "Jinak sekali burung ini."}
        self.assertEqual(boundary(first, second), [])

    def test_jannah_does_not_mask_a_shifted_jinn_reference(self):
        first = {
            "arabic": "وصفت مريم الجنة.",
            "indonesian": "Maryam menjelaskan surga. Lalu ia menyebut jin",
        }
        second = {"arabic": "ثم ذكرت الجن مع الإنس.", "indonesian": "bersama manusia."}
        self.assertIn("kata ← الجن", boundary(first, second))


if __name__ == "__main__":
    unittest.main()
