"""Small stdlib-only RSS/Atom -> CSV daily sample."""

from __future__ import annotations

import argparse, csv, json, os, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


HEADERS = ["title", "link", "published"]
MAX_BYTES = 1024 * 1024
MAX_TIMEOUT = 60.0
MAX_RETRIES = 2


class FeedError(Exception):
    """Safe, deliberately non-URL-bearing operational error."""


def validate_feed_url(url: str) -> None:
    try:
        parts = urlsplit(url)
    except ValueError:
        raise FeedError("invalid feed URL") from None
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        raise FeedError("invalid feed URL")


def fetch_feed(url: str, timeout: float = 10.0, retries: int = 2, opener=urlopen) -> bytes:
    validate_feed_url(url)
    if not 0 < timeout <= MAX_TIMEOUT or not isinstance(retries, int) or not 0 <= retries <= MAX_RETRIES:
        raise FeedError("invalid fetch limits")
    for attempt in range(retries + 1):
        try:
            request = Request(url, headers={"User-Agent": "rss-daily-demo/1.0"})
            response = opener(request, timeout=timeout)
            try:
                code = getattr(response, "status", None)
                if code is None and hasattr(response, "getcode"):
                    code = response.getcode()
                if code is not None and not 200 <= int(code) < 300:
                    if (int(code) == 429 or 500 <= int(code) <= 599) and attempt < retries:
                        continue
                    raise FeedError("HTTP response rejected")
                data = response.read(MAX_BYTES + 1)
            finally:
                close = getattr(response, "close", None)
                if callable(close):
                    close()
            if len(data) > MAX_BYTES:
                raise FeedError("feed exceeds size limit")
            return data
        except HTTPError as exc:
            code = int(getattr(exc, "code", 0) or 0)
            exc.close()
            if (code == 429 or 500 <= code <= 599) and attempt < retries:
                continue
            raise FeedError("HTTP request failed") from None
        except (URLError, TimeoutError, OSError):
            if attempt < retries:
                continue
            raise FeedError("network request failed") from None
    raise FeedError("network request failed")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(element: ET.Element, names: set[str]) -> str:
    for child in list(element):
        if _local(child.tag) in names:
            return "".join(child.itertext()).strip()
    return ""


def _link(element: ET.Element) -> str:
    fallback = ""
    for child in list(element):
        if _local(child.tag) != "link":
            continue
        value = (child.attrib.get("href") or "".join(child.itertext())).strip()
        if not value:
            continue
        if child.attrib.get("rel", "alternate") in {"alternate", ""}:
            return value
        fallback = fallback or value
    return fallback


def parse_feed(data: bytes) -> list[dict[str, str]]:
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, ValueError):
        raise FeedError("feed XML could not be parsed") from None
    records = []
    for element in root.iter():
        kind = _local(element.tag)
        if kind not in {"item", "entry"}:
            continue
        published = _child_text(element, {"pubdate", "date", "published"})
        records.append({"title": _child_text(element, {"title"}), "link": _link(element), "published": published})
    if not records:
        raise FeedError("feed has no RSS items or Atom entries")
    return records


def read_existing(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != HEADERS:
            raise ValueError("unexpected CSV headers")
        rows = []
        for row in reader:
            if None in row:
                raise ValueError("malformed CSV row")
            rows.append({key: row.get(key, "") or "" for key in HEADERS})
        return rows


def merge_rows(existing: list[dict[str, str]], incoming: list[dict[str, str]]) -> list[dict[str, str]]:
    result = []
    seen: set[tuple[str, ...]] = set()
    for row in existing + incoming:
        clean = {key: str(row.get(key, "") or "") for key in HEADERS}
        identity = ("link", clean["link"]) if clean["link"] else ("unlinked", clean["title"], clean["published"])
        if identity in seen:
            continue
        seen.add(identity)
        result.append(clean)
    return result


def write_csv_atomic(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        fd, temporary = tempfile.mkstemp(prefix=".rss-daily-", suffix=".csv", dir=path.parent)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=HEADERS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def log_run(path: Path, status: str, counts: dict[str, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"utc": utc_now(), "status": status, "counts": {key: int(value) for key, value in counts.items()}}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=True, separators=(",", ":")) + "\n")


def run_once(feed_url: str, csv_path: Path, log_path: Path | None = None, timeout: float = 10.0, retries: int = 2, fetcher=fetch_feed) -> dict[str, int]:
    log_path = log_path or Path(str(csv_path) + ".jsonl")
    existing = read_existing(csv_path)
    payload = fetcher(feed_url, timeout=timeout, retries=retries)
    incoming = parse_feed(payload)
    base = merge_rows([], existing)
    merged = merge_rows(base, incoming)
    counts = {"existing": len(base), "fetched": len(incoming), "added": len(merged) - len(base), "total": len(merged)}
    write_csv_atomic(csv_path, merged)
    log_run(log_path, "ok", counts)
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bounded RSS/Atom feed to UTF-8 CSV sample")
    parser.add_argument("--feed", required=True, help="caller-supplied HTTP(S) feed URL")
    parser.add_argument("--csv", required=True, type=Path, help="output CSV path")
    parser.add_argument("--log", type=Path, help="local JSONL run log path")
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--retries", type=int, default=2)
    args = parser.parse_args(argv)
    log_path = args.log or Path(str(args.csv) + ".jsonl")
    try:
        counts = run_once(args.feed, args.csv, log_path, args.timeout, args.retries)
    except (FeedError, ValueError, OSError):
        counts = {"existing": 0, "fetched": 0, "added": 0, "total": 0}
        try:
            counts["existing"] = len(read_existing(args.csv))
            counts["total"] = counts["existing"]
        except (ValueError, OSError):
            pass
        try:
            log_run(log_path, "error", counts)
        except OSError:
            pass
        print("rss_daily: run failed; check the output and run log", file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "counts": counts}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
