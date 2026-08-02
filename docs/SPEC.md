# PARTS v0.2 Specification

Status: target contract, revised 31 July 2026

Baseline: `feat-capacitors` at `a17d9ec7d13328c63fd9f17b32e00deae36c3c1e`

This document defines the required behaviour for PARTS v0.2.

The branch supplies the implementation baseline. Existing behaviour is not automatically part of this contract.

## 1. Product definition

PARTS creates print-ready labels for electronic parts and workshop hardware.

PARTS v0.2 provides a local command-line interface. A future graphical interface can use the same schema and application core.

PARTS reads one versioned JSON job. It validates the complete job before it creates a PDF.

Each label can show an identifier, selected specifications, a schematic symbol, and a physical package drawing.

### 1.1 Goals

- Produce repeatable label sheets from local data.
- Keep JSON concise, explicit, and suitable for hand editing.
- Support editor completion through JSON Schema.
- Reject invalid data before PDF creation.
- Preserve blank sheet positions.
- Keep electrical data separate from physical package data.
- Keep package and symbol extensions typed and testable.
- Produce consistent output on supported operating systems.

### 1.2 Non-goals

PARTS v0.2 does not provide these functions:

- inventory management
- BOM or ERP integration
- datasheet parsing
- KiCad import
- network access
- a graphical interface
- custom paper layout input
- folded or two-sided bag labels
- user branding
- QR codes
- schema presets or inheritance

## 2. Fixed decisions

- The `feat-capacitors` branch is the implementation baseline.
- Schema version 1 is a deliberate breaking change.
- Version 1 uses one flat `labels` array.
- A package is an explicit JSON object.
- Package IDs do not contain parameters or `@` qualifiers.
- Package fields describe physical form only.
- A pinout maps package terminals to component functions.
- The job does not select a schematic symbol directly.
- Repository Markdown is the documentation source.
- The GitHub Wiki is not authoritative.
- Disc capacitors form the minimum capacitor package scope for v0.2.

## 3. Terms

| Term | Meaning |
|---|---|
| Job | One JSON input and its output settings |
| Label entry | One object in the `labels` array |
| Blank entry | A `null` value that reserves one label cell |
| Label cell | One physical sticker position |
| Kind | The schema and presenter for one part category |
| Subtype | A supported variation within a kind |
| Package | The physical body, terminals, dimensions, and appearance |
| Package ID | A canonical package identifier |
| Package alias | An explicit alternative for one package ID |
| Pinout | A mapping from package terminals to component functions |
| Symbol | A schematic symbol selected from validated component data |
| Presenter | Code that converts a typed label into display content |
| Render plan | Fully resolved and fitted instructions for one output job |
| Drawer | Code that draws one package or symbol |

## 4. Job schema

PARTS shall read UTF-8 JSON.

The root value shall be an object.

Unknown fields shall cause a configuration error, except inside `metadata`.

PARTS shall validate the complete job before it creates an output file.

### 4.1 Root fields

| Field | Type | Required | Rule |
|---|---|---:|---|
| `$schema` | string | no | Points to the supplied schema file |
| `schema_version` | integer | yes | Must equal `1` |
| `title` | string | yes | Contains non-whitespace text |
| `layout` | string | yes | Names a supported layout |
| `options` | object | no | Defaults to an empty object |
| `metadata` | object | no | Contains arbitrary non-rendered JSON |
| `labels` | array | yes | Contains at least one non-null entry |

Example:

```json
{
  "$schema": "../schema/parts-job-v1.schema.json",
  "schema_version": 1,
  "title": "Ceramic capacitors",
  "layout": "AVERY_L7144",
  "options": {
    "draw_outlines": false
  },
  "metadata": {
    "owner": "Electronics lab"
  },
  "labels": [
    null,
    {
      "kind": "capacitor",
      "subtype": "ceramic",
      "part_number": "RC5300",
      "package": {
        "id": "CAP-DISC",
        "lead_pitch_mm": 5.0,
        "body_diameter_mm": 4.5,
        "body_colour": "yellow"
      },
      "spec": {
        "capacitance": "1 pF",
        "rated_voltage": "50 V",
        "tolerance": "±0.25 pF",
        "dielectric": "C0G"
      }
    }
  ]
}
```

