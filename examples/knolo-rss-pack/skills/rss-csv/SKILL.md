---
name: rss-csv
description: Preserve the RSS daily CSV contract for fields, dates, ordering, deduplication, and failure safety.
---

# RSS CSV contract

The output is UTF-8 CSV with exactly these columns, in this order:

`title,link,published`

- Preserve each feed's original publication-date string. If a publication date is absent, write an empty `published` cell; do not invent a timestamp or substitute an update time.
- Keep newly accepted rows in feed order. Existing rows remain ahead of newly accepted rows.
- Deduplicate exact non-empty links across consecutive runs. Entries without links use their title/date pair as the stable fallback identity.
- Replace the CSV atomically only after retrieval, XML parsing, and merge validation succeed. A fetch or parse failure leaves the existing CSV byte-for-byte unchanged.
- Reject an existing CSV with unexpected headers instead of silently migrating it. Keep the run log local and structured with UTC time, status, and counts; omit feed URLs and raw exception text.

This describes the sample's local data contract, not a promise about an arbitrary customer collector. Review any existing script and model-batching configuration before adapting it for a contract.

Source and license boundary: <https://github.com/huakelilinjie/agent-api-gateway-demo/tree/ed4390ac4d6379544a1014166450fadb020a3e7b/examples/rss-daily>. The original example remains MIT-licensed; this operational note is independently authored under Apache-2.0.
