# PARTS Workshop Release Roadmap

Status: active

Revised: 28 November 2026

Objective: a usable production release for printing workshop component labels.
The typed family-handler, package-composer, symbol-composer and immutable
plan/replay architecture is retained. Do not add compatibility wrappers or
speculative abstraction.

Rules for every work package:

- Implement the minimum coherent change, with tests that assert correct
  behaviour (not merely current output).
- Run the full suite, Ruff lint and format checks, mypy, and Git diff checks.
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

## WP-03 Production renderer — complete

Depends on: WP-02 and DATA-001.

- [x] Production CLI uses typed decode → preflight → immutable plan → replay →
  atomic publish, retaining positional and `--config` input, `--output`,
  `--quiet`, `--json`, and established exit codes.
- [x] `options.draw_outlines` plans a rounded outline for every sticker cell on
  every rendered page; the four supported layouts are checked cell-by-cell.
- [x] Removed superseded renderers, duplicate registries, adapters, obsolete
  tests, and all static-check exclusions for production modules.
- [x] Every shipped config renders through `main.py`; typed bounds and family
  tests remain in the regression suite. Component, package, and symbol galleries
  are generated and reviewed at enlarged and print scales.
- [x] Gallery generation remains available at `out/review/components.pdf`,
  `out/review/packages.pdf`, and `out/review/symbols.pdf`.

Regression policy: use semantic, geometry, full-job CLI, and gallery checks.
Do not add raster snapshots until the rasterizer and font environment can be
locked reproducibly; visual changes still require human review.

## WP-04 Workshop print commissioning

Depends on: WP-03.

- [x] `WP-04a` Generate calibration sheets for all four supported layouts from
  production page and cell geometry; prepare a representative sample job and
  document actual-size printing and commissioning records.
- [ ] `WP-04b` Physical commissioning, pending printer availability. Select
  one printer/stock combination for the first release. Print calibration targets on
  ordinary paper and overlay them on the adhesive stock. Measure dimensions and
  repeated feeds; print and inspect the sample job. Other layouts remain
  programmatically verified until physically commissioned.
- [ ] `WP-04c` First formal workshop release. After owner commissioning, correct
  confirmed defects, add optional offsets only for repeatable measured error,
  complete the release record, and
  verify generation from a clean checkout.

- [x] `WP-04d` Screen-reviewed visual design accepted at `c741c85`.
  See [visual design](visual-design.md).
- [x] `WP-04e` Repository consolidation, local commits, and verified archival
  relocation complete. See the [consolidation report](wp04e-consolidation.md).
- [x] `WP-04f` Presentation consolidation accepted at `93531f3`: families own
  visible presentation, minimum-only BJT gain shown as `h_FE ≥ min`, and
  capacitor dimensions printed only when job-specified. SCR/TRIAC keep the
  shared transistor presentation. The duplicated `RC5480` 1 µF entry is
  corrected to Jaycar `RC5499`.
- [ ] `RC5490` stock data: the job declares X7R with −30…+85 °C, but X7R
  specifies −55…+125 °C. Supplier listings give no dielectric or temperature
  range. Confirm from the physical part or a datasheet before changing it.

See [docs/commissioning.md](commissioning.md) for calibration commands, print
settings, measurement guidance, and the record template. No printer offsets are
currently configured.

Do not add X/Y job offsets before commissioning shows a repeatable correction is
needed and whether it belongs to the stock, printer, or driver.

## WP-05 Mechanical fasteners

Depends on: WP-04.

- [x] `WP-05a` Architecture and feasibility proposal recorded for owner review:
  [mechanical fasteners](mechanical-fasteners.md). One planner extension
  (stacked text/illustration arrangement); no replay or electrical change.
- [x] `WP-05a` accepted with amendments (mechanical-fasteners.md §10).
- [ ] `WP-05b` ISO 4762 / AS 1420 socket head cap screws M3–M6 implemented
  (mechanical-fasteners.md §11); awaiting owner visual and architectural
  review of `out/review/fasteners.pdf`. Functional slice and visual direction
  accepted.
- [ ] `WP-05b.1` Mechanical refinement and correctness (M01–M07) implemented
  (mechanical-fasteners.md §12); awaiting owner acceptance. Physical print
  commissioning remains outstanding.
- [ ] `WP-05c` Metric screw and bolt expansion implemented
  (mechanical-fasteners.md §13): ISO 7380-1, ISO 7380-2, ISO 10642,
  ISO 4014 / AS 1110.1, ISO 4017 / AS 1110.2, generic forms, M2–M12 threads
  and ISO 4762 rows, and the plan regression manifest (`tools/plan_digests`).
  Awaiting owner review. Primary standards copies and physical print
  commissioning remain outstanding.
- [ ] `WP-05d.1` Scale quantisation (5-point steps), redundant coverage lines
  omitted, and hexagon socket set screws ISO 4026/4027/4028/4029 with generic
  variants implemented (mechanical-fasteners.md §14). Awaiting owner review.
- [ ] `WP-05d.2` Metric nuts implemented (mechanical-fasteners.md §15):
  ISO 4032 / AS 1112.1, ISO 4033, ISO 4035, ISO 7040, ISO 10511 (2012
  tables) and generic variants, nut property classes, face-view-primary
  drawing. Awaiting owner visual and architectural acceptance of
  `out/review/nuts.pdf`. Registering the 2023/2025 editions needs their full
  tables (M2–M4 annexes; ISO 7040/10511:2025 h and dw).