### 4.2 Render options

| Field | Type | Required | Default |
|---|---|---:|---:|
| `draw_outlines` | boolean | no | `false` |

Strings such as `"false"` are invalid boolean values.

Schema version 1 rejects `draw_both_sides` and `draw_center_line`.

### 4.3 Label order

The `labels` array uses row-major order.

The first entry maps to the top-left label cell.

Each `null` entry consumes one cell and draws nothing.

PARTS shall start a new page after the last cell on a sheet.

## 5. Common label envelope

Every non-null label uses the same outer structure.

Kind-specific schemas define which optional fields become required.

| Field | Type | Required | Purpose |
|---|---|---:|---|
| `kind` | string | yes | Selects the component schema and presenter |
| `subtype` | string | yes | Selects a supported semantic variation |
| `part_number` | string | conditional | Identifies a specific manufactured part |
| `package` | object | no | Describes the physical form |
| `spec` | object | conditional | Contains kind-specific properties |
| `pinout` | object | no | Maps package terminals to functions |
| `metadata` | object | no | Stores arbitrary non-rendered data |

Required strings shall contain non-whitespace text.

Optional fields shall be absent when they have no value.

Optional fields shall not use empty strings or `null`.

Only a label-array entry can use `null`.

PARTS shall never convert `null` into display text.

## 6. Package object

The package object contains an ID and optional package-specific fields.

A standard package stays compact:

```json
{
  "package": {
    "id": "TO-220-AB"
  }
}
```

A configurable package adds explicit fields:

```json
{
  "package": {
    "id": "CAP-DISC",
    "lead_pitch_mm": 5.0,
    "body_diameter_mm": 4.5,
    "body_colour": "yellow"
  }
}
```

### 6.1 Package rules

- `id` is required.
- Package parameters sit directly beside `id`.
- A nested `parameters` object is not used.
- A string package shorthand is invalid.
- An `@` qualifier is invalid.
- Unknown package fields cause a configuration error.
- Each package ID defines its permitted fields and defaults.
- Geometry uses JSON numbers with units in field names.
- Geometry values shall be finite and positive.
- Enumerated fields use documented lowercase values.
- Shipped jobs and documentation use canonical package IDs.
- Explicit aliases can resolve to canonical package IDs.
- The resolver shall not use heuristic matching.

User data shall not contain a package family, drawer name, or render status.

An unknown package ID shall cause a configuration error.

A known package without a drawer shall produce a warning.

The renderer shall print the canonical package ID when no drawer exists.

### 6.2 Package boundaries

The package describes physical geometry and appearance.

The package does not contain electrical ratings, component subtype, or schematic meaning.

The package does not contain a pinout.

The same package can support unrelated component kinds.

## 7. Pinout object

The pinout maps package terminals to component functions.

Example:

```json
{
  "pinout": {
    "1": "G",
    "2": "D",
    "3": "S",
    "tab": "D"
  }
}
```

Terminal keys shall match terminals declared by the resolved package.

Function values shall contain non-whitespace text.

The package drawer can show prepared terminal labels.

The package drawer shall not inspect the component specification.

## 8. Specification objects

Each kind defines an exact specification schema.

Unknown specification fields shall cause a configuration error.

Field names shall use full technical names where practical.

Examples include `rated_voltage`, `reverse_recovery_time`, and `drain_source_on_resistance`.

Physical geometry uses numeric fields with unit suffixes.

Electrical quantities use readable strings with explicit units.

Examples include `"10 kΩ"`, `"50 V"`, and `"4.7 nF"`.

