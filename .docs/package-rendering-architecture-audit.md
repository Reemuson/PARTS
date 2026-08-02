# Package and symbol rendering architecture audit

Date: 2 August 2026

Repository state audited: `feat-capacitors` at `5dcab97`

Scope: analysis and documentation only. No production, test, schema, configuration,
fixture, roadmap, specification, or architecture file was changed.

## Reading guide

This report uses four explicit evidence labels:

- **Observed** — directly present in source, configuration, tests, fixtures, or Git
  history.
- **Inferred** — the most likely interpretation of observed code where the
  repository does not record intent or provenance.
- **Recommended** — a proposed target or migration action.
- **Unresolved** — a product or data-policy choice that repository evidence cannot
  settle and therefore needs user approval.

“Established” means implemented by the production legacy route at this commit. It
does not mean correct, standard-compliant, or approved for the target architecture.

## Executive conclusion

**Recommended.** Use catalogue definitions that select small, typed package-family
composers built from evidence-backed graphical primitives. Do not replace the
drawers with a universal configurable drawer or a scene graph. Keep specialised
family composers for axial parts, two-terminal SMD packages, radial cans, moulded
inline packages, tabbed inline packages, SMD lead banks, and the TO-204 diamond
base. Share only algorithms that are actually duplicated.

The catalogue should own stable identity, designation, immutable nominal geometry,
terminal topology, and composer selection. A composer should own the internal fit
of a complete package within a rectangle. Primitives should own canvas-level shapes
and repeated placement algorithms. Renderer style should own colours, strokes,
fonts, and nominal scale. Component presenters should supply already-prepared
annotations. Preflight should plan the package rectangle and resolved composer, not
every line, pad, and arc.

**Observed.** The present implementation already contains useful fragments of this
shape, but they do not form the production path. Schema-v1 package and symbol
objects and `render_plan_t` are created, then a compatibility conversion rebuilds
legacy component models. Production drawers re-resolve package strings, route
symbols from generic legacy subtypes, merge package dictionaries with component
specifications, and make layout decisions while drawing.

**Observed.** The starting raster state is stable. All five available 72-DPI
first-page PNG baselines were independently rendered and compared without updating
fixtures. Capacitor, diode, transistor, resistor, and integrated-circuit output were
each pixel-identical at 596 x 842. The full test suite passed (161 tests). This
stability protects current output. It does not validate the physical dimensions or
semantic correctness represented by that output.

## 1. Current pipeline and dependency map

### 1.1 Production path from JSON to pixels

**Observed.** The actual CLI path is:

```text
configured package object / component subtype
    |
    v
JSON Schema validation                         schema/parts-job-v1.schema.json
    |
    v
typed decode                                   src/config/models.py
    |-- package -> resolve_schema_package()    src/packages/schema_v1.py
    |-- pinout -> decode_pinout()               src/config/semantics.py
    `-- symbol -> resolve_symbol()              src/config/semantics.py
    |
    +-------------------------> typed job (retained as job_config.typed_job)
    |                               |
    |                               v
    |                         present_label() / preflight_job()
    |                               |
    |                               `-- content, fitted sizes, package drawer,
    |                                   typed symbol stored in render_plan_t
    |
    v
_legacy_render_data()                          src/config/config_loader.py:98
    |-- package object -> package["id"] string (all explicit fields discarded)
    |-- pinout values -> spec.pin_config string
    |-- typed quantities -> legacy field names
    |-- transistor selectors removed
    |-- integrated_circuit -> active
    `-- TVS directionality -> legacy subtype key
    |
    v
legacy src/model/devices.py + src/model/specs.py models
    |
    v
render_labels(plan=typed plan)                 src/render_engine.py:44
    |-- plan supplies cell row/column and a cell clip only
    `-- Python isinstance dispatch             src/render_engine.py:105
          |
          +-- resistor_renderer
          +-- diode_renderer
          +-- transistor_renderer
          +-- capacitor_renderer
          `-- active_renderer
                  |
                  +-- component renderer recomputes margins and subregions
                  +-- symbol subtype -> legacy fallback registry
                  +-- package string -> resolve_package()
                  +-- family id -> FAMILY_DRAWERS
                  `-- family wrapper -> legacy drawer -> ReportLab operations
```

The optional `typed_diode_plan` branch in `render_engine.py:77` bypasses this route
for one explicitly selected UF4003 label. The CLI never supplies it.

### 1.2 Every conversion, fallback, override, lookup, and dispatch

| Decision | Current behaviour | Consequence |
|---|---|---|
| Root validation | Schema validation runs in both `load_job_config()` and `decode_schema_v1()` | Duplicate validation, but raw invalid input does not reach drawing. |
| Package ID lookup (typed) | Exact `CATALOGUE` lookup first; otherwise normalised direct alias or variant lookup | Canonical shipped IDs remain exact; aliases normalise case, spaces, and underscores. |
| Variant lookup (typed) | `_alias_target()` returns the variant's `base_id` | Variant printable ID, overrides, and changed terminal count are lost. |
| Package defaults (typed) | `build_catalogue()` passes legacy dictionaries through family dataclasses | Legacy keys that do not match dataclass fields disappear silently. |
| Per-job package fields | Typed package receives allowed fields | The production adapter then keeps only `package.id`, so drawing ignores all of them. |
| Pinout | Typed decode sorts terminal keys and validates them | Production joins raw `pinout.values()` in JSON insertion order into `pin_config`; typed annotation is unused. |
| Symbol identity | Typed semantic resolver produces an explicit ID and immutable string parameter map | Production symbol drawers do not consume it. |
| Transistor routing | Legacy renderer looks up the schema subtype (`bjt`, `darlington`, `mosfet`, etc.) | None of those generic keys exists in `TRANSISTOR_DRAWERS`; all fall back to NPN BJT. |
| Diode routing | Known legacy keys select a drawer; missing/unknown keys fall back to standard | `signal` and `fast_recovery` happen to look correct through fallback; unknown input would also look standard. |
| Capacitor routing | Known subtype or standard fallback; drawer also receives subtype | `monolithic` and `supercapacitor` are not registry keys; variable and trimmer currently draw the fixed standard symbol. |
| Package text | Legacy renderer calls `format_package_for_text()` and re-resolves the string | Known aliases/variants print the legacy resolver's `print_id`; typed `printable_id` is unused. |
| Legacy package resolution | Variant before direct alias before canonical outline; qualifiers mutate a copied parameter dictionary | Six catalogue spellings are shadowed by aliases; legacy qualifiers can alter style or add opaque data. |
| Package drawer dispatch | Family string indexes `FAMILY_DRAWERS`; missing/invalid results return without error | The production API silently omits unknown, text-only, or unregistered packages. |
| Family wrapper | Often creates `SimpleNamespace(**params)` and copies pin metadata from component spec | Physical package data and component annotation are recombined immediately before drawing. |
| Layout | Preflight fits text against a full cell, but legacy renderers recompute actual text/symbol/package rectangles | Fitted sizes and most planned content are not rendering instructions. |
| Canvas isolation | Engine clips to the full label cell and saves/restores state | A drawer may escape its package rectangle but is clipped at the label cell. |

### 1.3 Target documentation versus implementation

**Observed.** `docs/ARCHITECTURE.md` specifies a one-way typed flow, no component
specifications in package drawers, no fallback symbol selection, and a renderer that
consumes only a completed plan. `docs/TODO.md` correctly records PRE-001 through
PRE-007, REN-008 through REN-013, DRAW-003 through DRAW-008, DRAW-013, and their gates
as incomplete. The source therefore conflicts with the target document but not with
the roadmap's recorded status.

**Observed.** `preflight_job()` does resolve typed content and drawer references, but
`render_engine._draw_single_label()` uses only the entry region for clipping and
still dispatches the legacy model. A successful preflight is therefore a partial
validation pass, not the source of all visible output decisions.

## 2. Package inventory

### 2.1 Concepts that must remain distinct

