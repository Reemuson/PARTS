# PARTS Workshop Release Roadmap

Status: active

Revised: 27 November 2026

Objective: a usable production release for printing workshop component labels.
The typed family-handler, package-composer, symbol-composer and immutable
plan/replay architecture is retained. Do not add compatibility wrappers or
speculative abstraction.

Phases 0–6 of the former v0.2 plan (contract reset, plan/replay framework,
package identity, first composers, authoritative presentation, typed symbols,
resistor and diode coverage) are complete; see Git history up to `4f4df71` and
`docs/baseline-inventory.md`.

Rules for every work package:

- Implement the minimum coherent change, with tests that assert correct
  behaviour (not merely current output).
- Run the full suite, `ruff check .` and `mypy`.
- Render representative labels and inspect them enlarged and at print scale.
- Record durable decisions in `SPEC.md` / `ARCHITECTURE.md`.
- Commit each package independently. Do not push or merge without approval.

## WP-01 Baseline stabilisation — complete

- [x] `WP-01a` Checkpoint, line-ending policy, resistor correctness
  (IEC 60062 EIA-96 letters, R-notation, zero ohm, no assumed tolerance,
  physical `spec.marking`, no `R =` prefix). SPEC §6.2.1–6.2.3.
- [x] `WP-01b` Diode and LED correctness (two-terminal polarity, bidirectional
  TVS, TO-220-AC, datasheet package identities, caption layout, LED lens
  colour). SPEC §6.3.1.
- [x] `WP-01c` Transistor correctness (pin captions on every package, front-view
  bodies, TO-204 case terminal, SOT captions, legible arrows). SPEC §6.4.1.
- [x] `WP-01d` Regression suite and tools (green suite, ruff and mypy over
  production code, render-tool smoke tests, dead-code removal).

## WP-02 Visual acceptance and data validation — complete

- [x] Close-out of WP-01 review: unrecognised resistor markings kept as
  printed, TO-3 manufacturer pin numbering, unspaced angles, short-label row
  stacking, config split into `workshop/` and `examples/` with frozen test
  fixtures.
- [x] `WP-02a` Capacitor family on the typed route: approved presenter,
  identity row with classification and dielectric, disc and bead composers,
  IEC 60062 reference code row, explicit `spec.marking`. SPEC §6.5.1.
- [x] `WP-02b` MLCC (shared chip geometry), radial aluminium, polymer and
  supercapacitor (`CAP-RADIAL`), box film (`CAP-BOX`), axial electrolytic
  (`CAP-AXIAL`), moulded tantalum EIA cases. Technology-specific polarity
  marking; IEC polarised symbol. SPEC §6.5.2.
- [x] `WP-02c` Thyristor family (SCR, TRIAC) with thyristor ratings and
  datasheet pinouts; TO-243 (SOT-89) composer. SPEC §6.4.2.
- [x] `WP-02d` Every shipped job renders through the typed route; coverage
  example; component, package and symbol review galleries; bounds tests;
  data validation record (`docs/data-validation.md`).
- [x] Owner-requested visual corrections implemented and independently
  verified: package fit/readability, BAV99
  dual-series symbol and pin functions, BPW34 package drawing, capacitor
  box/stripe, zero-ohm identity, multi-emitter arrows, SCR/TRIAC gate
  connectivity. Reviewed enlarged and at print scale in all three galleries.
- [x] `DATA-001` Apply only manufacturer-supported corrections; quarantine
  unverified ratings and package identity while preserving reported stock IDs.
  Sourced sample configurations are distinct from owner-reported workshop
  inventory; remaining owner evidence is listed in `docs/data-validation.md`.

Remaining owner data questions are listed in `docs/data-validation.md`.

## WP-03 Production CLI cutover and legacy removal

Depends on: WP-02 and DATA-001.

- [ ] `CUT-001` Point `main.py` at decode → preflight_v02 → replay → atomic
  publish, keeping the established exit codes, `--json` and `--quiet`.
- [ ] `CUT-002` Fold `tools/render_v02.py` into the CLI.
- [ ] `CUT-003` Pin the raster toolchain and capture reviewed v0.2 baselines for
  all shipped jobs (replaces legacy pixel identity).
- [ ] `CUT-004` Delete the legacy route: `src/components`, `src/render_engine.py`,
  `src/preflight.py`, `src/render_policy.py`, `src/layout` (after moving the
  layout definitions), legacy package drawers and registry, legacy symbol
  drawers, `src/core/markup.py`, `src/drawing/sticker_rect.py`, and the
  typed-to-legacy conversion in `config_loader.py`.
- [ ] `CUT-005` Remove the corresponding ruff/mypy exclusions in `pyproject.toml`.
- [ ] Gate: CLI smoke tests on all shipped jobs; no import of a deleted module;
  full suite, ruff and mypy clean with no legacy exclusions.

## WP-04 Workshop print acceptance

Depends on: WP-03.

- [ ] `PRN-001` Honour `options.draw_outlines` in the v0.2 plan.
- [ ] `PRN-002` Optional X/Y calibration offsets (mm) in job options, validated
  against the cell bounds.
- [ ] `PRN-003` Verify every layout (`AVERY_5260`, `AVERY_L7157`,
  `AVERY_L7144`, `EJ_RANGE_24`) against physical label stock; correct
  dimensions from measurement.
- [ ] `PRN-004` Calibration job per layout; record printer, driver scaling and
  measured offsets.
- [ ] Gate: printed sheets measured within ±0.5 mm per cell; minimum text
  legible at print scale; signed print record per layout.

## WP-05 Mechanical fasteners

Depends on: WP-04.

- [ ] Fastener family (screws, nuts, washers, standoffs): text presentation and
  simple outline composers. No planner or replay change.

## WP-06 Expanded passives

Depends on: WP-04.

- [ ] Film and tantalum capacitors, inductors, ferrites, potentiometers and
  trimmers with physical packages.

## WP-07 Integrated circuits

Depends on: WP-04.

- [ ] Generic DIP/SOIC/SOT outlines with pin-1 marking and pin-count
  parametrics.
- [ ] Specialised IC labels (logic, MCU, regulators) as presentation policies
  over the generic outlines.

## Deferred

- graphical interface, database/inventory, KiCad integration
- comprehensive package catalogue
- custom paper layouts
