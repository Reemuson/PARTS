# PARTS Production Architecture

Status: production architecture

Revised: 28 November 2026

Historical architecture audit: `git show 9aa1b63:.docs/package-rendering-architecture-audit.md`.

This document defines the implementation boundaries for the production renderer.
`SPEC.md` is the behavioural contract and `TODO.md` is the ordered work plan.

## 1. Architecture goals

- Validate the complete JSON job before output creation.
- Keep raw input at the configuration boundary.
- Preserve component meaning in immutable typed models.
- Make presenters authoritative for final visible text.
- Complete measurement, layout, composition, and bounds checks during preflight.
- Make package and symbol composition pure and independently testable.
- Give PDF replay a complete immutable device-space plan.
- Publish completed output atomically.
- Permit new package definitions and composers without replay or presentation changes.

The production renderer uses the typed route described here. Prior renderer code
is retained only in Git history; its interfaces are not compatibility contracts.

## 2. Runtime flow

```mermaid
flowchart TD
    INPUT["JSON job"] --> DECODE["Typed decoding and semantic validation"]
    DECODE --> RESOLVE["Package, topology, pinout, and symbol resolution"]
    RESOLVE --> PRESENT["Presentation with final visible text"]
    PRESENT --> PREFLIGHT["Measurement, layout, and pure composition"]
    PREFLIGHT --> PLAN["Immutable device-space render plan"]
    PLAN --> REPLAY["Replay-only PDF renderer"]
    REPLAY --> PUBLISH["Atomic publish"]
```

Each arrow carries immutable typed data after decoding. No later layer reconstructs
legacy strings or generic dictionaries.

Preflight completes before PARTS creates a temporary PDF. A planning failure is
reported and never falls back to another renderer.

## 3. Dependency direction

Dependencies point from orchestration and policy towards narrow immutable records
and pure functions.

| Layer | May depend on | Must not depend on |
|---|---|---|
| CLI | job loading, preflight, replay, atomic publish, typed errors | canvas, composers |
| Configuration | schema, decoders, domain models | presentation, planning, ReportLab canvas |
| Domain models | standard library, narrow shared value types | raw JSON, ReportLab, drawing code |
| Resolution | domain models, package and symbol catalogues | presentation, planning, canvas |
| Presentation | immutable component and resolved identity models | raw JSON, measurement, coordinates, canvas |
| Planning | presented content, layouts, metric interface, composers, immutable drawing types | raw JSON, CLI, canvas |
| Package composers | typed definition, geometry, topology, appearance, annotation, immutable bounds and primitives | component specifications, catalogues, canvas |
| Symbol composers | typed symbol parameters, immutable bounds and primitives | packages, component models, canvas |
| Replay | completed plan, geometry, styles, primitives, ReportLab canvas | configuration, presenters, catalogues, components, semantic selectors |
| Publishing (CLI step) | filesystem and completed plan | component meaning, layout policy |

The replay layer maps the closed primitive union to ReportLab operations. It does
not look up a component, package, symbol, composer, font size, or fallback.

## 4. Configuration and semantic boundary

`schema/parts-job-v1.schema.json` defines the machine-readable job shape.

The configuration boundary performs these operations:

1. Read UTF-8 JSON.
2. Validate the root and selected kind schema.
3. Decode exact immutable component records.
4. Parse electrical quantities once.
5. Decode a package reference using its definition-specific typed fields.
6. Validate semantic selectors and pinout values.

Unknown fields fail. Raw mappings do not pass beyond decoding. Package parameters
are never stored in a generic dictionary.

Resolution materialises package definitions, terminal topology, pin assignments,
and explicit symbol choices. It does not select a legacy drawer or canvas callback.

## 5. Component-family boundary

`src/families` owns component semantics above the shared physical and schematic
layers. One typed handler interface supplies visible presentation, family label
allocation policy, package compatibility, package appearance and annotations,
terminal-role mapping, symbol requests, and specialised illustrations. Generic
planning resolves a handler through `FAMILY_HANDLERS`; it does not dispatch on
resistor, diode, transistor, capacitor, SCR, or TRIAC types.

Resistor, diode, transistor, capacitor and thyristor handlers are all registered
in production. Integrated circuits are unsupported and fail explicitly during
preflight. SCR and TRIAC are schema kind `transistor` but resolve to the
`thyristor` family. Its handler reuses the
transistor planning (symbol plus captioned leaded package) and restricts
subtypes and visible ratings. Families select typed symbol requests, but all
symbol geometry remains under `symbols/composers`.

