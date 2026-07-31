# PARTS v0.2 Architecture

Status: target architecture, revised 31 July 2026

Baseline: `feat-capacitors` at `a17d9ec7d13328c63fd9f17b32e00deae36c3c1e`

This architecture stabilises the current application. It does not replace working drawing code without tests.

## 1. Architecture goals

- Keep the command-line workflow small.
- Support a future web or Qt interface through one application core.
- Validate all input before PDF creation.
- Keep raw JSON at the configuration boundary.
- Use immutable typed data after decoding.
- Separate component meaning from package geometry.
- Separate content decisions from drawing code.
- Make package geometry and symbol selection explicit.
- Make visual changes testable.

## 2. Runtime flow

```mermaid
flowchart TD
    INPUT["JSON job"] --> DECODE["Schema validation and decoding"]
    DECODE --> MODEL["Typed job model"]
    MODEL --> RESOLVE["Package, pinout, and symbol resolution"]
    RESOLVE --> PRESENT["Content presentation"]
    PRESENT --> PLAN["Layout preflight and fitting"]
    PLAN --> RENDER["PDF rendering"]
    RENDER --> PUBLISH["Atomic output publish"]
```

The decoder rejects invalid structure and values.

The resolver converts references into typed immutable objects.

The presenter chooses visible content.

The planner measures all content before rendering starts.

The renderer consumes only the completed render plan.

## 3. Dependency direction

Dependencies shall point towards stable models and pure helpers.

| Layer | May depend on | Shall not depend on |
|---|---|---|
| CLI | application service, errors | drawers, raw registries |
| Application service | decoder, resolver, presenter, planner, renderer, output | CLI argument parsing |
| Configuration | JSON Schema, decoders, domain models | ReportLab, drawers |
| Domain model | Python standard library | configuration, ReportLab |
| Resolution | domain model, package catalogue, symbol catalogue | CLI, ReportLab canvas |
| Presentation | typed components, resolved references | raw JSON, CLI |
| Planning | presented content, layouts, font metrics | raw JSON, CLI |
| Rendering | render plan, drawing helpers | raw JSON, component validation |
| Packages | package models, geometry, drawing helpers | component specifications |
| Symbols | symbol models, geometry, drawing helpers | packages, component specifications |

The model layer shall not format display text.

The renderer shall not make schema or subtype decisions.

## 4. Configuration boundary

`schema/parts-job-v1.schema.json` defines the machine-readable shape.

`SPEC.md` defines behaviour and semantic rules.

The configuration layer performs these steps:

1. Read UTF-8 text.
2. Parse one JSON value.
3. Validate the root schema.
4. Select the kind-specific schema branch.
5. Validate package fields against the selected package ID.
6. Apply semantic checks.
7. Decode immutable domain objects.

Semantic checks include finite values, recognised units, subtype selectors, and pinout rules.

Errors shall use stable paths such as `labels[4].package.lead_pitch_mm`.

The decoder should collect independent errors when practical.

The decoder shall not return a partial job.

Raw dictionaries shall not pass beyond this boundary.

## 5. Domain model

All domain models shall use frozen dataclasses or equivalent immutable types.

All optional state shall have an explicit type and initial value.

The component model shall use a discriminated union keyed by `kind`.

```text
label_t =
    resistor_label_t
  | diode_label_t
  | transistor_label_t
  | capacitor_label_t
  | integrated_circuit_label_t
```

Each label type owns one exact specification type.

The model shall not use one large specification object with unrelated optional fields.

### 5.1 Quantity model

A quantity decoder shall parse each supported quantity once.

The internal quantity contains:

- a decimal magnitude
- a recognised unit
- an optional display unit

The implementation shall not use binary floating point for stored electrical values.

Geometry can use finite floats after explicit unit conversion.

Renderers receive formatted quantity text from presenters.

### 5.2 Pinout model

The decoder shall convert the JSON pinout into immutable terminal assignments.

Each assignment contains a package terminal and a component function.

The resolver shall check assignments against the resolved package terminals.

The component specification shall not contain `pin_config` or `pin_labels`.

## 6. Package subsystem

The package subsystem has four separate parts:

1. Package catalogue.
2. Package decoder.
3. Package resolver.
4. Package drawer registry.

### 6.1 Package catalogue

Each package definition contains:

- canonical package ID
- explicit aliases
- package family ID
- typed defaults
- permitted input fields
- declared terminals
- render support status

Render support uses two states:

- `renderable`
- `text_only`

An unknown package has no catalogue entry. It is not a third valid state.

Catalogue entries are data and typed callbacks.

Catalogue construction shall reject duplicate IDs and aliases.

Shipped jobs shall use canonical IDs.

### 6.2 Package decoder

The decoder reads `package.id` first.

It then selects the parameter decoder for that package family.

Each family decoder accepts only its declared fields.

Examples include:

- `axial_package_parameters_t`
- `disc_capacitor_parameters_t`
- `tabbed_package_parameters_t`
- `fastener_package_parameters_t`

The decoder shall not retain a generic parameter dictionary.

The decoder shall apply documented defaults once.

The decoder shall not mutate catalogue defaults.

### 6.3 Resolved package

`resolved_package_t` contains:

- canonical package ID
- printable package ID
- package family ID
- typed package parameters
- declared terminals
- render support status

It does not contain:

- raw package text
- `@` qualifiers
- component subtype
- electrical specifications
- pinout assignments
- ReportLab objects

### 6.4 Package annotations

The presenter builds a separate `package_annotation_t`.

This object can contain:

- terminal labels
- polarity marks
- body markings
- display colours

The annotation contains only prepared drawing data.

The package drawer shall not inspect a component model.

### 6.5 Package drawer interface

Every family drawer uses one interface:

```python
def draw_package(
    canvas: Canvas,
    rect: simple_rect,
    package: resolved_package_t,
    annotation: package_annotation_t,
) -> None:
    ...
```

The registry maps one family ID to one drawer.

Registration shall reject duplicate family IDs.

A drawer shall report invalid geometry.

A drawer shall not fail silently.

## 7. Symbol subsystem

The component resolver selects a symbol from typed semantic data.

The user JSON does not contain a symbol ID.

`resolved_symbol_t` contains:

- canonical symbol ID
- typed symbol parameters
- render support status

Symbol parameters can contain polarity, channel, mode, or directionality.

One generic MOSFET drawer can consume typed channel and mode parameters.

The registry maps one symbol ID to one drawer.

Every supported semantic combination shall map explicitly.

Unknown data shall not map to a default symbol.

An explicit no-symbol result is valid for text-first kinds.

Every symbol drawer uses one interface:

```python
def draw_symbol(
    canvas: Canvas,
    rect: simple_rect,
    symbol: resolved_symbol_t,
) -> None:
    ...
```

## 8. Presentation

Each kind has one presenter.

The presenter converts typed component data into `label_content_t`.

`label_content_t` contains:

- title
- optional secondary text
- ordered specification lines
- optional resolved symbol
- optional resolved package
- package annotations

Presenters own technical captions and field order.

Presenters do not own physical layout.

Presenters do not draw on a canvas.

Specification models do not provide a `.format()` method.

This rule keeps stored data separate from display policy.

## 9. Layout preflight

Preflight converts presented content into an immutable `render_plan_t`.

The plan contains:

- resolved page layout
- resolved font
- one planned entry per label-array position
- fitted text and font sizes
- drawing regions
- resolved drawer references
- ordered warnings

Preflight performs these checks:

- every package resolves
- every pinout matches package terminals
- every semantic combination has an explicit symbol result
- every drawer exists or has a declared text fallback
- every required text block fits
- every required glyph exists
- every drawing region has positive dimensions

Preflight returns warnings in label order.

Warnings shall be deterministic and unique.

The application shall not create a temporary PDF before preflight succeeds.

## 10. Rendering

`src/render_engine.py` controls pages and label positions.

It shall not contain component-specific validation.

For each planned label, the engine shall:

1. Calculate the physical cell.
2. Save the canvas state.
3. Apply the cell clip region.
4. Draw the planned label.
5. Restore the canvas state.

Canvas restoration shall also occur after an exception.

### 10.1 Shared label layout

Diode, transistor, capacitor, and integrated-circuit labels share layout primitives.

The shared layout owns:

- content margins
- title position
- secondary text position
- specification line positions
- divider position
- symbol region
- package region
- text fitting

The resistor label can keep its specialised layout.

Component presenters shall not calculate shared geometry.