| Concept | Correct owner | Current conflation |
|---|---|---|
| Stable internal identity | Catalogue definition key | Human standard designations are used directly as dictionary identity; six are also alias keys. |
| Standard/manufacturer designation | Definition metadata | It is indistinguishable from the canonical key and printable text. |
| Printable label text | Presentation policy / resolved package | Usually identical to canonical identity; the legacy resolver preserves variant text but typed resolution does not. |
| Alias spelling | Separate resolver index | Stored in normalised dictionaries; original spelling and provenance are lost. |
| Physical dimensions | Immutable geometry object with units/provenance | Split between catalogue dictionaries, drawer defaults, one typed TO-204 dataclass, and visual constants. |
| Terminal topology | Definition/variant topology | Derived from a lossy typed parameter object, sometimes hard-coded by family. |
| Drawing composition | Family composer selected by definition | Encoded as a `family_id`, but wrappers and drawers contain component and style decisions. |
| Drawing style | Renderer style/theme | Hard-coded in each drawer and sometimes selected by package `material` or component optical data. |

### 2.2 Inventory notation

- Dimension source `C` means a hand-coded legacy catalogue dictionary in
  `outline_db.py`. `D` means a hand-coded drawer default. `T` means a typed
  drawer-local model.
  No entry cites a JEDEC document, manufacturer drawing, revision, min/nom/max
  choice, or measurement source.
- Units `mm?` means names/comments claim millimetres but the provenance is absent.
  `visual` means the value is explicitly a fraction, font size, colour, or local
  drawing constant rather than a physical dimension.
- Raster `C`, `D`, `T`, `R`, and `IC` refer to exact capacitor, diode,
  transistor, resistor, and integrated-circuit PNG comparisons. `E` means exercised
  only by the shipped example job, with no committed exact PNG comparison. `L` means
  present in the legacy LED PDF fixture, whose test checks only file size/dimensions.
- Shipped counts are package occurrences across the six shipped schema-v1 jobs.

### 2.3 Complete established definition matrix

All catalogue rows below print their canonical key in shipped canonical usage.
Aliases are accepted lookup spellings, not extra definitions.

| Canonical key | Accepted aliases; variants/subtype | Physical family; terminals | Dimension source and units | Legacy geometry -> typed geometry | Drawer | Shipped exercise; raster |
|---|---|---|---|---|---|---|
| `DO-201-AA` | `DO-27` | axial THT diode; 2 | C, `mm?` | `len=8.35`, `dia=5.3`, `material=epoxy` -> length/diameter lost, material retained | `axial_round_body` | diode x4; D |
| `DO-204-AC` | `DO-15` | axial THT diode; 2 | C, `mm?` | `len=7.0`, `dia=3.6`, `material=epoxy` -> dimensions lost | `axial_round_body` | unshipped; none |
| `DO-204-AF` | `DO-29` | axial THT diode; 2 | C, `mm?` | `len=9.5`, `dia=5.3`, `material=epoxy` -> dimensions lost | `axial_round_body` | unshipped; none |
| `DO-204-AH` | `DO-35` | axial THT diode; 2 | C, `mm?` | `len=3.9`, `dia=1.7`, `material=glass` -> dimensions lost | `axial_round_body` | diode x6; blue/glass job overrides; D/E |
| `DO-204-AL` | `DO-41` | axial THT diode; 2 | C, `mm?` | `len=4.7`, `dia=2.7`, `material=epoxy` -> dimensions lost | `axial_round_body` | diode x40; glass/metallic overrides; D/E; UF4003 proof |
| `DO-201-AD` | `DO-201` | axial THT diode; 2 | C, `mm?` | `len=9.0`, `dia=5.1`, `material=epoxy` -> dimensions lost | `axial_round_body` | diode x2; D/E |
| `R-6` | `R6` | axial THT diode; 2 | C, `mm?` | `len=8.8`, `dia=8.8`, `material=epoxy` -> dimensions lost | `axial_round_body` | diode x4; D/E |
| `T-18` | `T18` | axial THT diode; 2 | C, `mm?` | `len=8.8`, `dia=3.5`, `material=epoxy` -> dimensions lost | `axial_round_body` | diode x4; D/E |
| `DO-213-AB` | `MELF`, `MMB`, `SOD-106` | cylindrical SMD diode; 2 | C, `mm?` | `body_length=5`, `body_diameter=2.4`, `pad_width=.55`, `material=glass` -> dimensions/pad lost | `melf` | diode x1; D |
| `DO-214-AC` | `SMA` | moulded SMD diode; 2 pads | C, `mm?` | `body_w=4.3`, `body_h=2.6`, `pad_w=1.2`, `pad_h=1.45` -> all dimensions lost | `smd_2pad` | diode x6; D/E |
| `DO-214-AA` | `SMB` | moulded SMD diode; 2 pads | C, `mm?` | `4.32 x 3.62`, pads `1.2 x 2.1` -> all lost | `smd_2pad` | diode x2; E |
| `DO-214-AB` | `SMC` | moulded SMD diode; 2 pads | C, `mm?` | `6.86 x 5.9`, pads `1.2 x 2.97` -> all lost | `smd_2pad` | diode x2; D/E |
| `TO-92` | `TO92` | moulded inline THT; 3 | C plus D, `mm?` | `body_w/body_h=4.8`, `lead_len=11`, `lead_pitch=1.27`, `pin_count=3` -> only count retained | `to92_moulded` | transistor x23; T/E |
| `TO-204-AA` | `TO-3`, `TO3` | diamond metal can, 2 leads plus body terminal; typed terminals 1-3 | topology C, geometry T, `mm?` | arc/count/body-pin dictionary; `to204_dims_t` has six physical fields; typed catalogue keeps only count | `to204_diamond` | transistor x6; T/E |
| `TO-205-AD` | `TO-205`, `TO205`, `TO-39`, `TO39` | round metal can; 3 radial pins | C topology plus D geometry, `mm?` | `pin_count`, pin diameter/body connection; body/tab/ring defaults in drawer -> typed keeps count only | `to205_package` | transistor x1; T |
| `TO-206-AA` | `TO-206`, `TO206`, `TO-18`, `TO18` | round can; 3 radial pins | C topology plus D geometry, `mm?` | same field shape as TO-205 with different defaults -> typed keeps count only | `to206_package` | diode x1; E |
| `TO-218-AA` | `TO-218`; variant `TO-218-5` | tabbed inline; 3 or 5 leads, tab flag | C topology plus D geometry, `mm?` | count/tab plus drawer body/tab/lead/hole/scallop/pitch defaults -> typed keeps base count only; variant collapses | `to218_tab` | transistor x1 base; T |
| `TO-220-AB` | `TO-220`, `TO220`; variants `AA`, `AC`, `F`, 5L, 6L, 7L | tabbed inline; 2/3/5/6/7 leads; tab electrical/finish variants | C topology plus D geometry, `mm?` | count/tab/finish plus drawer tab/body/lead/width -> typed keeps base count only; all variant identity/overrides collapse | `to220_tab` | diode/transistor x17 base; D/T/E |
| `TO-225-AA` | `TO-126`, `TO126` | moulded inline with hole; 3 | C topology plus D geometry, `mm?` | count/tab plus drawer body/lead/pitch/hole -> typed keeps count | `to225_tab` | transistor x10; T/E |
| `TO-243-AA` | `TO243`, `SOT-89`, `SOT89`; variants `TO-243-AB`, `TO-243-6` | tabbed SMD; drawer supports 3/4/6 pads | C plus D, `mm?` | base `body_w=4.5`, `body_h=2.76`, no count; drawer defaults count=4 -> typed loses dimensions and declares only terminals 1-2; variants collapse | `to243_tab` | transistor x1 base; E |
| `TO-247` | `TO247`; variant `TO-247-4` | tabbed inline; 3/4 leads | C plus D, `mm?` | count/body/lead plus drawer hole/scallop/pitch -> typed keeps base count only; variant collapses | `to247_tab` | transistor x3 base; T/E |
| `TO-264` | `TO264`, `TO-264AA`, `TO-3P`; variants 2 and 5 leads | large tabbed inline; 2/3/5 leads | C plus D, `mm?` | body/height/lead/hole/scallop/count/pitch -> typed keeps base count only; variants collapse | `to264_body` | transistor x1 base; T |
| `SOT-23` | `SOT23`, 3L spellings, `TO-236`, `TO-236AA`, `SOT-23F`; 4/5/6/8 variants | asymmetric SMD lead banks; base 3 | C, `mm?` | body and top/bottom pad fields plus count -> typed keeps count only; variants collapse | `smd_3lead` | diode/transistor x2 base; E |
| `SOT-323` | `SOT323`, 3L spellings, `SC-70` | asymmetric SMD lead banks; 3 | C, `mm?` | body/pad fields plus count -> typed keeps count only | `smd_3lead` | transistor x1; E |
| `5MM ROUND T/H` | `LED5MM`, `5MMLED` | round/domed THT LED; 2 | C, `mm?` | body diameter/height, lead length/pitch/width -> all typed dimensions lost | `led_tht_round` | diode x26; E/L |
| `CAP-DISC` | none | radial disc capacitor; 2 | C plus job override plus D, `mm?` | typed diameter/lead diameter survive; pitch and job diameter decode, but production discards job values | `capacitor_disc` | capacitor x49; C |
| `CAP-BEAD` | none | dipped radial bead capacitor; 2 | C plus job pitch plus D, `mm?` | catalogue declares disc-like diameter fields while drawer expects body length/width; typed decoder exposes disc fields; production discards pitch | `capacitor_bead` | capacitor x7; C |