The validator shall parse supported quantities once.

The typed model shall store a decimal magnitude and a recognised unit.

Renderers shall not parse raw quantity strings.

Ranges are valid only for fields that explicitly permit ranges.

TVS stand-off and breakdown voltages shall use exact scalar values.

## 9. Supported kinds

PARTS v0.2 supports five kinds:

- `resistor`
- `diode`
- `transistor`
- `capacitor`
- `integrated_circuit`

### 9.1 Resistor

Schema:

```json
{
  "kind": "resistor",
  "subtype": "fixed",
  "spec": {
    "resistance": "10 kΩ",
    "tolerance": "1 %",
    "power_rating": "0.25 W"
  }
}
```

The `fixed` subtype is required in v0.2.

`resistance` is required.

`tolerance`, `power_rating`, and `temperature_coefficient` are optional.

`part_number`, `package`, `pinout`, and `metadata` are optional.

The presenter shall derive the title from `resistance` when `part_number` is absent.

### 9.2 Diode

`part_number` is required.

Supported subtypes:

- `standard`
- `rectifier`
- `signal`
- `fast_recovery`
- `zener`
- `schottky`
- `led`
- `photodiode`
- `tvs`
- `tunnel`
- `varactor`

The `signal` and `fast_recovery` subtypes use the standard diode symbol.

The `tvs` subtype requires `directionality`.

`directionality` accepts `unidirectional` or `bidirectional`.

Permitted specification fields:

| Group | Fields |
|---|---|
| Common | `reverse_voltage`, `forward_current`, `forward_voltage` |
| Fast recovery | `reverse_recovery_time` |
| Zener | `zener_voltage`, `zener_test_current`, `power_dissipation` |
| TVS | `stand_off_voltage`, `breakdown_voltage`, `clamp_voltage`, `peak_current`, `peak_power`, `directionality` |
| LED | `luminous_intensity`, `wavelength`, `viewing_angle`, `lens` |
| Varactor | `minimum_capacitance`, `maximum_capacitance`, `test_voltage` |

The subtype schema shall reject fields that do not apply.

### 9.3 Transistor

`part_number` is required.

Supported subtypes:

- `bjt`
- `darlington`
- `mosfet`
- `jfet`
- `igbt`
- `scr`
- `triac`

The schema uses explicit selectors instead of compound subtype aliases.

| Subtype | Required selectors |
|---|---|
| `bjt` | `polarity`: `npn` or `pnp` |
| `darlington` | `polarity`: `npn` or `pnp` |
| `mosfet` | `channel`: `n` or `p`, and `mode`: `enhancement` or `depletion` |
| `jfet` | `channel`: `n` or `p` |
| `igbt` | `channel`: `n` or `p` |
| `scr` | none |
| `triac` | none |

Selectors belong inside `spec` because they describe electrical behaviour.

Permitted rating fields:

| Group | Fields |
|---|---|
| Common | `power_dissipation` |
| BJT and Darlington | `collector_emitter_voltage`, `continuous_collector_current`, `peak_collector_current`, `dc_current_gain_min`, `dc_current_gain_max`, `transition_frequency`, `base_emitter_on_voltage` |
| MOSFET | `drain_source_voltage`, `continuous_drain_current`, `peak_drain_current`, `drain_source_on_resistance`, `gate_threshold_voltage`, `gate_charge` |
| JFET | `zero_gate_drain_current`, `gate_source_cutoff_voltage`, `transconductance` |
| IGBT | `collector_emitter_voltage`, `continuous_collector_current`, `collector_emitter_saturation_voltage`, `maximum_gate_emitter_voltage`, `switching_energy`, `gate_charge` |

Pin assignments belong in `pinout`.

### 9.4 Capacitor

Supported subtypes:

- `standard`
- `ceramic`
- `monolithic`
- `film`
- `mica`
- `paper`
- `electrolytic`
- `tantalum`
- `polymer`
- `supercapacitor`
- `variable`
- `trimmer`

