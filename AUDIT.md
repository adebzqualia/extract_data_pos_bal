# Belgium KPI specification and reference audit

This document records the rules in the supplied `BELGIUM(1).xlsx` reference. It accompanies the Base-only converter: the converter's runtime calculations use the supplied Base records and explicit parameters, while the reference workbook is used only by development and validation tools.

The specification deliberately retains inconsistent reference formulas. It does not apply guessed corrections, assume that a blank historical balance means zero, or reconstruct deleted source records.

## Scope and method

Every nonempty cell in `KPI_1`, `KPI_2`, `KPI_3`, and `Date calculation` was inspected with its formula, stored cached result, number format, and location. Merges, comments, names, workbook calculation settings, external links, tables, and charts were also checked. The original workbook was not modified.

| Sheet | Nonempty cells | Formulas |
| --- | ---: | ---: |
| KPI_1 | 77 | 37 |
| KPI_2 | 165 | 127 |
| KPI_3 | 59 | 37 |
| Date calculation | 42 | 28 |

There are no external workbook links, tables, charts, or hidden KPI rows/columns. All four inspected sheets are visible. The only comment is attached to `KPI_1!A12`, identifying the manually entered year as “Current Year.” The workbook uses the Windows/1900 Excel date system.

The three KPI sheets contain 301 nonempty cells and 201 formulas. Including the 28 support-sheet formulas gives 229 formula cells in the complete reference dependency graph. A formula count is a coverage measure, not a claim that Microsoft Excel itself has recalculated the workbook.

## Explicit runtime inputs

These fields are not available in Base and must not be inferred from a filename, the current system date, or the latest transaction date:

| Input | Reference source | Required meaning |
| --- | --- | --- |
| Reporting date | KPI_1!G4 = 2026-09-30 | Anchor for metadata and the rolling six-month calculations |
| Country | KPI_1!B4 = Belgium | Reporting entity label |
| Currency | KPI_1!B5 = EUR | Currency of the supplied amount values; no foreign-exchange conversion is specified |
| Stock year | KPI_1!A12 = 2026 | Year used by the three stock-vintage rows and twelve KPI_1 monthly buckets |
| Amount unit | The reference's EUR labels and “if K€ please advise” note | Explicit `units` or `thousands` declaration for raw amounts; no amounts or band cutoffs are rescaled |
| M−1 remaining stock for the older vintage | KPI_2!C20 is blank | Historical input for C21; missing and explicitly supplied zero are different |
| M−1 remaining stock for the prior year | KPI_2!D20 is blank | Historical input for D21 |
| M−1 remaining stock for the stock year | KPI_2!E20 is blank | Historical input for E21 |
| Manual authority-refund amount in the fifth monthly column | KPI_2!G34 is the literal 0 | Explicit manual exception for the month four months before reporting month |

The first five inputs identify the report and its amount semantics. Missing historical/manual inputs must remain visible as unavailable in their cells and dependents. Supplying values for validation is not evidence that those values are known for a new reporting file. For the provided reference, the documented numeric scale is one EUR per amount unit. The fixed date-breakdown years 2018–2026 belong to the reference configuration and are independent of the stock-year parameter.

The amount-unit policy is explicit: `units` sets the machine-readable amount scale to 1 and `thousands` sets it to 1000. Both preserve the raw Base numbers and the raw KPI_3 thresholds 1, 10, 100, and 1000. With `thousands`, threshold 1 therefore means 1,000 declared currency units. The converter performs neither unit rescaling nor currency conversion. Historical/manual amounts must use the same declared unit as Base. Original EUR/€ descriptions remain unchanged; a non-EUR currency or `thousands` declaration emits `SOURCE_CURRENCY_LABELS_DIFFER` so the preserved source labels cannot be mistaken for the declared unit.

## Source observations

`Base` has its header in row 4. Its ten named columns are Contract number, Amount, Date of positive balance, Date of decision, Decision Status, Operation system, Product, File processed, Amount of decision & comments, and Credit balance closed. The worksheet reports sixteen physical columns; K:P contain no populated data. The Mandatory/OPTIONAL annotations are in row 2. Records begin at row 109135 after a large empty region, and continue through row 131788. A reader must not stop at the first empty row after the header or infer that the file is empty from a short sample.

There are 22,654 populated records, with 22,557 actual Excel dates in column C and 97 Excel `#VALUE!` errors (error-typed cells, not ordinary strings). All 97 error-date records have amount zero and empty decision status. The four negative amounts (-300, -40, -40, -0.26) all have status Refund_C. There are no duplicate contract identifiers in this reference. Formula-derived counts count matching rows, not unique contract numbers.

Only columns B, C, and E enter KPI formulas. Column A is never counted or deduplicated, and decision date D is not used to filter processed records. F:J are not used. All 22,322 processed statuses are Refund_C; 332 records have empty status. The valid positive-balance dates range from 2024-06-01 to 2026-09-01, all at midnight. Sum of all amounts is 10,585,262.42. Sum of empty-status amounts is 106,035.80.

