# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Ahmad Fauzan
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from validasi import AR, ID, ROOT, audit, fingerprint

def unit(i,a,b):
    return dict(id=f'001-{i:04}',api_page=i,printed_page=str(i),volume='1',
                arabic=a,indonesian=b,translation_qc='PASS',alignment_qc='PASS')

class Audit(unittest.TestCase):

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.folder = self.root / 'aligned'
        self.folder.mkdir()
        self.a = unit(1, 'لا يعلمها', 'Tidak ada yang mengetahuinya selain Allah. Sang Pencipta:')
        self.b = unit(2, 'إلا الله، لأن الخالق لا يشبهه شيء', '“Tidak ada yang serupa.”')
        self.d = dict(
            chapter=1, book_id=8565, section_count=2, sections=[self.a, self.b], translation_qc='PASS', alignment_status='PASS',
            arabic_page_units=2, indonesian_consumed=2, indonesian_paragraphs=2, indonesian_remaining=0,
            page_reports=[dict(page=i, status='PASS', indonesian_start=i, indonesian_end=i,
                pair_validation={a + '_' + b: [] for a in ['missing', 'duplicate'] for b in ['arabic', 'indonesian']}) for i in (1, 2)])

    def check(self, known=None):
        (self.folder / '001.json').write_text(json.dumps(self.d))
        return audit(self.folder, [1], 8565, known)

    def test_pass_but_shift(self):
        r = self.check()
        self.assertFalse(r['struktur'])
        self.assertIn('الخالق', r['batas'][0]['sinyal'])

    def test_continuation(self):
        self.a[ID] = 'Tidak ada yang mengetahuinya'
        self.b[ID] = 'selain Allah. Sang Pencipta tidak diserupai apa pun.'
        self.assertFalse(self.check()['batas'][0]['sinyal'])

    def test_reverse(self):
        self.a[AR] = 'نص (٧٤)'
        self.b[ID] = 'Kutipan (74)'
        self.assertIn('angka → 74', self.check()['batas'][0]['sinyal'])

    def test_merged(self):
        self.b.update(api_pages=[2, 3], printed_pages=['2', '3'], alignment_qc='MERGED_PAGE_CONTINUATION')
        self.assertEqual([x['tingkat'] for x in self.check()['struktur']], ['REVIEW'])

    def test_gap(self):
        self.d['page_reports'][1]['indonesian_start'] = 1
        self.assertTrue(self.check()['struktur'])

    def test_no_report(self):
        del self.d['page_reports']
        self.assertEqual(self.check()['struktur'][0]['tingkat'], 'REVIEW')

    def test_text_missing(self):
        self.b[AR] = ' '
        self.assertTrue(self.check()['struktur'])

    def test_duplicate(self):
        self.b['id'] = self.a['id']
        self.assertTrue(self.check()['struktur'])

    def test_new_data(self):
        h = fingerprint(self.a[AR], self.a[ID], self.b[AR], self.b[ID])
        cat = {'001-0001': {'hash': h, 'status': 'MAJU'}}
        self.assertEqual(self.check(cat)['batas'][0]['status'], 'MAJU')
        self.a[ID] += ' revisi'
        self.assertEqual(self.check(cat)['batas'][0]['status'], 'BERUBAH_TINJAU')

    def test_omission(self):
        self.a.update(arabic='"والغلو" ومواقفه', indonesian='Sikap beliau sangat jelas.')
        self.assertTrue(self.check()['makna'])

    def test_malformed(self):
        (self.folder / '001.json').write_text('[')
        self.assertEqual(len(audit(self.folder, [1, 2], 8565)['struktur']), 2)

    def test_refuse_output_inside_source(self):
        cmd = [sys.executable, str(ROOT / 'validasi.py'), str(self.folder), '--out', str(self.folder / 'output')]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
        self.assertFalse((self.folder / 'output').exists())
if __name__ == '__main__':
    unittest.main()
