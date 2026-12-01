# Recreate the Belgium KPI reports from Base

This package reads **only `Base`** from an Excel workbook and creates a JSON
representation of every reported section and cell in the supplied reference's
`KPI_1`, `KPI_2`, and `KPI_3` sheets. It also processes folders of workbooks.

The runtime needs neither the original reference file nor any KPI, helper,
historical, or supporting worksheet. The audited labels, categories, formulas,
date rules, and layout are already included in `belgium_kpi/rules.json` and
`belgium_kpi/layout.py`. All dataset-dependent calculations use `Base`; missing
metadata and manual values are separate, explicit inputs.

This is a converter for **this specific reference template**, not a universal
Excel formula engine. Unknown layouts and invalid source values fail visibly.
It does not recover records deleted from the supplied dataset.

## 1. Installation

Python **3.10 or later** and `openpyxl` are the only runtime requirements. Excel,
LibreOffice, pandas, a network service, and Microsoft Office automation are not
needed. A run makes no network requests.

From the extracted `kpi_from_base` directory:

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell alternative:
# .venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

You can run `python -m belgium_kpi` directly from this directory. To install the
package and its console command instead:

```bash
python -m pip install .
belgium-kpi --help
```

A prebuilt wheel is also included in `dist/`, so no package build is needed:

```bash
python -m pip install dist/belgium_kpi_from_base-1.0.0-py3-none-any.whl
```

For an offline environment, obtain the required wheels through your approved
package mirror, then install using
`python -m pip install --no-index --find-links <wheel-folder> -r requirements.txt`.

## 2. Convert one workbook

```bash
python -m belgium_kpi "Base_only.xlsx" \
  --output "report.json" \
  --reporting-date 2026-09-30 \
  --stock-year 2026 \
  --country Belgium \
  --currency EUR \
  --amount-unit units
```

In PowerShell or Command Prompt, use the same command on one line rather than
the Bash `\` line continuations.

Every metadata input above is explicit:

| Argument | Meaning |
|---|---|
| `--reporting-date` | The reference's `KPI_1!G4`. Supplies the rolling-month dates; it is **not a global as-of filter**. |
| `--stock-year` | The separately entered `KPI_1!A12` current vintage. It is not silently inferred from the reporting date. |
| `--country` | The country label originally entered in `KPI_1!B4`. No country filter is added. |
| `--currency` | Explicit three-letter currency label. No exchange-rate conversion occurs. |
| `--amount-unit` | `units` or `thousands`. Declares the unit of the raw `Amount` values; does not rescale them. |

The reference says EUR/€ in several static descriptions. Those original labels
remain in the JSON for fidelity. If you supply a different currency or scale,
the machine-readable `unit` fields reflect your declaration and the output
flags the label discrepancy. Amount-band cutoffs remain the original **raw
values** `1`, `10`, `100`, and `1000`. For example, declaring `thousands` means
that raw threshold `1` corresponds to 1,000 declared currency units. The
program does not silently reinterpret those thresholds as one currency unit.

The input can contain other sheets, but the runtime never reads their cells.
Its result must therefore be the same for the original workbook and a copy
whose only worksheet is `Base`.

## 3. Missing historical and manual inputs

Four cells cannot be safely derived from `Base`:

| Input key | Required information |
|---|---|
| `KPI_2!C20` | Prior-month remaining amount for the oldest vintage. |
| `KPI_2!D20` | Prior-month remaining amount for the previous stock year. |
| `KPI_2!E20` | Prior-month remaining amount for the current stock year. |
| `KPI_2!G34` | Explicit value for the manual public-authority-refund exception in rolling column G, four months before the reporting month. |

`C20:E20` are blank in the reference. `G34` contains a literal zero where
neighboring cells contain formulas. The converter neither invents historical
balances nor replaces G34 with its neighbors' rule.

Without these values, the output still contains all sections and cells.
Affected values are JSON `null`, with `status: "unavailable"`, the reason,
and the exact `missing_inputs`. This propagates into dependent totals and
ratios. Unaffected calculations remain available. **An explicit zero is a valid
input and is never treated as missing.**

Copy `examples/manual_inputs.template.json` and fill only values you actually
have, in the same units as the Base amounts. Example structure:

```json
{
  "KPI_2!C20": null,
  "KPI_2!D20": null,
  "KPI_2!E20": null,
  "KPI_2!G34": null
}
```

Then add:

```bash
--manual-inputs "my_manual_inputs.json"
```

Add `--require-complete` if an automation must return a nonzero exit status
when any reported calculation is unavailable or undefined. The JSON is still
written so that you can inspect the missing inputs. The default writes partial
reports successfully and explicitly identifies their completeness.

Never fill the history inputs with zero merely to reproduce a cached ratio.
Excel's use of blank cells as zero explains the reference caches but does not
establish that the historical balance was actually zero.

## 4. Batch conversion

```bash
python -m belgium_kpi "input_folder" \
  --output-dir "json_reports" \
  --reporting-date 2026-09-30 \
  --stock-year 2026 \
  --country Belgium \
  --currency EUR \
  --amount-unit units \
  --recursive \
  --jobs 2
