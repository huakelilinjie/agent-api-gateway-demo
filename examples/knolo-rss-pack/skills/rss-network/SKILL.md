---
name: rss-network
description: Read a caller-supplied public RSS or Atom feed within bounded network and retry limits.
---

# RSS network boundary

Use this note for the retrieval boundary of the RSS daily CSV example.

- Accept only a caller-supplied `http://` or `https://` feed URL. Treat the URL as sensitive input: do not copy it to run logs, receipts, source control, or chat output beyond an explicitly approved public example.
- Read the feed body only. Do not add cookies, bearer tokens, mailbox access, private Google Alerts URLs, model API keys, customer data, or article archives to this workflow.
- The example caps the response at 1 MiB and uses a finite timeout. Its default timeout is 10 seconds and the implementation rejects values above 60 seconds.
- Retry at most two times, and only for network failures, HTTP 429, or HTTP 5xx. Do not retry malformed XML or ordinary 4xx responses. A failed fetch or parse must not replace the prior CSV.
- Accept parseable XML even when the server advertises a generic content type; content type is not a substitute for parsing.

Do not infer that a successful HTTP response is a valid feed. Parse the bounded body, then report only safe counts and status. This is an operational boundary, not permission to contact a private source.

Source and license boundary: the public implementation and validation are at <https://github.com/huakelilinjie/agent-api-gateway-demo/tree/ed4390ac4d6379544a1014166450fadb020a3e7b/examples/rss-daily>. The original RSS example is separately MIT-licensed; this short knowledge note is independently authored under Apache-2.0 and does not claim client deployment.
