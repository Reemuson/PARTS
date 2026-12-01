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

- [x] Engineering implementation through WP-05e.3. Metric and Unified inch
  jobs cover 19 forms, 48 geometry profiles and 363 dimensional rows.
  Supported behaviour is in the [mechanical contract](mechanical-fasteners.md).
- [x] WP-05g.2–05g.4 remediation implemented and owner accepted. See the
  [close-out record](wp05g-closeout.md) for commit evidence and audit status.
- [x] WP-05g.5 documentation consolidation and audit reconciliation owner
  accepted. Dispositions and remaining trade-offs are recorded.
- [x] The 403-label WP-05f workshop fastener library, including the WP-05f.1
  zinc-plated stock, is owner accepted for v0.3.0.
  See the [workshop stock record](workshop-fasteners.md) for supplied labels,
  source details and remaining identification limits. The imperial assortment
  and Jaycar HP0649 kit remain pending identification.
- [ ] Owner-confirmed mechanical backlog includes ISO 7379 and generic
  shoulder screws, hammerhead nuts, sliding T-slot nuts, brass heat-set
  threaded inserts, spacers and standoffs, wood screws, and other specialised
  mechanical hardware.
- [ ] Complete physical print commissioning under WP-04b and WP-04c. The
  mechanical workshop labels have not yet been physically printed.
- [x] Fastener branch released as v0.3.0 after remote CI verification.
- [x] WP-05i supplementary research reconciled and closed. Consult the
  [residual evidence checklist](data-validation.md#n-prioritised-checklist-for-remaining-owner-evidence)
  when a specific implementation needs it.
- [x] WP-05j closed. The owner accepted the
  [dimensional comparisons](data-validation.md#bounded-close-out).
- [x] Mechanical geometry policy settled. Generic components use generic
  geometry. Declared standards select applicable profiles and validation.
  Explicit dimensions retain precedence within applicable limits.
  See the [mechanical contract](mechanical-fasteners.md#product-standards-and-catalogue).
- [x] WP-05k closed. The owner accepted the corrected Style NU 1/4-inch
  geometry and thread-rendering settings. See the
  [acceptance record](data-validation.md#p-wp-05k-implementation-review).
- [x] Regression baseline approved and regenerated for v0.3.0 (36 intentional
  plan differences across nine mechanical jobs).
- [ ] Final physical print verification of the mechanical workshop labels.
- [ ] Future mechanical coverage includes UNEF, UNS, Whitworth, BSF, BA, BSP
  and NPT threads; standoffs and inserts; fine-pitch nut standards; and split,
  tooth and other specialised locking washers.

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

## WP-08 Interactive API (v0.4.0)

Scope and audit record: [v0.4.0-scope.md](v0.4.0-scope.md). Contract:
[api.md](api.md).

- [x] Public API, collect-all validation and structured diagnostics.
- [x] Single-label and selected-sheet planning and PDFs, in-memory bytes,
  opt-in reproducible output and progress callbacks.
- [x] Capability interface.
- [x] Native tests and plan-digest gate.
- [x] Pyodide, Chrome and Firefox verification of the candidate
  ([record](release-v0.4.0.md)).
- [x] Owner review and acceptance of the release candidate.
- [x] v0.4.0 merged, tagged and published after remote CI verification.
- [ ] Follow-up: validate only the selected sheets' labels against the schema
  for sheet previews of very large jobs (schema validation is currently the
  dominant cost of a one-sheet analysis).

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