### 10.2 Package scale

One constant defines nominal package scale:

```text
PACKAGE_POINTS_PER_MM = 2.0
```

The package helper calculates one uniform fit factor.

The fit factor shall not exceed `1.0`.

Individual drawers shall not define another nominal scale.

## 11. Application service

The application service is the public entry point for adapters.

It coordinates decoding, resolution, presentation, planning, rendering, and publishing.

The CLI shall call this service.

A future web or Qt interface shall call the same service or its validation functions.

The application service shall not import CLI argument definitions.

The schema shall remain the interchange format for saved jobs.

A graphical editor can use the schema for forms, completion, and validation.

## 12. Output

The output helper creates the destination parent directory.

It creates a temporary file in the same directory.

The renderer writes and closes the temporary PDF.

The output helper then replaces the final path atomically.

It removes the temporary file after a failure.

An existing final PDF shall remain unchanged after a failure.

## 13. Source structure

The v0.2 work shall keep the current broad source layout.

Large directory moves add risk without fixing behaviour.

```text
PARTS/
├── main.py
├── pyproject.toml
├── requirements.lock
├── schema/
│   └── parts-job-v1.schema.json
├── assets/
│   └── fonts/
├── config/
├── docs/
├── src/
│   ├── application.py
│   ├── components/
│   ├── config/
│   ├── core/
│   ├── drawing/
│   ├── layout/
│   ├── model/
│   ├── packages/
│   ├── symbols/
│   ├── preflight.py
│   └── render_engine.py
└── tests/
    ├── fixtures/
    ├── golden/
    ├── integration/
    └── unit/
```

The project may adopt a packaged `src/parts` layout after v0.2.

## 14. Prohibited coupling

The refactor shall remove these patterns:

- encoded package parameters in identifiers
- `SimpleNamespace` bridges
- `setattr` or generic `getattr` for domain data
- package and component-specification dictionary merges
- component models passed into package drawers
- raw dictionaries passed into presenters or renderers
- unknown subtype fallbacks
- silent package-drawer failures
- global catalogue mutation after application start

Temporary compatibility code can exist during migration.

Compatibility code shall have tests and a removal task.

No compatibility code remains in the v0.2 release.

## 15. Errors and warnings

Expected failures use typed PARTS errors.

| Error type | Exit code | Examples |
|---|---:|---|
| Usage | 2 | Missing path or incompatible flags |
| Configuration | 3 | Invalid JSON, field, subtype, package, or pinout |
| Input or output | 4 | Read, directory, temporary file, or replace failure |
| Rendering | 1 | Layout overflow or drawer failure |
| Internal | 1 | Broken invariant or unexpected exception |

Warnings belong to a successful result.

Warnings shall include the label index and a stable code.

Example:

```text
W_PACKAGE_TEXT_ONLY labels[8].package: TO-999 has no package drawer
```

## 16. Test architecture

### 16.1 Unit tests

Unit tests cover pure logic:

- root and kind-specific schema validation
- quantity parsing
- package-object decoding
- alias resolution
- typed package defaults
- pinout validation
- symbol resolution
- presenter output
- geometry conversion
- text measurement and fitting
- page and cell indexing

### 16.2 Integration tests

Integration tests run the CLI in a temporary directory.

They cover human output, JSON output, exit codes, warnings, and atomic writes.

Migration tests cover each legacy package and subtype form.

### 16.3 Visual tests

Golden tests render small representative jobs.

They rasterise PDFs in one pinned environment.

They compare image dimensions and pixel output.

Each approved visual change shall update only the affected golden files.

### 16.4 Physical calibration

Automated tests cannot prove printer alignment.

Each paper layout requires one printed calibration sheet.

The calibration record shall state printer settings and measured offsets.

## 17. Change strategy

The implementation shall use small changes in this order:

1. Protect current behaviour with tests.
2. Fix the bundled font and output lifecycle.
3. Add the schema version 1 envelope and typed models.
4. Replace package strings with package objects.
5. Move pin assignments into `pinout`.
6. Add explicit symbol resolution.
7. Add presenters and preflight.
8. Isolate canvas state and fix margins.
9. Standardise package and symbol drawers.
10. Complete the disc-capacitor release scope.
11. Update repository documentation.

Each structural change shall preserve verified output unless the specification requires a visual change.
