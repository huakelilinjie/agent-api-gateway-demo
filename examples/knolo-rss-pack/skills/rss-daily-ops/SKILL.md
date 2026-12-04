---
name: rss-daily-ops
description: Run and verify the RSS daily sample offline or on an authorized public feed, with scheduling examples only.
---

# RSS daily operations

Offline verification from the repository root:

`python -m unittest discover -s examples/rss-daily -p "test_*.py" -v`

For an authorized public feed, run the CLI with explicit output paths, then repeat that CLI command to check deduplication:

`python examples/rss-daily/rss_daily.py --feed "https://blog.python.org/feeds/posts/default?alt=rss" --csv examples/rss-daily/items.csv --log examples/rss-daily/runs.jsonl`

Check the JSONL record for UTC `status` and counts, confirm the CSV header is `title,link,published`, and confirm exact links are unique. The sample's Windows validation used Python 3.14; do not claim other platforms were tested unless you test them.

Daily scheduling is configuration guidance only. In Windows Task Scheduler, select the installed Python executable, pass the feed/CSV/log arguments, choose an explicit working directory, and inspect the run log. On Linux/macOS, a reviewed cron entry can invoke the same command. This package does not create tasks, install a scheduler, or run continuously.

The public validation records a synthetic/offline test suite plus observations from public Python RSS and CPython Atom examples; it does not package articles, personal profiles, transcripts, or customer input. A successful sample run is not evidence that a client's existing script is installed or that model batching is configured.

Source and license boundary: <https://github.com/huakelilinjie/agent-api-gateway-demo/tree/ed4390ac4d6379544a1014166450fadb020a3e7b/examples/rss-daily>. The original sample is MIT-licensed; this note is independently authored under Apache-2.0.