### 2.4 Complete variant and variant-alias matrix

These records are lookup variants in the legacy catalogue. They are not independent
`OUTLINES` definitions. The legacy resolver preserves the listed printable variant
and applies its overrides. The typed resolver returns the base definition shown in
the last column.

| Printable variant | Base definition | Accepted lookup spellings | Legacy overrides | Current typed result |
|---|---|---|---|---|
| `TO-218-5` | `TO-218-AA` | `TO-218-5` | `pin_count=5`, `tab_is_pin=True` | `TO-218-AA`, 3 terminals |
| `TO-220-AA` | `TO-220-AB` | `TO-220-AA` | `pin_count=3`, `tab_is_pin=False`, metallic | `TO-220-AB`, 3 terminals |
| `TO-220-AC` | `TO-220-AB` | `TO-220-AC` | `pin_count=2`, `tab_is_pin=True`, metallic | `TO-220-AB`, 3 terminals |
| `TO-220-AB-5L` | `TO-220-AB` | canonical spelling, `TO-220-5`, `TO220-5`, `TO-220-5L` | `pin_count=5` | `TO-220-AB`, 3 terminals |
| `TO-220-AB-6L` | `TO-220-AB` | canonical spelling, `TO-220-6`, `TO220-6`, `TO-220-6L` | `pin_count=6` | `TO-220-AB`, 3 terminals |
| `TO-220-AB-7L` | `TO-220-AB` | canonical spelling, `TO-220-7`, `TO220-7`, `TO-220-7L` | `pin_count=7` | `TO-220-AB`, 3 terminals |
| `TO-220-F` | `TO-220-AB` | `TO-220-F`, `TO220F`, `TO-220F` | `pin_count=3`, `tab_is_pin=True`, insulated | `TO-220-AB`, metallic base defaults |
| `TO-243-AB` | `TO-243-AA` | `TO-243-AB`, `TO243AB`, `SOT-89-2`, `SOT89-2` | `pin_count=3` | `TO-243-AA`, 2 typed terminals |
| `TO-243-6` | `TO-243-AA` | `TO-243-6`, `TO243-6`, `SOT-89-6`, `SOT89-6` | `pin_count=6` | `TO-243-AA`, 2 typed terminals |
| `TO-247-4` | `TO-247` | `TO-247-4` | `pin_count=4` | `TO-247`, 3 terminals |
| `TO-264-2` | `TO-264` | `TO-264-2`, `TO-264-2L`, `TO264-2` | `pin_count=2` | `TO-264`, 3 terminals |
| `TO-264-5` | `TO-264` | `TO-264-5`, `TO-264-5L`, `TO264-5` | `pin_count=5`, `pin_pitch_mm=3.81` | `TO-264`, 3 terminals and base pitch |
| `SOT-23-4` | `SOT-23` | `SOT-23-4`, `SOT-23-4L`, `SOT23-4`, `SOT23-4L` | `pin_count=4` | `SOT-23`, 3 terminals |
| `SOT-23-5` | `SOT-23` | `SOT-23-5`, `SOT-23-5L`, `SOT23-5`, `SOT23-5L` | `pin_count=5` | `SOT-23`, 3 terminals |
| `SOT-23-6` | `SOT-23` | `SOT-23-6`, `SOT-23-6L`, `SOT23-6`, `SOT23-6L` | `pin_count=6` | `SOT-23`, 3 terminals |
| `SOT-23-8` | `SOT-23` | `SOT-23-8`, `SOT-23-8L`, `SOT23-8`, `SOT23-8L` | `pin_count=8` | `SOT-23`, 3 terminals |

Normalisation makes these spellings case-insensitive and removes spaces and
underscores. It does not remove hyphens. The catalogue stores only normalised keys,
so it cannot reproduce the user's original alias spelling after resolution.

### 2.5 Definitions without a catalogue row

**Observed.** `smd_4lead` is registered but no `OUTLINES` definition selects it.
The drawer therefore cannot be reached through either current resolver without
runtime catalogue mutation. Conversely, 107 recognised catalogue entries have no
registered family and are text-only in schema v1.

**Observed.** The resistor axial body is drawn directly by
`components/resistor_renderer.py` and is not a package catalogue definition. It is
a specialised component visual showing three-band and four-band examples, not a
resolved physical package selected from JSON.

**Observed.** `capacitor_axial_can.py`, `capacitor_box.py`,
`capacitor_drop.py`, and `capacitor_radial_can.py` are empty. They are neither
established algorithms nor evidence for the proposed taxonomy.

### 2.6 Geometry meaning and provenance

**Observed.** `scale_physical()` multiplies claimed millimetres by 2.0 drawing
points, then only scales down to fit. Two points per millimetre is approximately
0.706 printed millimetres per real millimetre at 72 points/inch. The result is a
nominal visual scale, not a 1:1 physical drawing.

**Observed.** Several drawers use other rules:

- `smd3.py` uses 3.0 rather than 2.0.
- TO-204 maps 38.8 mm to `1.75 * min(rect.width, rect.height)`, so the package can
  exceed its package rectangle and rely on the label-cell clip.
- leads, pads, and terminal labels are often added after the code fits only the body.
  `scale_physical()` therefore does not fit the complete composition.
- `led_tht.py` places its centre at `rect.left - 0.1 * rect.width` and mixes body
  width/height ratios when scaling pitch and lead length.
- TO-225 computes a physical bounding box and then swaps body width and height for
  its rotated visual.
- fixed colours, band fractions, label offsets, glow layers, scallop placement,
  corner treatment, and font fractions are drawing/style parameters, not physical
  dimensions.

**Inferred.** Many numeric values look dimension-like and may have originated from
real outlines, but repository evidence cannot establish nominal versus maximum
dimensions, manufacturer versus standard provenance, or accuracy. They must be
treated as unverified legacy drawing inputs until sourced. Visual constants must
not be promoted into physical catalogue data.

## 3. Primitive and composition matrix

### 3.1 Drawer decomposition

