# PARTS v0.2 Implementation Plan

Status: active refactor plan

Revised: 2 August 2026

Implementation baseline: `feat-capacitors` at `5dcab97`

This plan lists remaining work only. Git history and `docs/baseline-inventory.md` retain completed groundwork.

Complete phases in order. Do not start a later phase until the current gate passes.

Do not create new compatibility wrappers or component-by-component migration slices.

## Phase 0: Reset the project contract and remove dead scaffolding

- [x] `RESET-001` Replace `docs/SPEC.md` and `docs/TODO.md` with the revised v0.2 documents.
- [x] `RESET-002` Rewrite the affected `docs/ARCHITECTURE.md` sections to match the revised contract.
- [x] `RESET-003` Run the full tests and record the starting toolchain and known raster drift.
- [x] `RESET-004` Trace imports before deleting any module.
- [x] `RESET-005` Remove unreferenced empty capacitor package modules.
- [x] `RESET-006` Remove unreferenced empty symbol modules.
- [x] `RESET-007` Remove the isolated UF4003 render slice and its dedicated dispatch.
- [x] `RESET-008` Remove stale duplicate roadmap or architecture text after preserving unique facts.
- [x] `RESET-009` Mark the current production renderer as legacy and prohibit new dependencies on it.
- [x] `RESET-010` Record the target source tree in `docs/ARCHITECTURE.md`.

Gate:

- [x] The full non-raster suite passes after cleanup.
- [x] No runtime import refers to a removed module.
- [x] `SPEC.md`, `ARCHITECTURE.md`, and `TODO.md` define one architecture and one work order.
- [x] The working tree contains no unexplained deletion or baseline change.

## Phase 1: Build the plan-and-replay framework

- [x] `FRAME-001` Add immutable point, rectangle, colour, stroke, fill, and text-style records.
- [x] `FRAME-002` Add the minimum immutable primitive union from `SPEC.md`.
- [x] `FRAME-003` Add immutable package, symbol, resistor-illustration, label, page, and job plan records.
- [x] `FRAME-004` Add a PDF replay engine that consumes only the completed job plan.
- [x] `FRAME-005` Add a font metric interface for preflight.
- [x] `FRAME-006` Add primitive replay tests without package or component dependencies.
- [x] `FRAME-007` Add canvas save, clip, and restore tests.
- [x] `FRAME-008` Add bounds validation for final primitives.
- [x] `FRAME-009` Create the `planning`, `drawing`, `packages/composers`, `packages/helpers`, `symbols/composers`, and `resistors` modules.

Gate:

- [x] The replay engine imports no configuration, presenter, package catalogue, or component module.
- [x] The replay engine performs no measurement, fitting, lookup, dispatch, or fallback.
- [x] All plan and primitive records are immutable and strongly typed.
- [x] A synthetic plan renders successfully through the replay engine.

## Phase 2: Build package identity and composition foundations

- [x] `PKG-001` Define immutable package IDs, printable designations, aliases, definitions, geometry records, and terminal topologies.
- [x] `PKG-002` Separate text-only catalogue records from drawable definitions.
- [x] `PKG-003` Build one immutable catalogue and alias index.
- [x] `PKG-004` Reject duplicate IDs, aliases, definitions, and composer registrations.
- [x] `PKG-005` Validate typed, definition-declared refinements for named-standard package references; reject undeclared and identity-changing fields.
- [x] `PKG-006` Decode typed instance fields for standard, parametric, manufacturer-specific, and custom package definitions.
- [x] `PKG-007` Define typed appearance and annotation records.
- [x] `PKG-008` Define the pure package composer interface.
- [x] `PKG-009` Define explicit visual profiles without one universal package scale.
- [x] `PKG-010` Resolve every shipped package reference into a complete immutable package instance.

Gate:

- [x] Every shipped drawable reference resolves to a complete immutable instance.
- [x] Every alias resolves to the identical canonical definition before refinements are applied.
- [x] Refinements never mutate the definition.
- [x] Variants that change identity, geometry family, or physical topology remain separate definitions.
- [x] No generic parameter mapping, canvas object, or unresolved drawing input survives resolution.

## Phase 3: Implement shared primitives and first composers

