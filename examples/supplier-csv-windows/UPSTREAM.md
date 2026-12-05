# Upstream pin and downstream diff scope

## Source pin

- Repository: https://gitnostr.com/npub188f3p5v46tl99y873rxxm0hu02m5fq3sfdkl5yv5250ytvw7ynqsla2mj0/supplier-csv-review.git
- Commit: `2daeb304c6f74ff62b2003980bb10f1a34818787`
- Source extraction: the five release files were read from this commit with `git show`; the upstream Git worktree was not edited.

## Downstream scope

- `review_catalog.py`: CLI-only stdout reconfiguration to UTF-8/no newline translation, plus the default `csv.writer(sys.stdout)` terminator. Review and grouping logic is unchanged.
- `test_review_catalog.py`: retains the upstream unit coverage and adds subprocess regression coverage for Windows CPython, forced `PYTHONIOENCODING=gbk`, `-X utf8=0/1`, Unicode `ST-ŁÓDŹ`, quoted comma, LF, CRLF, and lone-CR fields, plus the 19-row six-column reference comparison.
- `README.md`: records downstream provenance, source pin, fix credit, and package status.
- `LICENSE` and `example.csv`: copied from the pinned upstream tree unchanged.
- `fixtures/reference/`: public practice-pack data downloaded only from the fixed URLs listed in `SOURCES.md`; the third-party checker was not executed.
- `test_windows_io.py`: additional original CLI regressions separating encoding and product-identifier newline cases, with a complete six-column example check.
- `fixtures/upstream/`: the unmodified pinned MIT CLI and a source/hash record for the regression baseline.
- `VALIDATION.md`: the measured test matrix, scope and attribution.

The package is a downstream public revision, not an official upstream release and not a claim that the entire upstream mission is complete.