| Established drawer/composition | Principal operations | Package branches | Annotation/pin labels | Classification and evidence |
|---|---|---|---|---|
| resistor axial visual | rounded body, axial leads, gradients, coloured stripes/borders | 3 versus 4 bands | none from pinout | Component-specific specialised composition. It resembles axial packages but encodes resistance markings and label layout. |
| `axial_round_body` | axial leads, rectangular clipped gradients, polarity band | THT; material palette; suppress band for bidirectional TVS | hard-coded A/K | Reusable axial diode family composition. The body/lead/band algorithm is shared with MELF and duplicated in the typed UF4003 proof. Component-TVS inspection must move out. |
| `melf` | cylindrical gradient body, SMD end caps/pads, band | wrapper injects `mount=smd` | hard-coded A/K outside pads | Same axial composer with an SMD mount mode is supported by actual shared code, not appearance alone. Mount geometry should be a typed composition variant. |
| `capacitor_disc` | circular body, two kinked radial leads, sleeves, body marking | qualifier decoding, colour selection | marking derived by inspecting capacitor spec | Disc family composition. Kink-path and sleeve algorithms are duplicated with bead and are true primitive candidates. Marking belongs to annotation. |
| `capacitor_bead` | rounded rectangular body, same kinked leads/sleeves, body marking | separate length/width qualifiers and defaults | marking derived from spec | Bead family composition distinct from disc body, sharing lead primitives. Its catalogue geometry currently does not match its drawer. |
| `to92_moulded` | rectangular moulded body, three inline leads | effectively fixed at 3 despite `pin_count` parameter | parsed `pin_config` or numeric | Small moulded-inline composition. The lead-bank placement can share a primitive; body geometry is family-specific. |
| `to204_diamond` | custom filleted diamond path, two mounting holes, radial pins/rings | 1-15 lead clamp, arc range, body-as-terminal | body label plus radial labels | Unique family composition. Vector/tangent/fillet code is justified locally; extracting a universal outline language would add risk. Pin-ring and radial-label helpers are reusable primitives. |
| `to205_package` | circular can, rectangular index tab, radial pin rings | 3 special angles; otherwise ring | component/body pin labels | Round-can family composition. Source is nearly identical to TO-206. |
| `to206_package` | same algorithm as TO-205 | different dimensions, colours, font scale | same | Data variant of the TO-205 composition. The diff shows only names/defaults/style values, so these should share one composer. |
| `to218_tab` | chamfered tab, hole, body, clipped semicircle/scallop, stepped inline leads | 3 or 5 leads; insulated tab | component pin labels | Tabbed-inline family composition with package-specific chamfer/scallop policy. Lead bank and internal scallop are reusable operations. |
| `to220_tab` | rectangular tab, hole, body, straight/stepped inline leads | 2/3/5/6/7; stub-pin special case; insulated finish | component pin labels; tab electrical behaviour influences label selection | Tabbed-inline family composition, but topology variants need explicit typed definitions. It should not become flags on a universal drawer. |
| `to225_tab` | rotated moulded rectangle, hole and bosses, inline leads | implementation always places 3 leads | component pin labels | Distinct moulded-inline-with-hole composition. Shares lead bank/hole primitives, not the whole TO-220 composer. |
| `to243_tab` | SMD body, bottom/top pad banks, pin-one dot | 3/4/6 pads and tab sizing | component pin labels | SMD tab composition. It overlaps `smd3`/`smd4` pad-bank algorithms but has distinct topology and common-tab semantics. |
| `to247_tab` | body, hole, rectangular scallop, grouped/inline stepped leads | 3 or 4; grouped spacing for 4 | component pin labels | Large tabbed-inline family composition. Lead-bank primitive reusable; grouped layout is package-specific policy. |
| `to264_body` | body, hole, two sizes of clipped edge scallop, stepped leads | 2/3/5 | component pin labels | Large tabbed-inline family composition. Internal scallop duplicates TO-218 at algorithm level. |
| `smd_2pad` | rectangular body, two pads, polarity stripe | fixed two pads | A/K or component `pin_config` | True two-terminal SMD family composition; suitable for DO-214 definitions. Body, two-pad placement, and polarity mark are separable primitives only if independently reused. |
| `smd_3lead` | rectangular body, asymmetric top/bottom pads, pin-one dot | source does not implement registered 4/5/6/8 variants; count is ignored | three labels | Three-lead SMD composition. Variant catalogue promises exceed drawer behaviour, so variants need another composition or an extended, typed lead-bank algorithm. |
| `smd_4lead` | rectangular body, two pad-row arrangements, pin-one dot | `row_split` string `1_3`/`2_2` fallback | four labels | Unreachable generic composition with a flag-driven branch. Keep only after a real definition proves both layouts; otherwise it is premature abstraction. |
| `led_tht_round` | rectangular/domed lens, unequal axial-looking leads, internal anvil/post, optional glow | lens style and wavelength | hard-coded A/K | LED-specific package composition. Wavelength/lens are component appearance annotations, not immutable outline dimensions. Its placement and scaling require correction only through an approved visual change. |

### 3.2 Candidate reusable operations

| Candidate | Classification | Evidence / boundary |
|---|---|---|
| uniform physical fit of complete natural bounds | true reusable primitive/helper | Almost every family calls `scale_physical`, but several fit only the body or use another scale. The corrected helper must receive total composition bounds. |
| axial lead pair | true reusable primitive | Repeated in resistor and diode axial implementations; electrical markings remain composition/annotation. |
| kinked radial lead and sleeve | true reusable primitive | Near-line-for-line duplication in disc and bead capacitor files. |
| inline lead-bank offsets and rectangles | true reusable placement primitive | Repeated arithmetic in TO-92, TO-218, TO-220, TO-225, TO-247, and TO-264. It should return positions; composers decide stepped/grouped shapes. |
| SMD pad row/bank | true reusable placement primitive | Repeated in `smd3.py`, `smd4.py`, and `to243.py`. Pad counts and electrical topology stay in the composer. |
| terminal/pin label drawing | true reusable primitive plus annotation input | Existing radial helper is reused by three can drawers; other drawers duplicate inline placement. Text content must come from `package_annotation_t`. |
| pin with ring | true reusable primitive | Existing `draw_pin_with_ring()` is used by TO-204/205/206. |
| clipped internal semicircle/scallop | true reusable primitive | TO-218 and TO-264 implement the same clip-circle/fill-half algorithm independently. |
| mounting hole | true graphical primitive | Repeated circle cut-out operation; placement belongs to family composition. |
| pin-one dot / polarity band | graphical primitive driven by catalogue/annotation | Repeated pin-one dot in SMD drawers and bands in diode drawers. Meaning and placement cannot be inferred by a generic body. |
| round-can body with index tab and radial pins | package-family composition | TO-205/206 actual duplication proves one composer with definition/style data. |
| tabbed inline package | family taxonomy, not one universal composer | Similar bodies exist, but TO-218/220/225/247/264 have different outline, hole, scallop, lead, and topology algorithms. Share sub-operations first. |
| arbitrary body/pads/leads scene graph | false/premature abstraction | No repository need for arbitrary user scenes; it would turn family invariants into dictionaries, node ordering, and flags. |

### 3.3 Existing helpers that combine unrelated concerns

**Observed.** `registry._merge_package_and_device_spec()` combines mechanical
parameters and component pin metadata through `SimpleNamespace`, `setattr`, and
generic attribute access. `_draw_axial_round_body()` also asks a component spec
whether it is a bidirectional TVS. The capacitor and LED package drawers inspect
electrical/optical component fields. `diode_axial.py` combines physical scaling,
body material palette, polarity policy, pad composition, and terminal labels.

**Observed.** `tht_helpers.py` is a mixed module: pure clamping/offset/angle
functions sit beside ReportLab pin and text drawing. `core/drawing_utils.py` mixes
symbol primitives (`draw_arrow`, triangle, cathode bar) with label UI
(`draw_knockout_tag`). These are useful functions but not clean architectural
boundaries.

### 3.4 Family-fit assessment