- [ ] `WP-05d.3` Plain washers implemented (mechanical-fasteners.md §16):
  ISO 7089, ISO 7090, ISO 7092, ISO 7093-1 (2000 editions) and generic
  variants, nominal size independent of the hole, hardness classes,
  face-view-primary annulus drawing. Awaiting owner visual and architectural
  acceptance of `out/review/washers.pdf`. No Australian equivalent exists
  (AS 1237.1 = ISO 887, AS 1237.2 = ISO 4759-3).
- [ ] `WP-05e.1` Imperial thread architecture and proof slice implemented
  (mechanical-fasteners.md §17): ASME B1.1 UNC/UNF #0–1/2 in, exact inch
  lengths, thread classes, SAE J429/J995 grades, inch presentation, generic
  inch screws, nuts and washers, `out/review/imperial.pdf`; washer A4 200 HV
  amendment. Awaiting owner architectural and visual acceptance.
- [ ] `WP-05e.2` ASME screws, bolts and set screws implemented
  (mechanical-fasteners.md §18): ASME B18.3-2012 socket head cap, button,
  flat countersunk and flat/cone/half dog/cup set screws; ASME B18.2.1-2010
  hex bolts and hex cap screws (1/4–1/2 in); UNRC/UNRF thread form and the
  UN basic minor diameter correction; SAE grade size ranges; 82° flat head
  angle; standard-defined thread coverage; `out/review/asme.pdf`. Awaiting
  owner visual and architectural acceptance. Outstanding evidence: B18.3-2026
  and B18.2.1-2012 (R2021) tables, B1.1-2024 body, J429 current table,
  B18.3 heavy-line full-thread cutoff and short-screw key engagement.
- [ ] `WP-05e.3` Verified ASME B18.3 thread requirements, drawing-only
  coverage defaults, selected B18.2.2-2015 and B18.16.6-2017 nuts and
  B18.21.1-2009 plain washers implemented (§19). Awaiting owner acceptance
  of `out/review/asme-nuts.pdf` and `out/review/asme-washers.pdf`. Remaining
  evidence includes unregistered rows, B18.2.2-2022 table verification and
  complete cap/flat/hex grip-table validation. Physical print commissioning
  remains outstanding.
- [ ] Threads: UNEF, UNS, BSW, BSF, BA, BSP, NPT; current ASME B1.1 edition
  (2024: UNR constant 1.22686932 P, not yet verified or adopted).
- [ ] Standoffs and inserts.
- [ ] Fine-pitch nut standards (ISO 8673, 8674, 8675, 10512); generic fine
  nuts are supported.
- [ ] Backlog, outside current scope: split spring washers.
- [ ] Backlog, outside current scope: internal and external tooth lock
  washers.
- [ ] Backlog, outside current scope: other specialised locking washers.

- [x] `WP-05g.2` Bounded fastener geometry fitting, a committed 100-plan
  regression baseline, and structural catalogue tests. Owner accepted.

- [x] `WP-05g.3` Mechanical catalogue rows split by component family,
  generic classification data consolidated, and the hex bolt drawing
  allowance moved into its product profile. Owner accepted.

- [ ] `WP-05g.4` Typed label ownership, validation and formatting consolidation,
  and explicit standard edition defaults implemented. Awaiting owner acceptance.

## WP-06 Expanded passives

Depends on: WP-04.

- [ ] Inductors and ferrites with evidence-based identity and physical packages.
- [ ] Physical packages for potentiometers and trimmers.

## WP-07 Integrated circuits

Depends on: WP-04.

- [ ] Generic DIP/SOIC/SOT outlines with pin-1 marking and pin-count
  parametrics.
- [ ] Specialised IC labels (logic, MCU, regulators) as presentation policies
  over the generic outlines.

## Backlog

- [ ] Unsupported `crossover` capacitor subtype: capacitor identity maps it to
  film technology with a crossover application, but symbol resolution rejects
  it at decode, so jobs cannot use it. SPEC treats crossover as an application,
  not a technology. Model it as a film application or remove the dead branch.

- [ ] Fasteners: reduced-loadability property-class markings (ISO 7380 2022
  `08.8`, `010.9`) are not modelled or validated.
- [ ] Fasteners: newer editions are unsupported until their tables are seen:
  ISO 4014:2022, ISO 4017:2022, ISO 10642:2019/:2026, ISO 4026/4027/4028/4029:2026
  (M1,6–M30; ISO 4027 "truncated cone point"), AS/NZS 1110.x:2026.
- [ ] Washers: ISO 3506-7:2024 (stainless washers) evidence not seen;
  stainless F1, C1, C4 not modelled materials.
- [ ] Set screws: the shaded short-length region of ISO 4026–4029 Table 1
  (socket depth t, 90°/120° cone, short/long dog), dp/dt/dz minima, M1.6 and
  M16–M30, stainless groups A1/A3/A5 as materials, ISO 898-5 and ISO 3506-3
  clause text.

## Deferred

- graphical interface, database/inventory, KiCad integration
- comprehensive package catalogue
- custom paper layouts