Each family decides component meaning, then hands typed appearance and
annotations to package composers:

- capacitor polarity convention: stripe on `−` for aluminium, polymer and
  supercapacitor; band on `+` for tantalum
- diode cathode bands and bidirectional TVS handling
- LED lens colour from wavelength
- transistor and thyristor pin captions

Composers never interpret component meaning.

`packages/helpers/leaded_front_view.py` is the shared front-view construction
for vertically leaded bodies (TO-92, TO-126/225, TO-218, TO-247, TO-264,
SOT-89, ceramic disc and bead, radial can, box film). It offers body shapes, an
optional exposed tab and hole, a polarity stripe, a fitted body marking and the
non-overlapping lead-caption row. Capacitor technologies share these shapes;
none has its own geometry abstraction.

`label_content_t.secondary_text` lets a family replace the package designation
in the identity row (capacitors show `Ceramic  C0G`) without the generic
planner dispatching on component kind.

Mechanical fasteners (`src/families/fastener`) use the same handler boundary
with a stacked arrangement (`family_layout_t.stacked_illustration_floor`:
top-aligned content-height text, full-width illustration below taking the
remaining height; see `docs/mechanical-fasteners.md` §12). Geometry is
resolved once at decode into an immutable record. Declarative component forms
(`forms.py`), standards data, dimensional resolution with provenance,
appearance, reusable head foundations (`heads.py`), side-profile
composition, and nut resolution (`nuts.py`) and drawing (`nut_drawing.py`)
live in `src/mechanical`. A decoded fastener holds a screw, nut or washer
geometry record (washer resolution `washers.py`, drawing `washer_drawing.py`,
on the same scale rule and dimension resolver, with no thread); nuts reuse the shared hexagon prism, scale rule and
dimension resolver rather than a separate renderer (`mechanical-fasteners.md`
§15). Thread identity (`threads.py`: ISO metric and Unified, one
`nominal_size_t` per size, exact pitch) and exact mm/inch lengths
(`lengths.py`) are parsed once at decode; standards rows are keyed by the
typed size within one thread family (§17). Product-standard records
(`standard_types.py`) are declarative: ISO tables in `standards.py`, ASME inch
screw tables in `asme.py` and nut and washer tables in
`asme_nuts_washers.py`. A standard identity can cover several forms and styles.
The selected profile can supply the effective thread form and class while
presentation retains the supplied designation. Thread drawing defaults and
verified complete-thread limits are resolved separately (§18–§19). `src/mechanical` depends only on
drawing primitives and geometry. It
does not use the electrical package subsystem. See
`docs/mechanical-fasteners.md`.

`src/packages` owns physical identity, geometry, topology, fitting, placement, and
composition. Its appearance records describe generic physical construction such as
body/lead, body/termination, round-lens, axial, and round-can appearance. Component
meaning and the decision to apply polarity or terminal-role markings belong to the
family handler.

## 6. Presentation boundary

One presenter owns the display policy for each component kind. A presenter returns
the exact title, optional secondary text, zero to six ordered specification lines,
and prepared illustration requests, appearance, and annotations.

Presenters do not measure, fit, allocate rectangles, or draw. They do not depend on
JSON key order or schema field order.

Presentation returns immutable semantic content: title, component classification,
badges or prepared secondary content, ordered compact specification lines, printable
package designation, symbol request, and typed package appearance/annotations.
Stored catalogue data can remain searchable without being visible. Each family owns
an explicit field policy; presenters do not enumerate generic specification maps.

Each family owns its presenter (`src/families/<family>/presentation.py`) and is reached
only through `FAMILY_HANDLERS`. `src/presentation/` holds generic content models and
formatting helpers (`formatting.py`) only.

Capacitor identity is resolved by the capacitor family (`resolve_identity`) before presentation into independent function,
technology, construction, dielectric, polarisation, safety-class, and application
axes. Package form remains in the resolved package. Multilayer ceramic display names
can use typed package evidence but never part-number or legacy-subtype guessing.

The resistor presenter consumes separate typed four-band and five-band calculation
results. Band calculation, SMD code calculation, resistor-body composition, and the
combined resistor label layout remain separate functions.

Axial lead-extension and lead-width ratios are visual exaggeration settings in the
axial visual profile. Physical axial geometry contains only sourced body dimensions;
no visual-only ratio is stored as physical package data.

## 7. Planning and primitive plans

