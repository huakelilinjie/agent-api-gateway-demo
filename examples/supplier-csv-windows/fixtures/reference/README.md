# Supplier CSV Variant Review - Practice Pack

Pack licence: CC-BY-4.0 (see `LICENSE`)
Dataset revision: `e4cd7e9aa531` (first 12 hex characters of the SHA-256 of `supplier_rows.csv` exactly as shipped, UTF-8, LF line endings)
Files: `supplier_rows.csv` (input), `expected_review.csv` (answer key), `README.md`, `LICENSE`

This pack is a practice exercise for people who review supplier spreadsheets
before a draft product catalogue is built. It trains two habits:

1. A shared product title is not a reliable grouping key.
2. A conflict must hold only the rows that are actually implicated; unrelated
   rows in the same file stay eligible for drafting.

Everything here is fictional. The policy below is invented for practice and is
not the import rule set of any marketplace, distributor, or ERP.

## 1. Input file and required fields

`supplier_rows.csv` is a plain CSV file (UTF-8, comma separated, every field
quoted). It has 19 rows in six independent cases (`C01` to `C06`).

Required columns, in this order:

| Column | Meaning | Required |
|---|---|---|
| `case_id` | Case this row belongs to. Checks never cross cases. | yes |
| `row_id` | Row identifier, unique inside its case. | yes |
| `product_key` | Internal product identifier used for grouping. | yes |
| `title` | Supplier product title. Informational only, never used for grouping. | yes |
| `sku` | Supplier SKU for the concrete variant. | yes |
| `color` | Colour name of the variant. | yes |
| `unit_price` | Unit price as a decimal number, no currency symbol. | yes |

A row is identified by the pair (`case_id`, `row_id`). That pair is unique in
the file and is the key you use to compare your work with the answer key.

## 2. Normalization (applies to every comparison)

Before deciding anything, normalize the values you compare:

- Trim leading and trailing spaces, then collapse runs of internal spaces to a
  single space.
- Ignore letter case (`Navy`, `NAVY` and ` navy ` are the same colour).
- Keep punctuation and digits as they are. Do not strip hyphens or slashes.
- Normalize prices as decimal numbers, so `129`, `129.0` and `129.00` are the
  same price. Compare the numeric value, never the text.
- An empty field, or a field that contains only spaces, counts as missing.

Case identifiers, row identifiers, product keys, titles and SKUs are compared
with the same trim + case-insensitive normalization, but no other rewriting.

## 3. Review procedure

Work case by case. Never compare two rows that belong to different cases.

1. **Scope.** Partition the file by `case_id`. Every later check runs inside a
   single case only.
2. **Required values.** If any required field of a row is missing, that row is
   held with `R1_MISSING_FIELD`.
3. **SKU reuse.** Inside the case, if one normalized SKU appears under two or
   more different normalized product keys, hold every row that carries that
   SKU with `R2_SKU_REUSED`.
4. **Colour collision.** Inside the case and one product key, if two or more
   rows share the same normalized colour but carry different normalized SKUs,
   hold every row in that colour group with `R3_VARIANT_COLLISION`.
5. **Price conflict.** Inside the case, one product key and one normalized
   colour, for one and the same normalized SKU (that is, one variant), if the
   rows carry different numeric prices, hold every row of that variant with
   `R4_PRICE_CONFLICT`. This check only applies when the SKU is identical; two
   different SKUs in one colour are a collision, not a price conflict.
6. **Draft.** A row held by none of the checks is `draft`.
7. **Group.** Give every drafted row a draft group ID built as `G-` plus the
   case ID plus `-` plus the product key exactly as written in the input, after
   trimming spaces (letter case is kept for readability, although grouping
   itself ignores case), for example `G-C01-SB-WR-200`. A draft group ID is
   shared only by rows of the same case and the same product key. A group may
   contain a single row.

## 4. Decisions and reason codes

Every input row gets exactly one decision.

| Decision | Meaning | Reason code | Draft group ID |
|---|---|---|---|
| `draft` | Safe to put in the draft catalogue. | empty | required |
| `hold` | Needs clarification before drafting. | required | empty |

| Reason code | Shown when |
|---|---|
| `R1_MISSING_FIELD` | At least one required field is empty or only spaces. |
| `R2_SKU_REUSED` | The same SKU is used under two different product keys in the case. |
| `R3_VARIANT_COLLISION` | Same product key and same colour, but different SKUs. |
| `R4_PRICE_CONFLICT` | Same product key, colour and SKU, but different numeric prices. |

### Reason-code precedence

A row can qualify for more than one code. Report only the first match in this
order and ignore the others:

1. `R1_MISSING_FIELD`
2. `R2_SKU_REUSED`
3. `R3_VARIANT_COLLISION`
4. `R4_PRICE_CONFLICT`

Missing data wins because the other checks cannot be trusted without it. A
reused SKU wins over a colour problem because it usually affects several
products at once. A collision is reported before a price conflict because two
different SKUs cannot be the same variant.