Fixed capacitors require `capacitance`.

Variable and trimmer capacitors require `minimum_capacitance` and `maximum_capacitance`.

Permitted specification fields:

- `capacitance`
- `rated_voltage`
- `tolerance`
- `dielectric`
- `temperature_range`
- `esr`
- `ripple_current`
- `leakage_current`
- `minimum_capacitance`
- `maximum_capacitance`
- `test_frequency`

`part_number` is optional.

The presenter shall derive the title from capacitance when `part_number` is absent.

The subtype determines the symbol and polarisation.

Schema version 1 does not accept a separate `polarised` field.

### 9.5 Integrated circuit

The `integrated_circuit` kind replaces the legacy `active` kind.

`part_number` is required.

Supported subtypes:

- `logic`
- `memory`
- `timer`
- `amplifier`
- `regulator`
- `interface`
- `processor`
- `sensor`

Permitted specification fields:

- `function`
- `family`
- `supply_voltage`
- `channel_count`

The v0.2 presenter is text-first.

It can show a package drawing and pinout.

It does not draw a schematic symbol.

This no-symbol result is explicit. It is not an unknown-symbol fallback.

## 10. Legacy migration

Schema version 1 does not support both old and new forms.

Shipped jobs shall migrate once and then use only the new form.

| Legacy form | Schema version 1 form |
|---|---|
| `"package": "CAP-DISC@p5@d4.5@yellow"` | `package` object with `id`, `lead_pitch_mm`, `body_diameter_mm`, and `body_colour` |
| `"package": "TO-220-AB"` | `"package": {"id": "TO-220-AB"}` |
| `spec.pin_config` | Top-level `pinout` object |
| `kind: "active"` | `kind: "integrated_circuit"` |
| `subtype: "nmos_enh"` | `subtype: "mosfet"` with `channel` and `mode` selectors |
| `subtype: "tvs-bi"` | `subtype: "tvs"` with `directionality: "bidirectional"` |
| `spec.vr` | `spec.reverse_voltage` |
| `spec.if` | `spec.forward_current` |
| `spec.trr` | `spec.reverse_recovery_time` |
| `spec.view` | `spec.viewing_angle` |
| `spec.v_ds` | `spec.drain_source_voltage` |
| `spec.r_ds_on` | `spec.drain_source_on_resistance` |
| `spec.c` | `spec.capacitance` |
| `spec.v_rated` | `spec.rated_voltage` |
| `spec.tol` | `spec.tolerance` |
| `polarised` | Remove it and use the capacitor subtype |

A migration can change aliases to canonical package IDs.

The v0.2 loader shall reject legacy forms after shipped jobs migrate.

## 11. Future kind extension

The root schema shall not change when PARTS adds a new kind.

Each new kind shall add these items:

1. A discriminated JSON Schema branch.
2. An immutable typed model.
3. A presenter.
4. An explicit symbol rule.
5. Positive and negative fixtures.
6. User documentation.

PARTS shall not add a generic catch-all kind.

The following examples show the planned shape. PARTS v0.2 does not accept these kinds.

### 11.1 Inductor

```json
{
  "kind": "inductor",
  "subtype": "fixed",
  "package": {
    "id": "IND-TOROID",
    "outer_diameter_mm": 12.7,
    "height_mm": 5.0
  },
  "spec": {
    "inductance": "100 µH",
    "rated_current": "2 A"
  }
}
```

### 11.2 Ferrite

```json
{
  "kind": "ferrite",
  "subtype": "bead",
  "package": {
    "id": "FERRITE-BEAD-AXIAL",
    "body_length_mm": 4.0,
    "body_diameter_mm": 2.5
  },
  "spec": {
    "impedance": "120 Ω",
    "test_frequency": "100 MHz"
  }
}
```

### 11.3 Fastener

