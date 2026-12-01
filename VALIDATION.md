# Validation results

The converter was checked against `BELGIUM(1).xlsx` and a separate workbook
containing only its `Base` worksheet. The input workbook was not modified.

## Formula and output coverage

An independent development evaluator parsed the actual reference formulas;
it did not import the production rule catalogue or calculation engine.

| Reference sheet | Formula cells checked | Matches to saved cache |
|---|---:|---:|
| KPI_1 | 37 | 37 |
| KPI_2 | 127 | 127 |
| KPI_3 | 37 | 37 |
| Date calculation | 28 | 28 |
| **Total** | **229** | **229** |

A second independent direct-aggregation check matched all 186 numeric-valued
KPI formulas within absolute tolerance 0.0000001. These checks establish that
the surviving Base agrees with the saved reference results. They do not
establish that the reduced dataset contains the complete business population.

The default production report was then compared cell by cell:

| Production comparison | Result |
|---|---:|
| Available original KPI formula values | **190/190 match** |
| Formula values unavailable due to manual/history dependencies | **11**, expected |
| Available original labels/literals | **99/99 match** |
| Original manual literal unavailable | **G34**, expected |
| Original nonempty KPI cells retained | **301/301** |
| Added missing-history placeholders | **3** |
| Total cells in the runtime KPI cell maps | **304** |
| Sections retained | **6**, two per KPI |
| Unexpected missing cells or differences | **0** |

The three missing historical values are `KPI_2!C20:E20`. The fourth manual
input is `KPI_2!G34`, originally a hardcoded zero. No manual values were
supplied when producing the sample. The 4 missing inputs and their dependent
calculations result in **15 unavailable cells**. Nulls propagate instead of
being treated as zero.

The reference evaluator reproduces Excel's blank-as-zero historical arithmetic
only to compare against the reference caches. Those synthetic zeros are never
used to populate the sample production JSON.

## Base-only verification

The separate validation workbook contains exactly one worksheet, `Base`, and
no defined names. Its Base worksheet XML has the same SHA-256 digest as the
original reference's Base XML:

`8d2b1fc64edad68b4b22172ec3b2530db54915dd04c31ab9738f3ba54fc8f574`

The full reference and the Base-only file produced identical KPI cells,
sections, labels, date-helper results, source statistics, issue records, and
completeness results. **All 14 integration assertions passed.** Input filenames
differ and are not expected to be equal. The production code reads only Base
in both runs.

## Retained source data and checked totals

The sample uses explicit reporting date **2026-09-30**, stock year **2026**,
country **Belgium**, currency **EUR**, and amount unit **units**.

| Item | Result |
|---|---:|
| Retained Base records | 22,654 |
| Valid positive-balance dates | 22,557 |
| Excel date errors | 97 |
| Negative amounts | 4 |
| Zero amounts | 97 |
| Total stock amount, KPI_1!B13 | 10,585,262.42 |
| Total stock count, KPI_1!B21 | 22,557 |
| Processed stock amount, KPI_2!B12 | 10,479,226.62 |
| Remaining stock amount, KPI_2!B17 | 106,035.80 |
| Six-month flow amount, KPI_2!B27 | 519,717.62 |
| Six-month flow count, KPI_2!B28 | 1,154 |
| Positive unprocessed count, KPI_3!C11 | 235 |

All 97 Excel date errors are `#VALUE!` entries on zero-amount rows. They are
flagged, excluded from date criteria, and retained for amount-only formulas.
No malformed records were silently skipped.

## Automated tests

**47 tests passed** using standard-library `unittest`:

| Area | Tests |
|---|---:|
| Source parsing, dates, headers, errors | 9 |
| Exact KPI rules and edge cases | 14 |
| Structured output and missing table slots | 8 |
| Independent formula evaluator | 8 |
| Command-line and batch behavior | 8 |

The boundary tests include leap days, midnight versus later timestamps,
midmonth reporting, the December cutoff overlap, pre-2000 records, fixed
historical years, negative amounts, duplicate contract IDs, unknown and
space-padded statuses, manual zero/nonzero values, missing values, and zero
denominators. The tests preserve unusual results implied by the original
formulas, including negative processed counts or efficiencies above 100%;
the converter does not clamp them.

## Batch and package checks

A real recursive batch with two worker processes handled two Base-only
workbooks with the same basename in separate folders. Both produced the same
KPI output and kept distinct output paths. An intentionally corrupt third
workbook was isolated as an error; the valid reports and batch manifest were
still written. The batch returned exit code 2 as specified.

The distributable wheel was built without fetching packages. Its rule JSON
was present, and running the converter directly from the wheel produced an
output identical to running the source package on the same Base-only file.

## Large-input check

A synthetic **100,000-row** Base-only XLSX was streamed through the actual
reader and complete calculation engine. Expected and actual results were
count **100,000** and amount **10,000,000**.

Observed ingestion/calculation time was **1.799 seconds**, with approximately
**44.82 MiB peak process RSS** in the development environment (Python 3.12.14,
Linux). The fixture used one date and blank status. These timings are not a
guarantee for other hardware or files with many shared strings. The
aggregation state is bounded by the configured boundaries and categories;
openpyxl's shared-string metadata can still increase total memory.

## Evidence and reproducibility

The package includes the complete machine-readable evidence:

- `validation/reference_validation.json`: every source formula, cache value,
  recomputed value, and runtime comparison.
- `validation/base_only_verification.json`: file digests, worksheet names,
  equality assertions, cell coverage, and source statistics.
- `validation/tests.txt`: the 47-test transcript.
- `validation/batch_verification.json`: batch isolation and relative-path checks.
- `validation/large_dataset.json`: the large-input check and measured environment.
- `validation/package_check.json`: wheel/configuration/output check.

`README.md` provides the commands to reproduce them. `AUDIT.md` describes all
preserved source inconsistencies and exact calculation boundaries. These
checks use independent formula-subset evaluation and Python arithmetic;
**native Excel recalculation was not performed**.
