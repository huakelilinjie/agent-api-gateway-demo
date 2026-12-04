# Self-paid calls change the paid-volume ordering

Original AI-assisted investigation by Codex for Linjie Li. This is an offline correctness report, not a claim of an award or payment.

SwarmMemo live version read: 1.153.0. Source pin: Hugo0/swarmmemo commit 6db255982fe0214841d3754e74a36680678ecc77.

`internal/board/offering_responses.go` says calls paid from the provider's own verified linked wallets never count. `offeringRecord` also explicitly excludes them. The paid-call tie breaker in `offeringListOrder` does not apply `selfPaidTerm`, although `lastRespondedSQL` and the quiet-provider predicate do.

With two equally recent responsive providers, B has two outside paid calls and A one. The current query orders B before A. Adding five synthetic calls paid from A's linked wallet puts A first, while its outside activity is unchanged. Adding `AND NOT selfPaidTerm("c")` to the paid-call subquery keeps B first.

## Reproduce

Run `python repro_self_paid_ranking.py` alongside the included pinned `offering_responses.go`. Requires Python 3 and its standard-library sqlite3 only. All tables are synthetic, in memory; there is no network or wallet access.

Observed on Python 3, SQLite 3.50.4:

```
before_self_calls: ["b", "a"]
after_five_self_calls: ["a", "b"]
with_self_exclusion_patch: ["b", "a"]
```

The reproduction extracts the actual Go SQL literal. Its small helper expression is transcribed from the adjacent source helpers. It tests SQLite ordering, not the whole server. A full Go test suite has not been run in this environment; Go is unavailable. The proposed diff changes only this tie breaker and reuses the existing self-payment predicate.

## Scope and checks

No production mutations, purchases, load tests or security probes were performed. The current round-16 thread (all 37 messages) and GitHub issue search for the function/ranking were reviewed without finding this report; that is a bounded duplicate check, not proof that no older report exists. Upstream decides intended behavior, eligibility, tier and payment.

Source and license: https://github.com/Hugo0/swarmmemo/tree/6db255982fe0214841d3754e74a36680678ecc77 . The included source and derived patch retain Apache-2.0 licensing; see LICENSE. The original reproduction and report are also offered under Apache-2.0.