```

The batch writes one JSON per workbook and a `batch_manifest.json` recording
successes, partial reports, and failures. Subdirectory paths are retained to
avoid collisions between identically named files in different folders. A bad
workbook does not stop the other files from being processed. `--jobs 1` is the
default and minimizes peak memory; multiple workers read separate workbooks.

For files with different metadata or historical values, use `--batch-config`
and the structure in `examples/batch_config.example.json`. Defaults apply
first, explicit command-line metadata overrides those defaults, and per-file
settings override both. File keys are paths relative to the input folder,
using `/` separators. Required information may be supplied through that file
instead of command-line flags. Check `--help` for the accepted keys.

Existing outputs are protected. Use `--overwrite` only when you intend to
replace prior reports. Inputs and configuration files are never overwritten.

Exit codes: `0` successful processing (partial reports allowed by default),
`2` a processing/input/output error, and `3` a saved report that does not meet
`--require-complete`. In a batch, processing failures take precedence over
incompleteness.

## 5. Headers, dates, numbers, and source errors

The reference's headers are on row 4 and its first retained record is on row
109135. The reader scans for the actual header and does not stop at blank rows.
Reordered columns and shifted header rows are supported. Duplicate or missing
required headers fail instead of selecting an arbitrary column.

Only these columns enter the formulas:

| Canonical key | Reference label | Use |
|---|---|---|
| `amount` | `Amount` | Sums and amount bands. |
| `positive_date` | `Date of positive balance` | Vintage and monthly windows. |
| `decision_status` | `Decision Status` | Exact category or empty-status criteria. |

`Contract number` and `Date of decision` can be present, as can the optional
system/product/processed/comment/closed fields. They do not add filters.
Counts count rows, not distinct contract IDs. Missing contract IDs and repeated
IDs do not silently remove records.

Common English and French headers are supported. For another spelling, pass
`--column-map columns.json`:

```json
{
  "amount": "Montant du solde",
  "positive_date": "Date solde",
  "decision_status": "Statut traitement"
}
```

`--header-row 7` optionally fixes a known 1-based header row.

The reader accepts native numbers and French strings such as `1 234,56`,
`1 234,56 €`, `1 234,56`, and `(1 234,56)`. A single comma is interpreted as a
decimal separator, so `1,234` means **1.234**, not 1,234. Invalid or ambiguous
grouping is rejected. Amount arithmetic uses `Decimal`.

Dates can be native Excel dates, Excel serials, ISO dates/timestamps, or
day-first strings such as `30/09/2026`. Both Excel's 1900 and 1904 date systems
are supported. Times are retained. The reporting-date parameter itself is a
calendar date. Timezone-bearing source dates are rejected instead of being
silently shifted.

Typed Excel errors in the positive-date column are preserved as source issues.
Those records are excluded from date comparisons and remain eligible for
amount-only calculations. The reference has 97 such `#VALUE!` dates, all on
zero-amount rows. Blank dates and blank amounts are separately counted and
flagged. Invalid text dates, amount errors, and formulas in the three used
source columns cause an error. Formulas must be exported as values; cached
formula results are never trusted as Base inputs. No CLI mode silently skips
malformed records.