```json
{
  "kind": "fastener",
  "subtype": "socket_head_cap_screw",
  "package": {
    "id": "ISO-4762",
    "thread_diameter_mm": 3.0,
    "thread_pitch_mm": 0.5,
    "length_mm": 12.0
  },
  "spec": {
    "material": "A2 stainless steel",
    "property_class": "A2-70"
  }
}
```

Fastener subtypes can later include screws, bolts, nuts, washers, and spacers.

## 12. Symbol contract

The user job shall not contain a `symbol` field.

The component resolver shall select one symbol from validated kind, subtype, and selector fields.

Every supported combination shall have an explicit symbol rule.

An unknown combination shall cause a configuration error.

The resolver shall not select a default symbol for unknown data.

Symbol parameters shall be immutable and typed.

A symbol drawer shall receive only a resolved symbol and a drawing rectangle.

## 13. Label composition

The application shall build each label in four stages:

1. Validate and decode the job.
2. Resolve package, pinout, and symbol data.
3. Present and fit label content.
4. Draw the completed render plan.

The presenter shall produce a title, optional secondary text, specification lines, and drawing references.

The layout planner shall own margins, regions, text measurement, and fitting.

Drawers shall not inspect raw JSON or unrelated component fields.

The resistor presenter can use its specialised visual layout.

Diode, transistor, capacitor, and integrated-circuit presenters shall use shared layout primitives.

### 13.1 Detailed label text

A standard detailed label shall show these elements in order; the established
per-kind tables below override this structure where legacy behaviour is
specialized or provisional:

1. The part number as the title.
2. The resolved printable package designation.
3. A horizontal divider.
4. Zero to six ordered specification lines.

If `part_number` is optional and absent, the kind shall define the derived title.

Specification lines shall use compact engineering notation:

`<caption> = <value>`

Examples include `V_R = 40 V`, `I_F = 1 A`, and `R_DS(on) = 35 mΩ`.

Captions shall use established symbols and rendered subscripts. They shall not use
schema field names, expanded descriptions, prose, or unit names.

Each specification shall occupy one line. Lines shall not wrap. Missing optional
values shall not create blank lines.

Each kind and subtype shall define the exact displayed fields, captions, order,
combination rules, and omission rules. A presenter shall not depend on JSON or
dictionary order.

No kind shall define more than six specification lines. This limit is a presentation
rule, not an instruction to truncate an arbitrary list.

The `AVERY_L7144` layout shall accommodate the title, package designation, divider,
and six specification lines without overlap. Preflight shall report an error when
required text cannot fit within the permitted font sizes.

### 13.2 Established detailed-label snapshots

The following tables describe the known-good pre-refactor implementation. The
order is the order emitted by the established formatter or renderer. It is not
derived from schema, JSON, dictionary, or presenter order.

#### Resistor (specialized label)

| Element | Established rendering |
|---|---|
| Title | `resistor_value_t.format_value()` followed by `Ω`; for example `1k Ω` |
| Package text | None |
| Divider | None |
| Specifications | None; the label instead shows three- and four-digit SMD codes and the EIA-96 code |

The resistor value formatter uses compact engineering notation (`1`, `1k`,
`4.7k`, and so on). The three- and four-digit codes and EIA-96 code are
displayed in the established body layout. This specialized layout is not a
detailed-label line list.

#### Diode

| Element | Established rendering |
|---|---|
| Title | Required part number |
| Package text | Resolved printable package designation |
| Divider | Horizontal divider after package text |
| Specification order | `V_R`, `I_F`, `V_F`, conditional `T_rr`, `V_Z`, `I_ZT`, `P_D`, `V_BR`, `V_WM`, `V_C`, `I_pk`, `P_pk`, `I_V`, `λ`, `θ`, then varactor capacitance range |

Each populated scalar is rendered as `<caption> = <value>`, preserving compact
engineering units and rendered subscripts. `T_rr` is omitted for Schottky,
zener, TVS, LED, and varactor subtypes, and retained for other subtypes when
populated. The varactor range is a combined line: `min–max pF` or
`min–max pF @ test`.