- [x] `COMP-001` Extract pure lead, pad, band, terminal-caption, and body-placement helpers.
- [x] `COMP-002` Implement an axial cylindrical composer with typed THT termination geometry.
- [x] `COMP-003` Implement the shared two-terminal SMD composer.
- [x] `COMP-004` Support typed resistor, ceramic-capacitor, and diode appearance records in the two-terminal SMD composer.
- [x] `COMP-005` Implement a shared round-can underside composer for TO-205 and TO-206.
- [x] `COMP-006` Add primitive-plan tests for each composer.
- [x] `COMP-007` Add one compact package gallery for deliberate visual review.

Gate:

- [x] Composers receive only typed geometry, topology, appearance, annotations, and bounds.
- [x] Composers return only final immutable primitives.
- [x] Composers perform no semantic lookup or text measurement.
- [x] Shared helpers have at least two proven consumers or one clear primitive responsibility.

## Phase 4: Make presentation authoritative

- [x] `PRES-001` Make diode presenters match the established compact text and field order.
- [x] `PRES-002` Make transistor presenters match the established compact text and field order.
- [x] `PRES-003` Resolve capacitor text conflicts and approve its six-line policy.
- [x] `PRES-004` Implement the approved capacitor presenter.
- [x] `PRES-005` Separate resistor four-band and five-band encoding models.
- [x] `PRES-006` Keep one shared resistor colour map.
- [x] `PRES-007` Separate three-digit, four-digit, and EIA-96 SMD code calculation.
- [x] `PRES-008` Build one combined resistor illustration plan from the independent encodings.
- [x] `PRES-009` Fail preflight when required detailed text exceeds six lines.
- [x] `PRES-010` Add semantic snapshots for every shipped component subtype.

Gate:

- [x] Presenter snapshots contain exact final visible text.
- [x] Presenters perform no measurement, fitting, layout, or drawing.
- [x] Four-band and five-band resistor calculations pass independent boundary tests.
- [x] The combined resistor label contains both valid band representations.

## Phase 5: Port symbols behind the typed boundary

- [x] `SYM-001` Define immutable symbol IDs and narrow typed parameter records.
- [x] `SYM-002` Define the pure symbol composer interface and immutable registry.
- [x] `SYM-003` Port the established diode symbol algorithms.
- [x] `SYM-004` Port the established transistor symbol algorithms.
- [x] `SYM-005` Preserve polarity, channel, mode, and directionality through resolution.
- [x] `SYM-006` Remove unknown-subtype symbol fallbacks.
- [x] `SYM-007` Correct the current typed transistor fallback defect.
- [x] `SYM-008` Add explicit standard, polarised, variable, and trimmer capacitor symbols.
- [x] `SYM-009` Add a compact symbol gallery and typed plan tests.

Gate:

- [x] Every shipped diode and transistor semantic combination selects one explicit symbol.
- [x] Every supported capacitor subtype selects one explicit symbol or approved no-symbol result.
- [x] Symbol composers use no raw strings, generic mappings, or canvas objects.
- [x] The corrected transistor symbols receive deliberate visual approval.

## Phase 6: Complete resistor and diode package coverage

- [x] `RD-001` Compose the combined resistor illustration through the new primitive framework.
- [x] `RD-002` Preserve the established resistor title and SMD code display.
- [x] `RD-003` Materialise all diode package definitions used by shipped jobs.
- [x] `RD-004` Implement remaining diode composers required by shipped jobs.
- [x] `RD-005` Pass polarity bands, LED appearance, and terminal captions as typed annotations.
- [x] `RD-006` Connect resistor and diode jobs to the new preflight route.
- [x] `RD-007` Render complete resistor and diode comparison jobs.

Gate:

- [ ] Every shipped resistor and diode label has a complete new render plan.
- [ ] Semantic comparisons pass.
- [ ] Each visual difference is zero or understood and approved.

Family-boundary checkpoint:

- [x] Add one typed component-family handler interface and registry.
- [x] Move authoritative resistor semantics, encodings, presentation, and specialised
  composition under `families/resistor` with temporary compatibility imports.
- [x] Move diode presentation, appearance, polarity, terminal-role, package
  compatibility, and symbol planning out of generic preflight and package composers.
- [x] Split reusable MELF, round-lens, three-terminal SMD, and TO-220 physical
  composition into package-owned composers.
- [x] Give transistor, capacitor, and thyristor directories real typed symbol-semantic
  ownership without registering unfinished render routes.
