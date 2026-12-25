# PARTS Production Specification

This document owns product behaviour and the shared job contract. See the
[architecture](ARCHITECTURE.md) for implementation boundaries and the
[mechanical contract](mechanical-fasteners.md) for fastener-specific rules and the
[vacuum-tube contract](vacuum-tubes.md) for tubes.

## 1. Product definition

PARTS creates print-ready labels for electronic parts and workshop hardware.

PARTS reads one versioned JSON job. It validates the complete job before it creates a PDF.

Each label can show an identifier, technical data, a schematic symbol, and one or more physical illustrations.

The command-line interface is the production user interface. A future graphical
interface can use the same typed planning and replay core.

### 1.1 Goals

- Produce repeatable label sheets from concise local data.
- Reject invalid jobs before PARTS creates or replaces a PDF.
- Keep electrical meaning separate from package geometry.
- Keep visible text separate from layout and drawing.
- Reuse proven geometry without broad or misleading abstractions.
- Add package and symbol support through typed definitions and composers.
- Preserve the established useful label design.

### 1.2 Non-goals

PARTS does not include:

- inventory, BOM, or ERP functions
- physical stock conformity assessment or fastener certification
- datasheet parsing or network access
- a graphical interface
- custom paper layouts
- user branding or QR codes
- a public scene-graph or package-description language
- integrated-circuit label generation until a supported family is implemented
- a general CAD representation of electronic packages

## 2. Supported component families

The shipped configurations exercise these families and subtypes:

| Kind | Supported subtypes |
|---|---|
| Resistor | fixed |
| Diode | rectifier, fast-recovery, Schottky, signal, zener, TVS, varactor, dual-series, LED, photodiode |
| Transistor | BJT, Darlington, MOSFET, JFET, IGBT, SCR, TRIAC |
| Capacitor | ceramic, monolithic, electrolytic, tantalum, film, polymer, supercapacitor |
| Fastener | Screws, bolts, set screws, nuts and plain washers. See the [mechanical contract](mechanical-fasteners.md). |
| Vacuum tube | Receiving tubes, rectifiers, tuning and numeric indicators, voltage regulators and references, thyratrons. See the [vacuum-tube contract](vacuum-tubes.md). |

The production CLI rejects integrated-circuit labels and all other unsupported
families explicitly. Their future support must use the existing family-handler,
package-composer, symbol-composer, and immutable plan/replay boundaries.

Every package definition used by the shipped jobs has a registered composer.
The catalogue also distinguishes explicit text-only package records from drawable
definitions.

## 3. Renderer boundary

