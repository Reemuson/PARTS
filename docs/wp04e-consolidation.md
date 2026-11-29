# WP-04e repository consolidation

The owner accepted `c741c85` as the screen-reviewed visual baseline. WP-04b
physical print commissioning remains pending printer availability. The first
formal workshop release follows that qualification.

The starting checkout was clean at `c741c85` on `feat-capacitors`, 42 commits
ahead of `main/feat-capacitors`. Local `main` and `main/main` were both at
`3c71f75`. The `main` remote points to `Reemuson/PARTS` on GitHub. There was
one worktree. WP-04e is complete. Local commits cover Ruff formatting, profile
naming, repository and verification tooling, and acceptance documentation.
The annotated local tag `legacy-renderer-baseline` points to `9aa1b63`.
The main branch and remote-tracking references remain at their starting revisions.

## Repository inventory

| Area | Before | After |
| --- | --- | --- |
| Production | `main.py`, `src/` | Same typed CLI and render pipeline |
| Configuration | `config/examples/`, `config/workshop/`, `schema/` | Same ten shipped jobs and v1 schema |
| Maintained assets | `assets/fonts/`, historical screenshots under `docs/images/` | Bundled fonts and licence in `assets/fonts/`; historical screenshots recoverable from Git |
| Verification | `tests/`, `tests/fixtures/jobs/`, historical `.github/workflows/phase1.yml` | Same frozen fixtures, full CLI matrix, private test runner, and `checks.yml` |
| Tools | `tools/` calibration and gallery generators | Same generators plus `tools/run_tests.py` |
| Documentation | `README.md`, local `AGENTS.md`, `docs/`, package checklist and tracked audit under `.docs/` | Checked-in instructions at `AGENTS.md`, maintained documentation under `docs/`, historical documents in Git |
| Generated output | PDFs directly under `out/`, calibration and review subdirectories | `out/labels/`, `out/calibration/`, `out/review/`; older root PDFs moved outside the checkout |
| Temporary files and caches | OS pytest temp, protected tool folders, and material under `.docs/` and `out/` | Per-run `.tmp/pytest/`, `.tmp/scratch/`, and `.cache/{pytest,ruff,mypy}/`; old tool folders remain |
| Local historical files | `.docs/` and `out/`, including Git exports | Evidence, intermediates and the ZIP in the verified sibling archive |

The shipped package catalogue, v1 contract, and tests are the source of
package support. The old checklist, architecture investigation, regression
migration audit, and historical screenshots remain retrievable with
`git show c741c85:<path>`. The runtime import review found one production
renderer and one schema. Both axial resistor routes call
`compose_axial_resistor_illustration`. The resistor illustration-content
helper still validates and selects band and code data. The standalone symbol
gallery module supplies the symbol component of the maintained review tool.
The cleanup renamed the nominal package profile and removed no existing tests.

## Local preservation and disposition

The sibling directory `../PARTS-WP04e-archive-2026-11-28-verified/` contains
1,378 files. Each destination SHA-256 matched its source before the originals
were removed. The manifest `SHA256.tsv` records paths relative to the archive.
Archive subpaths below are relative to that directory.

- `archive/owner-reference/` holds the dated 260803/260804 sheets and
  `example_output.pdf` cited in the visual specification.
- `archive/wp04d-c741c85/` holds the final comparison, close-out PDF, four-layout
  overview, production check log, and the axial enlarged comparison and full
  L7144 proof with its source JSON. The close-out predates the axial consolidation,
  which is covered by the axial proof. The specification and data-validation
  documentation retain the dimensional-source references.
- `archive/audits/` holds the local phase 9 and 27 November workshop audit
  records. `archive/wp04e-relocations.tsv` records original and new paths and
  SHA-256 for each moved file. `archive/wp04e-local-inventory.tsv` records local
  artefact paths and sizes.
- Five local renderer exports were removed after their source blobs matched
  `9aa1b63`, `a3985a7`, `72c8326`, or `5c978cd` after line-ending
  normalisation. These contained generated Python bytecode and, in one case,
  Ruff cache files. A separate temporary Git export of `9aa1b63` rendered the
  historical diode job successfully using Windows Python 3.13 and the locked
  dependencies. See [historical recovery](development.md#reproduce-historical-output).
- The ZIP remains at its original relative path,
  `.docs/wp04d/axial-resistors/before.zip`, in the sibling archive. The remaining
  historical comparison scripts, intermediates, older root PDFs and old
  workspaces from `.docs/` and `out/` are preserved there.
- The checkout retains ignored tool environments, caches, scratch and
  reproducible render output. Editor settings remain local. No uncertain
  historical files were deleted.

## Verification

| Check | Baseline | Consolidated |
| --- | --- | --- |
| Full pytest | 629 passed with a fresh local base directory and normal Windows permissions | 660 passed with the isolated runner and again with direct pytest and a fresh base directory |
| Concurrent test workspaces | User-wide pytest temp root failed under the sandbox | Two concurrent runner sessions each passed all 11 CLI contract tests with independent cache histories |
| Ruff lint and format | Lint passed. 17 files needed formatting, including 13 tests | Both passed across 138 Python files |
| mypy and Git diff integrity | Passed | Passed |
| Production CLI | Ten original-config tests | All ten jobs on all four layouts, plus default output directory regression coverage |
| Plan comparison | Captured 40 plans before editing | All 40 SHA-256 values matched |
| PDF comparison | Captured invariant ReportLab PDFs | All 47 matched byte for byte, including four calibration sheets and three review galleries |
| Raster comparison | Poppler 24.03.0 at 150 DPI | All five representative first-page PNGs matched, with screen inspection of the L7144 sample |
| Isolated installation | Windows Python 3.13, existing lock | Fresh development and runtime-only environments installed successfully. Isolated source snapshot rendered the diode job, generated calibration and galleries, and passed static checks |

The plan and PDF manifests, comparison script, and raster hashes are under
`archive/wp04d-c741c85/verification/`. The comparison script sets ReportLab
invariant mode to stabilise timestamps and PDF IDs. Local verification covers Windows Python 3.13. The other interpreter and OS
combinations are delegated to CI.

The runtime requirements now declare jsonschema directly. Pillow remains a
ReportLab dependency and is still locked for reproducibility. Existing font
provenance and the one-way replay dependency checks remain in force. Open component data questions and physical print commissioning carry forward.