#### Transistor

| Subtype group | Exact established specification order |
|---|---|
| BJT and Darlington | `V_CEO`, `I_C`, `I_CM`, `P_D`, `h_FE`, `f_T`, `V_BE(on)` |
| MOSFET | `V_DS`, `I_D`, `I_DM`, `R_DS(on)`, `V_GS(th)`, `Q_G` |
| JFET | `I_DSS`, `V_GS(off)`, `g_m` |
| IGBT | `V_CES`, `V_CE(sat)`, `V_GE(max)`, `E_sw`, `Q_G` |
| SCR and TRIAC | No subtype-specific formatter fields; only populated fields from the same formatter are shown |

The title is the required part number, followed by the resolved printable
package designation, divider, and populated lines in the applicable row above.
Selectors and pin configuration are not displayed specification lines.
The legacy LED formatter accepts `lens` but does not display it.

#### Capacitor (provisional)

| Element or subtype | Established rendering |
|---|---|
| Title | Part number; when absent, capacitance or the variable minimum capacitance |
| Package text | Not drawn by the established capacitor renderer; the package drawing is drawn separately |
| Secondary text | Capitalized subtype; ceramic, monolithic, and film may add a dielectric knockout tag |
| Divider | Horizontal divider after the subtype line |
| Fixed capacitance | `C = <capacitance>` |
| Variable/trimmer | `C = <minimum>–<maximum>` with optional `@ <test frequency>` |
| Remaining order | `V_R`, optional dielectric except for ceramic/monolithic, `T_op`, `ESR`, `I_ripple`, `I_leak` |

Tolerance is not a normal specification line. When present, the established
renderer adds a knockout tolerance tag to the capacitance line. Exact ordering
for all combinations of dielectric, tolerance, temperature, ESR, ripple, and
leakage fields remains provisional because the shipped schema-v1 presenter and
the legacy capacitor formatter describe different field sets.

The schema-v1 presenter is not an authority for this table: it uses expanded
captions and a different field order from the legacy formatter. Those conflicts
remain until the renderer migration explicitly replaces the established
contract.

#### Integrated circuit

Integrated-circuit detailed-label text is future v0.2 scope. No established
contract is selected here.

#### Established conflicts and six-line rule

The legacy diode and transistor formatters emit every populated field in their
fixed groups, and the capacitor formatter can also emit more than six lines.
The legacy renderers draw every returned line. Therefore the normative maximum
of six is a presentation constraint for the formal v0.2 contract, but is not
enforced by the pre-refactor implementation. This conflict is recorded rather
than silently truncating or reordering established output.

## 14. Package drawing

Package dimensions shall use millimetres in the package catalogue.

Drawers shall use one nominal scale:

```text
PACKAGE_POINTS_PER_MM = 2.0
```

A drawer shall reduce the scale uniformly when a package does not fit.

A drawer shall not enlarge a package above the nominal scale.

The same package data shall produce the same physical drawing scale across labels.

The drawer shall use prepared annotations for terminal labels, polarity, markings, and colour.

The drawer shall not receive a complete component or specification object.

## 15. Rendering contract

Each non-null label shall stay inside its physical label cell.

The renderer shall apply each content margin once.

Each label shall use an isolated ReportLab canvas state.

One label shall not change the next label's colour, font, line width, or transform.

Unknown kinds, subtypes, packages, and symbols shall never use silent visual fallbacks.

### 15.1 Text fitting

PARTS shall measure text before drawing it.

It shall reduce text size only within the range for that text role.

The minimum title size is 6 points.

The minimum secondary and specification size is 4.5 points.

PARTS shall report an error when required text still does not fit.

It shall not clip, overlap, or silently omit required text.

### 15.2 Font

PARTS shall include one Unicode-capable bold font.

