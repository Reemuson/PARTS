# PARTS v0.4.0 release

Status: released as v0.4.0. The verification below was performed on the
accepted release candidate `58f9635`; the release commit changes documentation only.

Branch `feature/v0.4.0-interactive-api`, based on v0.3.0 (`59efc12`). The
source verified below is identical to `27c0f34` (the final review fixes);
later commits change only documentation, the version, one tool and tests.

## Release notes

PARTS v0.4.0 adds a small public API for interactive applications. The command
line, job schema, artwork and component data are unchanged: all 100 plan
digests and all 24 shipped jobs render byte-identically to v0.3.0.

- Collect-all validation of jobs and single labels with structured diagnostics
  (stable codes, severity, stage, path, label index), without producing a PDF.
- Public planning and rendering of whole jobs, individual labels and selected
  sheets; in-memory PDF bytes; opt-in reproducible output that does not change
  ReportLab's global configuration; optional progress callbacks.
- `capabilities()`: a versioned JSON description of kinds, packages and
  aliases, layouts, units, conditional rules and fastener standards, read from
  the schema and the engine's registries. Package applicability and supported
  fastener lengths are reported as unknown; integrated circuits are reported as
  schema-defined but unsupported.

Contract and examples: [api.md](api.md). Scope and audit: [v0.4.0-scope.md](v0.4.0-scope.md).

## Verification record

Native acceptance gate (CPython 3.13): full test suite, `ruff check`,
`ruff format --check`, `mypy`, `git diff --check` and the 100-plan digest
comparison all pass on the accepted release-candidate commit: 1,612 tests passed, 183
files checked by `ruff` and `mypy`, and 100 plan digests unchanged.

Pyodide 314.0.8 (Python 3.14.2) under Node, using a scratch copy of the Ryan
Dynamics Tools runtime with the candidate source overlaid:

- 24 of 24 shipped jobs: `render_job_pdf(reproducible=True)` bytes equal the
  v0.3.0 path (`decode_schema_v1`, `preflight_job`, `render_pdf` with ReportLab
  invariant mode); repeats and a second instance equal.
- Native CPython against Pyodide: 24 of 24 jobs, 37 of 37 single-label PDFs of
  `mixed_components.json`, and a selected-sheet PDF of a 60-label job are
  byte-identical.
- Public API under Pyodide: capabilities round trip, structured diagnostics
  for a broken job and for an invalid layout, single-label validation with an
  index, label PDF page size equal to the label size, selected-sheet plans equal
  to the same pages of the full plan, unselected-sheet errors ignored while
  job-wide errors are reported, progress totals, `copy` and `pickle` of
  `validation_error_t`, and the documented `ValueError` cases.

Real browsers (headless, via puppeteer-core, scratch copy of the runtime in a
module Web Worker, candidate overlaid after the runtime's integrity checks):
Chrome 158.0.8127.89 and Firefox 128.0 both passed boot, capabilities,
validation diagnostics, label PDF, whole-job and selected-sheet PDFs, with PDF
hashes identical to native CPython, and the PDFs opened in pdf.js. Boot took
2.5 s (Chrome) and 3.1 s (Firefox); single runs.

Performance is in [api.md](api.md#performance). The apparent difference between
a native one-sheet analysis of 570 ms and a Pyodide figure of 57 ms came from
different job sizes (a 1,000-label job against a 50-label job). On equal jobs
Pyodide is about 1.8 times slower than native.

## Limitations

- Whole-job schema validation still runs for a selected-sheet analysis and is
  the dominant cost for large jobs. Validating only the selected labels is a
  possible follow-up.
- A selected-sheet or single-label result says nothing about the rest of the
  job; export requires complete-job validation.
- Decode and preflight diagnostic paths are parsed from engine messages and are
  best-effort. Only the first job-wide schema error is reported.
- No interruption mechanism, cross-origin isolation, plan cache or CLI
  `--reproducible` flag.
- Diode and transistor subtypes, package applicability, Unified thread
  designations and supported fastener lengths are not published by the engine.
- Browser tests used headless Chrome and Firefox 128 with a scratch harness, not
  the Ryan Dynamics Tools worker, client or CSP. Pyodide Python (3.14.2),
  Pillow and rpds-py differ from the native 3.13 environment; output was still
  byte-identical. Timings are single runs on one machine.
- Mechanical workshop labels remain physically unprinted (unchanged from v0.3.0).