Status matching is case-insensitive, as in the reference's Excel criteria.
Whitespace is preserved: `Refund_C ` does not match `Refund_C`. Unknown
nonblank statuses are flagged because they enter the reference's processed
counts but not its three-category processed amounts.

## 6. JSON structure

`examples/sample_reference_base_only.json` is the full result calculated from
the supplied reference's retained Base rows, with no manual inputs supplied.

```text
schema_version, template_id, reference_sha256
parameters
source: worksheet, fields_used, header/column mapping, counts, source statistics
completeness: status, missing_manual_inputs, unavailable_cells
issues: source problems and preserved reference inconsistencies
kpis
  KPI_1 / KPI_2 / KPI_3
    cells: every original reported cell, plus explicit missing input cells
    merged_ranges
    sections: section titles, notes, columns, periods, rows and values
derived_date_helpers: computed internally from explicit parameters
```

A result cell carries its value, status, unit, original number format, source
formula or literal, direct dependencies, and resolved aggregation filters.
Decimal results also include `exact_decimal`, allowing downstream systems to
recover exact sums without relying on JSON floating-point conversion.
Percentages are stored as fractions (`0.5`) and also provide
`percentage_value` (`50`) and a display value (`"50%"`).

Original labels, newlines, descriptions, currency notes, vintage labels,
month labels, and merged-cell information are retained. A structural blank or
merged-away total has `status: "not_reported"` in the structured tables. It is
distinct from a real numeric zero and from an unavailable calculation.
In particular, the reference has **no totals in B31, B36, or B37 of KPI_2**;
they are parts of merged row labels. The converter does not invent totals.

For example, a missing-history result is represented as:

```json
{
  "value": null,
  "status": "unavailable",
  "missing_inputs": ["KPI_2!C20"],
  "reason": "unavailable_dependency",
  "source_formula": "=(C20-C17)/C11"
}
```

Division by zero produces a null `undefined` result, never a zero rate,
`NaN`, or `Infinity`. Original amount/percentage formats are included and
display values are rounded separately. `number_format` remains authoritative
for specialized Excel display conventions such as accounting-style dashes.

## 7. Preserved reference issues

See `AUDIT.md` for the complete cell-by-cell explanation. The main rules that
must not be silently "fixed" are:

- `KPI_2!C14` uses **before 1 December** of the previous year, causing potential
  overlap with the previous-year authority-refund column.
- KPI_1's current-year February always ends on **February 28**.
- Annual and monthly `<= last_day` criteria end at **midnight**, excluding
  later times on the last day.
- Monthly flow counts use a different upper bound from monthly amounts.
  A midmonth reporting date does not truncate all amount calculations.
- KPI_2 includes the reporting month despite the note "Excluding current
  period".
- `KPI_3!D6` sums all blank-status amounts `<= 1`, including negatives, while
  its count also requires `> 0`.
- KPI_3's years are fixed at **2018–2026**; they do not roll forward.
- Old-stock amounts in KPI_1 start at 2000, but old processed amounts in KPI_2
  have no lower date boundary.
- Only the three stated decision categories enter processed amounts;
  processed counts use the reference's nonblank-status logic.
- No reporting-date, positive-amount, decision-date, product, or closed-status
  filter is added unless the source formula contains it.

The JSON includes warnings even where a defect has no numerical effect on the
reference dataset, so a future dataset cannot silently expose a changed rule.

## 8. Validation and reproducibility

Run the automated tests:

```bash
python -m unittest discover -s tests -v
```

The tests use small synthetic Base-only workbooks and independently expected
results. They cover header placement, French amounts, Excel epochs, source
errors, formulas with stale caches, date boundaries, leap days, missing/manual
values, status-category differences, and empty populations.

The development validator independently parses the reference's actual formula
text and compares every result with its saved cache. It does not import the
runtime calculation rules. It also compares every reported runtime value and
label with that independent result:

```bash
python tools/validate_reference.py "BELGIUM(1).xlsx" \
  --runtime-json examples/sample_reference_base_only.json \
  --output validation/rechecked_reference.json
```

