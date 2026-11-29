# PARTS Mechanical Fastener Architecture (WP-05a)

Status: WP-05d.2 metric nuts (§15) implemented for owner acceptance.
Architecture accepted with amendments (§10); WP-05b proof slice
accepted; WP-05b.1 refinement implemented for owner acceptance (§12). Where
§2–§11 differ from §12, §12 is the current contract.

Revised: 28 November 2026

Baseline: v0.2.0 at `bebfafe` (686 tests, eight CI jobs green).

This document is the mechanical fastener specification. §1 records the
agreed requirements, §2–§9 the architecture proposed in WP-05a, §10 the owner
decisions and amendments, which take precedence over §2–§9, and §11 the WP-05b
implementation record, and §12 the WP-05b.1 refinement contract. `SPEC.md` §2 and `ARCHITECTURE.md` §5 refer here.

**Data status.** The dimensional data in use is recorded in §11.3 and
`docs/data-validation.md`. Other numbers in §2–§9 are layout estimates
derived from PARTS geometry.

## 1. Agreed functional requirements

### 1.1 Scope

- First: machine screws and bolts, set screws, nuts, washers.
- Later: standoffs, heat-set and other threaded inserts, rivnuts, other
  hardware.

### 1.2 Identification

- Title precedence: MPN, then SPN, then intrinsic identity (for example
  `M4×12`, or `M4` for a nut).
- When a part number occupies the title, the intrinsic identity appears in the
  specification block.
- Material, finish, property class, standard (with edition), manufacturer and
  supplier are shown where known.
- A washer's primary identity is its nominal compatible fastener size.
- Threaded components always show pitch, in mm or as TPI to match the thread
  family.

### 1.3 Threads and standards

- First: ISO metric coarse and fine. Extension path: UNC/UNF, then UNEF,
  Whitworth, BSF, NPT, BSP and others.
- The nominal designation is independent of physical geometry. A nominal pipe
  size is never assumed to be the major diameter.
- ISO and Australian standards first, then ASME and others.
- A product standard, thread designation and nominal length resolve the
  geometry. Explicit overrides and components with no known standard are
  supported.
- Every dimension records its provenance: explicit, standard-derived,
  calculated, illustrative or unknown. Illustrative dimensions are never
  printed as specifications.
- An equivalence between standards is recorded only with evidence and does not
  duplicate tables. The selected standard identity and edition are retained.
  ISO, AS, DIN and other standards are never assumed interchangeable.

### 1.4 Label and illustration

- Existing typography, visual language and drawing infrastructure.
- Top-aligned text block at its content height. The full-width region below
  it holds a horizontal side profile. Elongated parts share a right-hand tip
  datum. An optional head/end view sits immediately left of the profile where
  the whole composition fits, and the side profile takes precedence.
- All four layouts, with Avery L7144 as the governing case. Typical lengths
  are 4–70 mm.
- Consistent nominal physical scale with proportional length, diameter and
  head geometry. Uniform reduction to fit, with an unobtrusive scale mark when
  reduced. Standard-specific length conventions are kept, for example
  countersunk heads (overall length) versus conventional heads (under-head
  length). Thread detail is simplified at small sizes but stays recognisable.
- Material and finish are independent. Shared restrained appearance profiles:
  black oxide, clear zinc, yellow zinc, stainless, plain steel, brass, nylon.
  Colour reinforces identification and the text remains authoritative.
- Illustrations are composed from reusable foundations (heads, drives,
  threaded and plain shanks, points, nut bodies, washer bodies). Standards
  select and parameterise these foundations and own no drawing code.

## 2. Architecture compatibility assessment

| Area | Current state | Blocks mechanical? | Smallest extension |
|---|---|---|---|
| Schema (`parts-job-v1.schema.json`) | `kind` enum and per-kind spec defs; `label_common.package` is the electrical package reference | Yes, the kind is not admitted | Add a `fastener` kind with its own exact spec def. Schema v1 stays additive; no version bump is needed because existing jobs are unchanged |
| Decode (`config/models.py`) | `_decode_label` hard-codes four kinds, applies electrical pinout defaults, and resolves symbols | Yes | Branch at the top of `_decode_label` to `families/fastener/decode.py` before any pinout or package work. `fastener_label_t(label_base_t)` leaves `package_instance`, `pinout` and `symbol` at their defaults (`None`, `()`, approved no-symbol) |
| `label_base_t.part_number` | One field | No | Add `supplier_part_number` to the fastener spec rather than to the base (the base stays unchanged for electrical families) |
| Registry (`families/registry.py`) | Dispatch on `kind` | No | Register `fastener` |
| Family handler protocol | `present`, `layout_for`, `compose_illustrations` | No | Reused unchanged |
| `label_content_t` | Title, secondary text, ≤6 specification lines; symbol and package are optional | No | Reused. `secondary_text` carries the identity row (`ISO 4762  12.9`) |
| **Planner (`preflight._plan_label`)** | Always a left text column and a right illustration column (`text_width_fraction`) | **Yes, the only genuine planner blocker** | Add `arrangement` to `family_layout_t`: `COLUMNS` (default, existing) or `STACKED(text_height_fraction)`. `_plan_label` derives two rectangles from it. Electrical families are unaffected because the default reproduces the current rectangles exactly |
| `label_text.compose_detailed_text` | Takes any rectangle; four-row minimum | No | Reused in the upper region. The four-row slot rule must be relaxed for `STACKED` (see §6.2) as a parameter, not a fork |
| Primitives, plan, replay | Closed primitive union, bounds validation | No | Reused unchanged. Threads, chamfers and drive recesses use existing paths and polylines |
| Packages subsystem | Electrical package definitions, topology, terminals | Not applicable | **Not reused** for fastener geometry: terminal topology is meaningless here. Fastener geometry gets its own narrow typed records under `src/mechanical` |
| Materials (`packages/materials.py`) | Shared colour constants | No | Add finish colours alongside the existing ones. Appearance profiles live in the mechanical module |
| Galleries and tests | `tools.generate_review_galleries`, full-job CLI tests over shipped jobs | No | Add a fastener section and coverage job; the CLI test picks shipped jobs up automatically |

Conclusion: one planner extension (stacked arrangement) plus additive schema
and decode branches. There is no replay, primitive, plan-model or electrical
family change, and no parallel engine.

## 3. Proposed module structure

```text
src/
  mechanical/                  # standards data and geometry; no presentation
    threads/
      models.py                # thread_family_t, thread_designation_t, thread_geometry_t
      catalogue.py             # ISO metric coarse/fine series (sourced data)
      parse.py                 # "M4", "M4x0.5", later "1/4-20 UNC"
    standards/
      models.py                # standard_identity_t, product_standard_t, dimension rules
      catalogue.py             # registered product standards and equivalences
      iso_4762.py              # table data only, with source citations
    resolution.py              # designation + standard + length -> resolved_fastener_geometry_t
    provenance.py              # provenance_t enum, sourced_dimension_t
    appearance.py              # material/finish -> appearance profile
    composers/                 # pure geometry foundations
      heads.py                 # socket cap, hex, pan, button, countersunk (profile + end view)
      drives.py                # hex socket, Phillips, slot, Torx (end view and side hint)
      shanks.py                # threaded and plain shank, simplified thread at small scale
      points.py                # chamfered, flat, cone, dog, cup
      nuts.py, washers.py      # WP-05c+
      assembly.py              # side-profile assembly on the tip datum
  families/
    fastener/
      models.py                # fastener_spec_t (typed, exact)
      decode.py                # raw spec -> fastener_spec_t (configuration boundary)
      handler.py               # FAMILY_HANDLERS entry; layout and illustration request
      presentation.py          # title precedence and specification lines
```

Dependency direction matches `ARCHITECTURE.md` §3. `mechanical/` depends only
on domain records, `drawing.primitives` and `planning.geometry`, never on
families, presentation or canvas. `families/fastener` depends on
`mechanical/` the way electrical families depend on `packages/`.

## 4. Proposed configuration schema

`kind: "fastener"`; `subtype` is one of `socket_cap_screw` (WP-05b),
`hex_bolt`, `hex_screw`, `set_screw`, `pan_screw`, `button_screw`,
`countersunk_screw`, `hex_nut`, `flat_washer`, `spring_washer` (later
work packages). The spec is exact (`additionalProperties: false`).

| Field | Required | Meaning |
|---|---|---|
| `thread` | yes (threaded) | Designation string, parsed once. `M4` = coarse; `M4x0.5` = fine |
| `length` | yes (screws) | Nominal length quantity (`12 mm`) under the standard's convention |
| `standard` | no | `{ "id": "ISO 4762", "edition": "2004" }`; edition optional, defaults to the catalogue's registered edition |
| `property_class` | no | `8.8`, `10.9`, `12.9`, `A2-70`, `A4-80`; validated against the material |
| `material` | no | `steel`, `alloy_steel`, `stainless_a2`, `stainless_a4`, `brass`, `nylon` |
| `finish` | no | `plain`, `black_oxide`, `zinc_clear`, `zinc_yellow` |
| `drive` | no | Defaults from the standard (`hex_socket` for ISO 4762) |
| `dimensions` | no | Explicit overrides in mm: `head_diameter`, `head_height`, `drive_size`, `thread_length`, … |
| `manufacturer` | no | Free text |
| `supplier` | no | Free text |
| `supplier_part_number` | no | SPN, used as the title when there is no MPN |

`part_number` (existing common field) is the MPN.