Planning uses immutable finite device-space geometry. Rectangles have positive
dimensions. Colours, strokes, fills, and text styles are immutable.

The closed primitive union contains:

- lines and polylines
- rectangles and rounded rectangles
- circles and ellipses
- paths with lines, curves, arcs, and explicit closure
- bounded linear gradients with ordered colour stops
- final measured text runs
- explicit clip groups where a composition requires them

Text primitives contain final text, font name, font size, baseline origin, and
preflight-computed bounds. Replay does not parse markup or call font metrics.

Package, symbol, and resistor illustration plans contain only final primitives.
Label plans contain their physical cell, clipping rectangle, final label primitives,
and completed illustration plans. Page plans contain final page dimensions and label
plans. The job plan contains pages, a title, and deterministic unique warnings.

Plan construction validates that:

- every primitive remains inside its planned clip
- stroke width is included in primitive bounds
- every clip remains inside its label cell
- every label cell remains inside its page
- page, cell, clip, and primitive geometry is finite and positive where required

## 8. Font metric boundary

Preflight depends on a small font metric interface with text-width and glyph-support
operations. The ReportLab metric adapter can query registered font data, but it does
not create or draw on a canvas.

Text fitting is deterministic and bounded by explicit initial size, minimum size,
and decrement. Required text that does not fit is a preflight error.

## 9. Replay renderer

The replay renderer accepts one completed job plan.

For each page it applies the planned page size. For each label it:

1. Saves canvas state.
2. Applies the planned label clip.
3. Replays final label and illustration primitives in plan order.
4. Restores canvas state in a `finally` boundary.

It then ends the page. Replay performs no formatting, measurement, fitting,
resolution, semantic routing, composer selection, inference, or fallback.

Only `src/drawing/replay.py` imports the ReportLab canvas. Planning, package,
symbol, family, and presentation modules cannot depend on canvas objects.

## 10. Package subsystem

The package subsystem separates four concerns:

1. Catalogue identity and lookup.
2. Immutable typed definitions and topology.
3. Pure physical package composition.
4. Final drawing primitives and focused placement helpers.

A drawable definition owns:

- stable package ID
- printable designation
- narrow geometry record type, standard/default constraints, and refinement policy
- explicit terminal topology
- composer ID
- physical defaults and provenance

References are distinct immutable typed records. They contain one selected canonical
or alias ID and only refinements declared by the selected definition. Resolution
combines a definition, its defaults, and a validated reference into a complete
immutable instance containing effective geometry, construction material, body colour,
finish, topology, and
composer ID. Catalogue definitions are never mutated.

Aliases form a separate lookup index. An alias returns the identical canonical
definition object before refinements are applied. It owns no geometry, topology,
appearance, drawing behaviour, or refinement policy.

Topology-changing, geometry-family-changing, and identity-changing variants are
definitions, not aliases. Standard, parametric, manufacturer-specific, and custom
definitions each expose only their declared typed refinement fields. Named standards
can permit constrained dimensions, material, finish, or construction options without
changing package identity, topology, geometry family, or composer. `CAP-DISC` and
`CAP-BEAD` are canonical parametric families whose complete instances combine
declared typed dimensions with definition defaults.

The legacy axial values `glass`, `blue`, and `metallic` are boundary spellings, not
one material enum. Resolution maps them to explicit construction material, body
colour, and finish fields. In particular, blue does not assert a material.

The `TO-243-AA` definition follows the Vishay TO-243/SOT-89 package drawing and
the Nexperia SOT-89 datasheet: its physical topology is terminals `1`, `2`, and
`3`, with no independent fourth tab terminal. Component electrical assignments
remain a separate pinout concern and can be absent without weakening that topology.

Text-only catalogue records are separate from drawable definitions. A text-only
result is explicit and produces a stable warning; a failed drawing is never silently
omitted.

### 10.1 Composer boundary

A package composer receives one complete resolved package instance, typed appearance,
typed annotation, and one immutable rectangle. It returns a package primitive plan.

Composers do not receive raw JSON, unresolved defaults or drawing inputs, full
component models, generic mappings, catalogue lookups, callbacks, or canvas objects.
They do not measure text or resolve semantics.

Two-terminal SMD resistors, capacitors, and diodes can use one composer when their
placement algorithm and topology match. Their definitions, geometry, appearance,
markings, and annotations remain distinct.