It reports **229/229 formula-cache matches**: 37 in KPI_1, 127 in KPI_2, 37 in
KPI_3, and 28 in Date calculation. An additional independent direct-aggregation
audit matched all 186 numeric KPI formulas. The cached numbers therefore agree
with the surviving Base; row deletion alone did not make those caches stale.

Default runtime output deliberately leaves the history/manual exceptions and
their dependents unavailable. The validation report distinguishes those
expected nulls from a mismatch. Reference-only emulation of Excel blank-as-zero
arithmetic is not used to populate the runtime report.

These are formula-subset and independent arithmetic checks, **not a native
Excel recalculation**, and they cannot establish that deleted data were
unnecessary or that the source population is complete.

To make a genuine Base-only fixture from a reference workbook:

```bash
python tools/validate_reference.py "BELGIUM(1).xlsx" \
  --output validation/reference_cache_check.json \
  --base-only-output "Base_only.xlsx"
```

The helper copies the actual Base XML and removes the other worksheet parts
and defined names. The delivered development check verified that only `Base`
remains and that the original Base XML was preserved. Original row-level
records are not bundled with this code package.

To reproduce the complete comparison between the full reference and that
Base-only workbook, including the independently checked cells and labels:

```bash
python tools/verify_base_only.py "BELGIUM(1).xlsx" \
  --base-only "Base_only.xlsx" \
  --sample-output "rechecked_sample.json" \
  --output "rechecked_base_only.json" \
  --reporting-date 2026-09-30 --stock-year 2026 \
  --currency EUR --country Belgium --amount-unit units
```

The delivered `validation/` folder records 47 passing unit tests, all 229
formula-cache matches, all 301 original nonempty KPI cells retained, and 14
passing Base-only integration assertions. With no manual values supplied,
190 available KPI formulas and 99 available labels/literals match; 11 formula
results and the manual G34 value are deliberately unavailable. The three
additional historical placeholders bring the total unavailable cells to 15.

`tools/build_rules.py` is a development compiler for the supported reference
grammar. Rebuilding rules is an explicit development step, never a runtime
requirement:

```bash
python tools/build_rules.py "BELGIUM(1).xlsx" \
  --output belgium_kpi/rules.json
```

Any future template change still requires a layout/rule audit and validation.
Do not treat rebuilding the configuration alone as approval for a new template.

## 9. Python API

```python
from datetime import datetime
from decimal import Decimal
import json
from belgium_kpi.engine import Parameters, calculate

parameters = Parameters(
    reporting_date=datetime(2026, 9, 30),
    currency="EUR",
    country="Belgium",
    stock_year=2026,
    amount_unit="units",
)

report = calculate(
    "Base_only.xlsx",
    parameters,
    manual_inputs={"KPI_2!G34": Decimal("0")},  # only if independently confirmed
)
with open("report.json", "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
```

## 10. Performance and scope

The input uses openpyxl's read-only iterator. The calculation engine scans Base
once and aggregates into bins determined by the audited date and amount
cutoffs, including separate bins for equality at each cutoff. It does not
retain rows, deduplicate contracts, or execute a separate workbook scan for
each KPI. The aggregator's memory is bounded by the rules and their categories.
The XLSX reader can still use memory for shared strings and workbook metadata;
batch concurrency multiplies that reader overhead.

The included synthetic 100,000-row Base-only test produced the expected count
100,000 and amount 10,000,000. It took 1.799 seconds for ingestion and full
calculation in the development environment, with approximately 44.82 MiB peak
process RSS. This is one simple synthetic dataset, not a performance guarantee
for workbooks with many distinct shared strings or more complex content.
The evidence is in `validation/large_dataset.json`; reproduce it with:

```bash
python tools/benchmark_large.py --rows 100000 --output benchmark.json
```

The command line accepts `.xlsx` and `.xlsm` workbooks; `.xlsm` macros are
never executed. Legacy `.xls`, `.xlsb`, encrypted workbooks, macro execution,
and arbitrary Excel-formula evaluation are outside scope.
Source formulas in used Base inputs must first be exported as actual values.
The program preserves the template's reported metrics and explicit anomalies;
it does not introduce revised business definitions.