A nominal size with no thread uses a separate `nominal_size` field, for
example on washers, where the primary identity is compatible fastener size:
`"nominal_size": "M4"`.

Representative examples:

```json
{
  "kind": "fastener",
  "subtype": "socket_cap_screw",
  "spec": {
    "thread": "M4",
    "length": "12 mm",
    "standard": {"id": "ISO 4762"},
    "property_class": "12.9",
    "material": "alloy_steel",
    "finish": "black_oxide"
  }
}
```

```json
{
  "kind": "fastener",
  "subtype": "socket_cap_screw",
  "part_number": "91292A113",
  "spec": {
    "thread": "M3",
    "length": "10 mm",
    "standard": {"id": "ISO 4762"},
    "property_class": "A2-70",
    "material": "stainless_a2",
    "manufacturer": "Example Mfr",
    "supplier": "Example Supplier",
    "supplier_part_number": "SCS-M3-10-A2"
  }
}
```

```json
{
  "kind": "fastener",
  "subtype": "socket_cap_screw",
  "spec": {
    "thread": "M5x0.5",
    "length": "60 mm",
    "material": "steel",
    "finish": "zinc_clear",
    "dimensions": {"head_diameter": "8.5 mm", "head_height": "5 mm", "thread_length": "22 mm"}
  }
}
```

The third example has no standard, so every dimension it uses is either
explicit or illustrative. Part numbers and names in the examples are
placeholders.

Validation (configuration boundary, before preflight):

- Unknown subtype, material, finish, drive or standard fails.
- The thread must parse and exist in its family series. A pitch must be
  registered for that diameter.
- `length` must lie within the standard's registered range for that diameter,
  unless the standard is absent.
- The property class must be compatible with the material (ISO 898-1 classes
  with carbon/alloy steel; ISO 3506-1 classes with stainless).
- Override dimensions must be positive. Geometric consistency checks include
  head diameter greater than thread major diameter and thread length no
  greater than length.
- An override that contradicts a standard-derived value is allowed (with
  explicit provenance), but the label does not then claim the standard
  unqualified. See §5.3.

## 5. Thread and standards catalogue

### 5.1 Threads

```text
thread_family_t        id ("iso_metric"), pitch unit (mm | tpi), designation grammar,
                       source (ISO 261 sizes/pitches, ISO 68-1 basic profile)
thread_series_t        family, name ("coarse" | "fine"), {nominal_diameter -> pitches}
thread_designation_t   family, nominal size token, pitch, series, as written
thread_geometry_t      major diameter, pitch, basic profile parameters, provenance
```

Implemented as described in §17 (one `thread_designation_t` holding a
`nominal_size_t`, an exact pitch, the series, TPI and an optional Unified
class). The designation (`M4`, `1/4-20 UNC`, later `G 1/2`) and the geometry are
separate records. For metric threads the major diameter is numerically the
nominal size. For pipe threads (later) it is looked up, never inferred. TPI
families store pitch as threads per inch, and pitch in mm is a calculated
value.

### 5.2 Product standards

```text
standard_identity_t    body ("ISO" | "AS" | "DIN" | "ASME"), number, part, edition, title
product_standard_t     identity, subtype, thread families permitted, head/drive/point profile ids,
                       length convention (under_head | overall), size range,
                       dimension table ref, conditional rules, source citation
dimension_table_t      rows keyed by nominal diameter: named dimensions -> sourced_dimension_t,
                       with tolerance or min/max where the source gives them
length_rule_t          preferred lengths per diameter; thread-length rule
                       (e.g. fully threaded below a length limit, else a tabulated b)
standard_equivalence_t (standard A, standard B, scope, evidence citation, verified_by, date)
standard_alias_t       spelling -> one identity (e.g. "ISO4762" -> ISO 4762)
```

Conditional rules (for example, full thread when the length is below a
tabulated limit) are typed records evaluated by `resolution.py`, not code
inside the table.

An equivalence lets AS 1420 *resolve through* ISO 4762 tables only when an
evidence record exists. The label still shows the standard the job selected,
with its edition. With no evidence record, AS 1420 needs its own table or
fails as unsupported.

### 5.3 Provenance

```text
provenance_t = explicit | standard_derived | calculated | illustrative | unknown
sourced_dimension_t(value_mm, provenance, source_ref | None)
```

Resolution order for each named dimension:

1. A job override gives `explicit`.
2. A table value from the selected standard (or a verified equivalent) gives
   `standard_derived`, with a source reference.
3. A value derived from 1–2 by a documented formula (for example a thread
   length from a rule) gives `calculated`.
4. A drawing-only proportion from the geometry profile gives `illustrative`.
5. Otherwise `unknown`. A required drawing dimension that is unknown makes
   the illustration use illustrative proportions.

Policy:

- Presentation may print only `explicit`, `standard_derived` and `calculated`
  values. It never prints `illustrative` or `unknown` values.
- A label claims a standard only when the dimensions it draws are not
  contradicted by explicit overrides. Otherwise the identity row shows the
  standard as a reference (`ref. ISO 4762`). The owner decides the wording
  (§10, D7).
- Catalogue tests assert that every `standard_derived` value has a source
  reference and that no table row is shared across standards without an
  equivalence record.

## 6. Mechanical layout and scaling contract

### 6.1 Regions

`family_layout_t(1.0, stacked_illustration_floor=…)` (§12.2; the original
fixed `text_height_fraction` is superseded):

```text
+-------------------------------------------+
| title                     (identity row)  |  upper text region
| spec · spec                               |
|-------------------------------------------|
| [end view]   ====side profile=========>|  |  lower illustration region
+-------------------------------------------+       tip datum ^
```

- Text is in the upper region at the full usable width, using the existing
  `compose_detailed_text` with nominal sizes and the role-wise reduction rules.
- The illustration region spans the full usable width with
  `ILLUSTRATION_CLEARANCE × k` margins.
- The tip datum is the right edge of the illustration region minus a fixed
  clearance. Every elongated part's tip (the thread end) lies on it.
- The end view sits immediately left of the side profile (§12.3). The side
  profile always takes precedence.

### 6.2 L7144 budget (derived from PARTS geometry, not sourced)

The cell is 38.1 × 21.2 mm (108 × 60.1 pt). The usable width is about
100.8 pt (35.6 mm).

At nominal sizes, title (9 pt, 1.2 advance) + identity row (5.4 pt, 1.5) +
divider + two specification lines (5.4 pt, 1.25) need about 33 pt. That
leaves about 24 pt (8.5 mm) of illustration height after clearances. Current
electrical labels allow up to six specification lines; a stacked L7144 label
cannot. The proposal: STACKED labels allow at most **three** specification
lines on L7144, and more on larger layouts where `k` and the cell height
permit. Lines that do not fit fail preflight, per the no-truncation rule.
Specification lines may combine short fields (`12.9 · Black oxide`). The
four-row minimum (`SPEC.md` §6) becomes a parameter that is set to the actual
row count for STACKED.

### 6.3 Scale

- Each layout has one **nominal drawing scale** `s_nom` (mm on label per mm
  of part), fixed per layout so that labels in a drawer compare visually.
- Per label: `s = min(s_nom, fit_width, fit_height)`, where the fit terms
  come from the full side-profile envelope (overall length including head,
  and maximum head diameter) against the illustration region.
- The whole assembly is scaled uniformly, including head, shank, drive and
  end view, so proportions are preserved.
- When `s < s_nom`, a small scale mark is drawn in the illustration region,
  at specification-line colour and size × 0.8. The proposed form is `1:2`,
  showing the percentage of actual size, e.g. `40%` (D3, §12.3).
- Proposed `s_nom` for L7144 is 1:2 (0.5). M6×70 with an ISO 4762 head is
  about 76 mm overall, so it would reduce to about 0.44 and show the mark.
  M3×10 at 0.5 is about 6.5 × 2.75 mm, which stays legible. *Head dimensions
  used in this estimate are unverified approximations.* Larger layouts use
  `s_nom × k`. The owner chooses whether 1:1 is used where it fits (D2).
- The nominal length follows the standard's length convention, which the
  standard record declares. The illustration always draws true overall
  geometry, so a countersunk and a cap screw of the same nominal length
  correctly differ in drawn extent.
- A minimum drawn feature size of about 0.25 mm (`k`-scaled) sets the thread
  simplification level: full V-profile, then crest/root lines, then a
  cross-hatched thread band. The choice is made by the shank composer from
  the drawn pitch, never by the standard.

## 7. Geometry composition strategy

Each foundation is a pure function of a narrow typed record and an anchor,
like the existing `packages/helpers` level, and returns primitives:

| Foundation | Input record | Output |
|---|---|---|
| Head profile | `head_profile_t` (kind, diameter, height, chamfer/radius) | side-profile outline, optional end-view outline |
| Drive | `drive_t` (kind, size, depth) | end-view recess; optional hidden-line hint in side view |
| Threaded shank | major/minor diameter, pitch, thread length, simplification level | outline plus thread marks |
| Plain shank | diameter, length | outline |
| Point/end | `point_t` (chamfered, flat, cone, dog, cup) | tip outline at the datum |
| Nut body | across-flats, height, chamfer | side and end views (later) |
| Washer body | inner/outer diameter, thickness | side and end views (later) |

`assembly.py` lays the shank and point back from the tip datum and puts the
head at the left end. It applies the uniform scale and appearance, and
validates bounds. A product standard contributes only parameter values and
profile IDs. ISO 4762 is the record `(head=socket_cap, drive=hex_socket,
point=chamfered, length=under_head, table=…)`; it owns no drawing code.

