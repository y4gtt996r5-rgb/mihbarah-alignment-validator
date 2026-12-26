# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
"""Compare the browser's table checks with the Python CLI on identical input."""

import csv
import io
import json
import shutil
import subprocess
import unittest
from functools import partial
from pathlib import Path
from types import SimpleNamespace

from parallel_text import audit_pairs
from validasi import boundary, meaning


ROOT = Path(__file__).resolve().parent
NODE = shutil.which("node")
RUNNER = """
require('./docs/engine.js');
const {audit, csv} = globalThis.Mihbarah;
const data = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
function run({text, delimiter, numbers}) {
    try {
        return audit(text, delimiter, numbers);
    } catch (error) {
        return {error: error.message};
    }
}
process.stdout.write(JSON.stringify(data.rows ? csv(data.rows) : data.cases.map(run)));
"""


@unittest.skipUnless(NODE, "Install Node.js to run browser engine parity tests")
class BrowserEngine(unittest.TestCase):
    def browser(self, **payload):
        result = subprocess.run(
            [NODE, "-e", RUNNER], cwd=ROOT, timeout=30, capture_output=True,
            input=json.dumps(payload).encode("ascii"),
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", errors="replace"))
        return json.loads(result.stdout)

    def compare(self, samples):
        cases = [dict(text=text, delimiter=delimiter, numbers=numbers)
                 for text, delimiter in samples for numbers in (False, True)]
        reports = self.browser(cases=cases)
        self.assertEqual(len(reports), len(cases))
        for case, actual in zip(cases, reports):
            with self.subTest(**case):
                source = SimpleNamespace(
                    suffix=".tsv" if case["delimiter"] == "\t" else ".csv",
                    read_bytes=case["text"].encode,
                )
                check = partial(meaning, check_numbers=case["numbers"])
                expected = audit_pairs(source, boundary, check)
                del expected["bab"][0]["sha256"]  # Computed by the browser worker.
                self.assertNotIn("error", actual)
                records = actual.pop("records")
                self.assertEqual(len(records), expected["bab"][0]["bagian"])
                self.assertEqual(actual, expected)

    def test_published_examples(self):
        self.compare([((ROOT / "examples" / name).read_text(encoding="utf-8"), ",")
                      for name in ("shifted.csv", "corrected.csv")])

    def test_quoted_fields_and_unicode(self):
        self.compare([
            ('\ufeffpage,id,indonesian,arabic,notes\r\n'
             'i,x,"Ia berkata, ""Ya.""\r\nLalu 7.",قالت مريم «نعم.»,ignored\r\n'
             'ii,y,Kemarin.,وكتبت ٧ ملاحظات.,ignored\r\n', ","),
            ("arabic\tindonesian\n٢ ۱۰ ۳ ٣.\tTeks 3.\nنص ٠٧.\t10 2 07.", "\t"),
        ])

    def test_terms_and_meaning(self):
        self.compare([(
            "arabic,indonesian\nوَصَفَتْ مَرْيَمُ الْجَنَّةَ.,Maryam menjelaskan surga dan jin\n"
            "ثم ذكرت الجن مع الإنس.,bersama manusia.\nالشرك الأصغر,syirik besar\n"
            "والغلو في ذلك.,<em>Sikap itu.</em>\n", ","
        )])

    def test_structural_errors_break_adjacency(self):
        self.compare([(
            "id,arabic,indonesian\n a ,نص.,Teks 7.\na,نص.,Teks.\nb,نص ٧.,Teks.\n"
            "c, ,Teks.\nd,نص.,\n,نص.,Teks.\n\ne,نص.\nf,نص.,Teks.,extra\n", ","
        )])

    def test_malformed_input_is_rejected(self):
        cases = [dict(text=text, delimiter=",") for text in (
            "", "arabic,indonesian\n", "id,arabic\n", "arabic,indonesian, arabic\n",
            'arabic,indonesian\n"نص,Teks', 'arabic,indonesian\n"نص"x,Teks',
        )]
        reports = self.browser(cases=cases)
        self.assertEqual(len(reports), len(cases))
        for case, report in zip(cases, reports):
            with self.subTest(**case):
                self.assertTrue(report.get("error"), report)

    def test_csv_export_escapes_spreadsheet_formulas_and_quotes(self):
        rows = [{"id": " =1+2", "note": 'Teks, "Arab"\nنص'}, {"id": "@x", "note": "+7"}]
        data = self.browser(rows=rows)
        self.assertTrue(data.startswith("\ufeff"))
        self.assertIn("\r\n", data)
        reader = csv.DictReader(io.StringIO(data[1:]), strict=True)
        self.assertEqual(list(reader), [
            {"id": "' =1+2", "note": rows[0]["note"]}, {"id": "'@x", "note": "'+7"}
        ])
