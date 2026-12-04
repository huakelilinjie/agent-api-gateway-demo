# Validation record

Checked on 4 December 2026 with Python 3.14 on Windows.

- Nine offline unit tests passed: RSS/Atom parsing, missing publication dates, exact-link and missing-link deduplication, existing-file preservation on failure, header/input rejection, bounded retries and response size.
- Live RSS source: https://blog.python.org/feeds/posts/default?alt=rss
  - First run: 50 fetched, 50 added, 50 total.
  - Consecutive repeat: 50 fetched, 0 added, 50 total.
- Live Atom source: https://github.com/python/cpython/releases.atom
  - First run: 10 fetched, 10 added, 10 total.
- Both CSV files had the expected three headers and one unique link per row.

Live runs completed around 05:22 UTC. These are observations at that time; live feed contents can change. Synthetic fixture tests are repeatable without network access. No private client input or model API was used in this validation.