The production route validates and plans the whole job before PDF replay.
See the [runtime flow](ARCHITECTURE.md#2-runtime-flow).

## 4. Terms

| Term | Meaning |
|---|---|
| Job | One JSON input and its output settings |
| Label entry | One object in the `labels` array |
| Label cell | One physical sticker position |
| Kind | One component category with a schema and presenter |
| Subtype | One supported semantic variation within a kind |
| Package ID | The stable canonical identity of one package definition |
| Printable designation | The package text shown to the user |
| Package alias | An alternative lookup key for the same package definition |
| Package definition | Immutable identity, geometry record type and constraints, topology, composer selection, defaults, and refinement policy |
| Package reference | A selected canonical or alias ID plus only the typed instance refinements declared by its definition |
| Refinement | A validated instance value permitted by a definition without changing its identity, geometry family, topology, or composer |
| Resolved package instance | Complete immutable effective geometry, construction material, body colour, finish, topology, and composer selection after defaults and refinements are applied |
| Parametric package | A canonical family whose references supply required typed dimensions |
| Geometry record | Typed physical dimensions for one honest composer contract |
| Terminal topology | Stable terminal identities and conductive body or tab relationships |
| Appearance | Component-dependent colours and finishes selected before composition |
| Annotation | Prepared terminal captions, polarity bands, dots, and body markings |
| Primitive | One immutable device-space drawing instruction |
| Composer | Pure code that converts typed inputs and one rectangle into final primitives |
| Presenter | Code that produces the exact visible content for one component |
| Preflight | Planning that resolves, measures, fits, composes, and validates the complete job |
| Render plan | The complete immutable input to PDF replay |
| Replay renderer | Code that draws only the primitives and text already stored in the render plan |

## 5. Job and schema contract

PARTS must read UTF-8 JSON.

The root value must be an object with these fields:

| Field | Type | Required | Rule |
|---|---|---:|---|
| `$schema` | string | no | Points to the supplied schema |
| `schema_version` | integer | yes | Must equal `1` |
| `title` | string | yes | Contains non-whitespace text |
| `layout` | string | yes | Names a supported layout |
| `options` | object | no | Uses documented rendering options |
| `metadata` | object | no | Contains arbitrary non-rendered JSON |
| `labels` | array | yes | Contains at least one non-null entry |

Unknown fields must cause a configuration error, except inside `metadata`.

The `labels` array uses row-major order. A `null` entry reserves one label cell and draws nothing.

Every non-null entry must contain a supported `kind`, `subtype`, and exact specification object.

Raw dictionaries must not pass beyond configuration decoding.

### 5.1 Package reference

A label selects a package by ID:

```json
{
  "package": {
    "id": "DO-204-AL"
  }
}
```

Each definition declares its permitted typed refinements. A named-standard
definition can permit actual dimensions, material, finish, or construction options
when they remain within the same package identity, geometry family, physical terminal
layout, and composer. A parametric family can require instance dimensions:

Legacy axial selector spelling is decoded at the configuration boundary into narrow
style fields: `glass` selects glass construction, `blue` selects body colour without
claiming a known material, and `metallic` selects metal construction and metallic
finish. Composers never receive these legacy selector strings.

```json
{
  "package": {
    "id": "CAP-DISC",
    "lead_pitch_mm": 5.0,
    "body_diameter_mm": 4.5
  }
}
```

Package fields sit beside `id`. PARTS does not use an untyped `parameters` dictionary.
`CAP-DISC` and `CAP-BEAD` are canonical parametric package families.

All geometry values must be finite and positive. Field names must state their units.

Unknown, misplaced, and undeclared package fields must cause a configuration error.
Required parametric dimensions must be present. A reference cannot change terminal
count, topology, composer, geometry family, or canonical identity.

The job must not select a package composer, symbol, primitive, or appearance profile directly.

### 5.2 Package identity policy

A canonical standard package represents one sourced nominal definition.

A manufacturer-specific definition requires a separate ID when its geometry or topology materially changes the result.

A custom measured package uses an explicit generic or custom ID. It must not claim an unchanged standard identity.

An alias resolves to the identical canonical definition object before reference
refinements are applied. It owns no refinements or alternate policy. A reference
using an alias can supply the refinements permitted by the canonical definition.

A geometry-changing or topology-changing variant is a package definition, not an alias.
A name that makers use for more than one outline, such as `TO-220` or `DO-27`, is
not an alias either: PARTS refuses it and names the near ones.

A label prints the canonical designation. When the job used an alias, the alias
follows in parentheses, `DO-214-AA (SMB)`, unless that would make any text smaller
or leave a line off. Parametric bodies and former identifiers ending in `T/H` print
no alias. The job file keeps the name it was given.

`TO-243-AA` is the three-lead SOT-89/SC-62 package with physical terminals
`1`, `2`, and `3`. Its broad heat-transfer feature is construction associated with
the relevant terminal, not a fourth independent terminal. A missing component
pinout leaves electrical function captions unknown; it does not change package
topology or justify a guessed B/C/E assignment.

Text-only group headings are catalogue reference records. They are not drawable package definitions.

A known text-only record can print its designation without a package illustration when the label contract permits this result.

Preflight must emit a stable warning for that explicit text-only result. It must not silently omit a failed drawing.

### 5.3 Pinout

A pinout maps package terminals to component functions.

Pinout keys must match the resolved package topology. Vacuum-tube keys must match
the selected base.

Package composers can receive prepared terminal captions. They must not inspect component specifications.

## 6. Presentation contract

Each kind has one presenter.

A presenter receives immutable component data and resolved printable package text.

A presenter returns:

- the final title
- optional secondary text
- zero to six ordered specification lines
- prepared appearance and annotations
- explicit requests for package and symbol illustrations

A presenter owns captions, field order, units, combination rules, and omission rules.

A presenter must not depend on JSON order or schema field order.

A presenter must not measure text, calculate coordinates, or draw. Vacuum tubes
plan the whole label in their handler, because the text depends on the
illustration; their [contract](vacuum-tubes.md#illustration) replaces the line
limits below.

Detailed specification lines use compact engineering notation such as `V_R = 40 V`.

Each specification occupies one line. Missing optional values do not create blank lines.

Quantities are written with a space between value and unit (`40 V`, `±1 %`,
`-40 °C`). Plane angles in degrees, minutes and seconds take no space (`15°`),
per the SI Brochure.

Text rows stack from the top of the text column. A label with fewer than four
rows still uses four row slots, so the title and package designation stay
together.

Required identification (title, part number, value and package designation) must
never be truncated or omitted; if it cannot fit, the job fails during preflight.
When the optional ratings do not all fit in six lines, or at a readable size, the
least important line is left off and reported as `W_FIELD_NOT_PRINTED`. The field
contract defines the importance (`drop_order` in `src/families/contract.py`):

| Subtype | Left off first → last |
|---|---|
| BJT, Darlington | V_BE(on), I_CM, f_T, h_FE, P_D, I_C, V_CEO |
| MOSFET | I_DM, Q_G, V_GS(th), P_D, R_DS(on), I_D, V_DS |
| IGBT | E_sw, V_GE(max), Q_G, V_CE(sat), P_D, I_C, V_CES |
| Capacitor | C_nom of a variable or trimmer, I_leak, I_ripple, ESR, T_op, V_R |
| Diode | ratings not expected for the subtype, then the others, each from the last printed, except that θ and V_R of an LED, and I_F and V_F of a Zener, go first; never V_Z of a Zener or C of a varactor |
| Others | from the last printed |

Every supplied value that the label does not show produces a diagnostic. Only
`metadata` and the edition of a fastener standard are exempt.

### 6.1 Detailed label structure

A normal detailed label uses this order:

1. Part number or the defined derived title.
2. Printable package designation.
3. Horizontal divider.
4. Zero to six ordered specification lines.

The resistor label uses its specialised structure.

### 6.2 Resistor presentation and illustration

The resistor title and visible resistance use engineering notation with a space
before the prefixed ohm unit, for example `4.7 kΩ`. The visible resistance does not
use an `R =` prefix.

Four-band and five-band encodings are separate typed results.

The four-band encoder owns two significant digits, a multiplier, and a tolerance.

The five-band encoder owns three significant digits, a multiplier, and a tolerance.

Both encodings use one shared colour mapping.

The generic resistor label centres the value alongside vertically stacked axial
illustrations. It shows both banded bodies when both representations are valid.
The bodies and reference codes form one centred group. The zero-ohm group
uses one body. `RES-AXIAL` identifies the parametric axial resistor package.
When there is no part number, the resistance title carries its tolerance in a
reduced-size knockout tag. With a part number, the visible resistance and its
tolerance share a specification line, with the tolerance knocked out. Common
fractional power ratings use `1/16 W`, `1/8 W`, `1/4 W`, or `1/2 W`.
A fixed axial resistor
may declare `spec.band_count` of 4 or 5 with its tolerance to show just that
physical configuration. The value and tolerance must have an exact encoding for
the selected count. Both layouts use one cylindrical composer with nominal or
resolved package dimensions respectively.

The combined layout can also show the established three-digit, four-digit, and EIA-96 SMD codes.

Resistor code calculation, band calculation, body composition, and label layout must remain separate functions.

Axial body, lead, and band placement are reusable package construction. The
resistor family supplies resolved band colours and arranges the combined four-band
and five-band label; package code must not interpret resistance digits,
multipliers, or tolerances.

SMD resistors use a package definition and the shared two-terminal SMD composer.

#### 6.2.1 Encoding rules (WP-01a)

References: IEC 60062:2016 (colour bands, R-notation letter code, E96 code
Table 6), Vishay "Resistor Marking Codes", Yageo RC-series marking notes.

| Encoding | Rule | Examples |
|---|---|---|
| Four-band | two digits, multiplier (silver ×0.01 to white ×10⁹), tolerance | 1 kΩ 5 % brown black red gold |
| Five-band | three digits, multiplier, tolerance | 1 kΩ 1 % brown black black brown brown |
| Three-character | ≥10 Ω: two digits + power of ten; <10 Ω: `R` as decimal point | `472`, `100`, `4R7`, `R47` |
| Four-character | ≥100 Ω: three digits + power of ten; <100 Ω: `R` as decimal point | `4701`, `10R0`, `R470` |
| EIA-96 | E96 index `01`–`96` + letter Z ×0.001, Y ×0.01, X ×0.1, A ×1, B ×10, C ×100, D ×10³, E ×10⁴, F ×10⁵ | `01X` = 10 Ω, `01B` = 1 kΩ |
| Zero ohm | one centred black band; codes `000` and `0000`; no EIA-96 code | — |

PARTS emits the primary EIA-96 letters only. The alternatives `R`=Y, `S`=X and
`H`=B are accepted when a printed marking is decoded.

A code that cannot be represented exactly is unavailable; PARTS never rounds a
value into a code.

#### 6.2.2 Tolerance

PARTS never assumes a tolerance. Without a stated tolerance, band
illustrations omit the tolerance band and leave its position empty, so the digit
grouping still reads in the correct direction. EIA-96 is shown as a reference
unless a tolerance looser than 1 % is stated.

#### 6.2.3 Reference encodings versus physical marking

Calculated codes are references and appear in a separate row below the
illustration. They are never drawn on a chip body as though printed there.

`spec.marking` records the actual physical marking:

| Value | Meaning | Chip body |
|---|---|---|
| absent | unspecified | blank |
| `{"kind": "unmarked"}` | the part has no marking | blank |
| `{"kind": "code", "text": "01X"}` | the printed code | that code |

A marking requires a two-terminal SMD package. A printed code that a standard
scheme recognises (three- or four-character, EIA-96, zero-ohm) must decode to the
stated resistance; a recognised but contradictory code fails decoding. A code no
standard scheme recognises (for example a manufacturer-specific marking) is kept
exactly as printed, shown on the body and never decoded.

A physical marking is scaled to fit the chip. Below 3 pt on the body it moves
immediately above the chip. The reference row omits an exact duplicate of a
physical marking.

All specification lines on one label use the same font size, the smallest size
at which every line fits.

### 6.3 Diode text

The title is the required part number. The second line is the printable package designation.

The established specification order is:

`V_R`, `I_F`, `V_F`, conditional `T_rr`, `V_Z`, `I_ZT`, `P_D`, `V_BR`, `V_WM`, `V_C`, `I_pk`, `P_pk`, `I_V`, `λ`, `θ`, then a varactor capacitance range.

The presenter must preserve the established subtype conditions and omission rules.

The presenter must combine a varactor range into one line.

#### 6.3.1 Diode polarity, identity and LEDs (WP-01b)

- Two-terminal diode packages (axial, MELF and two-terminal SMD) take the
  conventional pinout terminal 1 = A, terminal 2 = K when the job gives none.
  The cathode band is drawn at terminal 2.
- Bidirectional TVS diodes have no cathode. They get no default pinout, no
  polarity band and no A/K captions.
- A physical TVS record whose exact identity is unverified may set
  `metadata.data_status` to `unverified_stock_identity` and omit
  `spec.directionality`. Such a record gets no TVS symbol or default pinout;
  invalid or unknown directionality values still fail validation. This status
  does not establish a manufacturer or validate any retained rating.
- The visible package designation comes from the typed package instance.
  Distinct definitions such as `TO-220-AC` are never shown under their parent
  variant designation.
- `TO-220-AC` is a two-terminal definition with leads in the outer grid
  positions. Lead 1 is K, lead 2 is A, and the tab is K (onsemi MBR735,
  Case 221B Style 1).
- Each pin caption is centred on its terminal and never reorders terminals or
  changes pitch. Where captions would collide, the drawing is enlarged within
  its bounds where allowed, then captions fan evenly in terminal order. No
  leader lines are drawn. Captions that cannot fit fail preflight rather than
  overlap. Two-terminal SMD captions sit outside the pads. Placement rules are
  in [visual design](visual-design.md) section 6.
- LED lens colour follows the stated wavelength: violet <450 nm, blue <500,
  green <570, yellow <590, orange <610, red <760, infrared above that. A
  diffused lens takes the emission colour, a water-clear lens a light tint of
  it, and a lens with no wavelength stays neutral. Every lens has a thin rim.
- Round LED terminal captions and polarity-specific leadframe details require
  an explicit A/K assignment. A missing assignment leaves two equal leads.

Shipped diode identities corrected against datasheets: SM4004 and SM5819 are
MELF DO-213-AB (Diotec); SM4004 is a standard-recovery rectifier. BY229 and
MBR735 are TO-220-AC. SM5822 remains DO-214-AB (SMC).

#### 6.3.2 Additional diode visuals (WP-02 acceptance)

- BAV99 uses a two-diode series symbol with the shared electrical junction
  brought out as pin 3. Physical pin functions are 1 = A1, 2 = K2, and
  3 = K1/A2, following the [Nexperia BAV99 datasheet](https://assets.nexperia.com/documents/data-sheet/BAV99_SER.pdf).
- The Vishay BPW34 package uses the flat, two-lead body in datasheet 81521.
  Package geometry is drawn from its mechanical views. No lead polarity
  caption or cathode mark is added without a verified orientation.
- Package illustrations preserve each package's physical aspect ratio. Their
  visual scale is selected by family profile, not forced to one physical size
  across unrelated packages. Diode, transistor, and radial-capacitor packages
  receive 55 % of the available illustration stack and use a 4.5 pt/mm fit
  target; chip packages retain their larger dedicated profile.
- Package pin captions use 6 pt text. Crowded rows are spread with thin
  leaders, with at least 3 pt between the SOT-23 lower pin captions;
  preflight rejects captions that cannot fit without overlap.
- Film-box bodies have near-square corners. The negative stripe on a blue
  axial electrolytic sleeve uses a light contrasting colour.
- A zero-ohm label does not repeat its title as a specification line.

### 6.4 Transistor text

The title is the required part number. The second line is the printable package designation.

The established subtype orders are:

| Group | Order |
|---|---|
| BJT and Darlington | `V_CEO`, `I_C`, `I_CM`, `P_D`, `h_FE`, `f_T`, `V_BE(on)` |
| MOSFET | `V_DS`, `I_D`, `I_DM`, `R_DS(on)`, `P_D`, `V_GS(th)`, `Q_G` |
| JFET | `V_DS`, `I_D`, `P_D`, `I_DSS`, `V_GS(off)`, `g_m` |
| IGBT | `V_CES`, `I_C`, `P_D`, `V_CE(sat)`, `V_GE(max)`, `E_sw`, `Q_G` |
| SCR and TRIAC | `V_DRM`, `I_T(RMS)`, `I_GT`, `V_GT`, `I_H` |

Polarity, channel, mode, and pin assignments are semantic selectors. They are not specification lines.

#### 6.4.1 Transistor packages and symbols

- BJT, Darlington, MOSFET, JFET, IGBT, SCR, and TRIAC labels use typed family and
  symbol resolution.
- Every transistor package shows its pinout as upper-case pin functions
  (`E`, `B`, `C`, `G`, `D`, `S`) in terminal order. Captions never overlap.
- TO-226 (TO-92), TO-126/TO-225, TO-218, TO-247 and TO-264 use one front-view
  construction: body, any exposed tab and mounting hole, vertical leads, and
  the lead-caption row. As a visual-profile choice, leads are drawn no longer
  than the body is tall.
- TO-204 (TO-3) is drawn as an underside view: metal can, two mounting holes,
  and two pins 10.92 mm apart (JEDEC). Topology terminals are the
  manufacturer-numbered pins `1` and `2` plus `case`. The function of each
  terminal is part data, not a package rule: onsemi CASE 1-07 defines several
  styles. The shipped parts (2N3055A, MJ2955, MJ15003, MJ10012, 2N3773) are
  Style 1: pin 1 base, pin 2 emitter, case collector.
- SOT-23/SOT-323 captions sit beyond the pads: the top pad above, the bottom
  pads below.
- A single BJT emitter arrow uses 0.50 of the symbol radius. Multi-emitter
  BJT arrows use 0.24 to leave a visible gap between branches. FET arrows use
  0.30. NPN/PNP and N/P-channel direction remains distinguishable at print
  size.

#### 6.4.2 Thyristors (WP-02c)

- SCR and TRIAC are schema kind `transistor` and resolve to the `thyristor`
  family. It reuses the transistor planning (typed symbol plus captioned
  leaded package) and accepts only those two subtypes.
- Visible ratings, in order: `V_DRM` (`repetitive_peak_off_state_voltage`),
  `I_T(RMS)` (`rms_on_state_current`), `I_GT` (`gate_trigger_current`), `V_GT`
  (`gate_trigger_voltage`), `I_H` (`holding_current`). These replace the
  earlier reuse of MOSFET field names.
- Shipped data, corrected against datasheets: BT136-600E is TO-220AB with
  pin 1 MT1, pin 2 MT2, pin 3 G and tab MT2 (NXP/WeEn). C106D is TO-225AA
  with pin 1 K, pin 2 A, pin 3 G and tab A (Littelfuse/onsemi Style 2).
- TO-243 (SOT-89) is drawn as a top view: body, three leads and a
  heat-transfer tab on the opposite side. The tab belongs to terminal 2.
- The SCR gate branch meets the cathode bus. The TRIAC gate branch meets one
  main-terminal bus; its two thyristor halves face opposite directions.

### 6.5 Capacitor text

Capacitor identity uses separate closed axes for function, technology,
construction, dielectric, polarisation and safety class. Physical
format belongs only to the resolved package. MLCC and monolithic ceramic share one
multilayer-ceramic technology; X/Y values are safety classes; crossover is an
application, not a subtype; polymer does not erase an aluminium or tantalum base technology.

The title is the part number when present, otherwise the capacitance or minimum
variable capacitance. Classification and optional badges are separate from the zero
to six specification lines and from printable package designation.

For a fixed capacitor without a part number, the title shows the capacitance and
its tolerance together; the tolerance uses a reduced-size knockout tag. The
redundant `C =` line is omitted. With a part number, fixed capacitance uses
`C = <value> <tolerance>` and the tolerance is a knockout tag on that line.
Variable and trimmer capacitance
uses `C = <minimum>–<maximum>`; a nominal value that neither the title nor the
calculated code shows is printed as `C_nom`. A test frequency remains attached to the value it
qualifies. AC/DC voltage qualification and endurance conditions are preserved.
Temperature ranges share one unit when possible and show a positive upper
limit explicitly, for example `−55…+125 °C`.

Leaded radial capacitor labels show lead pitch. Radial-can labels show pitch
and body diameter × height on one specification line. Only dimensions the job
explicitly specifies are printed, including values equal to the catalogue
default. Catalogue defaults are typical sizes, not claims about a specific part,
so a dimension the job omits is never printed. A radial can with partial
knowledge prints exactly the known parts: `P = …`, `Ø… × … mm`, `Ø… mm` (diameter
only) or `H = … mm` (height only), joined by `; `. Printed values come from the
resolved typed package geometry; the decoder records the specified field names.

Visible family policies are:

| Family | Classification | Ordered visible fields | Catalogue-only examples |
|---|---|---|---|
| Ceramic | Ceramic or package-evidenced MLCC/Monolithic Ceramic; dielectric badge | capacitance, rated voltage, operating temperature, then supported key fields | search aliases, package form |
| Aluminium electrolytic | Aluminium Electrolytic | capacitance, rated voltage, operating temperature, ESR, ripple current, then endurance or leakage | construction detail not selected for display |
| Tantalum | Tantalum | capacitance, rated voltage, operating temperature, ESR, leakage current, ripple current | searchable construction metadata |
| Film | Film; dielectric/construction and safety badges | capacitance, rated voltage, operating temperature, then supported technology fields | crossover application unless approved as secondary content |
| Mica | Mica | capacitance, rated voltage, operating temperature, then supported key fields | package form |
| Safety rated | Base technology plus X/Y badge | safety-critical stored ratings before ordinary optional fields | approval data not stored by the current model |
| Variable/trimmer | Variable or Trimmer | capacitance range first, then rated voltage and supported key fields | package form |

Package evidence may display `MLCC` for multilayer ceramic in an SMD package and
`Monolithic Ceramic` for a leaded package; otherwise it displays `Multilayer
Ceramic`. Package form itself never becomes component classification.

Presenters explicitly classify populated fields as required visible, optional
visible, classification/badge content, or catalogue-only. They never iterate a
generic mapping to construct a label. Optional lines beyond six are left off by
importance (section 6); no presenter truncates.

#### 6.5.1 Capacitor labels on the typed route (WP-02a)

- The identity row under the title shows classification and badges
  (`Ceramic  C0G`). It replaces the package designation through
  `label_content_t.secondary_text`. A fixed-size package designation (for
  example `0805`) is appended. Parametric bodies (disc, bead, radial can, box,
  axial) are drawn to their dimensions, so their generic designation is omitted.
- The calculated capacitance code uses the three-digit pF form from 10 pF
  (`104` = 100 nF) and the RKM form below 10 pF (`4p7`). Generic dipped
  ceramic labels use compact literal pF below 10 pF (`4.7`). An exact
  tolerance letter uses absolute pF below 10 pF (B C D F) and percentage
  from 10 pF (F G J K M). Values without an exact code get none.
- `spec.marking` records the actual printed marking, using the same shape as
  for resistors. The renderer preserves the supplied text and gives it
  precedence over a calculated code. A physical marking that fits below
  3 pt on the body moves below the leads. Generic dipped ceramics can carry a
  calculated code when the marking is unspecified. Explicitly unmarked
  bodies stay blank. Calculated codes that lack a body placement appear
  below the illustration. Marking provenance stays in the typed model.
  The marking row has fixed space so changes to the marking preserve the
  component illustration scale.
- Polarised two-terminal capacitors default to terminal 1 = `+` and
  terminal 2 = `-`.

#### 6.5.2 Capacitor packages and polarity (WP-02b)

| Package | Definition | Composer | Notes |
|---|---|---|---|
| Ceramic disc | `CAP-DISC` (parametric diameter, pitch) | `capacitor-disc` | front view, round body |
| Dipped bead | `CAP-BEAD` (parametric) | `capacitor-bead` | monolithic ceramic, dipped mica or film, or dipped tantalum |
| Dipped tantalum | `CAP-TANTALUM` (diameter, height, pitch) | `capacitor-drop` | narrow body, straight leads, `+` on the body |
| MLCC | chip sizes `0201`–`2512` | `two-terminal-smd` | same definitions as chip resistors; ceramic body, no polarity, no invented marking |
| Radial electrolytic | `CAP-RADIAL` (diameter, height, pitch) | `radial-can` | aluminium, polymer, supercapacitor |
| Box film | `CAP-BOX` (length, height, thickness, pitch) | `box` | non-polarised |
| Axial electrolytic | `CAP-AXIAL` (length, diameter) | `axial-cylindrical` | coloured sleeve |
| Moulded chip | `EIA-3216-12`, `EIA-3216-18`, `EIA-3528-12`, `EIA-3528-21`, `EIA-6032-15`, `EIA-6032-28`, `EIA-7343-20`, `EIA-7343-31`, `EIA-7343-43`, `EIA-7360-38` | `two-terminal-smd` | tantalum; 7343 sizes also aluminium polymer |

`Case A` to `Case D` name `EIA-3216-18`, `EIA-3528-21`, `EIA-6032-28` and
`EIA-7343-31` on a tantalum capacitor only; on any other part they are an
unsuitable package. Other case letters are not accepted, because makers use them
for different sizes. `TANT-A` to `TANT-D`, accepted up to 0.6.0, are refused with
the size that replaces them, and `capabilities()` lists them as `retired_names`.

Polarity marking follows the technology convention:

- Aluminium electrolytic, aluminium polymer and supercapacitors mark the
  **negative** terminal with a stripe (radial can, axial sleeve).
- Tantalum marks the **positive** terminal with a band (moulded chip).
- A dipped tantalum (`CAP-TANTALUM`) carries `+` on the body beside the positive
  lead. A moulded aluminium polymer chip has no band; its captions identify the
  terminals.
- A dipped tantalum bead (`CAP-BEAD`) has no drawable band; its `+`/`−` captions identify
  the terminals.
- Every polarised part shows `+` and `−` captions. The polarised symbol is the
  IEC 60617 form: hollow positive plate on the left with `+`, solid negative
  plate.

Polymer construction is classified as `Aluminium Polymer`, keeping the base
technology visible. The radial and box views draw leads shorter than physical
(a visual-profile choice). Parametric dimensions come from the job; the
definition defaults are typical sizes, not claims about a specific part.

## 7. Composition and rendering

Family presenters supply the visible text. Preflight fits required label elements, composes illustrations, validates bounds and completes the immutable plan before PDF creation. Required content that cannot fit fails preflight. Replay draws the completed plan. Publishing replaces the destination after successful rendering.

The [architecture](ARCHITECTURE.md) owns the package and symbol composition boundaries, primitive records, replay and module map. The [visual design](visual-design.md) owns layout and appearance.

## 8. Compatibility policy

The production route is typed decoding, family presentation and composition, immutable
planning, replay, and atomic publishing. Superseded canvas renderers, duplicate
registries, conversion code, and compatibility-only tests are removed. Git history
is the archive for the prior renderer. No fallback or replacement wrapper is allowed.

Validation is strict by default in the API and the CLI: a wrong unit category,
sign or order, a field that does not apply to the subtype, an unsuitable package
and a terminal role of another device are errors. An unrecognised terminal name
is used without change, with a warning. An explicit compatibility mode
(`strictness="compat"`, `--compat`) must accept every job that version 0.5.0
rendered and must report the same findings as warnings. It changes only the
severity of findings, never the plan. Vacuum-tube findings are errors in both
modes, because no 0.5.0 job has that kind. See the [API](api.md).

## 9. Verification policy

Use the following verification levels:

| Level | Required evidence |
|---|---|
| Presenter | Exact semantic snapshots for established visible text |
| Pure helper | Deterministic unit tests for quantities, bands, codes, geometry, and placement |
| Composer | Representative primitive-plan tests and a small visual gallery |
| Component kind | Complete shipped-job render and deliberate visual review |
| Production CLI | Full suite, CLI smoke tests for every shipped job, gallery generation, and visual review |

Visual acceptance retains the approved component styles. Galleries are inspected
enlarged and at actual-print scale. Functional correctness (values, markings,
polarity, and pinouts) must be preserved. Gallery generation is regression-tested
through the production planner and replay renderer.

## 10. CLI, output, and layouts

The established schema-version, CLI, atomic output, font, and layout contracts remain in force unless this specification changes them.

PARTS must support the shipped layouts:

- `AVERY_5260`
- `AVERY_L7157`
- `AVERY_L7144`
- `EJ_RANGE_24`

Each label must remain inside its physical cell.

The `AVERY_L7144` electrical layout must fit a detailed title, package
designation, divider and six specification lines. Fasteners use the
[stacked layout](mechanical-fasteners.md#illustration-and-label-presentation).

When `options.draw_outlines` is true, replay draws a rounded outline for every
sticker cell on each rendered page, including unoccupied cells. Outlines stay
inside the physical cell. When false or omitted, no outline primitive is planned.

The permanent calibration command is
`python -m tools.generate_calibration_sheets`. It produces a target for each
supported layout using production preflight geometry, then adds cell outlines,
row/column identifiers, centre marks, and 25 mm horizontal and 15 mm vertical
references to the first cell. Calibration PDFs use the same page dimensions,
cell positions, and replay renderer as label jobs.

PARTS must preserve an existing destination file after any validation, planning, or rendering failure.

## 11. Production acceptance criteria

The production renderer is accepted when all these statements are true:

- Every shipped resistor, diode, transistor, capacitor and fastener job validates and renders through the production CLI.
- Resistor four-band and five-band encodings are independent and appear together in the combined label.
- Diode and transistor symbols use explicit typed selection without fallbacks.
- Shipped disc, bead, radial, axial, box-film, chip, tantalum, and photodiode packages use the package composer architecture.
- Every drawable package reference resolves to one complete immutable instance and one registered composer.
- Aliases resolve to the identical canonical definition before refinements are applied.
- Refinements never mutate a package definition or change identity, geometry family, topology, or composer.
- Package topology is explicit and pinouts validate against it.
- Presenters reproduce the approved compact text contract.
- Preflight creates complete immutable primitive plans.
- PDF replay performs no semantic or layout decisions.
- Package parameters use definition-specific records.
- No superseded drawer registry, component renderer, or conversion adapter remains in production.
- Unknown and unsupported inputs fail before PARTS creates a PDF.
- Every supported family has an inspected review gallery and regression coverage.
- The full test, Ruff, mypy, and production CLI gates pass across all shipped jobs.
- Repository documentation matches the implemented architecture.
