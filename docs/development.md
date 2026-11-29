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

`python -m tools.plan_digests [--source-root DIR] [--output FILE]` prints one
SHA-256 per job and layout, computed over `repr` of the immutable
`job_plan_t`. The manifest is discovered, not listed: every
`config/**/*.json` job (`shipped`) and every `tests/fixtures/jobs/*.json`
(`fixtures`), each on every supported layout, sorted. `--source-root`
plans with another checkout's `src`, for example a detached worktree under
`.tmp/scratch/`:

```sh
git worktree add --detach .tmp/scratch/wt-v020 v0.2.0
python -m tools.plan_digests --source-root .tmp/scratch/wt-v020 --output .tmp/scratch/v020.tsv
python -m tools.plan_digests --output .tmp/scratch/head.tsv
```

At v0.2.0 the manifest has 64 plans: the ten shipped electrical jobs (the
40 plans WP-04e compared) and the six fixtures. Fastener examples add four
plans each (seven examples: 92 plans; the 84 earlier plans are unchanged by
WP-05e.1 and WP-05e.2, which intentionally changed the four
`fasteners_imperial.json` plans, mechanical-fasteners.md §18.8). Digests depend on the interpreter's float formatting; compare
them within one environment and keep them out of Git. WP-05e.3 adds eight
plans for the ASME nut and washer examples, preserving 88 of the 92 baseline
plans and intentionally changing four ASME screw and bolt plans (§19).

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
