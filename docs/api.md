# PARTS public API

For standalone package and symbol illustrations, see the
[standalone artwork API](artwork-api.md).

`src/api.py` is the supported programmatic entry point for applications that
embed PARTS. It wraps the engine's own decode, preflight and replay stages and
adds no second implementation of any rule. The CLI is unchanged and keeps its
fail-first behaviour.

```python
import src.api as parts
```

Run from the checkout root, as the CLI does. The module never writes files and
never changes ReportLab's global configuration.

## Compatibility guarantees

- Names in `src.api.__all__`, the fields of the public types below, diagnostic
  codes and the capability `capabilities_version` are the stable surface.
  `API_VERSION` (currently `1`) increases only on an incompatible change.
- Diagnostic codes are never renumbered or reused. New codes may be added;
  consumers should treat an unknown code as a generic error or warning.
- Diagnostic `message` text is for people. Match on `code`, `stage`, `path` and
  `label_index`, not on message wording.
- Other modules (`src.planning`, `src.config`, `src.drawing`, ...) are internal.
  Plan dataclasses are returned and may be passed back to `render_job_pdf`, but
  their field layout is not part of the guarantee.
- The job schema (`schema/parts-job-v1.schema.json`) and CLI are unchanged.

## Validation

| Function | Returns |
| --- | --- |
| `validate_job(data, *, sheets=None)` | `validation_report_t` |
| `validate_label(label, *, layout, options, index)` | `validation_report_t` |
| `analyze_job(data, *, sheets=None, progress=None)` | `job_analysis_t` (report and plan from one pass) |
| `analyze_label(label, *, layout, options, index)` | `label_analysis_t` |

`data` is a job already parsed from JSON (`dict`). Problems with the job are
reported, not raised. Argument misuse raises: `ValueError` for an empty or
out-of-range `sheets` or a negative `index`, and `TypeError` for a non-integer
sheet. `sheets` is not range-checked when the job's layout is unusable (only
job-wide errors are reported then). An unreadable schema file or font raises the
engine's `config_error_t` or `io_error_t`.

Validation runs three stages and collects every independent failure:

1. **schema** - one error per failing label, and the first job-wide error. Each
   is the error the CLI would raise for that part alone; further job-wide
   schema errors appear once the first is fixed.
2. **decode** - each label that passed the schema is decoded on its own.
3. **preflight** - each decoded label is planned in its sheet cell.

A label that fails a stage is not examined by later stages, so one cause never
produces follow-on errors. Job-wide errors (`label_index is None`) are separate
from label errors. Decode and preflight need a usable `layout`; with an invalid
one only the job-wide error is reported.

`sheets` (zero-based) limits decode and planning to those sheets. Errors in
labels on other sheets are then not reported because those labels are not
examined; job-wide errors always are. See *Performance*.

### Types

`diagnostic_t` (frozen): `code`, `severity` (`"error"` or `"warning"`), `stage`
(`"schema"`, `"decode"` or `"preflight"`), `message`, `path` (for example
`labels[3].spec.resistance`, or `None`), `label_index` (or `None` for job-wide),
`to_dict()`, `legacy_text`.

`validation_report_t` (frozen): `diagnostics` in discovery order (schema, then
decode, then preflight), `errors`, `warnings`, `ok`, `job_errors`,
`label_errors` (mapping of label index to errors), `to_dict()`.

`job_analysis_t`: `report`, `plan` (`None` when the report has errors),
`sheet_count`, `labels_per_sheet`, `sheets` (planned sheets).

`validation_error_t` (a `config_error_t`): raised by `plan_*` and `render_*`.
`report` holds all diagnostics; `message` and `detail` describe the first.

### Collect-all versus fail-first

The CLI and `plan_job` stop at the first error (`parts_error_t`). The `analyze_*`
and `validate_*` functions instead report one error per independent part:

- **Label errors** (`label_index` set): one per failing label, at the first stage
  that failed it. Labels are independent, so the result does not depend on
  which other labels are present.
- **Job-wide errors** (`label_index is None`): only the *first* schema-level
  job-wide error is reported, in the validator's path-text order (with a bad
  `layout` and a bad `title`, `layout` is reported and `title` appears once it
  is fixed). When the layout is unusable, decode and preflight are skipped
  rather than guessed, so label errors may be absent until it is fixed.

The first error the CLI would raise is always among the reported errors
(tested), but the CLI may raise a different label's error first because it
orders schema errors by path text.

### Which fields to rely on

