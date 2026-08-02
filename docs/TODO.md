# PARTS v0.2 Roadmap

Status: revised 31 July 2026

This roadmap starts from `feat-capacitors`.

Complete phases in order.

Do not start a later phase before the current gate passes.

## Phase 0: Freeze the contract

- [x] `DOC-001` Define the v0.2 product scope.
- [x] `DOC-002` Define the explicit schema version 1 structure.
- [x] `DOC-003` Define package, pinout, and symbol boundaries.
- [x] `DOC-004` Define the target architecture.
- [x] `DOC-005` Add this ordered roadmap.
- [x] `DOC-006` Keep `AGENTS.md` as a minimal repository guardrail.

Gate:

- [x] `SPEC.md`, `ARCHITECTURE.md`, and `TODO.md` use the same terms and work order.

## Phase 1: Establish a safe baseline

- [x] `BASE-001` Add `pyproject.toml` with supported Python and tool settings.
- [x] `BASE-002` Add `pytest` and a small test structure.
- [x] `BASE-003` Add Ruff format and lint checks.
- [x] `BASE-004` Add type checks for new and changed modules.
- [x] `BASE-005` Add a dependency lock for repeatable rendering.
- [x] `BASE-006` Add GitHub Actions for Linux and Windows.
- [x] `BASE-007` Add tests for page indexing and blank entries.
- [x] `BASE-008` Add tests for current package resolution.
- [x] `BASE-009` Add tests for current resistor and capacitor helpers.
- [x] `BASE-010` Record the current package, symbol, and example inventories.

Gate:

- [ ] Pure logic tests pass on each supported Python version.
- [x] The recorded inventories expose missing drawers and invalid examples.

## Phase 2: Make clean execution work

- [x] `RUN-001` Select one Unicode-capable bold font with a redistribution licence.
- [x] `RUN-002` Store the font and licence under `assets/fonts`.
- [x] `RUN-003` Resolve the font path relative to installed source.
- [x] `RUN-004` Remove the unreachable `--roboto` behaviour.
- [x] `RUN-005` Test glyph coverage for `Ω`, `µ`, `λ`, `θ`, and `±`.
- [x] `RUN-006` Add a clean-environment CLI smoke test.
- [x] `RUN-007` Record baseline PDF fixtures before layout changes.

Gate:

- [ ] A clean checkout renders one PDF without system fonts.
- [ ] Font metrics match in supported Linux and Windows environments.

## Phase 3: Stabilise the CLI and output

- [x] `CLI-001` Remove `--verbose` from the v0.2 interface.
- [x] `CLI-002` Make `--quiet` and `--json` mutually exclusive.
- [x] `CLI-003` Return JSON for argument failures when `--json` is present.
- [x] `CLI-004` Require explicit output paths to end in `.pdf`.
- [x] `CLI-005` Create missing output parent directories.
- [x] `CLI-006` Create temporary PDFs in the destination directory.
- [x] `CLI-007` Replace the final PDF only after successful rendering.
- [x] `CLI-008` Preserve an existing PDF after any failure.
- [x] `CLI-009` Return ordered warnings in human and JSON output.
- [x] `CLI-010` Test every exit code and output stream.

Gate:

- [x] CLI tests cover success, warnings, and each error class.
- [x] Failed commands leave no partial output.

## Phase 4: Add schema version 1 and typed models

- [x] `CFG-001` Add `schema/parts-job-v1.schema.json` with JSON Schema 2020-12.
- [x] `CFG-002` Support the optional `$schema` editor hint.
- [x] `CFG-003` Require `schema_version`, `title`, `layout`, and `labels`.
- [x] `CFG-004` Define the common label envelope.
- [x] `CFG-005` Add a discriminated schema branch for each supported kind.
- [x] `CFG-006` Reject unknown fields outside `metadata`.
- [x] `CFG-007` Reject type coercion and empty optional values.
- [x] `CFG-008` Add stable field paths to all configuration errors.
- [x] `CFG-009` Add immutable job and kind-specific label models.
- [x] `CFG-010` Replace the large optional specification models.
- [x] `CFG-011` Add exact specification models for each subtype.
- [x] `CFG-012` Add a decimal quantity parser with recognised units.
- [x] `CFG-013` Reject invalid, negative, NaN, and infinite values.
- [x] `CFG-014` Add immutable job and label metadata.
- [x] `CFG-015` Add `integrated_circuit` and remove legacy `active`.
- [x] `CFG-016` Reject `draw_both_sides` and `draw_center_line`.
- [x] `CFG-017` Return no partial job after any validation failure.

Gate:

- [x] Positive tests cover every root field and supported kind.
- [x] Negative tests cover required types, units, and unknown fields.
- [x] Raw dictionaries do not pass beyond the configuration boundary.

## Phase 5: Replace package strings with package objects