**Recommended.** Axial packages fit one axial family composer with typed THT/MELF
mount variants. Two-terminal DO-214 packages fit a two-pad SMD composer. TO-205 and
TO-206 fit one radial-can composer selected by separate definitions. TO-92 and
TO-225 can share inline-lead primitives but should remain separate compositions.
TO-218/220/247/264 fit a tabbed-inline taxonomy but not one flag-heavy composer.
TO-243 requires an SMD-tab composition. TO-204 remains distinct.

**Unresolved.** No established axial-can or radial-can capacitor drawer exists; the
empty modules and deferred roadmap cannot establish whether future capacitor cans
should reuse electronic can primitives or need package-specific compositions.

## 4. Canonical and alias findings

### 4.1 Observed identity defects

1. `OUTLINES` contains 134 canonical keys, `PACKAGE_ALIASES` 49 normalised keys,
   `PACKAGE_VARIANTS` 49 lookup keys, and 27 directly renderable definitions.
2. Six raw canonical spellings are also direct alias keys: `DO-201`, `TO-205`,
   `TO-206`, `TO-218`, `TO-220`, and `TO-236`. Legacy resolution checks aliases
   before `OUTLINES`, so those catalogue entries cannot resolve to themselves.
3. Alias registration is assignment into a dictionary. Duplicate normalised aliases
   would overwrite silently; `register_family()` likewise overwrites a duplicate
   family. Existing tests check target existence and counts, not rejection at
   construction, despite completed roadmap text claiming duplicate rejection.
4. Normalisation removes case, spaces, and underscores but not hyphens. It is
   deterministic, but punctuation-equivalent aliases must all be registered
   manually. Original spelling and provenance are not preserved.
5. Legacy variants correctly merge base parameters, apply overrides, and retain a
   `print_id`; typed resolution treats a variant as an alias to the base. Examples:
   `TO-220-AC` becomes printable `TO-220-AB` with 3 terminals instead of its legacy
   2-pin override; `SOT-23-4` becomes 3-terminal `SOT-23`; `TO-264-5` becomes
   3-terminal `TO-264`.
6. Base and override data survive in the legacy resolver, but not in
   `schema_v1.build_catalogue()`. Most base physical fields are also discarded due
   to legacy/typed field-name mismatch.
7. Shipped jobs use canonical IDs, so alias and variant loss is weakly covered by
   the normal CLI path. Tests assert that aliases resolve but do not assert variant
   printable identity, geometry, or topology at the typed boundary.
8. The schema allows all fields exposed by a family's dataclass on any definition
   of that family. It therefore permits `pin_count` overrides on nominal standard
   packages, changing topology while retaining the same canonical identity.
9. Shipped per-job geometry/style overrides exist for capacitor pitch/diameter and
   axial diode material. They decode in the typed model but are discarded before
   production drawing, so current raster output does not show their requested
   differences.

### 4.2 Corrected identity invariants

**Recommended.** Enforce these invariants at catalogue construction and resolution:

1. A definition ID identifies exactly one physical outline and terminal topology.
2. A variant that changes terminal count, terminal meaning, or render-significant
   geometry is a definition, not an alias.
3. An alias maps to exactly one definition and never carries overrides.
4. Normalised definition IDs, aliases, and reserved printable IDs are globally
   collision-free; construction fails rather than overwriting.
5. Canonical identity, standard/manufacturer designation, and printable text are
   separate fields even when their current strings match.
6. Resolution preserves the requested definition identity, printable designation,
   immutable geometry, terminals, and composer selection.
7. Geometry field units and provenance are explicit. Visual exaggerations and style
   constants do not enter physical geometry.
8. Topology cannot be changed by an instance override.
9. A definition's defaults are decoded once and cannot be mutated or silently
   dropped. Unknown legacy-to-typed fields fail catalogue construction.
10. A package annotation cannot change identity, geometry, or terminal topology.
11. Every registered composer is selected by at least one definition, or is marked
    experimental and unreachable from production.

### 4.3 Policy comparison

| Policy | Evidence fit | Risks |
|---|---|---|
| 1. Canonical entries are nominal standard outlines | Fits JEDEC-like IDs and shipped generic labels | Repository lacks sourced nominal values; manufacturer differences and topology variants are already mixed in. |
| 2. Canonical entries are exact manufacturer packages | Fits per-part precision in principle | No manufacturer/revision/provenance fields exist; shipped components reuse common IDs; would multiply definitions without evidence. |
| 3. Nominal standard entries plus separate render-significant manufacturer definitions | Best fit: shipped jobs mostly use standard designations, while variants/topologies and explicit capacitor dimensions demonstrate a need for distinct instances | Requires a policy for dimension overrides and printable names; nominal data must be sourced before being called standard. |

**Recommended.** Adopt policy 3. Keep nominal standard definitions where reliable
source data exists. Add manufacturer-specific definitions only when geometry affects
visible output or terminal meaning. Until dimensions are sourced, label them
“legacy nominal drawing data,” not verified standard dimensions.

**Recommended.** Do not allow topology overrides on a canonical standard package.
For a truly parameterised generic form such as `CAP-DISC`, resolve a separate
immutable package instance whose allowed dimensional fields are part of that
generic definition. For a manufacturer-specific standard outline, prefer an
explicit definition (`definition_id`, standard designation, printable designation,
and sourced geometry) over free-form overrides.

**Unresolved.** User approval is required on whether standard definitions may
accept dimension-only job overrides. If yes, the resolved instance must retain the
same standard identity plus an explicit “custom dimensions” status, and the label
policy must decide whether to print only the standard designation or mark it as
custom. If no, generic/custom definitions are required for any non-nominal geometry.

## 5. Symbol-boundary findings

### 5.1 Typed identities and parameters

**Observed.** `config.semantics.resolve_symbol()` establishes these canonical
identities:

- resistor: `resistor.fixed`;
- diode: standard, rectifier, fast-recovery, zener, Schottky, LED, photodiode,
  TVS, tunnel, and varactor identities; signal aliases semantically to standard;
- transistor: BJT, Darlington, MOSFET, JFET, IGBT, SCR, and TRIAC identities, with
  polarity/channel/mode in immutable string maps;
- capacitor: one identity per schema subtype;
- integrated circuit: explicit `no_symbol` with support `none`.

The job cannot supply a symbol ID, and unknown typed combinations fail. This
identity boundary is independent from package identity and pin functions.

### 5.2 Complete typed-to-established symbol route

| Validated input | Typed canonical identity and parameters | Production legacy key | Visible drawer/behaviour |
|---|---|---|---|
| resistor `fixed` | `resistor.fixed`, no parameters | none | specialised resistor label, no symbol registry |
| diode `standard` | `diode.standard` | `standard` | standard diode |
| diode `rectifier` | `diode.rectifier` | `rectifier` | standard diode function alias |
| diode `signal` | `diode.standard` | `signal` | missing key falls back to standard |
| diode `fast_recovery` | `diode.fast_recovery` | `fast_recovery` | missing key falls back to standard |
| diode `zener` | `diode.zener` | `zener` | zener cathode variant |
| diode `schottky` | `diode.schottky` | `schottky` | Schottky cathode variant |
| diode `led` | `diode.led` | `led` | standard diode plus outgoing arrows |
| diode `photodiode` | `diode.photodiode` | `photodiode` | standard diode plus incoming arrows. Legacy alias `photo` selects the same drawer |
| diode `tvs` | `diode.tvs`, typed directionality | adapter creates `tvs-uni` or `tvs-bi` | zener drawer for unidirectional, paired diode body for bidirectional. Legacy key `tvs` also selects paired body |
| diode `tunnel` | `diode.tunnel` | `tunnel` | tunnel cathode variant |
| diode `varactor` | `diode.varactor` | `varactor` | varicap drawer. Legacy alias `varicap` selects the same drawer |
| transistor `bjt` | `transistor.bjt`, polarity | `bjt` | missing key falls back to NPN BJT, including PNP input |
| transistor `darlington` | `transistor.darlington`, polarity | `darlington` | missing key falls back to NPN BJT, not a Darlington |
| transistor `mosfet` | `transistor.mosfet`, channel and mode | `mosfet` | missing key falls back to NPN BJT |
| transistor `jfet` | `transistor.jfet`, channel | `jfet` | missing key falls back to NPN BJT |
| transistor `igbt` | `transistor.igbt`, channel | `igbt` | missing key falls back to NPN BJT |
| transistor `scr` | `transistor.scr` | `scr` | SCR drawer |
| transistor `triac` | `transistor.triac` | `triac` | TRIAC drawer |
| capacitor standard, ceramic, film, mica, paper | subtype-specific typed identity | same subtype | fixed, non-polarised plate drawer |
| capacitor `monolithic` | `capacitor.monolithic` | `monolithic` | missing key falls back to fixed standard |
| capacitor electrolytic, tantalum, polymer | subtype-specific typed identity | same subtype | polarised drawer |
| capacitor `supercapacitor` | `capacitor.supercapacitor` | `supercapacitor` | registry has `supercap`, so input falls back to fixed standard |
| capacitor variable, trimmer | subtype-specific typed identity | same subtype | explicit registry entries incorrectly select the fixed standard drawer |
| integrated circuit, any valid subtype | `no_symbol`, support `none` | converted to `active` | text-only label with no symbol |

