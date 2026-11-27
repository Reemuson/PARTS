# PARTS v0.2 Architecture

Status: active refactor architecture

Revised: 2 August 2026

Implementation baseline: `feat-capacitors` at `5dcab97`

Architecture evidence: `.docs/package-rendering-architecture-audit.md`

This document defines the implementation boundaries for the v0.2 internal rewrite.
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

Legacy rendering is a visual, text, and geometry reference. Its internal interfaces
are not compatibility contracts.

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

Preflight completes before PARTS creates a temporary PDF. A planning failure never
falls back to the legacy renderer.

## 3. Dependency direction

Dependencies point from orchestration and policy towards narrow immutable records
and pure functions.

| Layer | May depend on | Must not depend on |
|---|---|---|
| CLI | application service, typed errors | canvas, composers, legacy renderers |
| Application service | decoding, resolution, presentation, preflight, replay, publish | CLI parsing details |
| Configuration | schema, decoders, domain models | presentation, planning, ReportLab canvas |
| Domain models | standard library, narrow shared value types | raw JSON, ReportLab, drawing code |
| Resolution | domain models, package and symbol catalogues | presentation, planning, canvas |
| Presentation | immutable component and resolved identity models | raw JSON, measurement, coordinates, canvas |
| Planning | presented content, layouts, metric interface, composers, immutable drawing types | raw JSON, CLI, canvas |
| Package composers | typed definition, geometry, topology, appearance, annotation, immutable bounds and primitives | component specifications, catalogues, canvas |
| Symbol composers | typed symbol parameters, immutable bounds and primitives | packages, component models, canvas |
| Replay | completed plan, geometry, styles, primitives, ReportLab canvas | configuration, presenters, catalogues, components, semantic selectors |
| Publishing | filesystem and completed PDF callback/result | component meaning, layout policy |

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
on the primitive-plan route (WP-01, WP-02). Only integrated circuits remain
unmigrated (WP-07) and fail explicitly. SCR and TRIAC are schema kind
`transistor` but resolve to the `thyristor` family. Its handler reuses the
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

Capacitor identity is resolved before presentation into independent function,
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

Only `src/drawing/replay.py` in the new architecture imports the ReportLab canvas.
Legacy files can continue to use canvas objects until cutover, but new planning,
package, symbol, resistor, and presentation modules cannot depend on them.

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

The combined resistor label remains specialised family presentation, but it does
not own axial construction. `packages/helpers/banded_axial.py` owns the reusable
physical body, lead, gradient, band-placement, and band-rendering algorithm. The
resistor family converts its typed four-band and five-band semantic results into
component-neutral physical appearances and arranges those package constructions in
the combined label. Package code never imports resistor models or interprets band
roles. This is the same boundary used by capacitor and diode packages: a family
selects meaning and appearance; a package composer owns physical construction.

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

## 12. Legacy boundary and migration

`src/render_engine.py`, `src/components`, the existing package registry/drawers, and
the typed-to-legacy conversion remain the legacy production route until coherent
component migration gates pass.

The legacy route can be called only by existing production orchestration. New v0.2
modules must not import it. No new adapter, `SimpleNamespace`, dynamic attribute
bridge, generic parameter mapping, or string-based bridge is permitted.

The isolated UF4003 proof slice is obsolete because it hard-coded one component,
package, symbol, and out-of-band engine dispatch. Its useful behaviour remains in
Git history and the architecture audit; the common plan-and-replay framework replaces
its parallel types.

At cutover, production uses typed decoding, resolution, presentation, preflight,
immutable plans, replay, and atomic publish. Only then are superseded component
renderers, registries, legacy drawers, and the typed-to-legacy conversion removed.

Integrated-circuit rendering is deferred and does not constrain these interfaces.

## 13. Source structure

The v0.2 refactor keeps the current broad source layout:

```text
src/
  application.py
  config/
  core/
  model/
  presentation/
    models.py
    presenters/
  planning/
    geometry.py
    layout.py
    models.py
    preflight.py
    text_metrics.py
  drawing/
    primitives.py
    replay.py
    styles.py
  families/
    api.py
    registry.py
    resistor/
    diode/
    transistor/
    capacitor/
    thyristor/
  packages/
    catalogue.py
    models.py
    annotations.py
    composers/
    helpers/
      banded_axial.py
  symbols/
    catalogue.py
    models.py
    composers/
```

Files are added as their responsibility becomes real. Empty speculative package and
symbol modules are not placeholders. Package algorithms move under `composers` only
when migrated. The project does not add `src/parts` or a temporary `v02` namespace.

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
Dependency tests keep configuration, presentation, catalogue, component, and legacy
imports out of replay.

Component gates render complete shipped jobs. Visual acceptance compares against
an explicitly reviewed v0.2 baseline, not pixel identity with legacy output
(decision of WP-01). Raster baselines are never regenerated to conceal
unexplained differences. Printer alignment remains a separate physical
calibration task (WP-04).

Static checks: `ruff check .` and `mypy` cover all production modules, tools and
tests. The only exclusions are the legacy rendering modules listed in
`pyproject.toml`, which are removed at CLI cutover (WP-03). Tests relax only the
`union-attr` narrowing check. `tests/test_render_v02_tool.py` renders every
shipped job through the v0.2 tool. `tests/test_core_electrical_acceptance.py`
checks coverage and bounds for every shipped job.

Job data is split three ways:

- `config/workshop/`: printed stock
- `config/examples/`: user-facing examples, including
  `electrical_coverage.json`, with one label per supported kind, subtype,
  selector and package
- `tests/fixtures/jobs/`: frozen test inputs

Owner-review galleries are generated through the production route by
`python -m tools.generate_review_galleries` (default `out/review/`).
`docs/data-validation.md` records datasheet verification of shipped data.
