# Changelog

## 0.6.0 — 2026-12-25

### Breaking

- Validation is strict by default. Wrong units, fields that do not apply to the
  component type and unsuitable packages are errors. Use `--compat`
  or `strictness="compat"` for jobs written for 0.5.0: it accepts every job that
  0.5.0 rendered and reports the same findings as warnings.
  `API_VERSION` is 2.

### Added

- Component artwork for pickers: `list_components()` and `render_component()` in
  the standalone artwork API give a schematic symbol for every vacuum-tube
  subtype and a mechanical drawing for every fastener subtype, from a reference
  label or from a label of your own. `representative` in the result tells which.
- Vacuum tubes: receiving tubes, rectifiers, tuning and numeric indicators,
  regulators, voltage references and thyratrons. Symbols are drawn from the pinout,
  checked against it, and refused if they differ.
  B7G, B9A, octal, B13B and UX4 bases, validated custom bases, illustration modes
  with job defaults and label overrides, and 40 presets with their source, rating
  system and conditions. The rating system prints as a tag. The maker and other
  provenance are `I_DETAIL_NOT_PRINTED` diagnostics. Preset values are transcriptions, not a design reference.
  Bases are drawn from below, and labels carry no view caption.
  A symbol beside a base view has pin numbers where they cost no value and little size;
  otherwise `I_DETAIL_NOT_PRINTED` at `illustration` says why.
  Captions put a qualifier in the subscript: `P_{a,tot}`, `I_{a,peak}`, `I_{a,av}`, `I_{k,av}` and `I_{k,peak}`.
- Vacuum tubes: the base view prints heater and filament pins in ochre. For a
  printer that has only black, set `heater_pins` to `black` in the job's
  `vacuum_tube` object.
- Vacuum tubes: UX5, UX6, UX7, Magnoval, Decal, Duodecar and E8-10 bases, with
  dimensions from dated maker handbooks. A job cannot give its own base the name
  or designation of any standard base, in any letter case.
- Vacuum tubes: thyratrons take `average_anode_current` and `peak_anode_current`
  as well as the cathode currents. The example job adds a 5869.
- Vacuum tubes: in conditions, `V`, `I`, `P` and `R` of an electrode (`a`, `k`,
  `g`, `g1` to `g5`) print with a subscript.
- Vacuum tubes: the UX4 base is drawn to the dimensions of an RCA handbook.
- `capabilities()["vacuum_tubes"]` publishes the pinout rules: electrode names
  and symbols, section kinds, the electrodes, section combinations and section
  letters of each subtype, and heating pins.
- `capabilities()` gives each standard tube base a `terminal_map`: view, outline,
  orientation mark and terminal positions, as drawn.
- Standard tube bases accept optional top caps: a pinout names `cap`, and `cap2`
  for a second one. The terminal map lists them as `external`.
- One field contract, published through `capabilities()`, states which fields,
  units, packages and terminal roles apply to each component type.
- JFET, IGBT and MOSFET labels print their headline ratings when there is room.
  A supplied value that a label does not show gives `W_FIELD_NOT_PRINTED`.
- `info` diagnostics.
- LED packages: 3, 8 and 10 mm round, 5 mm flat top and 2 × 5 mm rectangular.

### Fixed

- Resistances in milliohms no longer raise an exception, and extreme exponents
  are rejected at once.
- Trimmer and variable capacitors print a nominal value that has no exact code.
- Unrecognised terminal names print with a warning.
  Long names shrink; one that still does not fit is left off with a warning.
- The LED cathode cues follow the pinout for `K` or `C`, in either case.
- The strokes of a vacuum-tube symbol are joined at every corner.
- The resistor symbol outline is closed at every corner.
- A resistor title with a tolerance tag closes its gap before it is rejected as
  too wide, so 470 mΩ ±10 % in a MELF body fits L7144.

### Changed

- Package artwork: distinctive transistor outlines (TO-92 flat face, TO-264 edge
  recesses, SOT moulding), aligned terminal captions, axial diodes with sourced
  proportions and inset cathode bands, MELF end caps from maker drawings, and
  polarity cues that follow the pinout.
- Resistor colour bands use muted material colours, and the tolerance band is
  1.5 times as wide as the others (IEC 60062).
- Transistor and thyristor drawings of in-line packages always have the body
  left and the leads right. TO-205 and TO-206 cans turn, without mirroring, so
  that their main terminals are in the same order as in the symbol.
- Gold and silver bands follow the curve of the body, and all bands stand clear
  of the body ends.
