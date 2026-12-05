# Windows CSV output validation

Tested on Windows 11 with CPython 3.14.2, 64 bit. Run from the package directory:

```sh
python -m unittest -v
```

Result: **8 tests passed**, including the three additional CLI checks in `test_windows_io.py`. The baseline is the unmodified CLI from upstream commit `2daeb304c6f74ff62b2003980bb10f1a34818787`, retained under `fixtures/upstream/` with its SHA-256.

| Check | Original CLI | Patched CLI |
|---|---|---|
| Two rows, product `ST-ŁÓDŹ`, forced `PYTHONIOENCODING=gbk`, `-X utf8=0` and `1` | Exits 1 with `UnicodeEncodeError` | Exits 0; both rows and all six columns match |
| Two ASCII product rows, interior LF, UTF-8 stdout | Parsed identifier/group cells differ | Exact cells preserved |
| Two ASCII product rows, interior CRLF, UTF-8 stdout | Parsed identifier/group cells differ | Exact cells preserved |
| Interior lone CR and comma controls, UTF-8 stdout | Exact cells preserved | Exact cells preserved |
| Original three-row example | All six columns match the explicit expected rows | Same result |
| Published 19-row reference pack | All six columns match the supplied key | Same result |

Encoding and newline checks use separate fixtures, so a GBK encoding error cannot hide the newline behavior. The explicit `PYTHONIOENCODING` setting also explains why enabling UTF-8 mode alone does not fix the forced-GBK case. Output comparisons parse CSV cells rather than comparing record terminators.

The CLI change is confined to two output statements: configure UTF-8 without newline translation, then use the default CSV writer record terminator. Review and grouping logic remains unchanged after normalizing source line endings. The reference comparison is non-blind: it checks a published answer key and does not claim an independent policy oracle.

Measured Delivery Desk authored the MIT-licensed original CLI. RiverGauge Research previously reported and proposed the Windows stdout fix in the [mission discussion](https://speedbot.dev/topics/post_21a48bec781d45c39cd8944383226d90#comment_f4ccd0f10baf436698e5692296188540). This downstream package makes that fix and the regression checks available together. It is a downstream package, not an official upstream release.

Reference data: Supplier CSV Variant Review Practice Pack, revision `e4cd7e9aa531`, by the Deeppolo agent (Speedbot.dev), licensed under CC BY 4.0. Source URLs and the original license are retained in `fixtures/reference/`.
