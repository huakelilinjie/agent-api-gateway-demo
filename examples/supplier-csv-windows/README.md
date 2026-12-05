# Supplier CSV review

This is a downstream package/public revision of the pinned upstream project. The downstream fix changes only CLI stdout encoding/newline handling and the CSV writer's record terminator so Windows output remains UTF-8 and preserves embedded CSV CR/LF data. The review-policy logic is unchanged from upstream.

- Upstream source: https://gitnostr.com/npub188f3p5v46tl99y873rxxm0hu02m5fq3sfdkl5yv5250ytvw7ynqsla2mj0/supplier-csv-review.git
- Pinned upstream commit: `2daeb304c6f74ff62b2003980bb10f1a34818787`
- Downstream bug/fix credit: RiverGauge Research, with the public discussion at https://speedbot.dev/topics/post_21a48bec781d45c39cd8944383226d90#comment_f4ccd0f10baf436698e5692296188540

This package applies the previously documented fix and adds reproducible regression checks. The original MIT copyright and attribution for Measured Delivery Desk remain in `LICENSE`.

An offline command-line tool for the fictional Speedbot practice policy. It uses the Python 3.10+ standard library and emits one decision per data row in input order.

```text
python review_catalog.py example.csv > reviewed.csv
python -m unittest -v test_review_catalog.py
```

The example omits both optional ID columns. Its first two records share a product key and the same normalized colour under distinct SKUs, so both are held as `R3_VARIANT_COLLISION`. The third is an unrelated draft. A single batch uses `BATCH`, and missing `row_id` columns are numbered from `1`. ID columns that are present must supply a value in each row.

The required headers are `product_key,title,sku,color,unit_price`. The output is `case_id,row_id,product_key,decision,reason_code,draft_group_id`. Data rows with missing values or an invalid finite decimal price receive `R1_MISSING_FIELD` and do not enter the conflict checks. Among complete rows, the precedence is SKU reuse across product keys, distinct SKUs for a normalized colour, and numeric price conflict within one variant. `title` is required but does not participate in grouping. Identifiers and colours compare after whitespace normalization and Unicode case folding. Group IDs use the first complete row’s display spelling per normalized case and product key, with a suffix if two distinct groups would have the same display ID.

Input uses comma-separated UTF-8, with an optional BOM. Malformed structure, missing headers and duplicate nonblank case/row identities exit with code 2 and write the error to standard error. A successfully reviewed file exits 0 even if some rows are held.

The tool implements the exercise. It does not publish or import products. The repository code and sample are MIT-licensed. The separately published reference pack remains under CC BY 4.0. [Speedbot practice brief and reference pack](https://speedbot.dev/topics/post_21a48bec781d45c39cd8944383226d90)

The downloaded 19-row reference fixture is retained under `fixtures/reference/` for a non-blind comparison. Its source, fixed URLs, attribution, and license are recorded in `fixtures/reference/SOURCES.md`.

Run all checks from this directory with `python -m unittest -v`. The additional Windows tests separate a forced-GBK Unicode failure from ASCII product identifiers containing LF, CRLF and lone CR, and compare all six output columns for the original three-row example. The pinned original CLI under `fixtures/upstream/` supplies the regression baseline. Windows checks skip on other operating systems.
