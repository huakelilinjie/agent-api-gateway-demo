import json
import tempfile
import unittest
from pathlib import Path
from rss_daily import MAX_BYTES, FeedError, fetch_feed, merge_rows, parse_feed, read_existing, run_once


ROOT = Path(__file__).parent


class RssDailyTests(unittest.TestCase):
    def test_updated_time_is_not_invented_as_publication_time(self):
        data = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><updated>later</updated><published>original</published></entry><entry><updated>only-update</updated></entry></feed>'
        rows = parse_feed(data)
        self.assertEqual([row['published'] for row in rows], ['original', ''])

    def test_distinct_items_without_links_are_preserved_and_deduplicated(self):
        rows = [{'title': 'First', 'link': '', 'published': ''}, {'title': 'Second', 'link': '', 'published': ''}]
        self.assertEqual(merge_rows(rows, rows), rows)

    def test_parse_synthetic_rss_preserves_order_and_blank_date(self):
        rows = parse_feed((ROOT / "fixtures" / "synthetic_rss.xml").read_bytes())

        self.assertEqual([row["title"] for row in rows], ["RSS first item", "RSS item without a date"])
        self.assertEqual(rows[0]["published"], "Tue, 01 Dec 2026 10:00:00 GMT")
        self.assertEqual(rows[1]["published"], "")

    def test_parse_synthetic_atom_namespace_and_blank_date(self):
        rows = parse_feed((ROOT / "fixtures" / "synthetic_atom.xml").read_bytes())

        self.assertEqual(rows[0]["link"], "https://example.test/atom/1")
        self.assertEqual(rows[1]["title"], "Atom entry without a date")
        self.assertEqual(rows[1]["published"], "")

    def test_repeat_runs_keep_exact_links_once(self):
        payload = (ROOT / "fixtures" / "synthetic_rss.xml").read_bytes()
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            folder = Path(temp)
            csv_path, log_path = folder / "items.csv", folder / "runs.jsonl"
            fetcher = lambda _url, **_kwargs: payload
            first = run_once("https://example.test/feed", csv_path, log_path, fetcher=fetcher)
            second = run_once("https://example.test/feed", csv_path, log_path, fetcher=fetcher)
            rows = read_existing(csv_path)
            logs = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(first["added"], 2)
        self.assertEqual(second["added"], 0)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len({row["link"] for row in rows}), 2)
        self.assertEqual([entry["status"] for entry in logs], ["ok", "ok"])
        self.assertTrue(all(set(entry) == {"utc", "status", "counts"} for entry in logs))
        self.assertNotIn("example.test/feed", json.dumps(logs))

    def test_failure_preserves_existing_csv(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            csv_path = Path(temp) / "items.csv"
            csv_path.write_text("title,link,published\nold,https://example.test/old,\n", encoding="utf-8")
            before = csv_path.read_bytes()

            def failing_fetcher(_url, **_kwargs):
                raise FeedError("network request failed")

            with self.assertRaises(FeedError):
                run_once("https://example.test/private-feed", csv_path, fetcher=failing_fetcher)
            self.assertEqual(csv_path.read_bytes(), before)

    def test_retries_are_finite_and_only_retryable_statuses_retry(self):
        payload = (ROOT / "fixtures" / "synthetic_atom.xml").read_bytes()
        calls = []

        def busy_then_ok(request, timeout):
            calls.append((request.full_url, timeout))
            if len(calls) < 3:
                return FakeResponse(b"", 503)
            return FakeResponse(payload, 200)

        self.assertEqual(fetch_feed("https://example.test/feed", retries=2, opener=busy_then_ok), payload)
        self.assertEqual(len(calls), 3)

        bad_calls = []

        def forbidden(request, timeout):
            bad_calls.append(request.full_url)
            return FakeResponse(b"", 403)

        with self.assertRaises(FeedError):
            fetch_feed("https://example.test/feed", retries=2, opener=forbidden)
        self.assertEqual(len(bad_calls), 1)

    def test_invalid_url_and_existing_headers_are_rejected(self):
        with self.assertRaises(FeedError):
            fetch_feed("ftp://example.test/feed", retries=0)
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            path = Path(temp) / "bad.csv"
            path.write_text("title,link\nwrong,https://example.test/wrong\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_existing(path)

    def test_response_size_is_bounded(self):
        with self.assertRaises(FeedError):
            fetch_feed(
                "https://example.test/feed",
                retries=0,
                opener=lambda _request, **_kwargs: FakeResponse(b"x" * (MAX_BYTES + 1)),
            )


class FakeResponse:
    status = 200

    def __init__(self, data, status=200):
        self.data = data
        self.status = status

    def read(self, _limit):
        return self.data

    def close(self):
        pass


if __name__ == "__main__":
    unittest.main()

