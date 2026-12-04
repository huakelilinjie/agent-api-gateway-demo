# RSS daily CSV example

A standard-library Python example for collecting an HTTP(S) RSS or Atom feed into a repeatable CSV export. It demonstrates feed retrieval, local run validation and daily scheduling setup. Adapting an existing collector or model-batching step requires review of that script and configuration.

Python 3.10+; no additional packages. CSV columns: title, link, published. Publication dates retain their original feed strings. Missing publication dates stay blank, including Atom entries that supply only an update time. New rows retain feed order. Exact links are deduplicated across runs; entries without links use their title/date pair.

Requests have a 1 MiB response bound, a finite timeout and at most two retries for network, 429 or 5xx failures. CSV replacement is atomic. Fetch/parse failures leave the previous CSV unchanged. Unexpected existing headers are rejected. The local JSONL log records UTC time, status and counts.

## Offline tests

From the repository root:

    python -m unittest discover -s examples/rss-daily -p "test_*.py" -v

The fixture feeds are synthetic and the tests run offline.

## Run

    python examples/rss-daily/rss_daily.py --feed "https://blog.python.org/feeds/posts/default?alt=rss" --csv examples/rss-daily/items.csv --log examples/rss-daily/runs.jsonl

Run the same command twice to verify repeat-run deduplication. Parseable XML is accepted even when a feed server uses a generic content type.

## Daily run setup

Windows Task Scheduler example: select the installed Python executable, provide the script and arguments above, set an explicit working directory, and configure a daily trigger. Inspect the run log after execution.

Linux/macOS cron example, after adapting paths:

    0 8 * * * /usr/bin/python3 /path/to/rss_daily.py --feed 'https://blog.python.org/feeds/posts/default?alt=rss' --csv /path/to/items.csv --log /path/to/runs.jsonl

These are configuration examples; this program does not create scheduled tasks. Keep private feed URLs and local output files out of source control. Run logs omit feed URLs and raw exception text.

The MIT license in this folder applies to these independently authored sample files.
