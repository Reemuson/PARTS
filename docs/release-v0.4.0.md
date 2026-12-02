# PARTS v0.4.0 release

Released as v0.4.0.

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

See the [API reference](api.md) for the contract and examples.

## Verification

The release passed 1,612 tests and 100 plan digests on native CPython.
The 24 jobs from the release tree rendered byte-identically under native
CPython and Pyodide. The browser harness verified rendering in Chrome and
Firefox. See [development](development.md) for the public verification workflow.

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