The legacy diode registry also accepts `diode`, `photo`, `tvs`, and `varicap`.
The legacy transistor registry accepts compound aliases such as `npn`, `bjt_pnp`,
`nmos_dep`, and `jfet_p`. Schema-v1 jobs cannot produce those compound keys after
the adapter removes selector fields.

### 5.3 Legacy drawer registries and routing

| Group | Legacy identities/aliases | Shared graphical operations | Production defect or fallback |
|---|---|---|---|
| diode | multiple synonyms such as `diode`, `photo`, `varicap`, TVS direction keys | standard diode body/template, cathode variants, arrows | unknown/missing -> standard; typed ID/TVS parameter unused |
| transistor | compound keys such as `bjt_npn`, `nmos_dep`, `jfet_p` | circle frame, arrows, diode sub-shapes, transistor-specific paths | generic schema subtype cannot select compound key; unknown -> NPN BJT |
| capacitor | subtype keys map to standard or polarised functions | plates, leads, segmented curve, plus mark | variable/trimmer map to standard; unknown -> standard; `supercapacitor` key mismatch |
| resistor | no symbol registry or symbol drawer file content | resistor package bodies are used as component visual instead | typed `resistor.fixed` is planned but never drawn as a symbol |
| integrated circuit | no symbol drawer | none | legacy active renderer intentionally draws text only; typed no-symbol is correct but unused |

**Observed.** Diode drawers already use small graphical primitives (`tri_path`,
`draw_cathode_bar`, arrows) and a family template. Transistor drawers use grouped
private family functions with boolean polarity/channel arguments. This is a better
fit for typed family drawers than for a package-style physical catalogue.

**Recommended.** Symbols should share the high-level pattern—canonical identity,
typed parameters, explicit registry, planned rectangle, style, and no fallback—but
not the package catalogue's physical-definition model. A symbol is semantic
graphics, not a manufactured outline: it needs a semantic resolver and a symbol
family drawer, not dimensions, terminals, or manufacturer definitions.

**Recommended.** Use typed parameter objects (for example `bjt_symbol_t(polarity)`,
`mosfet_symbol_t(channel, mode)`, `tvs_symbol_t(directionality)`) rather than a
generic string map. Reuse existing diode/transistor graphical primitives after
state/style boundaries are made explicit. Keep component pin functions out of
symbol drawers unless a future symbol contract explicitly supplies terminal labels
as symbol annotation.

## 6. Architecture options and trade-offs

| Criterion | 1. Typed family drawers with limited helpers | 2. Catalogue selects family composers made from primitives | 3. Generic data-driven / scene graph |
|---|---|---|---|
| Type safety | Good if each family owns a geometry type | Best: definition geometry and composer contract can be statically paired | Superficially generic; often degrades to untyped node/property dictionaries or a large union |
| Clarity | High for small repository, but identity/composition selection can remain scattered | High when catalogue and composer responsibilities are explicit | Low for special paths, electrical annotations, and package-specific topology |
| Pixel-identical migration | Good; easiest to wrap existing algorithms | Good if composers initially preserve operation order and constants | Poor; changing operation ordering/path construction risks raster drift |
| Testability | Family tests are direct | Best separation: resolver, geometry, composer, primitive, and raster tests | Scene snapshots test many nodes but obscure family invariants |
| Extension cost | New family type/drawer for each algorithm | Data-only entry for proven same-family packages; new composer only for new algorithm | Low only for shapes anticipated by the schema; exceptions grow the schema |
| Boolean/dictionary growth | Moderate if families become too broad | Controlled by narrow composers and definition variants | High; optional node fields, flags, and ordering rules become the architecture |
| Duplication | Some family duplication remains | Evidence-backed primitives remove actual duplication without merging unlike bodies | Shape duplication falls, but semantic and layout exceptions move into data |
| Exceptions | Explicit family code | Explicit composer or definition-specific hook | Conditional nodes, callbacks, or escape hatches weaken the abstraction |
| Preflight effect | Plan stores family drawer and geometry | Plan stores resolved definition/composer/geometry/annotation; composer owns internal fit | Preflight may need to plan/validate every node, greatly enlarging plans |

**Recommended.** Choose option 2, implemented conservatively as option 1 plus a
clean catalogue/composer boundary. Do not build a general renderer. The repository
has clear family repetition, but TO-204, LED, capacitor markings, grouped TO-247
leads, and tabbed variants prove that a universal configurable drawer would need
many flags or callbacks.

## 7. Recommended target architecture

### 7.1 Boundaries

```text
package catalogue
  definition_id + designation + printable designation + aliases
  immutable sourced geometry + terminal topology + composer_id
          |
          v
resolved_package_t ---------------------- package_annotation_t
          |                               (prepared labels/marks/colours)
          +------------------+--------------------+
                             v
                     package render instruction
                     rectangle + composer + style
                             |
                             v
                    typed family composer
                    validates/fits natural bounds
                             |
                             v
             small canvas primitives / placement helpers
```

- **Catalogue identity:** stable definitions, alias index, standard/manufacturer
  metadata, printable designation, support status, topology, composer selection.
- **Immutable physical geometry:** one family-specific type, explicit millimetres,
  source/provenance, and no renderer colours or font offsets.
- **Drawing composition:** a typed family composer decides body/lead/pad/hole order
  and package-specific branches.
- **Graphical primitives:** stateless operations such as fit, pad/lead placement,
  hole, pin ring, clipped scallop, arrow, and text anchor.
- **Renderer style:** points-per-mm, colours/material palettes, strokes, label font,
  and visual exaggeration constants.
- **Component annotations:** prepared terminal labels, polarity/body markings, and
  optional appearance tokens. No component model or electrical spec reaches a
  package composer.
- **Label layout/render planning:** cell margin, text baselines and fitted sizes,
  divider, symbol rectangle, package rectangle, resolved drawer/composer references,
  warnings, and clipping.

### 7.2 Example contracts

```python
@dataclass(frozen=True)
class package_definition_t(Generic[GeometryT]):
	definition_id: str
	standard_designation: str | None
	manufacturer: str | None
	printable_designation: str
	aliases: tuple[str, ...]
	geometry: GeometryT
	terminals: tuple[terminal_t, ...]
	composer_id: package_composer_id_t

@dataclass(frozen=True)
class axial_geometry_t:
	body_length_mm: Decimal
	body_diameter_mm: Decimal
	mount: Literal["tht", "melf"]
	end_cap_length_mm: Decimal | None = None

@dataclass(frozen=True)
class package_annotation_t:
	terminal_labels: tuple[terminal_label_t, ...] = ()
	body_marking: str | None = None
	polarity: polarity_annotation_t | None = None
	appearance: package_appearance_t | None = None

def compose_axial_package(
	canvas: Canvas,
	rect: validated_rect_t,
	geometry: axial_geometry_t,
	annotation: package_annotation_t,
	style: package_style_t,
) -> None: ...
```