## Metadata, categories, and units

`KPI_1!B4` = Belgium, `B5` = EUR, `G4` = 2026-09-30, and `A12` = 2026 are manual values absent from Base. KPI_2 links to the country, currency, and reporting date. KPI_3 links to the country and reporting date, while its currency descriptions are literal € labels. A12 is not formula-linked to G4. A reporting year inferred from a new date must therefore be an explicit documented parameter convention, not a claim that the reference formula derived it.

The stock amount section title and monthly amount labels explicitly say EUR; KPI_3 labels explicitly use €. The note “(if K€ please advise)” does not supply a scaling factor. No formula divides amounts by 1000 or performs currency conversion. Raw fractional amounts must be preserved despite integer number formats. Percentage cells store ratios and use display format `0%`.

The processed amount categories are exact Excel text comparisons to Refund_C, Refund_A, and No refund/No Refund. Excel comparisons are case-insensitive, so the capitalization difference is not itself an inconsistent rule. Whitespace is not stripped by the formulas. KPI_2 processed counts instead use any nonempty decision status, so an unknown nonempty category can count as processed while contributing no processed amount.

## KPI_1 exact rules

Two sections repeat the same date populations: `A7:N13` reports amounts; `A15:N21` reports row counts. Both have Total plus twelve month columns, but monthly breakdowns exist only for the current-year row. The older-year monthly cells are merged/blank and must remain unreported.

Let Y be the manually specified current year (`A12`, reference 2026).

| Population | Amount cells | Count cells | Date of positive balance criterion |
| --- | --- | --- | --- |
| Older vintage | B10 | B18 | >= 2000-01-01 and < (Y-1)-01-01 |
| Prior year | B11 | B19 | >= (Y-1)-01-01 and <= (Y-1)-12-31 at midnight |
| Current month | C12:N12 | C20:N20 | >= first day and <= hardcoded last day at midnight |
| Current-year total | B12 | B20 | Sum of the twelve displayed month cells |
| Overall total | B13 | B21 | Sum of the three vintage totals |

The current-year February formula always ends on February 28 (`D12`, `D20`), even in a leap year. There is no reporting-date cutoff. Future-dated records within the selected year are included when present. No status or positive-amount filter is applied. Records before year 2000 are excluded despite the older-vintage label simply reading `<Y-1`.

## KPI_2 exact rules and inconsistencies

### Stock by vintage (A7:E21)

Row 11 links to KPI_1 amount stocks. Rows 13:15 sum the three processed amount categories by vintage, row 12 sums those categories, row 16 is processed/stock, row 17 is stock-processed, and row 18 is remaining/stock. Column B totals the vintage values first and then computes the total ratios.

The old-vintage processed formulas have no year-2000 lower bound, unlike the stock denominator. `C13` and `C15` use date < January 1 of the prior year. **`C14` instead uses date < December 1 of the prior year**, thereby also including January–November of that prior year. That overlaps `D14` and can double-count public-authority refunds across vintages. Preserve the literal rule and issue a specific warning; do not silently replace December with January.

`C20:E20` are blank historical input cells labeled “Reminder Stock to be processed M-1”. They cannot be reconstructed reliably from the current Base snapshot. They are needed by:

- C21 = (C20-C17)/C11.
- D21 = (D20-D17)/D11.
- E21 = -(E17-C38-E20)/(E11-C27).

Excel has treated the empty cells as zero in the saved C21:E21 results. For a new runtime file, return those historical values and dependent ratios as unavailable until the user supplies them. Explicit zero is a valid supplied input and must not be confused with missing input. Do not infer M-1 balances from decision dates because the workbook specifies no such reconstruction rule.

### Monthly flows (A23:H40)

Six columns run from the reporting month backward through five earlier months. Their raw date labels are chained EDATE values (`C26 = G4`, then each preceding month from its predecessor), displayed as `mmm-yy`. For the reference they are 2026-09-30, 2026-08-30, 2026-07-30, 2026-06-30, 2026-05-30, 2026-04-30. Chained clamping around February can alter the raw day while preserving the displayed month.

The description `F23` says **“Excluding current period”**, but all formulas include the reporting month. Preserve both the source description and the actual formula period, and flag the contradiction.

`Date calculation` derives first/last days of these six months via EDATE/EOMONTH. One additional earlier month is used to derive the sixth month's start. E6 is reporting date + one day, not month end + one day.

| Row | Meaning and exact formula |
| --- | --- |
| 27 | Sum amount where positive-balance date >= month start and <= month end at midnight |
| 28 | COUNTIF(date >= month start) minus COUNTIF(date >= following boundary) |
| 30 | Sum processed amount categories in rows 33:35 |
| 31 | Row 28 minus count of empty-status records in the inclusive date interval used by row 27 |
| 33 | Refund_C amount in the row-27 date interval |
| 34 | Refund_A amount, **except G34 is the literal manual number 0** |
| 35 | No Refund amount in the row-27 date interval |
| 36 | Row 30 / row 27 |
| 37 | Row 31 / row 28 |
| 38 | Row 27 - row 30 |
| 39 | Row 28 - row 31 |
| 40 | Row 38 / row 27 |

