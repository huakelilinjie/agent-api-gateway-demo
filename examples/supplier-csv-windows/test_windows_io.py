# SPDX-License-Identifier: MIT
"""Independent CLI checks separating encoding from embedded identifier newlines."""
import csv
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
BASELINE = ROOT / 'fixtures' / 'upstream' / 'review_catalog.py'
PATCHED = ROOT / 'review_catalog.py'
FIELDS = ['case_id', 'row_id', 'product_key', 'decision', 'reason_code', 'draft_group_id']


def run_cli(script, payload, encoding, mode=0):
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = encoding
    env.pop('PYTHONUTF8', None)
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / 'input.csv'
        source.write_bytes(payload)
        return subprocess.run([sys.executable, '-X', f'utf8={mode}', str(script), str(source)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=15)


def input_bytes(key):
    out = StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(['product_key', 'title', 'sku', 'color', 'unit_price'])
    writer.writerows([[key, 'Synthetic tray', 'SKU-1', 'Blue', '1.00'],
                     ['Chair', 'Unrelated control', 'SKU-2', 'Red', '2.00']])
    return out.getvalue().encode('utf-8')


def parse(data):
    return list(csv.reader(StringIO(data.decode('utf-8'), newline='')))


def expected(key):
    return [FIELDS, ['BATCH', '1', key, 'draft', '', 'G-BATCH-' + key],
            ['BATCH', '2', 'Chair', 'draft', '', 'G-BATCH-Chair']]


@unittest.skipUnless(os.name == 'nt', 'requires actual Windows text-mode output')
class WindowsOutput(unittest.TestCase):
    def test_unicode_under_forced_gbk(self):
        key = 'ST-\u0141\u00d3D\u0179'
        for mode in (0, 1):
            with self.subTest(mode=mode):
                baseline = run_cli(BASELINE, input_bytes(key), 'gbk', mode)
                self.assertNotEqual(baseline.returncode, 0)
                self.assertIn(b'UnicodeEncodeError', baseline.stderr)
                patched = run_cli(PATCHED, input_bytes(key), 'gbk', mode)
                self.assertEqual(patched.returncode, 0)
                self.assertEqual(parse(patched.stdout), expected(key))

    def test_ascii_embedded_product_keys_independently_of_encoding(self):
        for separator in ('\n', '\r\n', '\r', ','):
            key = 'Part' + separator + 'A'
            with self.subTest(separator=repr(separator)):
                baseline = run_cli(BASELINE, input_bytes(key), 'utf-8')
                self.assertEqual(baseline.returncode, 0)
                baseline_rows = parse(baseline.stdout)
                if separator in (',', '\r'):
                    self.assertEqual(baseline_rows, expected(key))
                else:
                    self.assertNotEqual(baseline_rows, expected(key))
                patched = run_cli(PATCHED, input_bytes(key), 'utf-8')
                self.assertEqual(patched.returncode, 0)
                self.assertEqual(parse(patched.stdout), expected(key))

    def test_original_example_all_six_columns(self):
        payload = (ROOT / 'example.csv').read_bytes()
        wanted = [FIELDS, ['BATCH', '1', 'CASE-01', 'hold', 'R3_VARIANT_COLLISION', ''],
                  ['BATCH', '2', 'case-01', 'hold', 'R3_VARIANT_COLLISION', ''],
                  ['BATCH', '3', 'CASE-02', 'draft', '', 'G-BATCH-CASE-02']]
        for script in (BASELINE, PATCHED):
            result = run_cli(script, payload, 'gbk')
            self.assertEqual(result.returncode, 0)
            self.assertEqual(parse(result.stdout), wanted)


if __name__ == '__main__':
    unittest.main()