The registry should pair a composer ID with its geometry type during catalogue
construction. A mismatched geometry/composer or unconsumed catalogue field should
fail startup/tests, not disappear.

### 7.3 Internal fit versus primitive-level preflight

**Recommended.** Preflight should plan one validated package rectangle and the
resolved package/composer/style/annotation instruction. The composer should compute
the natural bounds of the complete body, leads, pads, and package annotations, then
apply one uniform fit within that rectangle. Preflight can call a pure
`measure_package()`/`natural_bounds()` function to validate fit and warnings, but it
should not store every primitive.

This boundary preserves family invariants and makes a pixel-identical migration
possible by retaining each draw operation's order inside the composer. Planning
every rectangle, line, arc, gradient clip, and label would effectively create the
scene-graph option, expand immutable plans dramatically, and couple preflight to
ReportLab-specific details. The current raster requirement needs stable composition
order more than it needs primitive-level planning.

## 8. Migration sequence

No stage below is assigned an existing PRE, REN, or DRAW identifier. Existing tasks
should only be closed when their full acceptance criteria independently match.

### Stage A — Characterise identity and geometry contracts

- **Scope:** Add generated/invariant tests for all 134 definitions, aliases,
  variants, 18 registered families, 27 renderable definitions, and 25 shipped
  package IDs. Record legacy geometry fields consumed by each drawer and explicit
  symbol-output snapshots for every shipped resistor, diode, and transistor semantic
  combination. Capacitor expectations remain provisional.
- **Dependency:** This audit and approval of the identity policy.
- **Expected files/modules:** new test helpers/fixtures; no production routing;
  possibly internal generated inventory data.
- **Evidence required:** current five raster baselines exact; per-family draw-call or
  small raster coverage; tests that expose variant/topology loss, alias shadowing,
  ignored job overrides, and transistor fallback.
- **Completion criterion:** every observed mismatch has a failing characterization
  or an explicitly approved expected result; no unsupported claim of physical data.
- **Rollback boundary:** tests/fixtures only.
- **Commit boundary:** one characterization commit, with no baseline updates.

### Stage B — Correct catalogue identity without changing drawing

- **Scope:** Separate definition identity, designation, printable text, aliases,
  topology, and family selection. Promote topology-changing variants to definitions.
  Reject collisions and unconsumed legacy geometry. Preserve a read-only legacy
  geometry projection solely for current drawers.
- **Dependency:** Stage A and user decision on dimension overrides.
- **Expected files/modules:** `outline_db.py` replacement/split, typed package model
  and resolver, catalogue tests. Do not change component renderers.
- **Evidence required:** exact resolver matrices for canonical, alias, and variant
  cases; immutable geometry; shipped schema-v1 decode; unchanged five rasters.
- **Completion criterion:** one definition always yields one identity/topology and no
  catalogue field is silently lost.
- **Rollback boundary:** new catalogue/resolver can be reverted while the frozen
  legacy projection remains authoritative.
- **Adapter:** `legacy_geometry_projection(definition)` is permitted only here. Its
  removal condition is typed composers for every production-rendered family and no
  production import from the projection.
- **Commit boundary:** identity/catalogue commit separate from drawing work.

### Stage C — Extract proven primitives under legacy composers

- **Scope:** Move only duplicated algorithms: uniform complete-bounds fit, pin ring,
  radial label, kinked lead/sleeve, inline lead offsets, SMD pad rows, and clipped
  scallop. Consolidate TO-205/206 through one round-can composer with definition
  data. Preserve operation order and constants.
- **Dependency:** Stage A; can partly precede B if signatures remain internal.
- **Expected files/modules:** focused `packages/primitives.py` or small modules,
  TO-205/206, capacitor disc/bead, tabbed/SMD drawers and unit tests.
- **Evidence required:** exact affected-family rasters and geometry bounds tests;
  full current baselines unchanged.
- **Completion criterion:** duplicated algorithms have one implementation without
  adding flags unrelated to their primitive.
- **Rollback boundary:** one primitive/family extraction per commit.
- **Commit boundary:** separate commits for round-can consolidation, capacitor lead
  primitive, and lead/pad placement primitives.

### Stage D — Introduce typed composers for established diode packages

- **Scope:** Implement typed axial THT/MELF and two-pad SMD composers first. Feed
  physical geometry and prepared A/K/polarity annotations without component specs.
  Retain existing production routing until semantic and raster matrices match.
- **Dependency:** Stages B and relevant parts of C.
- **Expected files/modules:** typed geometry/contracts, axial and SMD composers,
  annotation preparation, package composer registry, focused tests.
- **Evidence required:** every shipped diode package definition and material case;
  exact diode baseline; bounds/state/error tests; no generic dictionaries.
- **Completion criterion:** all established shipped diode packages have typed
  semantic coverage and exact raster coverage; unsupported packages remain explicit
  text-only results.
- **Rollback boundary:** typed composer registry is unused by production until the
  gate passes.
- **Adapter:** a test-only dual-render harness may call legacy and typed paths. It is
  removed when the last package in scope is routed to the typed composer and direct
  legacy calls are deleted.
- **Commit boundary:** one composer family per commit, then a separate routing
  commit only after equivalence.

### Stage E — Integrate typed detailed-label and symbol rendering

- **Scope:** Reuse the established label text contract and UF4003 geometry to make
  the common detailed-label planner authoritative for diodes. Replace symbol
  fallback with typed symbol family drawers. Keep the resistor specialised planner
  and exact output. Add transistor semantic coverage without routing combinations
  whose correct symbol differs from the current raster until approved.
- **Dependency:** Stage D and resolution of the semantic-versus-raster conflict.
- **Expected files/modules:** presenter captions/order, shared detailed-label planner,
  render instructions, symbol typed parameters/registry, render engine.
- **Evidence required:** exact diode and resistor baselines; every planned font and
  baseline used by drawing; explicit no-fallback tests; per-symbol semantic rasters.
- **Completion criterion:** production diode rendering consumes only plan content and
  typed package/symbol instructions; resistor remains unchanged; no optional proof
  hook remains.
- **Rollback boundary:** the routing commit can revert to legacy while typed tests
  remain.
- **Adapter:** an engine branch selecting a typed label is allowed only with a fixed
  list of covered positions/types. Removal condition: typed plan is the sole engine
  input for all in-scope labels and the branch parameter is deleted.
- **Commit boundary:** planner, symbol family, diode route, and adapter deletion are
  separate cohesive commits.

### Stage F — Migrate established transistor packages and symbols

- **Scope:** Typed composers for TO-92, TO-204, round can, TO-218/220/225/247/264,
  and shipped SMD cases. Route BJT/Darlington/MOSFET/JFET/IGBT/SCR/TRIAC through
  explicit typed symbol parameters. Integrated circuits remain future v0.2 scope.
- **Dependency:** Stages B/C/E and approval of corrected transistor visuals.
- **Expected files/modules:** family geometry/composers, transistor symbol families,
  package annotations, plan integration.
- **Evidence required:** per-package and per-symbol semantic/raster fixtures; terminal
  topology tests; exact current transistor baseline before any approved semantic
  change; separately reviewed replacement golden if correctness is chosen.
- **Completion criterion:** no generic transistor subtype reaches drawing, no
  component spec reaches a package composer, and every shipped transistor has the
  intended symbol and package.
- **Rollback boundary:** package-family commits independent from the explicit visual
  correction commit.
- **Adapter:** legacy pin-label projection is allowed only for a family with missing
  typed annotation coverage. Removal condition: all terminals in that family's
  definition matrix have typed annotation tests and the projection has no callers.
- **Commit boundary:** one package family per commit; symbol semantic correction is
  a separate user-approved visual commit.