- `5MM ROUND T/H` is now `LED-5MM` and prints as "5 mm T-1¾". The old name is
  still accepted.
- Labels with too many ratings drop the least important ones with a warning
  instead of failing. Identification is never dropped.

## 0.5.0 — 2026-12-02

- Add standalone package and schematic symbol discovery and SVG artwork, with
  reference and configured rendering, fit scaling and selected physical
  projections. A browser helper produces PNG derivatives.
- Switch the current PARTS release to PolyForm Shield 1.0.0 with alternative
  commercial licensing by written agreement. Preserve historical MIT grants
  and upstream notices.
- Move public regression inputs to `config/fixtures/`. Existing schema-v1 job
  files and the existing job API remain supported.
- Accept washer and nut dimensional overrides that fit the drawing geometry
  beyond the former tolerance bounds, and shorter ASME half-dog points that fit.
  Representative dimensions, default artwork, and existing thread coverage
  and nut insert-height rules are preserved. Validation does not establish
  manufacturing-standard conformity.

## 0.4.0 — 2026-12-01

Interactive API and rendering capabilities. The CLI, job schema, artwork and
component data are unchanged; all 100 regression plan digests are identical.
See [the API reference](docs/api.md) and [release notes](docs/release-v0.4.0.md).

- Public `src/api.py`: collect-all validation of jobs and labels with
  structured diagnostics (stable codes, severity, stage, path, label index),
  structured warnings, and public job and label planning.
- Selective rendering: single-label and selected-sheet planning and PDFs,
  in-memory PDF bytes, opt-in reproducible output without changing
  `reportlab.rl_config`, and optional progress callbacks.
- `capabilities()`: versioned JSON description of kinds, packages and
  aliases, layouts, units, conditional rules and fastener standards, read from
  the schema and engine registries. Package applicability and supported
  fastener lengths are reported as unknown; integrated circuits are reported
  as schema-defined but unsupported.

## 0.3.0 — 2026-11-30

Mechanical fastener library and workshop label set. The mechanical workshop
labels have not yet been physically printed, so this release makes no physical
print acceptance claim. See the [roadmap](docs/TODO.md).

- Generic metric and Unified inch hardware plus selected ISO, Australian and
  ASME product profiles for screws, bolts, set screws, nuts and plain washers.
- Bounded fastener geometry fitting, structural catalogue checks and a
  committed 100-plan regression baseline.
- Form-specific catalogue rows, consolidated classification rules and
  explicit evidence-backed standard edition defaults.
- Accepted dimension corrections (WP-05j), including corrected ASME Style NU
  1/4-inch nuts, and thread rendering (WP-05k). 36 curated plans changed
  intentionally across nine mechanical jobs and the baseline was regenerated.
- Typed family label ownership and shared validation and formatting boundaries.
- 403-label workshop fastener library in the v0.3.0 source tree (A4 Avery L7144),
  including supplier-identified items and zinc-plated stock. The Core
  Electronics washer is labelled with unspecified zinc plating.
- Current documentation consolidated by subject. See the
  [mechanical contract](docs/mechanical-fasteners.md) and
  [engineering references](docs/data-validation.md).

Standards evidence gaps and unsupported component families remain documented
backlog items in the [roadmap](docs/TODO.md).

## 0.2.0 — 2026-11-28

Consolidated, screen-verified electrical baseline. Physical print commissioning
(`WP-04b`) is outstanding, so this release makes no physical print acceptance
claim. See the [roadmap](docs/TODO.md).

- Typed schema-v1 jobs with whole-job validation, preflight, immutable render
  plans, and PDF replay.
- Family-owned presentation, symbols, and package illustrations for resistors,
  capacitors, diodes and LEDs, transistors, and thyristors, dispatched through
  `FAMILY_HANDLERS`.
- Typed package catalogue with parametric geometry. Capacitor dimensions are
  printed only when the job specifies them; catalogue defaults remain nominal
  drawing sizes.
- Minimum-only BJT gain is shown as `h_FE ≥ min`.
- Calibration sheets for the four supported layouts, review galleries, and
  deterministic render verification.
- Workshop and example jobs reviewed against supplier data. Open item:
  `RC5490` dielectric and temperature rating are unconfirmed.

The historical renderer remains available at tag `legacy-renderer-baseline`.

## 0.1.1 — 2025-12-27

- Updated the example output PDF.

## 0.1.0 — 2025-12-27

- Initial documented release of the original renderer.