- [x] Remove resistor/diode type dispatch from the new generic preflight route.
- [x] Move banded axial body, lead, gradient, and band-placement construction under
  component-neutral package composition; keep only encoding and combined-label
  arrangement in the resistor family.
- [x] Remove the resistor-specific render-plan record so every family emits the
  same package and symbol primitive-plan categories.
- [x] Render resistor values in engineering notation and remove the redundant
  `R =` label prefix.

## Phase 7: Complete transistor package coverage

- [ ] `TRANS-001` Implement typed composers for shipped three-terminal SMD packages.
- [ ] `TRANS-002` Implement the TO-92 composer.
- [ ] `TRANS-003` Port TO-204 as a dedicated composer without hiding its package-specific geometry.
- [ ] `TRANS-004` Port TO-218, TO-220, TO-225, TO-243, TO-247, and TO-264 as honest composers.
- [ ] `TRANS-005` Extract only proven shared lead and body helpers.
- [ ] `TRANS-006` Source and approve unresolved terminal topologies before materialising definitions.
- [ ] `TRANS-007` Connect all shipped transistor jobs to the new preflight route.
- [ ] `TRANS-008` Render the complete transistor comparison job.

Gate:

- [ ] Every shipped transistor label has a complete new render plan.
- [ ] Package and pinout topology tests pass.
- [ ] Semantic comparisons pass.
- [ ] Each visual difference is zero or understood and approved.

## Phase 8: Complete the v0.2 capacitor scope

- [ ] `CAP-001` Freeze the approved capacitor text and symbol contract.
- [ ] `CAP-002` Implement capacitor disc geometry and composition.
- [ ] `CAP-003` Implement capacitor bead geometry and composition.
- [ ] `CAP-004` Move body value, tolerance, polarity, and colour into typed appearance or annotations.
- [ ] `CAP-005` Connect all shipped capacitor jobs to the new preflight route.
- [ ] `CAP-006` Render the complete capacitor comparison job.
- [ ] `CAP-007` Prove extension isolation with a design note for radial-can and two-terminal SMD capacitors.

Gate:

- [ ] Every shipped capacitor label has a complete new render plan.
- [ ] Disc and bead composers contain no component specification lookup.
- [ ] A future radial-can or SMD capacitor needs no presenter, preflight, or replay change.
- [ ] Each visual difference is zero or understood and approved.

## Phase 9: Integrate, cut over, and delete legacy rendering

- [ ] `CUT-001` Connect configuration, resolution, presentation, preflight, replay, and atomic publishing through one application service.
- [ ] `CUT-002` Run the new route for all shipped resistor, diode, transistor, and capacitor jobs.
- [ ] `CUT-003` Pin the raster toolchain and run complete legacy-to-v0.2 comparisons.
- [ ] `CUT-004` Record every approved visual change.
- [ ] `CUT-005` Switch the command-line interface to the new route.
- [ ] `CUT-006` Delete the typed-to-legacy conversion.
- [ ] `CUT-007` Delete superseded component renderers, drawers, registries, and routing fallbacks.
- [ ] `CUT-008` Delete temporary comparison code that has no continuing test value.
- [ ] `CUT-009` Remove legacy terminology from public interfaces and documentation.

Gate:

- [ ] The production command-line route uses only immutable typed plans and PDF replay.
- [ ] No runtime legacy fallback or compatibility adapter remains.
- [ ] Full tests, static checks, CLI smoke tests, and pinned visual checks pass.
- [ ] The final Git diff contains no unexplained generated file or baseline change.

## Phase 10: Release v0.2

- [ ] `REL-001` Generate component, package, composer, and symbol support tables.
- [ ] `REL-002` Update examples and migration notes.
- [ ] `REL-003` Document how to add a package definition, composer, appearance, and symbol.
- [ ] `REL-004` Add one radial electrolytic or two-terminal SMD capacitor as the first post-core extension proof when time permits.
- [ ] `REL-005` Run clean Linux and Windows environments.
- [ ] `REL-006` Print and record one calibration sheet for each supported layout.
- [ ] `REL-007` Run the complete release matrix.
- [ ] `REL-008` Tag v0.2 only after every prior gate passes.

## Deferred work

- integrated-circuit rendering
- broad package authoring formats
- arbitrary standard-package geometry overrides
- full radial, axial, film, and SMD capacitor libraries
- inductors, ferrites, and fasteners
- graphical interfaces
- custom layouts
- KiCad and inventory integration
