# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
"""Unit tests for the single-file table format."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from parallel_text import audit_pairs
from validasi import boundary, meaning


class ParallelText(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)

    def check(self, text, suffix=".csv"):
        path = self.folder / ("pairs" + suffix)
        path.write_bytes(text.encode("utf-8"))
        return audit_pairs(path, boundary, meaning)

    def test_bom_quoted_cells_and_checksum(self):
        text = (
            '\ufeffpage,id,indonesian,arabic,notes\r\n'
            'iv,left,"Saya menulis,\r\nlalu membaca 7 buku.",كتبت.,private\r\n'
            'v,right,"Kemarin.",وقرأت ٧ كتب أمس.,ignored\r\n'
        )
        report = self.check(text)
        self.assertEqual(report["struktur"], [])
        self.assertEqual(report["bab"], [dict(
            bab=1, bagian=2, laporan=0, batas=1, sha256=hashlib.sha256(text.encode()).hexdigest()
        )])
        self.assertEqual(report["batas"], [dict(
            bab=1, kiri="left", kanan="right", hal_kiri="iv", hal_kanan="v",
            status="TINJAU", sinyal="angka ← 7"
        )])
        for word in ("private", "ignored", "كتبت", "menulis"):
            self.assertNotIn(word, json.dumps(report, ensure_ascii=False))

    def test_tsv_default_ids_and_no_page(self):
        report = self.check("arabic\tindonesian\nنص ١.\tTeks 1.\nنص ٢.\tTeks 2.\n", ".TSV")
        self.assertEqual(report["batas"], [dict(
            bab=1, kiri="row-0001", kanan="row-0002", hal_kiri="", hal_kanan="",
            status="TANPA_SINYAL", sinyal=""
        )])

    def test_single_row_uses_meaning_rules(self):
        report = self.check("arabic,indonesian\nالشرك الأصغر,syirik besar\n")
        self.assertEqual(report["makna"], [dict(id="row-0001", indikasi="syirik kecil / besar")])
        self.assertFalse(report["batas"])
        self.assertFalse(report["antarbab"])

    def test_invalid_rows_break_adjacency(self):
        for bad in ("s1,نص,Teks", "  ,نص,Teks", "s2,  ,Teks", "s2,نص,",
                    "s2,نص", "s2,نص,Teks,extra", ""):
            with self.subTest(bad=bad):
                report = self.check(
                    "id,arabic,indonesian\n s1 ,نص.,Teks 7.\n"
                    + bad + "\ns3,نص ٧.,Teks.\ns4,نص.,Teks.\n"
                )
                self.assertEqual(len(report["struktur"]), 1)
                issue = report["struktur"][0]
                self.assertEqual(issue["tingkat"], "ERROR")
                self.assertEqual(issue["lokasi"], "row-0002")
                self.assertEqual(report["bab"][0]["batas"], 1)
                self.assertEqual([(r["kiri"], r["kanan"]) for r in report["batas"]], [("s3", "s4")])

    def test_malformed_tables(self):
        for text in ("", "arabic,indonesian\n", "arabic,id\n", "arabic,indonesian,\n",
                     "arabic,indonesian, arabic\n", 'arabic,indonesian\n"نص,Teks'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.check(text)


if __name__ == "__main__":
    unittest.main()