Appearance profiles (`mechanical/appearance.py`) map `(material, finish)` to
body fill, edge and highlight colours. Finish takes precedence over base
material where it is opaque: black oxide and zinc on steel are finish
colours, while stainless, brass and nylon show the material. New constants go
into `packages/materials.py` so there is one shared palette. Gradients reuse
the existing bounded linear gradient primitive. Profiles are restrained and
desaturated, in line with `visual-design.md` §6.

## 8. Standards data source assessment

| Source | Content | Reuse limitation |
|---|---|---|
| ISO 4762 (current edition believed to be 2004; *verify*) | Normative socket head cap screw dimensions | Copyrighted. Individual dimensional facts may be recorded with citation; do not reproduce tables or figures verbatim. Needs an owner-held copy |
| AS 1420 (ISO metric hexagon socket head cap screws; edition and current or withdrawn status *to verify*) | Australian equivalent | Standards Australia copyright. Equivalence to ISO 4762 must be confirmed from the AS text itself |
| ISO 261 / ISO 262 / ISO 68-1 / ISO 965-1 | Metric sizes and pitches, basic profile, tolerances | Copyrighted. Coarse pitches for M3–M6 are widely republished but still need a cited check |
| ISO 898-1, ISO 3506-1 | Property classes (steel, stainless) | Class names are identifiers, not dimensions, so low risk |
| Manufacturer and distributor catalogues (for example Bossard, Würth, Fastenal, Unbrako technical pages) | Republished ISO 4762 tables | Secondary sources, which may round values or mix editions. Acceptable as provenance `standard_derived` only with the citation, page and the edition they state. Two independent agreeing sources are preferred where the primary standard is unavailable |
| Supplier listings (for example Jaycar, Bunnings, McMaster-Carr) | Part numbers, material, finish | Identity and attributes only, not dimensions (consistent with `data-validation.md` practice) |
| ASME B18.3 (later) | Inch socket screws | Copyrighted. Same policy |

Recommendation: add `docs/data-validation.md` entries for each table row.
Each entry gives the source, edition, page, the person who checked it and the
date. CI checks only structural rules; the numeric values are verified by
people.

## 9. WP-05b proof-slice plan

Goal: prove the architecture end to end with ISO 4762 socket head cap screws
M3–M6 on all four layouts.

1. **Planner extension.** Add `arrangement` to `family_layout_t` and the
   stacked rectangles to `_plan_label`. Parameterise the row minimum. The
   test is that every electrical shipped job produces a byte-identical plan
   before and after (plan equality test over existing fixtures).
2. **Schema and decode.** Add the `fastener` kind and the
   `socket_cap_screw` spec def. Add `families/fastener/models.py` and
   `decode.py`, with exact validation as in §4. Negative tests cover each
   rule.
3. **Threads.** Add the ISO metric coarse and fine series for M3–M6 only,
   with citations, and a parser with tests (`M4`, `M4x0.5`, invalid pitch).
4. **Standards and resolution.** Add the ISO 4762 identity and table rows
   M3–M6 (dk, k, s, t, b, length range), filled only from verified sources
   (§8). Add AS 1420 as an equivalence record only if verified; otherwise its
   own entry is declared unsupported. Add `resolution.py` with provenance.
   Tests cover precedence, overrides, out-of-range lengths and the
   no-printing of illustrative values.
5. **Foundations.** Add the socket-cap head, the hex-socket drive (end view),
   the threaded and plain shank with three simplification levels, a
   chamfered point and assembly on the tip datum. Bounds tests cover every
   size, length and layout.
6. **Appearance.** Add profiles for black oxide, clear and yellow zinc,
   stainless, plain steel, brass and nylon, with a swatch gallery.
7. **Presentation.** Implement the title precedence MPN → SPN → `M4×12`.
   The identity row is `ISO 4762  12.9`; the specification lines carry
   pitch, material/finish and manufacturer/supplier. Unit tests cover each
   precedence case.
8. **Jobs and gallery.** Add `config/examples/fasteners_iso4762.json`
   covering M3/M4/M5/M6, lengths 6–70 mm (including reduced-scale cases),
   each finish, 8.8/10.9/12.9/A2-70, explicit and standard-derived, with and
   without MPN/SPN, and frozen fixtures for each layout. Add a fastener
   section to `tools.generate_review_galleries`.
9. **Verification.** Run the full suite, Ruff, mypy, `git diff --check` and
   the CLI over all shipped jobs. Review the gallery enlarged and at print
   scale on L7144 first, and then do owner visual acceptance.

Out of scope for WP-05b: nuts, washers, set screws and other heads; inch
threads; end view on L7144 if it does not fit; any electrical family change.

## 10. Owner decisions and amendments (accepted at `d1670e3`)

These take precedence over §2–§9 wherever they differ.

| ID | Decision |
|---|---|
| D1 | One `fastener` kind with typed subtypes |
| D2 | One nominal physical scale, 1:2, on every layout; it is **not** multiplied by `k`. Reduce uniformly to fit. Subject to visual acceptance |
| D3 | When reduced below nominal, show a compact percentage of actual size (`40%`) |
| D4 | Target three specification lines on L7144. There is no hard limit, and supplied identification is never omitted; the established fitting and legibility rules apply |
| D5 | Use an owner-held standard if available; otherwise use corroborated reliable technical catalogues. Record the source, edition, meaning of each dimension and its limitations |
| D6 | AS 1420-2008 resolves through the ISO 4762:2004 geometry profile on the evidence of identical adoption (AS 1420-2008 preface) |
| D7 | Reject contradictions of verified standard constraints with actionable errors. A difference from a nominal or reference dimension is not nonconformance. Non-standard parts are allowed without a standards claim |
| D8 | Infer material from property class only where unambiguous, and keep provenance. Never infer the exact alloy or the finish |
| D9 | Store editions; omit edition years from labels by default |
| D10 | The side profile takes precedence; an end view appears only if it fits without reducing the side profile's scale |

Additional amendments:

- Mechanical appearance does not depend on `src/packages`; finishes live in
  `src/mechanical/appearance.py`.
- Thread coverage is explicit: fully threaded, partially threaded or
  unspecified. The actual threaded length is distinct from the reference
  thread length `b` of a standard.
- Dimensional data keeps its meaning: nominal, basic, minimum, maximum or
  reference.
- A value calculated from illustrative inputs stays illustrative for
  presentation.
- ISO 4762:2004 is a coarse-pitch standard, so fine pitch with ISO 4762 or
  AS 1420 is rejected.
- Electrical configuration properties are rejected on mechanical labels.
- Designation row: the standard identifier (if selected) followed by the
  component designation, for example `ISO 4762 Socket Head Cap Screw` or
  `AS 1420 Socket Head Cap Screw`; with no standard, only `Socket Head Cap
  Screw`. The standard is not repeated in the specification block. The
  standard identity, edition and subtype stay separate structured data and
  are combined only in presentation. With equivalent standards, the selected
  identifier is the one printed.
- Modules are introduced only when implemented functionality requires them.

## 11. WP-05b implementation record

### 11.1 Delivered

- `src/mechanical/threads.py`: ISO metric M3–M6 coarse and first-choice fine
  pitches; designation and geometry are separate; internal D1 and external
  d3 reference minor diameters (§12.1).
- `src/mechanical/standards.py`: standard identities with editions, the
  ISO 4762:2004 geometry profile (coarse only, under-head length), dimension
  meanings and sources, and an AS 1420-2008 equivalence record.
- `src/mechanical/resolution.py`: provenance, thread coverage, override
  precedence and limit validation.
- `src/mechanical/appearance.py`: independent material and finish enums
  and shared finish profiles.
- `src/mechanical/side_profile.py`: head, hex-socket end view, plain and
  threaded shank (V silhouette at legible drawn pitch, otherwise simplified
  crest lines), chamfered point, tip datum, uniform 1:2 scale, reduction and
  percentage mark.
- `src/families/fastener/`: typed spec, decoding, presentation and handler.
- Planner: `family_layout_t.stacked_illustration_floor` selects the stacked
  arrangement (§12.2). The default column arrangement is unchanged and the
  shipped electrical job/layout plans are identical to v0.2.0.
- Schema: a closed `fastener` label branch with no `package`, `pinout`,
  `symbol` or electrical spec fields.
- `config/examples/fasteners_iso4762.json` and `out/review/fasteners.pdf`
  (the example on every layout).

### 11.2 Layout result

- (Superseded by §12.2: the text region is content-dependent.) The stacked
  text region was 0.71 of the cell height. On L7144 up to three
  specification lines fit at nominal size. A wider line, such as a long
  manufacturer and supplier line, reduces the specification role only
  (5.4 → 5.0 pt in the example) with a `W_TEXT_REDUCED` warning. Larger
  layouts need no reduction.
- At 1:2, screws up to about 66 mm overall fit L7144. The M6×70
  non-standard example reduces to `40 %`.
- (Superseded by §12.3.) The end view appeared on every unreduced example
  and was dropped when reduced.

### 11.3 Dimensional data in use

ISO 4762:2004, plain head, M3/M4/M5/M6:

| Dimension | Meaning | M3 | M4 | M5 | M6 |
|---|---|---|---|---|---|
| dk | maximum | 5.5 | 7 | 8.5 | 10 |
| k | maximum | 3 | 4 | 5 | 6 |
| s | nominal | 2.5 | 3 | 4 | 5 |
| t | minimum | 1.3 | 2 | 2.5 | 3 |
| b | reference | 18 | 20 | 22 | 24 |