PARTS shall load the font relative to the installed source.

The font licence shall remain beside the font asset.

The font shall support `Ω`, `µ`, `λ`, `θ`, and `±`.

### 15.3 Determinism

The same job, PARTS version, font, and dependency lock shall produce visually identical output.

Default timestamped filenames are not part of visual determinism.

The renderer shall not use network data, locale-specific formatting, or random values.

## 16. Supported layouts

| Layout ID | Paper | Grid | Label size |
|---|---|---:|---:|
| `AVERY_5260` | Letter | 3 × 10 | 66.675 × 25.4 mm |
| `AVERY_L7157` | A4 | 3 × 11 | 64 × 24.3 mm |
| `AVERY_L7144` | A4 | 5 × 13 | 38.1 × 21.2 mm |
| `EJ_RANGE_24` | A4 | 3 × 8 | 63.5 × 33.9 mm |

Each layout shall have a geometry test.

Each layout shall also have a 100 percent print-calibration record.

Users shall print without page scaling.

## 17. Command-line contract

Supported invocation:

```text
python main.py <job.json> [--output <path>] [--quiet | --json]
python main.py --config <job.json> [--output <path>] [--quiet | --json]
```

`--verbose` is not part of the v0.2 interface.

An explicit output path shall end in `.pdf`.

PARTS shall create missing parent directories.

Without `--output`, PARTS shall write to `out/<timestamp>_<title>.pdf`.

PARTS shall write to a temporary file in the destination directory.

It shall replace the destination only after a successful render.

A failed command shall not leave a partial destination file.

### 17.1 Human output

Success messages shall use standard output.

Warnings and errors shall use standard error.

`--quiet` shall suppress the success message.

`--quiet` shall not suppress warnings or errors.

### 17.2 JSON output

`--json` shall emit exactly one JSON object.

Successful output:

```json
{
  "ok": true,
  "result": {
    "labels_rendered": 1,
    "pages_rendered": 1,
    "output_path": "out/labels.pdf",
    "warnings": []
  }
}
```

Failed output:

```json
{
  "ok": false,
  "error": {
    "exit_code": 3,
    "message": "Invalid configuration",
    "detail": "labels[2].package.lead_pitch_mm must be greater than zero"
  }
}
```

Argument errors shall also honour `--json`.

### 17.3 Exit codes

| Code | Meaning |
|---:|---|
| `0` | Success |
| `1` | Rendering or internal runtime error |
| `2` | Command-line usage error |
| `3` | Configuration error |
| `4` | Input or output error |

## 18. Documentation contract

The repository shall contain the authoritative specification and architecture.

The repository shall also contain versioned schema and package references.

The README shall contain setup, basic use, examples, and documentation links.

The Wiki shall direct readers to repository documentation.

Every shipped example shall pass validation without warnings.

Examples shall not claim support for unfinished kinds or package drawers.

## 19. v0.2 acceptance criteria

PARTS v0.2 is complete when all these statements are true:

- A clean supported environment can render every shipped example.
- Every shipped example validates without warnings.
- Invalid jobs do not create or replace a PDF.
- All five supported kinds have positive validation tests.
- All rendered kinds have positive rendering tests.
- Unknown fields, kinds, subtypes, packages, and selectors have negative tests.
- String packages and `@` qualifiers have migration tests and then fail validation.
- Multi-page jobs preserve row-major order and blank entries.
- Package fields resolve into immutable typed data.
- Pinouts validate against resolved package terminals.
- Symbol selection uses explicit rules without unknown fallbacks.
- Package drawers do not receive component specification objects.
- The bundled font renders every required glyph.
- Long text fits within policy or produces a clear error.
- Package drawings use one nominal scale and remain inside their regions.
- Raster snapshots cover each rendered kind and supported layout.
- Continuous integration runs unit, integration, and snapshot tests.
- The README and repository documentation match schema version 1.
- Each physical sheet layout has a recorded calibration result.