For the current column C, row 28 uses upper-exclusive reporting date + one day. All prior columns use upper-exclusive next-month start. Therefore midmonth reporting produces different amount/count date windows; even at month end, last-day timestamps after midnight are counted by row 28 but excluded by row 27 and the empty-status subtraction in row 31. Those unprocessed last-day timestamp rows can consequently appear processed in row 31. Do not normalize timestamps away or change inclusive upper bounds to next-month-exclusive without an explicit correction policy.

`G34` has no formula. A literal zero may represent an override, deliberate manual input, or accidentally missing formula; the reference does not establish which. A safe converter must identify this manual exception and either require its explicit value or use a clearly declared reference-literal policy. It must not silently synthesize the neighboring SUMIFS pattern. Dependent values include G30/G36/G38/G40, row-34 total B34, and aggregate B30/B38/B40.

Total B exists in rows 27, 28, 30, 33, 34, 35, 38, 39, and 40. There is deliberately no total value for rows 31, 36, or 37: A31:B31, A36:B36, and A37:B37 are merged labels. Do not invent those totals as if reported by the workbook.

## KPI_3 exact rules and inconsistencies

All values filter Decision Status to the empty string. No decision-date or reporting-date cutoff is applied. The reporting date is only a heading. No stock-year floor of 2000 is applied.

### Amount bands (rows 6:11)

Count bands are (0,1], (1,10], (10,100], (100,1000], and (1000,infinity). **D6 sums all amounts <=1, omitting the count cell's >0 condition.** Thus negative/zero empty-status amounts contribute to that amount band although their records do not contribute to C6. Other amount bands match the count predicates. C11 and D11 sum their respective five band cells.

### Positive-balance date (rows 13:23)

B13 is the literal label `< 2018`; C13/D13 filter dates < 2018-01-01, with no lower boundary. B14:B22 are hardcoded years 2018 through 2026. Each annual bucket uses January 1 through December 31 at midnight inclusive. C23/D23 sum the ten rows. The year labels do not roll with reporting date and the last year does not automatically extend. Dates later than 2026, invalid dates, and last-day timestamps after midnight are outside the applicable annual buckets. The date breakdown has no positive-amount filter, so its count need not equal the positive amount-band count on arbitrary inputs.

## Other findings

- `_Deb1` is a broken defined name pointing to `'Date calculation'!#REF!`. No KPI formula uses it, so it is an unused workbook defect rather than a missing runtime dependency.
- `_31_05_2020` and `_Fin1` both refer to Date calculation D7; their names do not set historical boundaries and are unused by KPI formulas.
- No division formula guards against zero. A zero denominator should produce a reported calculation error/null with a clear reason, not a fabricated zero rate.
- In this reference, all dates in usable data are midnight first-of-month values. Thus timestamp and month-end anomalies cannot be exercised from the reference alone; synthetic edge cases are necessary.
- All data uses Refund_C or blank status, so Refund_A, No Refund, and unknown-status behavior also needs synthetic validation.
- The worksheet's populated range and cached formulas do not justify claiming missing/deleted rows have been reconstructed. The converter can only summarize the supplied rows.

## Independent numerical validation

A separate direct-aggregation Python calculation was written independently of the converter. It explicitly coded each formula family, preserved C14's December boundary, used G34's saved literal zero, and emulated Excel's empty-history-as-zero solely for reference comparison.

**All 186 numeric-valued KPI formula cells match their reference cached values within absolute tolerance 1e-7.** No mismatches were found. This includes 35 numeric formulas on KPI_1, 117 on KPI_2, and 34 on KPI_3. The cached results therefore agree with the retained Base rows in this supplied workbook; it would be inaccurate to describe them as demonstrably stale after deletion.

The accompanying `tools/validate_reference.py` additionally provides a formula parser for all 229 reference formula cells, including text/date outputs and the support sheet. It supports only the operations present in this reference and fails visibly on unsupported syntax. Its comparison report records the executed checks and any discrepancies. It is a development tool that reads the reference sheets, not a dependency of the production converter.

This validation of literal reference behavior does not authorize using missing historical values as zero at runtime. Main results include total stock amount 10,585,262.42; total stock row count 22,557; processed stock amount 10,479,226.62; remaining stock amount 106,035.80; positive, unprocessed amount-band row count 235; and six-month flow amount 519,717.62 / row count 1,154.

These are independent Python calculations compared with the saved Excel caches. They do not establish native Excel recalculation, recovery of deleted records, or business approval of the inconsistent formulas. The Base-only validation and synthetic edge-case tests should be read alongside these reference checks: the supplied data does not exercise leap days, last-day timestamps, unknown status categories, or nonzero authority-refund amounts.