- [x] `PKG-001` Define the package object with required `id`.
- [x] `PKG-002` Put package-specific fields directly beside `id`.
- [x] `PKG-003` Reject string packages and `@` qualifiers.
- [x] `PKG-004` Add explicit alias-to-canonical-ID resolution.
- [x] `PKG-005` Add typed parameter decoders for each package family.
- [x] `PKG-006` Apply documented package defaults once.
- [x] `PKG-007` Keep catalogue defaults immutable.
- [x] `PKG-008` Add declared terminals to package definitions.
- [x] `PKG-009` Add `renderable` and `text_only` support states.
- [x] `PKG-010` Reject unknown package IDs.
- [x] `PKG-011` Warn and print canonical text for `text_only` packages.
- [x] `PKG-012` Reject duplicate package IDs, aliases, and family registrations.
- [x] `PKG-013` Add migration tests for every legacy package form.
- [x] `PKG-014` Remove long-lived generic parameter dictionaries.

Gate:

- [x] Every package object has one explicit typed resolution result.
- [x] Package resolution does not mutate the catalogue.
- [x] Package resolution never fails silently.

## Phase 6: Separate pinouts and symbols

- [x] `SEM-001` Add immutable terminal assignments for `pinout`.
- [x] `SEM-002` Validate pinout keys against resolved package terminals.
- [x] `SEM-003` Remove `pin_config` and `pin_labels` from specifications.
- [x] `SEM-004` Add typed symbol parameters.
- [x] `SEM-005` Map kind, subtype, and selectors to explicit symbol IDs.
- [x] `SEM-006` Replace compound transistor subtype aliases with selectors.
- [x] `SEM-007` Add explicit TVS directionality.
- [x] `SEM-008` Add an explicit no-symbol result for integrated circuits.
- [x] `SEM-009` Reject unknown symbol combinations.
- [x] `SEM-010` Remove default symbol fallbacks.
- [x] `SEM-011` Reject a user-supplied `symbol` field.

Gate:

- [x] Every supported semantic combination has one symbol result.
- [x] Every pinout matches a resolved package.
- [x] No package or symbol decision relies on an unknown fallback.

## Phase 7: Add presenters and migrate data

- [x] `DATA-001` Add one presenter for each supported kind and `label_content_t`.
- [x] `DATA-002` Move display formatting out of specification models.
- [x] `DATA-003` Add `schema_version` and `$schema` to shipped jobs.
- [x] `DATA-004` Convert every package string into a package object.
- [x] `DATA-005` Convert abbreviated specification names to full names.
- [x] `DATA-006` Move every `pin_config` value into `pinout`.
- [x] `DATA-007` Convert transistor aliases into subtype selectors.
- [x] `DATA-008` Convert TVS aliases into explicit directionality.
- [x] `DATA-009` Rename `active` labels to `integrated_circuit`.
- [x] `DATA-010` Use `viewing_angle` for LED data.
- [x] `DATA-011` Remove capacitor field aliases.
- [x] `DATA-012` Remove every ignored `polarised` field.
- [x] `DATA-013` Repair corrupted `RC5308` and `RC5309` part numbers.
- [x] `DATA-014` Verify duplicate and uncertain capacitor part numbers.
- [x] `DATA-015` Remove unsupported examples from runnable jobs.
- [x] `DATA-016` Remove stale `src/config` paths.
- [x] `DATA-017` Validate every shipped job without warnings.

Do not guess uncertain inventory data.

Archive old config samples, for later reference and comparison.
Remove an uncertain sample when no reliable source is available.

Preserve local capacitor work before changing the same files.

Gate:

- [x] All shipped JSON files use only schema version 1.
- [x] All shipped JSON files render without warnings.
- [x] Presenter tests verify title and specification order.

## Phase 8: Add preflight

- [ ] `PRE-001` Integrate the immutable `label_content_t` into preflight.
- [ ] `PRE-002` Add an immutable render-plan model.
- [ ] `PRE-003` Resolve layouts, packages, pinouts, and symbols before rendering.
- [ ] `PRE-004` Measure every required text block.
- [ ] `PRE-005` Enforce the minimum font sizes from `SPEC.md`.
- [ ] `PRE-006` Check required glyphs.
- [ ] `PRE-007` Return warnings in stable label order.
- [x] `PRE-008` Reject invalid drawing regions.
- [x] `PRE-009` Add overflow fixtures for long text.

Proof slice: an isolated typed UF4003 diode path now records complete text,
geometry, symbol, and DO-204-AL package decisions and is pixel-identical to
the established baseline.  The default CLI route remains legacy; PRE-001
through PRE-007, REN-008 through REN-013, DRAW-003 through DRAW-008 and
DRAW-013, and the Phase 8/9 gates remain incomplete pending production
routing migration.

Gate:

- [ ] A failed preflight does not create a temporary PDF.
- [ ] Every rendering decision exists in the render plan.

## Phase 9: Make label rendering safe