| Field | Status |
| --- | --- |
| `code`, `severity`, `stage`, `label_index` | Authoritative and stable. |
| `path` | Authoritative for schema errors (taken from the schema validator). For decode and preflight errors it is parsed from the engine's message text and is best-effort: it is `None` when the engine reported none. |
| `label_index` when `path` is `None` | Attribution by the stage that found the error. |
| `message` | For people; wording can change. |

Codes are mapped from the engine's error titles: stage `schema` gives
`E_SCHEMA_INVALID`, and an engine title such as "Invalid schema-v1
configuration" raised while decoding gives `E_VALUE_INVALID`. An unrecognised
title gives `E_INVALID`.

### Preview validity and export validity

`sheets=` checks only what a preview of those sheets needs: the whole job is
schema-validated for job-wide errors, but label-level schema, decode and
preflight errors are reported only for labels on the selected sheets. A report
that is `ok` for `sheets=[1]` therefore says sheet 1 can be drawn, **not** that
the job can be exported. A complete export must pass `validate_job(data)` (or
`plan_job(data)` / `render_job_pdf(data)` without `sheets`). A single-label
check (`validate_label`) is likewise independent of the rest of the job. Do not
treat a selected-sheet or single-label result as job validity.

Selected-sheet analysis does validate the *whole* job against the schema (the
only way to find job-wide errors); it skips decode and preflight for other
sheets, and reports no label-level schema errors for them.

### Codes

Errors: `E_SCHEMA_INVALID`, `E_VALUE_INVALID`, `E_SEMANTIC_INVALID`,
`E_FASTENER_SPEC_INVALID`, `E_FAMILY_UNSUPPORTED`, `E_LAYOUT_UNSUPPORTED`,
`E_JOB_EMPTY`, `E_LABEL_CONTENT_INVALID`, `E_INVALID`. Warnings:
`W_PACKAGE_TEXT_ONLY`, `W_TEXT_REDUCED`.

The engine reports a path inside each error's text. `path` and `label_index`
are read from it (`src/core/diagnostics.py`); an error whose text carries no
path has `path = None` and takes its `label_index` from the stage that found it.

### Warnings

Warnings are `diagnostic_t` values with severity `"warning"`. For a job with no
errors `plan.warnings` equals `tuple(d.legacy_text for d in report.warnings)`,
the text the CLI prints.

## Planning

| Function | Returns |
| --- | --- |
| `plan_job(data, *, sheets=None, progress=None)` | `job_plan_t` |
| `plan_label(label, *, layout, options, index)` | `label_plan_t` |

Both raise `validation_error_t` when validation fails. A label plan is exactly
the plan the same label receives in its sheet cell at `index`: positions, sizes
and artwork are identical. `layout` defaults to `DEFAULT_LAYOUT`
(`"AVERY_L7144"`); `options` is the job `options` object (`draw_outlines`).
`index` is the label's position in its job; it chooses the cell and the
`labels[index]` attribution. A label is validated without reference to any
other entry of a job.

A `sheets` plan holds the selected sheets in ascending order, each with the
geometry and label positions it has in the full job. Warnings cover only the
planned labels.

## Rendering

| Function | Returns |
| --- | --- |
| `render_job_pdf(source, *, sheets=None, reproducible=False, progress=None)` | `bytes` |
| `render_label_pdf(label, *, layout, options, index, reproducible=False)` | `bytes` |

`source` is a raw job or a `job_plan_t`; a plan cannot be combined with
`sheets`. `render_label_pdf` accepts a raw label or a `label_plan_t` and returns
a one-page PDF whose page is exactly the label's physical size (the layout's
sticker width and height); the artwork is the sheet's, moved to the page origin.

`reproducible=True` makes the bytes depend only on the plan (fixed timestamp and
document identifiers). It is a per-call option and does not change
`reportlab.rl_config`. Without it, output is unchanged: each render carries the
current time.

`progress(stage, done, total)` is called with `"plan"` per label that is planned
(empty cells and labels that failed an earlier stage are not counted) and
`"render"` per page. Callbacks run in the calling thread. There is no
interruption mechanism; a callback may raise to abandon the call.

Lower-level helpers in `src.drawing.replay` (`render_pdf`, `render_pdf_bytes`,
`render_label_pdf_bytes`) take plans directly; `render_pdf` accepts a path or a
binary file object and the same `reproducible` and `progress` arguments.

## Capabilities

`capabilities()` returns plain JSON-serialisable data, versioned by
`capabilities_version`. Every value is read from the schema or from the registry
the engine uses, and each section states its authority: `schema`, `engine`,
`advisory` or `unknown`. See `src/capabilities.py` and `tests/test_capabilities.py`.