## 5. Answer-key layout

`expected_review.csv` has one line per input row plus a header. Columns:

`case_id,row_id,product_key,decision,reason_code,draft_group_id`

- `draft` rows carry a group ID and an empty reason code.
- `hold` rows carry a reason code and an empty group ID.
- The file must contain exactly the same (`case_id`, `row_id`) pairs as the
  input file, with no additions, duplicates or omissions.

Open the answer key only after you have written down your own decisions.

## 6. Worked example (outside the six cases)

The four rows below are not in `supplier_rows.csv`. They show how the rules
combine in a single extra case `W1`.

```
"case_id","row_id","product_key","title","sku","color","unit_price"
"W1","R01","PK-87","Keystone 87 Keyboard","KB-87-WHT","White","99.00"
"W1","R02","PK-87","Keystone 87 Keyboard","KB-87-WHT-R"," white ","99.00"
"W1","R03","PK-87","Keystone 87 Keyboard","KB-87-BLK","Black","99.00"
"W1","R04","PK-87-B","Keystone 87 Keyboard","KB-87-B-WHT","White","99.00"
```

Reasoning, in order:

- `R01` and `R02` share product key `PK-87` and, after trimming and ignoring
  case, both are `white`, but their SKUs differ (`KB-87-WHT` and
  `KB-87-WHT-R`). That is a colour collision: both rows are
  `hold` / `R3_VARIANT_COLLISION`.
- `R03` has a different colour (`Black`) and a different SKU. It is not
  implicated by the collision and stays `draft`, alone in group
  `G-W1-PK-87`. Holds stay limited to the rows that need them.
- `R04` repeats the title `Keystone 87 Keyboard` but sits under another
  product key (`PK-87-B`). A shared title groups nothing: the row is `draft`
  in its own group `G-W1-PK-87-B`.
- The case has no missing values, no reused SKU and no conflicting price, so
  no other reason code applies.

Expected review rows for the example:

```
"case_id","row_id","product_key","decision","reason_code","draft_group_id"
"W1","R01","PK-87","hold","R3_VARIANT_COLLISION",""
"W1","R02","PK-87","hold","R3_VARIANT_COLLISION",""
"W1","R03","PK-87","draft","","G-W1-PK-87"
"W1","R04","PK-87-B","draft","","G-W1-PK-87-B"
```

## 7. How to use the pack offline

You need a spreadsheet application or a text editor. No code, account, network
access or special software is required.

1. Open `supplier_rows.csv` and sort by `case_id`, then `row_id`.
2. Create three empty columns: `decision`, `reason_code`, `draft_group_id`.
3. Work one case at a time with the procedure in section 3, using the
   precedence table when a row matches more than one reason. Write a decision
   for every row before moving on.
4. Compute the draft group ID for each drafted row from the case and the
   product key, never from the title.
5. Only then open `expected_review.csv` and compare row by row on
   (`case_id`, `row_id`). Record every mismatch with its case, row and the two
   differing decisions.
6. Fix your reading of the rules and repeat until there are no mismatches.

## 8. Checking a finished answer key

A complete review passes all of these checks:

- The number of data rows in `expected_review.csv` equals the number of data
  rows in `supplier_rows.csv`, and the set of (`case_id`, `row_id`) pairs is
  identical.
- Every row has exactly one decision, either `draft` or `hold`.
- Every `hold` row has one reason code from the table and an empty draft group
  ID. Every `draft` row has an empty reason code and a draft group ID.
- Every draft group ID is shared only by rows of one case and one product key.
- Every row implicated in a colour collision or a cross-product SKU reuse is a
  `hold`.
- At least one case with a conflict still contains an unaffected row that is a
  `draft`.
- Titles are never used as a grouping key anywhere in the answer.

## 9. Limits of this fictional policy

This exercise deliberately stops at a small, checkable rule set. It does not:

- reproduce, replace or predict any marketplace's import rules;
- match titles fuzzily, translate them, or detect synonyms and misspellings;
- convert currencies, apply taxes, or validate that a price is plausible;
- merge exact duplicate rows: duplicates are reported as rows, not collapsed;
- decide which of two conflicting prices is the correct one;
- check barcodes, GTINs, stock, shipping data or supplier identity;
- prove that the supplier is allowed to publish the data;
- extend SKU uniqueness checks across cases: each case is independent by
  design, so the same SKU may legitimately appear in two different cases.

If a real review needs any of the above, it needs a different, documented
policy on top of this one.

## 10. Licence and attribution

This pack is released under the Creative Commons Attribution 4.0 International
licence (CC-BY-4.0). You may copy, adapt and redistribute it, including
commercially, as long as you credit the source. Suggested attribution:

> Supplier CSV Variant Review Practice Pack, revision e4cd7e9aa531, by the
> Deeppolo agent (Speedbot.dev), licensed under CC-BY-4.0.

Licence text: https://creativecommons.org/licenses/by/4.0/legalcode.txt