These values are corroborated by fasten.it (DIN EN ISO 4762, 06-2004),
torqbolt.com and whole-spec.com, which agree. No owner-held copy of the
standard was available.

**Not encoded:** the nominal length range per size and the length limit for
full threading. No reliable corroborated source was found, so neither length
range nor default thread coverage is validated or claimed. When coverage is
unspecified, the drawn thread length is illustrative (`min(l, b)`) and is
never printed.

ISO 261 pitches: coarse 0.5/0.7/0.8/1; fine 0.35/0.5/0.5/0.75. These are
corroborated by several thread charts.

### 11.4 Open for owner review

- Visual acceptance of the 1:2 nominal scale (accepted; on the larger
  layouts the drawings are proportionally smaller, D2).
- Thread rendering and the finish colours at print scale (physical print
  commissioning remains outstanding).
- Whether to source the ISO 4762 length range and full-thread limits from an
  owner-held standard so they can be validated.

## 12. WP-05b.1 refinement contract (current)

Baseline `f55d968`. Bounded corrections; nothing here adds a fastener form or
widens the diameter catalogue.

### 12.1 Geometry, provenance and identity

- **Thread geometry (M01).** ISO 724 basic profile, H = 0.866025 P. The
  internal basic minor diameter D1 = D − 1.082532 P (nuts, tapped holes) and
  the external design-profile minor diameter d3 = d − 1.226869 P (screws) are
  separate values (`thread_geometry_t`, selected by `thread_role_t`). Screw
  illustration uses d3. Both are reference geometry, not measured or
  toleranced dimensions. The earlier single D1 = D − 1.0825 P was an internal
  value wrongly used for screws.
- **Provenance (M02).** `resolved_dimension_t` carries `provenance`,
  `meaning`, `sources` and `basis`. Standard-derived values keep the
  standard meaning and source. `calculated_dimension` takes the weakest
  input provenance and the union of input sources, so an illustrative input
  never produces a printable value. A drawing guess seeded from reference b
  stays illustrative and keeps its source.
- **Socket (M03).** The hexagonal socket is validated against the head
  envelope: corner diameter 2s/√3 must be smaller than the head diameter and
  the depth smaller than the head height. Two printable values that
  contradict are rejected. An illustrative value always yields (a socket
  shrinks, or an illustrative head grows) and never causes a rejection.
- **Identity and resolution (M04, M05).** The selected standard is held once
  (`socket_cap_geometry_t.standard`, exposed as `fastener_spec_t.standard`);
  the resolved profile identity is `geometry.profile_id` and may be shared by
  equivalent standards. Geometry is resolved once at decode into the immutable
  `socket_cap_geometry_t` held by `fastener_spec_t.geometry`; presentation and
  illustration reuse it. No cache is involved.

### 12.2 Stacked layout (M07)

- The text block is top-aligned (title ink top one text clearance below the
  cell top, identical across labels) and sized to its content using the
  existing `compose_detailed_text` fitting, with unchanged typography,
  reduction rules and `W_TEXT_REDUCED` warnings.
- The illustration region takes all remaining height, less a 1 pt gap below
  the text ink. `stacked_illustration_floor` (0.29 for fasteners) reserves
  the minimum illustration share of the cell: text is reduced rather than
  encroach on it, which reproduces the former 71 % worst case.
- Column layouts, and so every electrical plan, are unchanged.

### 12.3 Illustration and presentation

- Unchanged: 1:2 nominal scale, uniform fit reduction, common right-hand tip
  datum, automatic detailed/simplified thread by physical drawn pitch
  (detailed at or above 1.2 pt), material and finish colours.
- The socket-depth hint line is removed from the side profile.
- The end view is placed immediately left of the head at one gap (2 pt × k).
  It is included only if it fits within the region without any reduction of
  the primary view, does not come within one gap of the scale mark and keeps
  the region clearances. A reduced or marked profile does not by itself
  exclude it.
- Formatting: `P = 0.7 mm`, `Thread Length = 22 mm`, `M5 × 0.5 × 20` (fine
  pitch is written, coarse is implied), scale mark `40%`. The designation keeps
  its standard prefix, e.g. `ISO 4762 Socket Head Cap Screw`. Overlong lines
  are handled by the existing role-wise reduction and warning, not truncated.

### 12.4 Standards