| Section | Content | Authority |
| --- | --- | --- |
| `schema` | schema id and version, job fields, options | schema |
| `kinds` | schema kinds, renderable kinds, schema-only kinds, per-kind label and spec fields, required fields, subtypes | schema or engine |
| `families` | registered handlers | engine |
| `packages` | canonical ids, designations, aliases, composer, terminals, refinement permissions, text-only records | engine; **applicability is `unknown`** |
| `layouts` | page and label size, grid, labels per sheet, scale | engine |
| `units` | accepted unit strings by category, canonical unit, field categories, value formats | engine |
| `rules` | capacitor required fields by subtype, resistor `band_count` conditions, polarised capacitor subtypes | engine (the decoder reads the same constants) |
| `fasteners` | registered standards, editions, subtypes, thread family, registered sizes, identifying fields, length format | engine; **supported lengths are `unknown`** |

Integrated circuits appear in `kinds.schema_only_unsupported`: the schema
defines them and the engine rejects them. Diode and transistor subtypes are
free text in the schema and are reported as `unknown`; the engine publishes no
list, so none is invented.

## Examples

The blocks below are executed by `tests/test_api_examples.py`.

Validate a job and read every problem:

```python
import json
import src.api as parts

job = json.loads(open("config/examples/mixed_components.json", encoding="utf-8").read())
job["labels"][1] = {
    "kind": "resistor",
    "subtype": "fixed",
    "spec": {"resistance": "10 furlongs"},
}
report = parts.validate_job(job)
if not report.ok:
    for item in report.errors:
        print(item.code, item.stage, item.label_index, item.path, item.message)
```

Preview one label and one sheet, with reproducible bytes:

```python
job["labels"][1]["spec"]["resistance"] = "10 kΩ"
label_pdf = parts.render_label_pdf(
    {"kind": "resistor", "subtype": "fixed", "spec": {"resistance": "4.7 kΩ"}},
    layout="AVERY_L7144",
    reproducible=True,
)
analysis = parts.analyze_job(job, sheets=[0])
print(analysis.sheet_count, analysis.labels_per_sheet, len(analysis.plan.pages))
```

Export the whole job only after complete validation:

```python
assert parts.validate_job(job).ok  # complete-job validity, not a preview check
pdf = parts.render_job_pdf(job, reproducible=True)
caps = parts.capabilities()
print(len(pdf), caps["kinds"]["schema_only_unsupported"])
```

## Performance

Reproduce with `python -m tools.benchmark_api --sizes 50 1000 5000`; the tool
labels what each timing includes. Figures are medians in milliseconds on one
Windows development machine (CPython 3.13, native; Pyodide 314.0.8 under Node),
for resistor, diode, transistor and capacitor labels on `EJ_RANGE_24` (24
labels per sheet). They are measurements, not guarantees, and no test asserts
them.

| Measurement (what it includes) | 50 labels | 1,000 | 5,000 |
| --- | --- | --- | --- |
| Whole-job schema validation only | 27 | 549 | 2,730 |
| `analyze_job`: schema, decode and plan, all sheets | 42 | 862 | 4,928 |
| `analyze_job(sheets=[0])`: whole-job schema, decode and plan of one sheet | 34 | 561 | 2,730 |
| `render_job_pdf(plan)`: replay an existing plan | 22 | 407 | 2,073 |
| `render_job_pdf(data, sheets=[0])`: analyze and render one sheet | 45 | 568 | 2,791 |
| `render_job_pdf(data)`: analyze and render all sheets | 63 | 1,283 | 6,945 |

Single label: `analyze_label` about 1.0 ms; `render_label_pdf` (validate, plan and
PDF bytes) about 4.0 ms.

- Whole-job schema validation (about 0.55 ms per label) is required for
  job-wide errors and dominates a one-sheet analysis. Selecting sheets skips
  only decode and planning of the others, so a one-sheet analysis of a large job
  costs about as much as schema validation alone. Replaying one sheet is
  independent of job size (about 12 ms).
- Under Pyodide the same operations take 1.5 to 2.0 times as long (median about
  1.8): for example 1,000-label `analyze_job` 1,489 ms and one-sheet analysis
  991 ms, and a single-label PDF 7.2 ms. Measurements from different job sizes
  must not be compared: a 50-label one-sheet analysis is 34 ms native and 61 ms
  under Pyodide, while the same call on a 1,000-label job is 561 ms and 991 ms.