- [x] `REN-001` Save and restore canvas state around each label.
- [x] `REN-002` Clip each label to its physical cell.
- [x] `REN-003` Apply each standard margin once.
- [x] `REN-004` Detect canvas-state leakage in tests.
- [x] `REN-005` Detect drawing outside a cell in tests.
- [x] `REN-006` Centralise font roles and minimum sizes.
- [x] `REN-007` Use deterministic fitting from preflight; rendering does not fit.
- [ ] `REN-008` Add shared detailed-label layout primitives.
- [ ] `REN-009` Migrate diode rendering to the shared primitives.
- [ ] `REN-010` Migrate transistor rendering to the shared primitives.
- [ ] `REN-011` Migrate capacitor rendering to the shared primitives.
- [ ] `REN-012` Migrate integrated-circuit rendering to the shared primitives.
- [ ] `REN-013` Keep resistor output stable unless a test proves a defect.

Gate:

- [ ] No label changes the next label's canvas state.
- [ ] Required text never overlaps or disappears.
- [ ] Approved golden images cover each rendered kind.

## Phase 10: Standardise package and symbol drawers

- [ ] `DRAW-001` Centralise `PACKAGE_POINTS_PER_MM = 2.0`.
- [ ] `DRAW-002` Make each package drawer use the common scale helper.
- [ ] `DRAW-003` Standardise the package drawer interface.
- [ ] `DRAW-004` Integrate the existing `package_annotation_t` with the standard drawer interface.
- [ ] `DRAW-005` Remove component specifications from package drawer calls.
- [ ] `DRAW-006` Remove `SimpleNamespace`, `setattr`, and generic `getattr` bridges.
- [ ] `DRAW-007` Remove package and device-spec dictionary merges.
- [ ] `DRAW-008` Standardise the symbol drawer interface.
- [ ] `DRAW-009` Report invalid geometry instead of returning silently.
- [ ] `DRAW-010` Consolidate shared TO-205 and TO-206 code.
- [ ] `DRAW-011` Extract focused helpers from `to204.py`.
- [ ] `DRAW-012` Split outline data by family after tests protect lookup.
- [ ] `DRAW-013` Keep one public package API for renderers.
- [ ] `DRAW-014` Add geometry tests for each renderable family.

Gate:

- [ ] Every drawer receives only its typed drawing data.
- [ ] Every package drawer uses one nominal physical scale.
- [ ] Every drawer remains inside its supplied rectangle.
- [ ] Registry and catalogue tests cover all entries.

## Phase 11: Complete capacitor scope

- [ ] `CAP-001` Preserve the working disc-capacitor drawing.
- [ ] `CAP-002` Decode pitch, diameter, and colour from the package object.
- [ ] `CAP-003` Validate pitch and diameter as positive millimetres.
- [ ] `CAP-004` Build body markings as package annotations.
- [ ] `CAP-005` Test disc markings across supported capacitance values.
- [ ] `CAP-006` Reject invalid capacitance quantities.
- [ ] `CAP-007` Add explicit standard and polarised symbol rules.
- [ ] `CAP-008` Add correct variable and trimmer symbols.
- [ ] `CAP-009` Add explicit monolithic symbol routing.
- [ ] `CAP-010` Test dielectric and tolerance layout.
- [ ] `CAP-011` Remove empty capacitor modules only after checking local work.
- [ ] `CAP-012` Add new package modules only with data, a drawer, and tests.

Gate:

- [ ] The disc-capacitor job renders without errors or warnings.
- [ ] Each supported capacitor subtype has an explicit symbol test.
- [ ] No empty placeholder module remains.

## Phase 12: Verify visual and physical output

- [ ] `VIS-001` Add one compact mixed-component golden job.
- [ ] `VIS-002` Add one golden job for each supported layout.
- [ ] `VIS-003` Pin the PDF rasteriser in CI.
- [ ] `VIS-004` Compare raster size and pixels in CI.
- [ ] `VIS-005` Review all changed golden images manually.
- [ ] `VIS-006` Print one calibration sheet for each physical layout.
- [ ] `VIS-007` Record printer settings and measured offsets.
- [ ] `VIS-008` Correct layout geometry from measured results.

Gate:

- [ ] Golden tests pass in the pinned environment.
- [ ] Physical calibration records exist for each supported layout.

## Phase 13: Document and release v0.2

- [ ] `REL-001` Replace Wiki links with repository documentation links.
- [ ] `REL-002` Add a concise schema version 1 reference.
- [ ] `REL-003` Add generated component and package support tables.
- [ ] `REL-004` Add a v0.1 to v0.2 migration guide.
- [ ] `REL-005` Document each legacy-to-v1 field mapping.
- [ ] `REL-006` Update all CLI examples to use `config/`.
- [ ] `REL-007` Add clean-environment installation instructions.
- [ ] `REL-008` Add the bundled font licence attribution.
- [ ] `REL-009` Mark the Wiki as non-authoritative.
- [ ] `REL-010` Run the complete release test matrix.
- [ ] `REL-011` Tag v0.2 only after each previous gate passes.

## Deferred work

These items are outside v0.2:

- axial and radial capacitor drawings
- monolithic bead and box capacitor drawings
- SMD capacitor package families
- inductors
- ferrites
- fasteners
- more integrated-circuit presenters
- QR codes
- custom layouts
- KiCad integration
- inventory integration
- web interface
- Qt interface
