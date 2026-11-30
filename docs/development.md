# PARTS development

Run PARTS from the checkout with `python main.py`. The schema and bundled
fonts are located relative to the source tree. Use `requirements.txt` for
workshop installation and `requirements.lock` to reproduce checks and renders.

| Dependency | Role |
| --- | --- |
| ReportLab | PDF replay, embedded fonts, and text metrics |
| jsonschema | Draft 2020-12 job validation |
| Pillow and charset-normalizer | ReportLab dependencies |
| pytest, Ruff, mypy | Tests, formatting and lint, and type checking |

The lock includes Windows-only colorama and Python 3.10-only exceptiongroup
and tomli. See [font provenance](../assets/fonts/PROVENANCE.md) for the bundled
font hashes, licence, and upstream revision. Poppler is optional for raster
comparisons.

| Path | Use |
| --- | --- |
| `out/labels/` | Default CLI output relative to the working directory |
| `out/calibration/` | `python -m tools.generate_calibration_sheets` |
| `out/review/` | `python -m tools.generate_review_galleries` (components, packages, symbols, fasteners, set-screws, nuts, washers, imperial, asme, asme-nuts, asme-washers) |
| `.tmp/pytest/` | Private directories created by `python -m tools.run_tests` |
| `.tmp/scratch/` | Scratch work and isolated Git exports |
| `.cache/pytest/`, `.cache/ruff/`, `.cache/mypy/` | Tool caches |
| `archive/` | Reserved local archive staging |

The test runner accepts pytest options and paths. Each invocation allocates a
distinct workspace, gives pytest a child directory, and removes its workspace
on normal exit. Interrupted runs can leave private directories. The pytest
cache is shared. Pass a per-session `-o cache_dir=...` for independent cache
histories. Direct pytest uses the OS temporary directory unless supplied an
explicit, unused `--basetemp`. Pytest can replace the directory passed to that
option. Windows sandbox identities may need normal user permissions to reopen
Python's private temporary directories.

## Plan regression manifest

Run `python -m tools.plan_digests` to compare the current plans with
`tests/fixtures/plan_digests.tsv`. CI runs the same check across every
supported Python and operating system in its matrix. The tool expects 25
named shipped and fixture jobs and four named layouts, for 100 plans.
All 25 listed jobs remain mandatory and are decoded even if their contents
lack job fields. Additional jobs in `config/workshop/` are covered by the
shipped-job schema and CLI tests. Extra JSON objects with a job marker outside
that directory fail the manifest membership check. Other valid JSON is ignored,
and unreadable or malformed JSON fails with its path.

Each SHA-256 covers the canonical JSON for one immutable plan, including its
record types, field names, ordered primitives, layout and warnings. Floating
values are encoded to nine decimal places with a single representation for
zero. This precision absorbs ordinary machine rounding below drawing
precision. The manifest covers planning. Replay tests exercise PDF output
separately.

For an intentional plan change, generate a candidate with
`python -m tools.plan_digests --output .tmp/scratch/plan-digests.tsv`.
Review the changed job and layout rows and inspect their rendered output.
If membership changes, update the explicit jobs or layouts and expected
plan count in the tool. Run `python -m tools.plan_digests --regenerate`,
review the baseline diff and document the reason for the changed plans
with the implementation. Run the comparison again before committing.
The default check and ordinary test runs never rewrite the baseline.

## Reproduce historical output

Use the config files, lock, and bundled fonts from the revision being rendered.
For the historical renderer on Windows PowerShell:

```powershell
git worktree add --detach ../PARTS-history-9aa1b63 legacy-renderer-baseline
Set-Location ../PARTS-history-9aa1b63
py -3.13 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.lock
.venv/Scripts/python.exe main.py config/diodes_config.json --output out/historical-diodes.pdf
```

Alternatively, export with `git archive --format=zip -o parts-9aa1b63.zip 9aa1b63`
and extract into a dedicated scratch directory. For the accepted production
version select `c741c85` and use `config/workshop/diodes.json` with its lock.
The historical LED comparisons included an overlay described in the
[visual design](visual-design.md).

The annotated local tag `legacy-renderer-baseline` points to `9aa1b63`.
The owner reference PDFs, close-out materials, and audit records are in the
sibling directory `../PARTS-WP04e-archive-2026-11-28-verified/`.
Its `SHA256.tsv` records the verified relocation.