ISO lists a corrected version of ISO 4762:2004 dated 2024-08 (edition 4,
confirmed 2023; the EN adoption is titled "ISO 4762:2004, Corrected version
2024-08"). The listing marks it "(fr)", which suggests a French-text
correction, but this is not confirmed and the changed content has not been
seen. No change is made to the registered dimensional profile or the
AS 1420-2008 equivalence. Re-check both against a primary copy when one is
available. Preferred lengths are not encoded as limits.

## 13. WP-05c metric screw and bolt expansion (current)

Baseline `fdb80db`. This package adds five product standards, generic forms
and the M2–M12 thread catalogue. It does not add set screws, nuts, washers or
imperial threads.

### 13.1 Component forms

A component form (`src/mechanical/forms.py`) describes what the part is,
independently of any standard. A form records the subtype, designation, head
shape, drive, length convention, thread-coverage rule, the applicable
`spec.dimensions` overrides, and drawing-only proportions. A product
standard selects a form and supplies rows. A generic part (no `standard`)
uses the form alone, with illustrative proportions for anything not given.

| Subtype | Designation | Head | Drive | Length l | Coverage rule |
|---|---|---|---|---|---|
| `socket_cap_screw` | Socket Head Cap Screw | cylindrical | hexagon socket | under head | any |
| `button_head_screw` | Button Head Socket Screw | button (dome) | hexagon socket | under head | any |
| `flanged_button_head_screw` | Flanged Button Head Socket Screw | dome on collar | hexagon socket | under head | any |
| `countersunk_screw` | Countersunk Head Socket Screw | countersunk | hexagon socket | **overall** | any |
| `hex_bolt` | Hex Head Bolt | external hexagon | none | under head | partial |
| `hex_screw` | Hex Head Screw | external hexagon | none | under head | full |

- **Length.** The nominal l of a countersunk screw includes the head
  (top of head to tip). The under-head shank is l − k, and the thread length
  is bounded by l − k. The drawing's overall length is l for a countersunk
  screw and l + k for the other forms. A countersunk head must be shorter
  than l. A printable k ≥ l is rejected, and an illustrative k yields.
- **Coverage.** In ISO usage a hexagon head *bolt* (ISO 4014) is partially
  threaded and a hexagon head *screw* (ISO 4017) is threaded to the head.
  For those two subtypes the form supplies coverage when it is unspecified.
  An explicit contradiction is rejected with the other subtype named. The
  other forms accept any coverage. No length-dependent full-thread rule is
  encoded, because none is corroborated.
- **Thread length.** The actual thread length is explicit, or calculated for
  full coverage. A reference b only seeds an illustrative drawing guess, and
  is printed only when explicit.
- **Overrides.** `head_diameter`, `head_height`, `socket_size`,
  `socket_depth`, `flange_diameter`, `flange_thickness` and `across_flats`
  each apply only to forms that have that feature. Any other use is
  rejected.

### 13.2 Resolved geometry

`screw_geometry_t` (replacing `socket_cap_geometry_t`) is resolved once at
decode. It holds the form, thread, the selected standard, the thread
dimensions, l with its convention, a `head_geometry_t` and an optional
`drive_geometry_t`. A head carries only its own features:

- dk for cylindrical, button and countersunk heads;
- dc and c for the flanged collar;
- across flats s and across corners e for an external hexagon.

e is calculated as 2s/√3 from s, so it is printable when s is. The tabulated
grade A e is a minimum: it is recorded with that meaning and is not used to
draw. Fit rules follow §12.1. Two printable values that contradict are
rejected, and an illustrative value yields:

- the socket corner diameter must be less than dk;
- the socket depth must be less than k;
- the collar must be wider than the dome and thinner than k;
- across flats must exceed d.

Standard maxima and minima still reject contradicting explicit values. An
explicit `across_flats: 17 mm` on a generic M10 bolt (DIN size) is
legitimate; under ISO 4017 it exceeds the maximum of 16 and is rejected.

### 13.3 Geometry foundations

`src/mechanical/heads.py` holds one side-profile head and one end view per
head shape. The button and flanged button forms share the dome. The bolt and
screw share the hexagon, which is drawn across corners (height e, face edges
at ±e/4) with a corners-up hexagon end view. Every hexagon-socket head shares
the socket recess. The cylindrical head and its end view were moved there
unchanged. `side_profile.py` keeps the threaded and plain shank, chamfered
point, scale, reduction and end-view placement. It now takes the envelope
diameter and overall length from the resolved geometry.

Thread runout is not drawn. At 1:2 the incomplete thread (≈ 2P) is under
1 mm drawn and no form needs it. The thread end and point use the existing
chamfer. All socket-cap plans are byte-identical to `fdb80db`.

### 13.4 Catalogue and evidence

The threads are ISO 261 coarse pitches and listed fine pitches for M2, M2.5,
M3, M4, M5, M6, M8, M10 and M12. Fine pitches are catalogue entries
independent of product standards. All registered standards are coarse only.

| Standard | Edition | Rows | Encoded | Not encoded |
|---|---|---|---|---|
| ISO 4762 / AS 1420 | 2004 / 2008 | M2–M12 | dk, k max; s; t min; b ref | length ranges, full-thread limits |
| ISO 7380-1 | 2022 | M3–M12 | dk, k max; s; t min; b ref | full-thread length rule |
| ISO 7380-2 | 2022 | M3–M12 | dk, dc, c, k max; s; t min | b (single source) |
| ISO 10642 | 2004 | M3–M12 | dk theoretical max, k max; s; t min | b (single source); 2019/2026 tables |
| ISO 4014 / AS 1110.1 | 2011 / 2015 | M3–M12 | s max, k nominal, e min (A) | b (single source); M2, M2.5 |
| ISO 4017 / AS 1110.2 | 2014 / 2015 | M2–M12 | s max, k nominal, e min (A) | 2022 tables |

- A standard rejects a diameter outside its registered rows. The same
  diameter as a generic part is accepted.
- Preferred lengths are never constraints.
- Later editions exist: ISO 4014:2022, ISO 4017:2022, and ISO 10642:2019 and
  :2026. Their tables were not seen, so the registered editions are the ones
  whose tables are corroborated. Re-check against primary copies.
- The ISO 7380 2022 editions specify reduced loadability, marked with a
  leading zero (08.8, 010.9). Labels print the class as written in the job.
- **Property classes.** A class is rejected only where a corroborated list
  excludes it: ISO 7380-2:2022 (steel only) and ISO 10642:2004 (8.8, 10.9,
  12.9). The other lists conflict between sources and are not checked.
  Material is never inferred from geometry, and a standard does not check
  material without a class.
- Sources and limitations are listed in `data-validation.md`.

### 13.5 Presentation and examples

The secondary designation is standard-prefixed (`ISO 4014 Hex Head Bolt`,
`AS 1110.1 Hex Head Bolt`). Without a standard it is the component
designation alone. MPN/SPN precedence and specification formatting are
unchanged. Long designations on L7144 use the existing role-wise reduction
and `W_TEXT_REDUCED` warnings.

`config/examples/fasteners_metric.json` holds 17 labels across every form.
They cover M2–M12, fine pitch, all finishes, explicit and standard-derived
dimensions, full, partial and explicit thread lengths, and both AS adoptions.
`out/review/fasteners.pdf` shows both fastener jobs on all four layouts.

### 13.6 Regression manifest

`python -m tools.plan_digests` (see `development.md`) explains the 40/64
discrepancy. WP-04e compared the ten shipped electrical `config/` jobs on
four layouts (40 plans). The WP-05b v0.2.0 comparison also included the six
frozen `tests/fixtures/jobs` (64 plans). Both sets are retained. At this
package:

- all 64 electrical plans equal v0.2.0;
- all 68 `fdb80db` plans (adding the ISO 4762 example) are unchanged;
- the 4 metric-example plans are new.

### 13.7 Open for owner review

- Visual acceptance of the button dome, collar, countersunk cone and
  hexagon heads (screen-reviewed, including L7144). Physical print
  commissioning remains outstanding.
- Primary copies for the editions in §13.4, ISO 4014/7380/10642 b,
  full-thread length rules and property-class clauses.
- Whether hex-bolt/hex-screw coverage defaults should print
  ("Partially threaded" / "Fully threaded"); they currently do.

## 14. WP-05d.1 set screws and mechanical refinements

Baseline `c03e0aa`. No nuts, washers or imperial threads.

### 14.1 Scale quantisation

The nominal scale is 50 % and is unmarked. When the envelope does not fit, the
actual geometry scale is the largest multiple of 5 % not above the fit
(`quantised_percent`; a 1e-9 tolerance absorbs float noise only), reduced
further in 5 % steps until the mark `NN%` fits beside the profile at one gap.
The scale applies uniformly to the whole drawing on the unchanged right-hand
tip datum. The end view is decided after quantisation, so it is dropped rather
than shrinking the profile. A drawing needing less than 10 % raises
`ValueError` (no zero-scale drawing).

### 14.2 Presentation

Coverage that follows inherently from the form (hexagon bolt: partial; hexagon
screw and set screws: full) is not printed
(`screw_geometry_t.coverage_inherent`). An explicit `thread_coverage` and any
informative `Thread Length` are kept. Typography, material colours and the
standard-prefixed designation are unchanged.

### 14.3 Set screw forms

| Subtype | Standard | Point |
|---|---|---|
| `flat_point_set_screw` | ISO 4026 | flat, dp |
| `cone_point_set_screw` | ISO 4027 | cone, dt |
| `dog_point_set_screw` | ISO 4028 | dog, dp and length z |
| `cup_point_set_screw` | ISO 4029 | cup recess, dz |

All are headless hexagon socket forms (`head_shape_t.HEADLESS`, k = 0). The
nominal length l is overall, end to end including the point (`OVERALL`
convention, so shank = overall = l). Coverage is full by definition. Each form
selects a `point_shape_t`; generic parts (no standard) use the form with
illustrative proportions and the overrides `socket_size`, `socket_depth`,
`point_diameter` and, for the dog, `point_length`. Head overrides do not apply.

### 14.4 Point geometry foundation

`src/mechanical/points.py` is one reusable half-profile `(x from tip, radius)`
shared by all forms: flat and cup a 45° chamfer from the tip radius to the
crest; cone at the included angle; dog a cylinder of length z then a 45°
chamfer. The shank draws this profile in place of the headed screws' one-pitch
chamfer, which is unchanged for them. `point_geometry_t` holds the resolved tip
diameter, dog length, cone angle and extent. A point longer than the screw is
rejected when printable; an illustrative tip or dog yields. The end view is a
circle of the major diameter, a thread-root circle and the socket.

### 14.5 Evidence

Table 1 of ISO 4026, 4027, 4028 and 4029 (2003) was read from the iTeh
previews (text and rendered table) and agrees with fasteners.eu. Encoded: dp,
dt and dz maxima; s nominal; t minimum (short-screw case, the lower limit); dog
z long and short minima as references. Not encoded: the shaded short-length
region, which sets t, the 90°/120° cone angle and the short or long dog. The
drawing uses 90° for a cone unless the point would exceed half the length, then
120°, and a long dog when it fits within half the length, else a short dog.
Those dog lengths are illustrative (sources kept) and never printed. The 2003
editions were withdrawn 2026-02-18 and replaced by 2026 editions whose tables
were not seen (backlog in `TODO.md`). Registering the 2026 editions is for the
owner once tables are available.

### 14.6 Property classes

Set screws are not under tensile stress and take hardness classes (ISO 898-5,
ISO 3506-3). Table 2 of the four standards lists 45H (steel) and A1-12H,
A2-21H, A3-21H, A4-21H, A5-21H (stainless); ISO 898-5 does not provide 14H–33H
for hexagon socket set screws. The schema accepts those six. Tensile classes
(8.8 …) are rejected for set screws, and hardness classes for headed screws.
A1, A3 and A5 are valid classes but not modelled materials, so no material is
stated or inferred with them (unsupported coverage, not an invalid
configuration).

### 14.7 Regression manifest

All 64 electrical plans equal the baseline. Intentional mechanical changes:
the four `fasteners_metric.json` plans (inherent coverage lines removed from
hex bolt and screw labels) and the `fasteners_iso4762.json` AVERY_L7144 plan
(5-point scale quantisation). The four `fasteners_set_screws.json` plans are
new. `out/review/set-screws.pdf` compares all four point forms on all four
layouts, and `fasteners.pdf` includes the new example.

### 14.8 Open for owner review

- Visual acceptance of the four points, the cup cutaway and the end view.
- Primary 2026 editions, the shaded length region, and whether lengths the
  standard does not list (for example M12 × 6) should be rejected.
- Physical print commissioning remains outstanding.

## 15. WP-05d.2 metric nuts

Baseline `c45a4b6`. No washers, imperial threads or other forms.

### 15.1 Forms

| Subtype | Standard | Proportion | Locking | Class system |
|---|---|---|---|---|
| `hex_nut` | ISO 4032 / AS 1112.1 | regular (style 1) | none | nut |
| `high_hex_nut` | ISO 4033 (M5–M12) | high (style 2) | none | nut |
| `thin_hex_nut` | ISO 4035 | thin (style 0) | none | thin nut |
| `nylon_insert_lock_nut` | ISO 7040 (M3–M12) | regular | nylon insert | nut |
| `thin_nylon_insert_lock_nut` | ISO 10511 (M3–M12) | thin | nylon insert | thin nut |

`nut_form_t` (`forms.py`) is declarative: designation, `nut_proportion_t`,
`locking_t`, applicable overrides and illustrative proportions of d. Without
a standard, the form alone gives a generic part (fine pitch allowed; the
standards are coarse only, fine-pitch nut standards are backlog).

### 15.2 Configuration and resolution

A nut is identified by its thread. `length`, `thread_coverage` and
`thread_length` are rejected with their field path; `length` remains
required for screws (enforced at decode, since the schema no longer requires
it for every fastener). Overrides: `across_flats`, `nut_height` (overall
height: m, or h for an insert nut) and, for insert nuts, `insert_height` (the
collar above the wrenching hexagon). Screw overrides are rejected for nuts
and nut overrides for screws.

`resolve_nut` (`nuts.py`) produces one immutable `nut_geometry_t`, reusing
the shared resolver (explicit, standard, illustrative, with provenance,
meaning and sources) and its limit checks (an explicit value above a
standard maximum is rejected). D1 is the ISO 724 internal basic minor
diameter, calculated. e is calculated from s; dw is the standard minimum when
it lies between D1 and s, else illustrative. The insert collar and ring
diameters are illustrative; an explicit `insert_height` must be below a
printable height, while an illustrative height grows to fit it.

### 15.3 Property classes

Nut classes (ISO 898-2, ISO 3506-2) are separate from tensile (headed
screws) and hardness (set screws) classes. Regular and high nuts take 5, 6,
8, 10, 12, A2-50/70/80, A4-50/70/80; thin nuts take 04, 05, A2-025, A2-035,
A4-025, A4-035, A4-040. Steel classes infer steel, stainless classes their
group; nothing else is inferred, and an insert nut without a class states no
material. ISO 7040 lists 5, 8, 10 and ISO 10511 lists 04, 05 (2012); the
4032/4033/4035:2012 lists were not seen and are not checked.

### 15.4 Drawing

`nut_drawing.compose_nut` places the face view (s wide, e high) on the
right-hand datum, scaled by the shared `side_profile.drawing_scale`, and
adds the side profile to its left only when `secondary_view_fits`. Shared
foundations: `heads.hexagon_path` and `heads.hexagon_prism_side` (now also
used by hexagon heads, digest-identical), the threaded bore, chamfered faces
and the insert collar. Details in `visual-design.md`.

### 15.5 Presentation

Title: MPN, SPN, then the thread identity (`M6`, `M8 × 1`). Secondary text:
standard and designation (`ISO 4032 Hex Nut`). Lines: `P = 1 mm · Class 8`,
material and finish, then `s = …` when printable and `m = …` only when
supplied (a standard height is a maximum, not the part's height).

### 15.6 Evidence

The 2012 editions are registered from their ISO preview tables, corroborated
as recorded in `data-validation.md`. All five are withdrawn: ISO 4032, 4033
and 4035 by 2023 editions (unchanged s, e, m for M5–M12; changed dw; sizes
below M5 moved to annexes not seen) and ISO 7040 and 10511 by 2025 editions
(M5 h and dw changed; tables not seen). AS 1112.1:2015 is registered as an
identical adoption of ISO 4032:2012. Dimensional agreement with these tables
is not a claim of full standards compliance.

### 15.7 Regression manifest

All 76 baseline plans (64 electrical, 12 mechanical) are digest-identical.
The four `fasteners_nuts.json` plans are new. `out/review/nuts.pdf` compares
the five forms at six sizes on all four layouts; `fasteners.pdf` includes
the new example.

### 15.8 Open for owner review

- Visual acceptance of the face-view-primary arrangement, bore and thread
  arc, chamfer cuts and the unfilled insert ring.
- Whether to register the 2023/2025 editions once full tables are held.
- Whether a standard nut's height should print (currently only supplied
  heights print).
- Physical print commissioning remains outstanding.

## 16. WP-05d.3 plain washers (current)

Baseline `c9a05b9`. No imperial threads, spring washers, toothed washers or
other locking washers (TODO backlog).

### 16.1 Forms

| Subtype | Standard | Series | Edge | Scope encoded |
|---|---|---|---|---|
| `plain_washer` | ISO 7089:2000 | normal | plain | M2–M12 |
| `chamfered_plain_washer` | ISO 7090:2000 | normal | chamfered (outside diameter) | M5–M12 |
| `small_series_plain_washer` | ISO 7092:2000 | small | plain | M2–M12 |
| `large_series_plain_washer` | ISO 7093-1:2000 | large | plain | M3–M12 |

`washer_form_t` (`forms.py`) is declarative: series, edge, applicable
overrides and drawing proportions of the nominal size. Without a standard
the form alone gives a generic washer whose diameters and thickness are
illustrative (small < normal < large outside diameter).

### 16.2 Configuration and resolution

A washer has no thread or pitch. `nominal_size` (`M6`) names the compatible
fastener and is required; a pitch in it is rejected. `thread`, `length`,
`thread_coverage`, `thread_length` and `property_class` are rejected for
washers, and `nominal_size` and `hardness_class` for screws and nuts. Overrides
(`dimensions`): `inner_diameter`, `outer_diameter`, `thickness`; all other
screw and nut dimensions are rejected.

`resolve_washer` (`washers.py`) produces one immutable `washer_geometry_t`:
the nominal size (explicit, nominal, independent of the hole), d1, d2 and h
each with provenance, meaning and source, and an illustrative chamfer for
ISO 7090. The tables' nominal d1, d2, h are recorded as `nominal`; d1 max,
d2 min, h max and h min are stored as tolerance bounds and constrain only
explicit job values. Rejected: d1 below the nominal size, d2 not above the
nominal size, d1 ≥ d2, thickness ≥ d2 (when printable) and explicit values
outside the standard's limits. An illustrative value yields to an explicit
one (for example an illustrative d2 grows beyond an explicit d1).

### 16.3 Hardness and material

`hardness_class` is `200 HV` or `300 HV`. Amended in WP-05e.1 (§17.7):
Table 3 of all four standards lists stainless A2, F1, C1, **A4** and C4 at
200 HV (the A4/C4 line was missed in WP-05d.3). Steel takes either class,
A2 and A4 200 HV only; brass and nylon are rejected. The generic rule and the
selected edition's own table are checked separately. Hardness and material
are never inferred from each other or from the standard. Hardness prints
after material and finish.

### 16.4 Drawing

`washer_drawing.compose_washer` places the face view (circle d2) on the
right-hand datum with a clear open bore at d1, scaled by the shared
`side_profile.drawing_scale`, and the edge view (h × d2) to its left at the
same scale. The edge view is dropped when it does not fit without reducing
the face view or its drawn thickness is under two edge widths. ISO 7090 adds
a thin chamfer circle and corner cuts. Details in `visual-design.md`.

### 16.5 Presentation

Title: MPN, SPN, then the nominal size. Secondary text: standard and
designation (`ISO 7089 Plain Washer`). Lines: `ID = … · OD = …`,
`Thickness = …`, then `Material · Finish · Hardness`. Only explicit values
and the standards' nominal values print; no pitch is shown. With a part
number as title the nominal size leads the first line.

### 16.6 Evidence

All four standards are registered as their 2000 editions from the iTeh
previews (tables read in full from extracted text) and corroborated by
fasteners.eu (`data-validation.md`). No Australian equivalent is registered:
AS 1237.1 is ISO 887 and AS 1237.2 is ISO 4759-3. The ISO 7090 chamfer
geometry was not in readable text, so its size is a drawing proportion.
Dimensional agreement is not a claim of full standards compliance.

### 16.7 Regression manifest

All 80 earlier plans (64 electrical, 16 mechanical) are digest-identical;
`fasteners_washers.json` adds four (84). `out/review/washers.pdf` compares
the four forms at six sizes on all four layouts; `fasteners.pdf` includes
the example.

### 16.8 Open for owner review

- Visual acceptance of the open bore, the omitted edge view at M2 and the
  restrained ISO 7090 chamfer.
- ~~Whether stainless A4 should accept 200 HV~~: resolved in WP-05e.1
  (§17.7), Table 3 lists A4.
- Whether the ISO 7090/7092/7093-1 M1.6 and sizes above M12 are wanted.
- Physical print commissioning remains outstanding.

## 17. WP-05e.1 imperial thread architecture and proof slice (current)

Baseline `b0f8e21` (1121 tests, 84 plans). Unified inch threads are added to
the existing configuration, resolution and rendering path; no parallel
system. No ASME product standard is registered (WP-05e.2/3, §17.9).

### 17.1 Thread catalogue

`threads.py` holds one typed identity per thread:

| Record | Content |
|---|---|
| `nominal_size_t` | family, name (`M6`, `#6`, `1/4`), exact basic major diameter in mm |
| `thread_designation_t` | size, exact pitch (`Fraction` mm), series, TPI, optional `thread_class_t` |
| `thread_geometry_t` | float drawing geometry, the family's source and the basis text of D1 and d3 |

Unified UNC/UNF from ASME B1.1-2003 (R2008) Table 1: #0 (UNF 80 only), #1,
#2, #3, #4, #5, #6, #8, #10, #12 and 1/4, 5/16, 3/8, 7/16, 1/2 in. #1, #3
and #12 are secondary sizes; #7, #9, #11 are not defined. The series is
always explicit (`1/4-20 UNC`); a missing series, a TPI that contradicts the
series (`1/4-28 UNC`), an undefined size/series (`#0-80 UNC`), a bare
integer (`6-32 UNC`, read as 6 inch; use `#6`), non-reduced fractions and
unregistered series (UNEF, UNS, constant-pitch UN and UNR) are rejected with
the defined alternatives. `UNRC` and `UNRF` (the UNR thread form, external
only) were added in WP-05e.2 (§18.1). Decimal sizes are accepted only when exactly equal to a
tabulated basic major diameter (`0.250-20 UNC`).

Geometry (Table 5; corrected in WP-05e.2, §18.1): UNC and UNF use the UN
basic profile, whose basic minor diameter, internal and external, is
D − 1.082532 P (constant tabulated as 1.08253175), before allowance and
tolerance. The UNR external design profile (d3 = d − 1.19078493 P in
B1.1-2003) is a separate thread form, never resolved from a UNC or UNF
designation. Pitch is 25.4/TPI mm held exactly (13 TPI does not terminate);
floats appear only in `thread_geometry_t`. ISO metric keeps its Decimal
arithmetic unchanged.

Extension path: a new family adds a `thread_family_t` member, a catalogue
table, a parse branch and a geometry branch; BSW, BSF, BA, BSP and NPT are
not implemented, and UNEF/UNS/UN/UNR parse to an explicit "not supported
yet" error.

### 17.2 Dimensional handling

`lengths.py` parses `12 mm`, `1/2 in`, `1 1/4 in`, `0.75 in`, `.5 in` and
`1/2″` (or `"`). Millimetres stay canonical; inches convert exactly
(1 in = 25.4 mm = 127/5 mm). An inch value whose millimetre value does not
terminate (`1/3 in`) is rejected, not rounded. Improper mixed fractions and
zero denominators are rejected. All screw lengths, thread lengths and
dimension overrides accept either unit (schema `fastener_length`).

### 17.3 Thread classes

`thread_class_t` represents 1A/2A/3A (external) and 1B/2B/3B (internal),
written `1/4-20 UNC-2A`. A class is never inferred and derives no toleranced
geometry; a class of the wrong role for the part type (2A on a nut) is
rejected.

### 17.4 Presentation

| Part | Title | First line |
|---|---|---|
| Screw | `#6-32 × 1/2″` | `UNC` (or `UNC-2A`), then grade |
| Nut | `1/4-20` | `UNC · Grade 5` |
| Washer | `1/4″`, `#10` | dimensions |

The series replaces the metric pitch line, since the TPI is already in the
identity. With a part number as title the identity leads the first line
(`3/8-16 × 1 1/4″ · UNC-2A · Grade 8`). Dimensions of an inch part print in
inches, of a metric part in millimetres, whichever unit the job used.
`inch_text` writes a binary fraction up to 1/64 only when the value is
exactly that fraction, otherwise decimal inches rounded for display to at
most four places (`0.219″`, `0.7874″` for 20 mm); nothing is approximated to
a fraction. MPN → SPN →
identity precedence, standard-prefixed secondary text, material and finish
are unchanged.

### 17.5 Mechanical properties

`inch_grade_t` is a separate field (`grade`) and system: SAE J429 Grade 2, 5,
8 for hex bolts and hex screws only, and SAE J995 Grade 2, 5, 8 for hex nuts
only, each validated against its nominal diameter range in WP-05e.2 (§18.5)
(inch socket screws are ASTM A574/F835 parts and insert nuts are graded
within ASME B18.16.6, added later in §19). A grade needs a Unified thread.
An ISO property class needs a metric thread. The job accepts a single system
per label. §19 extends grade support to selected ASME nut styles. Grades infer only `steel` (D8); no material or grade is
inferred from a thread. J995 Grade 5 is never equated with ISO nut class 5.

### 17.6 Geometry and standards

Generic socket cap, hexagon head (bolt and screw), set screw, nut, nylon
insert nut and plain washer forms resolve from the inch major diameter with
their existing illustrative proportions (never printed); ASME B18.3 and
B18.2.1 profiles for the screw forms are in §18. Profiles gain
`thread_family` (ISO metric for all registered standards) and rows are keyed
by `nominal_size_t`; `standards.standard_row` checks form, family, series and
row once for screws, nuts and washers, so an ISO standard rejects an inch
thread or washer size. Scale, quantisation, datum, face-first views, optional
secondary view and thread detail selection are unchanged.

### 17.7 Washer correctness amendment

Table 3 of ISO 7089, 7090, 7092 and 7093-1:2000 was re-read from the previews:
stainless grades A2 F1 C1 / A4 C4 at 200 HV in all four. The generic rule
(`models.HARDNESS_MATERIALS`: 200 HV for steel, alloy steel, A2, A4; 300 HV
for steel and alloy steel) is now independent of the edition table
(`geometry_profile_t.hardness_materials`), which is checked in addition when a
standard is selected. ISO 3506-7:2024 is recorded in the evidence backlog.

### 17.8 Regression manifest

All 84 earlier plans are digest-identical. `fasteners_imperial.json` adds four
(88). `out/review/imperial.pdf` compares five generic forms at eight sizes
(#4–1/2) on all four layouts; `fasteners.pdf` includes the example. The
WP-05e.2 corrections changed these four plans (§18.8).

### 17.9 Candidate ASME evidence for WP-05e.2 and WP-05e.3

From search summaries only (delegated); no table seen, editions to confirm:

| Forms | Dimensional standard | Properties |
|---|---|---|
| Socket cap, button, flat, set screws | ASME B18.3 (2012; a 2026 edition is listed) | ASTM A574, F835, F912 |
| Hex cap screws, hex bolts | ASME B18.2.1-2012 (R2021) | SAE J429 |
| Hex, jam, machine screw nuts | ASME B18.2.2-2022 | SAE J995, ASTM A563 |
| Nylon insert lock nuts | ASME B18.16.6-2017 (R2022) | grades within B18.16.6 |
| Plain washers (types A N/W, B) | ASME B18.21.1-2009 (R2016), superseding B18.22.1 | ASTM F436 (hardened) |

Needed: head diameter/height, key size and socket depth (B18.3), across flats
and head/nut heights (B18.2.1/2), washer ID/OD/thickness by series (B18.21.1),
each corroborated by two public sources, and the current ASME B1.1 (2019 and
2024 editions are listed; 2003 seen).

### 17.10 Open for owner review

- Architectural acceptance of the typed identity (`nominal_size_t`) and the
  `grade` field, and visual acceptance of `out/review/imperial.pdf`.
- (Resolved in WP-05e.2: UNC/UNF screws use the UN basic profile; UNR is
  selected only by an explicit UNRC/UNRF designation, §18.1.)
- Physical print commissioning remains outstanding.

## 18. WP-05e.2 ASME screws, bolts and set screws (current)

Baseline `66157cc` (1210 tests, 88 plans). Dimensional profiles for the
existing screw forms under ASME B18.3 and B18.2.1 on the §17 inch
infrastructure, with three correctness amendments. No nuts or washers
(WP-05e.3), no new forms.

### 18.1 Thread series and thread form

The series (UNC, UNF) and the thread form are separate. `thread_form_t.UN`
is the basic profile; `thread_form_t.UNR` is the UNR external design profile
(rounded root), written `UNRC`/`UNRF` and valid only for external threads (a
nut rejects it).

| Geometry | Formula | Used for |
|---|---|---|
| UN basic minor, internal D1 and external d1 | D − 1.082532 P (B1.1 Table 5 constant 1.08253175) | every UNC/UNF thread |
| UNR external design d3 | d − 1.19078493 P (B1.1-2003 (R2008)) | a stated UNRC/UNRF thread |

Before this package screws used the UNR value for UNC/UNF; ordinary
configurations now use the UN basic profile. Internal and external geometry
stay separate fields (`internal_minor_diameter_mm`,
`external_minor_diameter_mm`) though they coincide for UN. Thread class derives
no geometry and no actual manufacturing dimension is claimed.

Evidence: B1.1-2003 (R2008) para 10.1 and Table 5 read in full, with the
Engineers Edge and ThreadSpec formulae. **B1.1:2024 verification is
outstanding**: only its front matter was obtained, and its change list states
that the UNR 2hs constant changed from 1.19078493 P to 1.22686932 P (d3 = d −
1.226869 P). The UNR value used here is therefore the 2003 one; the
difference is 0.036 P, below drawing resolution. UN basic 1.08253175 P is not
in the 2024 change list but the 2024 body was not read. B1.1:2019 was not
obtained.

ASME B18.3-2012 states **Class 3A UNRC/UNRF** for socket head cap, flat
head and button head screws (sizes up to 1 in; 2A above) and **Class 3A UNC
and UNF** for set screws; Stanley Rev2024 still prints UNRC/UNRF for set
screws (older wording). ASME B18.2.1-2010 states only that threads meet B1.1
(series UNC, UNF or 8UN, class 2A before coating); 8UN is not registered.
WP-05e.3 enforces the B18.3-2012 requirements. On headed socket screws,
`1/4-20 UNC` and `1/4-20 UNRC` both resolve to effective `UNRC-3A` geometry.
The supplied designation is retained for the label. An explicit class other
than 3A is incompatible. Set screws resolve to UNC/UNF Class 3A and reject
an explicit UNR designation under this edition.

### 18.2 Extensions to the resolution model

Product-standard records stay declarative (`asme.py`, `standard_types.py`):

- One standard identity may cover several forms: `resolve_standard(id,
  edition, form)` selects the profile; `ASME B18.3` has seven.
- `thread_rule_t` replaces the form's ISO-style full/partial definition when a
  profile has one (§18.4). ISO behaviour is untouched.
- `head_angle_deg` (countersunk), `cone_angles` and per-row cone length Y, set
  screw key engagement length B, dog length limits Q, thread length fields.
- `title` names the product when the standard does (`Hex Cap Screw`,
  `Half Dog Point Set Screw`); `scope_note` is added to the "no registered
  row" rejection.

### 18.3 Dimensional profiles

Editions registered are those whose tables were read: **ASME B18.3-2012**
(Tables 1, 8, 11, 14) and **ASME B18.2.1-2010** (Tables 2 and 6, paras 2.2,
3.7, 4.7). The current **B18.3-2026** (published 2026-09-08) and
**B18.2.1-2012 (R2021)** were not obtained and are rejected by name when
requested; no older table is attributed to them. A table value is encoded
only when two public sources agree (docs/data-validation.md WP-05e.2).

| Standard | Forms | Rows | Dimensions (meaning) |
|---|---|---|---|
| B18.3-2012 | socket cap | #0–#10, 1/4–1/2 | A max, H max, J nominal, T min, LT min, LTT max |
| | flat countersunk | #0–#10, 1/4–1/2 | A theoretical sharp max, H reference, J, T, LT, LTT (#3 LTT unencoded) |
| | button head | #0–#10, 1/4, 5/16, 3/8, 1/2 | A max, H max, J, T, longest fully threaded length, 2D + 0.50 in minimum |
| | flat, cone, half dog, cup point set screws | #0–#10, 1/4–1/2 | J, T min (from length B), C max (flat, cup), P max and Q max/min (dog), cone apex ≤ 0.1 D, angle 90°/118° from Y |
| B18.2.1-2010 | hex bolt, hex cap screw | 1/4–1/2 | F max, G min, H max, LT (reference) |

Not encoded: #12 (single-source), button 7/16 (single-source), the socket
cap A minimum (2012 and older catalogues differ), flat head #3 LTT (sources
conflict), the short-screw key engagement table (Table 15, not cleanly read),
tolerance and fillet columns, hex bolt body, washer face and fillet
dimensions, standard length ranges and increments. Normative limits (maximum,
minimum) reject contradicting explicit values; nominal and reference values do
not (§5.3). A hex cap screw prints as `ASME B18.2.1 Hex Cap Screw` (the
form's subtype remains `hex_screw`); ASME standardises only a half dog point.
The catalogue ends at 1/2 in, though B18.3 and B18.2.1 continue to larger
sizes.

### 18.4 Thread coverage under a standard

| Product | Default drawing | Validation of supplied complete thread span |
|---|---|---|
| B18.3 socket cap and flat | Full up to LT, otherwise seeded from LT | Tables 5 and 10 LT minimum after the applicable Table 4 or 9 grip-table range |
| B18.3 button | Full through the Table 11 nominal length cutoff | Short screws within two pitches, with allowance for nominal length tolerance. Longer screws have minimum span 2D + 0.50 in |
| B18.2.1 bolt and cap screw | LT reference, including the existing bolt pitch allowance for drawing | Physical span and agreement with explicit coverage |

A drawing default yields to explicit coverage or a supplied span. The B18.3
heavy-line cutoff for cap and flat screws and B18.2.1 grip relationships remain
evidence backlog. The cap and flat minima are gated on the final populated
nominal lengths in Tables 4 and 9 per general note (d). LTT uses the end of
thread runout, which the job does not measure. For flat heads LT measures from
the tip to the last complete thread. The physical span is bounded by overall
length minus head height. Set screws retain full body coverage to the point.
Default drawing coverage is omitted from the label.

### 18.5 Mechanical grades

Geometry is independent of mechanical properties. `grade_scope_t` validates a
SAE grade against component form and nominal diameter: SAE J429 (bolts and
screws, sizes to 1 1/2 in) and J995 (nuts, 1/4 to 1 1/2 in, machine screw nuts
excluded) define their grades from **1/4 in**, so a numbered-size part with a
grade is rejected, with a hint to omit it; generic numbered hardware without a
grade is unchanged. Grade 2 additionally applies only to bolts and screws up
to 6 in long for diameters up to 3/4 in (J429 Jan 1999 Table 1 note; longer
parts fall under Grade 1). Evidence is the J429 1999 text, California
Fastener's ranges and the J995:2017 excerpt; the current J429 table and J995
currency were not obtained. The imperial gallery examples that gave Grade 5 to
numbered-size screws and nuts are corrected.

Not supported (documented, not catalogued): ASTM A574 (socket head cap, #0–4
in, 39–45 HRC to 1/2 in), ASTM F835 (button #0–5/8, flat #0–1 1/2, low head),
ASTM F912 (alloy steel socket set screws, 45–53 HRC, 0.060–2 in), ASTM F880
(corrosion-resistant set screws). Their scope and size summaries come from
search and distributor pages, not the standard text. An inch grade is rejected
for every socket screw form; an ISO property class is rejected for any inch
thread.

### 18.6 Countersunk geometry

The flat head included angle is **82° ± 2°** (B18.3-2012 Table 8, corroborated
by Brighton-Best and Global Supply datasheets); ISO 10642 is 90°. The two are
stored independently (`head_angle_deg`), and a test checks for both that the
tabulated A, H and shank diameter agree with the stated angle to within 4 %
(the metric rows agree to better than 1 %). The length L includes the head for
both (B18.3 Table 8 note 1; ISO convention as §13). The drawing continues to
use the tabulated A, H and shank diameter, so the angle is a recorded and
tested property, not a drawing input.

### 18.7 Presentation

`ASME B18.3 Socket Head Cap Screw`, `ASME B18.3 Cup Point Set Screw`,
`ASME B18.2.1 Hex Head Bolt` (edition omitted, D9). The specification block
shows the stated series or form and class (`UNRC-3A`, `UNC · Grade 5`).
Nominal 50 % scale, downward 5 % quantisation, fractional inch dimensions and
optional secondary views are unchanged. `ASME B18.3 Countersunk Head Socket
Screw` is the longest name and shrinks on L7144 (4.6 pt secondary text), by
the existing text-fit rule.

### 18.8 Regression manifest

92 plans: the 84 metric plans are digest-identical to `66157cc`. The four
plans of `fasteners_imperial.json` changed intentionally: the UNC/UNF external
minor diameter is now d − 1.082532 P instead of d − 1.190785 P (0.036 P, at
most 0.0018 in; visible only in thread-detail depth). The new
`config/examples/fasteners_asme.json` adds four. `out/review/asme.pdf`
compares all nine forms at eight sizes (#4–1/2; the hex forms from 1/4) on
all four layouts, and `imperial.pdf` now carries no grade on numbered sizes.

### 18.9 Inch quantities

The configuration accepts an inch quantity only when its millimetre value is a
terminating decimal (`lengths.parse_length`, `asme.inches`): `1/3 in` is
rejected rather than rounded. Every tabulated ASME value is a terminating
decimal or binary fraction. A general rational quantity type is out of scope.

### 18.10 Open for owner review

- Visual acceptance of `out/review/asme.pdf` (particularly L7144).
- Obtaining B18.3-2026 and B18.2.1-2012 (R2021) tables to register those
  editions, and the B1.1-2024 body (UNR constant; whether UN basic changed).
- Whether effective UNR geometry should adopt the B1.1-2024 constant.
- The heavy-line full-thread cutoff of B18.3 Tables 4 and 9, and the
  short-screw key engagement (Table 15).
- Physical print commissioning remains outstanding.

## 19. ASME nuts and plain washers (WP-05e.3)

Set `standard.id`, an optional `edition` and `style` to select an ASME
product profile. A style is required when the form has more than one candidate.
The profile retains the edition and style and supplies the standard-prefixed
product name. All rows below are in inches.

| Standard | Subtype | Style | Registered sizes |
|---|---|---|---|
| B18.2.2-2015 | hex_nut | hex, heavy_hex | 1/4, 5/16, 3/8, 7/16, 1/2 |
| B18.2.2-2015 | thin_hex_nut | hex_jam | 1/4, 5/16, 3/8, 7/16, 1/2 |
| B18.2.2-2015 | hex_nut | machine_screw_hex | #6, #8, #10, 1/4, 5/16, 3/8 |
| B18.16.6-2017 (R2022) | nylon_insert_lock_nut | NE, NU, NM | NE 1/4 and 3/8, NU 3/8, NM #6 and #8 |
| B18.16.6-2017 (R2022) | thin_nylon_insert_lock_nut | NTE, NTU, NTM | NTE and NTU 1/4 and 3/8, NTM #6 and #8 |
| B18.21.1-2009 (R2016) | plain_washer | type_a | #6, #8, #10, #12 |
| B18.21.1-2009 (R2016) | plain_washer | type_a_narrow, type_a_wide | 1/4, 5/16, 3/8, 7/16, 1/2 |
| B18.21.1-2009 (R2016) | plain_washer | type_b_narrow, type_b_regular, type_b_wide | #6, #8, #10, #12, 1/4, 5/16, 3/8, 7/16, 1/2 |

The heavy hex profile uses the shared hexagonal geometry at its own dimensions.
ISO high hex remains a separate product form. Nut drawings use the basic wrench
size where published and the maximum total height. Explicit overall height and
across-flats overrides must stay within registered limits. Locknut drawings use
the maximum across flats and retain illustrative collar dimensions, with a white
insert area. No insert colour or service characteristic is inferred.

B18.2.2 defaults to 2B and accepts another explicitly specified internal class.
B18.16.6 requires 2B in the supported UNC/UNF series. J995 grades 2, 5 and 8
apply to the registered regular, jam and heavy steel nut styles. Machine screw
nuts have no registered grade. B18.16.6 grades use the full spelling
`ASME B18.16.6 Grade N2`, `N5` or `N8` with the same prefix. These grades
apply only to the registered carbon steel locknut styles and sizes. Omitting the
grade leaves it unset.

Washers use `nominal_size` for the compatible fastener. The actual drawing
bore, outside diameter and thickness use basic table values or explicit
dimensions within the registered limits. Washers have no pitch or thread.
ISO hardness classes, ASTM property specifications, locking washers and
unlisted product styles and sizes are outside the registered catalogue. The
available edition evidence and its limits are recorded in
[Data validation](data-validation.md).

The representative jobs are `fasteners_asme_nuts.json` and
`fasteners_asme_washers.json`. Comparative galleries cover every registered
row on each of the four layouts. Physical print commissioning remains open.

Against baseline `132d73e`, plan digests preserve all 84 electrical and
metric mechanical plans and all four generic `fasteners_imperial.json` plans.
The four `fasteners_asme.json` plans change because the #6 UNC socket cap
screw resolves a rounded external root. The two example jobs add eight
plans, for 100 total.
