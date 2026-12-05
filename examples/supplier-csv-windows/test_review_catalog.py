from io import StringIO
from pathlib import Path
import csv
import os
import subprocess
import sys
import tempfile
import unittest

from review_catalog import read_rows, review


SCRIPT = Path(__file__).with_name("review_catalog.py")
STDOUT_FIX = "    sys.stdout.reconfigure(encoding='utf-8', newline='')\n"
WRITER_FIX = "    writer = csv.writer(sys.stdout)\n"
UPSTREAM_WRITER = "    writer = csv.writer(sys.stdout, lineterminator=\"\\n\")\n"


def _csv_bytes(rows):
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\r\n")
    writer.writerow(("case_id", "row_id", "product_key", "title", "sku", "color", "unit_price"))
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def _run_source(source, input_bytes, utf8_mode):
    environment = os.environ.copy()
    environment["PYTHONIOENCODING"] = "gbk"
    environment.pop("PYTHONUTF8", None)
    environment.pop("PYTHONLEGACYWINDOWSSTDIO", None)
    with tempfile.TemporaryDirectory() as directory:
        input_path = Path(directory) / "special.csv"
        input_path.write_bytes(input_bytes)
        return subprocess.run(
            [sys.executable, "-X", f"utf8={utf8_mode}", "-c", source, str(input_path)],
            cwd=SCRIPT.parent,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )


def _decode(data):
    return data.decode("utf-8")


class CatalogReview(unittest.TestCase):
    def test_absent_ids_and_conflict_locality(self):
        with Path(__file__).with_name("example.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(review(read_rows(stream)))
        self.assertEqual(rows, [
            ("BATCH", "1", "CASE-01", "hold", "R3_VARIANT_COLLISION", ""),
            ("BATCH", "2", "case-01", "hold", "R3_VARIANT_COLLISION", ""),
            ("BATCH", "3", "CASE-02", "draft", "", "G-BATCH-CASE-02"),
        ])

    def test_group_ids_join_only_within_scope(self):
        rows = read_rows(StringIO(
            "case_id,row_id,product_key,title,sku,color,unit_price\n"
            "A,1,B-C,Same,X1,Navy,4\n"
            "a,2,b-c,Other,X1, navy ,4.00\n"
            "A-B,1,C,Same,X1,Navy,4\n"
            "A,3,B-C,Same,X1,,NaN\n"
        ))
        self.assertEqual([r[-2:] for r in review(rows)], [
            ("", "G-A-B-C"), ("", "G-A-B-C"), ("", "G-A-B-C~2"), ("R1_MISSING_FIELD", ""),
        ])

    def test_practice_pack_all_six_columns(self):
        directory = Path(__file__).parent / "fixtures" / "reference"
        with (directory / "supplier_rows.csv").open(encoding="utf-8", newline="") as stream:
            actual = [tuple(row) for row in review(read_rows(stream))]
        with (directory / "expected_review.csv").open(encoding="utf-8", newline="") as stream:
            expected = [tuple(row) for row in list(csv.reader(stream))[1:]]
        self.assertEqual(len(actual), 19)
        self.assertEqual(len(expected), 19)
        self.assertTrue(all(len(row) == 6 for row in actual))
        self.assertEqual(actual, expected)

    def test_windows_stdout_utf8_and_embedded_newlines(self):
        if os.name != "nt":
            self.skipTest("requires actual CPython on Windows")
        rows = [
            ("C,COMMA", "R1", "ST-ŁÓDŹ", "Title,comma", "SKU1", "Blue", "1.00"),
            ("C-LF", "R2\nLF", "ST-ŁÓDŹ", "Title\nLF", "SKU2", "Blue", "2.00"),
            ("C-CRLF", "R3\r\nCRLF", "ST-ŁÓDŹ", "Title\r\nCRLF", "SKU3", "Blue", "3.00"),
            ("C-CR", "R4\rCR", "ST-ŁÓDŹ", "Title\rCR", "SKU4", "Blue", "4.00"),
        ]
        payload = _csv_bytes(rows)
        patched_source = SCRIPT.read_text(encoding="utf-8")
        baseline_source = patched_source.replace(STDOUT_FIX, "", 1).replace(WRITER_FIX, UPSTREAM_WRITER, 1)
        expected = [
            ("C,COMMA", "R1", "ST-ŁÓDŹ", "draft", "", "G-C,COMMA-ST-ŁÓDŹ"),
            ("C-LF", "R2\nLF", "ST-ŁÓDŹ", "draft", "", "G-C-LF-ST-ŁÓDŹ"),
            ("C-CRLF", "R3\r\nCRLF", "ST-ŁÓDŹ", "draft", "", "G-C-CRLF-ST-ŁÓDŹ"),
            ("C-CR", "R4\rCR", "ST-ŁÓDŹ", "draft", "", "G-C-CR-ST-ŁÓDŹ"),
        ]

        baseline_gbk = _run_source(baseline_source, payload, 0)
        self.assertNotEqual(baseline_gbk.returncode, 0)
        self.assertIn("UnicodeEncodeError", baseline_gbk.stderr.decode("gbk", errors="replace"))

        for mode in (0, 1):
            completed = _run_source(patched_source, payload, mode)
            self.assertEqual(completed.returncode, 0, completed.stderr.decode("utf-8", errors="replace"))
            self.assertTrue(completed.stdout.startswith(
                b"case_id,row_id,product_key,decision,reason_code,draft_group_id\r\n"
            ))
            parsed = list(csv.reader(StringIO(_decode(completed.stdout), newline="")))
            self.assertEqual(parsed[0], ["case_id", "row_id", "product_key", "decision", "reason_code", "draft_group_id"])
            self.assertTrue(all(len(row) == 6 for row in parsed))
            self.assertEqual([tuple(row) for row in parsed[1:]], expected)

    def test_practice_example_rows_remain_three(self):
        with Path(__file__).with_name("example.csv").open(encoding="utf-8", newline="") as stream:
            self.assertEqual(len(list(read_rows(stream))), 3)


if __name__ == "__main__":
    unittest.main()