### Stage G — Reassess provisional capacitors; defer IC work

- **Scope:** Reconcile CAP-DISC/CAP-BEAD geometry with job fields, markings, colours,
  and capacitor symbol policy. Do not infer algorithms from empty capacitor files.
  Leave integrated-circuit package/symbol rendering to future v0.2 scope.
- **Dependency:** Stable target contracts from earlier stages and user decisions on
  overrides/appearance.
- **Expected files/modules:** capacitor definition/geometry/composers, presenter and
  symbol rules, targeted tests.
- **Evidence required:** exact existing capacitor baseline as the starting point;
  explicit tests showing whether job overrides should change pixels; reviewed raster
  changes for variable/trimmer or geometry corrections.
- **Completion criterion:** capacitor package data matches drawer input, all supported
  subtype symbols are explicit, and provisional text decisions are approved.
- **Rollback boundary:** disc and bead migrations separate; future empty families
  add no code until a definition and evidence exist.
- **Adapter:** no new capacitor string-qualifier adapter. If the existing legacy
  adapter remains temporarily, its removal condition is all shipped capacitor fields
  reaching typed composers with equivalence tests.
- **Commit boundary:** data contract, each composer, symbol policy, and any approved
  visual update are separate commits.

## 9. Effect on `5dcab97`

**Classification: reusable after interface changes.**

The commit is valuable evidence that one typed end-to-end slice can preserve the
established UF4003 pixels, canvas state, exact label geometry, ordered text, typed
quantity requirement, and early six-line failure. Its standard diode drawing and
axial composition deliberately reproduce legacy operation order and are suitable
starting algorithms.

It should not enter production unchanged:

- it hard-codes UF4003, `DO-204-AL`, dimensions, material, THT mount, and the
  `fast_recovery`/standard mapping;
- it defines parallel rectangle, symbol, package, text, divider, and plan types
  instead of using the application contracts;
- it duplicates the axial renderer and diode presentation order;
- its engine hook selects one position out-of-band rather than dispatching a
  complete typed plan;
- it proves one package, symbol, and three-line content case, not a registry or
  architecture.

**Recommended.** Retain its tests and expected coordinates as a migration control.
Move the reusable drawing calculations into the typed axial composer and diode
symbol family; move text/baselines into the shared detailed-label planner; obtain
dimensions from the corrected catalogue; then delete the proof-specific plan,
hard-coded guards, and optional engine hook. The deletion condition is production
UF4003 rendering through the common typed plan with the same exact raster plus full
semantic/package coverage for the diode migration stage.

## 10. Unresolved decisions requiring user approval

1. **Standard dimension overrides.** May a canonical standard outline accept
   dimension-only job overrides, or must non-nominal values select a generic/custom
   or manufacturer-specific definition? The report recommends the latter by
   default, except explicitly parameterised generic forms such as `CAP-DISC`.
2. **Printable text for custom geometry.** If standard identity plus custom
   dimensions is permitted, should the label print the standard designation alone,
   a custom marker, or a manufacturer/package designation?
3. **Dimension authority.** Which JEDEC/manufacturer documents and which value
   policy (nominal, maximum envelope, or typical) should replace unproven legacy
   numbers? Pixel-preserving legacy geometry can remain until that data is approved.
4. **Appearance overrides.** Are diode material and LED lens/wavelength package
   appearance, component annotation, or renderer style? Shipped jobs request them,
   but production currently ignores package-object material overrides.
5. **Semantic correctness versus frozen raster.** The transistor baseline includes
   generic schema subtypes falling back to NPN BJT. Should migration first preserve
   those incorrect pixels and make the semantic correction in a separately approved
   visual commit, or should the corrected semantic contract supersede the baseline
   at the transistor stage? This report recommends a separately approved correction.
6. **Capacitor symbol/text policy.** Variable/trimmer currently use a fixed symbol;
   `monolithic` and `supercapacitor` rely on fallbacks; typed and legacy caption/order
   contracts conflict. Capacitor behaviour is correctly marked provisional and must
   not define the package architecture by accident.
7. **TO-243 topology.** The base definition has no count, the drawer defaults to
   four pads, and typed resolution declares two terminals. The intended base
   designation/topology must be sourced before migration.
8. **SOT multi-lead variants.** The catalogue accepts 4/5/6/8 variants while the
   `smd3` drawer always draws three pads. Decide whether these are distinct package
   definitions/composers or unsupported aliases to remove.
9. **Physical calibration versus visual representation.** Confirm that package
   drawings remain intentionally miniature visual representations at 2 points/mm,
   rather than 1:1 physical outlines. Automated raster equality cannot decide this.

## 11. Concrete evidence index

| Major conclusion | Evidence |
|---|---|
| Production remains legacy | `src/config/config_loader.py:98`, `src/render_engine.py:105`, legacy component renderers; `docs/TODO.md` Phase 8/9 proof note |
| Typed package fields are dropped before drawing | `_legacy_render_data()` replaces a package mapping with `package["id"]`; shipped config override inventory |
| Typed catalogue loses legacy geometry | `outline_db.py` keys versus `_decode_parameters()` dataclass fields in `schema_v1.py:181`; direct runtime inventory in this audit |
| Typed variants lose identity/topology | `_alias_target()` returns `base_id`; direct resolutions of TO-220-AC, SOT-23-4, TO-264-5, and TO-243-AB |
| Six canonical/alias collisions | `tests/test_inventory.py:test_catalogue_ids_that_are_also_aliases` and live dictionaries |
| Transistor symbols fall back to NPN | adapter removes selectors but retains generic subtype; `symbols/routing.py:47`; `TRANSISTOR_DRAWERS` lacks generic keys and has `default=draw_bjt_npn` |
| Package drawers inspect component data | `registry.py:52-101`; capacitor marking builders; `led_tht.py:29-42` |
| Actual duplicate family algorithms exist | TO-205/206 source diff; capacitor disc/bead kink helpers; SMD pad-bank implementations; TO-218/264 clipped scallops |
| Universal drawer is not justified | unique TO-204 path construction; LED internals; TO-247 grouped leads; differing tab/scallop algorithms; unreachable flag-driven `smd4` |
| Complete composition is not fitted | `scale_physical()` fits passed dimensions only; axial leads, SMD pads, and labels are added afterward; TO-204 uses 1.75x rectangle reference |
| Raster starting state is exact | independent five-baseline render/PIL comparisons on 2 August 2026; `ca88d98`; typed proof test in `5dcab97` |
| Label text contract is established separately | `3203263`, `docs/SPEC.md` sections 13.1-13.2, `tests/test_label_text_contract.py` |
| Physical dimension provenance is absent | catalogue and drawer source contain values but no document/manufacturer/revision references; `Supported-Packages.md` is only a checklist |

## Verification record

### Repository and history inspected

- `AGENTS.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`, `docs/TODO.md`, baseline
  inventory/migration notes, supported-package list, schema/configuration files, all
  package and symbol drawers, shared drawing helpers, typed and legacy models,
  presenters, preflight, render engine, shipped jobs, tests, and fixtures.
- Checkpoints `ca88d98`, `3203263`, and `5dcab97`, plus recent branch history and
  clean starting status.

### Checks

- `.venv\Scripts\python.exe -m pytest`: **161 passed**, one pre-existing pytest
  cache permission warning.
- Independent CLI render + `pdftoppm -r 72` + PIL exact comparison:
  **capacitor, diode, transistor, resistor, integrated circuit all exact**, each
  596 x 842. `pdftoppm` emitted display-font diagnostics for Symbol/ArialNarrow/
  HelveticaNarrow names; comparisons still matched.
- `.venv\Scripts\python.exe -m ruff check .`: **all checks passed**.
- `.venv\Scripts\python.exe -m mypy`: **success, no issues in 18 source files**.
- Baselines were not regenerated or approved.

`git diff --check`, staged-diff review, commit details, and final status are recorded
in the hand-off after this document is checked and committed.