The resistor family arranges its generic and detailed labels and converts typed
encodings into component-neutral bands and coatings. Both layouts call
`packages/composers/axial.py` for the geometry, leads, and cylindrical body.
Generic labels use the nominal RES-AXIAL outline. Detailed labels use resolved
package dimensions and apply any explicit body-colour refinement. The package
composer receives prepared band positions and colours.

Shared code follows three levels: primitives, proven focused placement helpers, and
honest family composers. Similar appearance alone does not justify a common composer.
There is no generic scene graph, universal scale, or broad tabbed-package hierarchy.

## 11. Symbol subsystem

Typed semantic resolution selects one explicit symbol ID and narrow typed parameter
record. The job does not select a symbol or composer.

The immutable symbol catalogue maps supported IDs to composer IDs. Pure symbol
composers receive typed parameters and one immutable rectangle and return final
primitives. They do not receive package data, full components, raw strings, generic
mappings, or canvas objects.

Unknown subtype fallback is prohibited. Transistor polarity, channel, and mode and
diode directionality survive resolution as typed state. A supported explicit
no-symbol result is distinct from failed resolution.

## 12. Production boundary

`main.py` loads schema-v1 jobs, completes typed preflight, resolves a destination,
and calls replay through an atomic same-directory temporary file. It does not create
an output before validation and planning succeed.

There is one production renderer. Unsupported families, unknown package IDs, invalid
pinouts, and invalid drawing plans return explicit errors before publishing a PDF.
No dynamic bridge, compatibility adapter, or renderer fallback is permitted.

Integrated-circuit rendering is deferred and rejected until an IC family handler and
its required package and symbol composers are explicitly supported.

## 13. Source structure

```text
src/
  config/
  core/
  presentation/
  families/
    api.py
    registry.py
    resistor/
    diode/
    transistor/
    capacitor/
    thyristor/
    fastener/
  mechanical/
  planning/
    geometry.py
    models.py
    preflight.py
    paper_layouts.py
    text_metrics.py
  drawing/
    primitives.py
    replay.py
    styles.py
  packages/
    catalogue.py
    models.py
    annotations.py
    composers/
    helpers/
  symbols/
    catalogue.py
    models.py
    composers/
```

Files live under their current production responsibility. Package algorithms live
under `packages/composers`; family-specific semantics and presentation live under
`families`; paper geometry and preflight live under `planning`.

## 14. Output and failure handling

Preflight finishes before output creation. The output helper creates a temporary
file beside the destination, asks replay to complete and close it, and atomically
replaces the final path. It removes the temporary file after failure. A validation,
planning, replay, or publish failure preserves any existing destination.

Expected errors use the established typed PARTS errors and exit-code contract.
Successful warnings are deterministic, unique, and ordered by label position.

## 15. Verification architecture

Unit tests cover immutable geometry and styles, every primitive, primitive bounds,
font metrics, package catalogue invariants, typed composition, and semantic
presentation.

Replay tests use synthetic completed plans. They cover primitive replay, page and
cell replay, and save/clip/restore behaviour, including exception restoration.
Dependency tests keep configuration, presentation, catalogue, and family imports
out of replay.

Component gates render complete shipped jobs. Owner-review galleries are generated
through the production route and reviewed enlarged and at print scale. Physical printer alignment and readability remain part of WP-04b commissioning.

Static checks: Ruff and mypy cover all remaining source modules, tools, tests, and
the CLI. No production-module exclusions remain. `tests/test_production_cli.py`
renders every shipped job on every supported layout through `main.py`. `tests/test_core_electrical_acceptance.py`
checks family coverage and bounds for the shipped jobs.

Job data is split three ways:

- `config/workshop/`: printed stock
- `config/examples/`: user-facing examples, including
  `electrical_coverage.json`, with one label per supported kind, subtype,
  selector and package
- `tests/fixtures/jobs/`: frozen test inputs

Owner-review galleries are generated through the production route by
`python -m tools.generate_review_galleries` (default `out/review/`).
`docs/data-validation.md` records datasheet verification of shipped data.

Calibration sheets are generated by `tools/generate_calibration_sheets.py`.
The tool creates a blank typed job with outlines enabled and derives its page,
cell, clip, and outline geometry through `preflight_job`; calibration marks are
then added as immutable primitives and replayed by the same PDF renderer.
Measurement references and row/column identifiers are inside those planned
cells. This keeps calibration positioning identical to production label
positioning without introducing printer-specific offsets. The four PDFs are
programmatically verified; physical commissioning is recorded separately in
`docs/commissioning.md`.
