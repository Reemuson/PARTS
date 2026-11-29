# PARTS Visual Design Specification (WP-04d)

Status: **screen-reviewed and accepted at `c741c85`**.
Physical readability remains subject to WP-04b print commissioning.

Legacy values are recovered from the historical renderer `9aa1b63`, which
reproduces the owner reference sheets (`260803_*`, `260804_*`,
`example_output.pdf`). The accepted design uses the typed architecture, verified electrical data,
package identities, pinouts, polarity and quarantine behaviour.

Each parameter is either a **nominal design value** (what a label uses when it
fits) or a **fit constraint** (the bounded mechanism applied only when content
would otherwise overflow).

Implementation stages: 1 audit (done) · 2 circuit symbols (provisionally
accepted) · 3 package geometry and pin annotations (provisionally accepted) ·
4 typography and composition (implemented) · 5 regression and comparisons
(complete, awaiting owner visual acceptance).

## 1. Layout scale

L7144 (38.1 × 21.2 mm) is the reference cell. Every other layout scales nominal
typography **and symbol stroke weights** by

```text
k = min(cell_width / 38.1 mm, cell_height / 21.2 mm, 1.35)
```

Extra space on larger labels may improve composition (spacing, illustration
size) rather than only enlarging text. Implemented in Stage 4
(`planning/preflight.layout_scale`): k scales typography, divider, margins,
pin captions, reference codes, the package nominal (2.0 × k pt/mm) and every
symbol stroke (`families/api.scale_strokes`). Resulting k: L7144 1.00, L7157
1.146, EJ_RANGE_24 1.35 (capped), Avery 5260 computed from its cell.

## 2. Label composition (nominal at k = 1)

| Parameter | Nominal (legacy) |
|---|---|
| Horizontal inset | 3.6 pt (0.05 in) each side |
| Text column | 67 % of usable width |
| Text block | vertically centred, natural leading |
| Title | 9.0 pt |
| Classification / package designation | 5.4 pt, black |
| Specification lines | 5.4 pt, line pitch 1.25 × size |
| Spacing | title advance 1.2×, designation 1.5×, divider gap 1.2× |
| Divider | 0.6 pt black, 75 % of text column |
| Subscripts | 0.72 × size |
| Cell outline (`draw_outlines`) | 0.1 pt black at 50 % alpha; stays configurable |
| Symbol area (semiconductors, capacitors) | right column, top 60 % of height |
| Package area | right column, bottom 32 % of height, 90 % width |

Family-specific composition (for example resistors) is retained where it exists.

**Fit constraints.** Text reduction is an exceptional fit mechanism, not
per-label optimisation: sizes stay nominal unless a line would overflow, and a
reduced line shrinks uniformly with its role group. Never truncate electrical
information or part numbers; fail preflight instead. Preserve content bounds and
safe clearance from label edges.

## 3. Strokes and joins

Semantic shared constants (`src/symbols/composers/common.py`):

| Constant | Width | Use |
|---|---|---|
| `BODY` | 1.2 pt | circles, leads, conductors, gates, channels |
| `BAR` | 2.0 pt | BJT base plate, JFET channel |
| `CATHODE` | 1.6 pt | diode, thyristor and varactor cathode bars and their variants |
| `CAPACITOR_PLATE` | 1.2 pt | capacitor plates (own constant although equal to `BODY`) |
| `ARROW_SHAFT` | 1.0 pt | free-standing arrows (LED, photodiode, adjustment) |
| `THIN` | 0.9 pt | polarised-plate outline, + sign |

All strokes use **butt caps and mitred joins**. Every connected run (lead → knee
→ terminal, Zener/Schottky/tunnel bars, gate take-offs, MOSFET body to source)
is one continuous path. Separate segments remain only where a gap or a
junction is electrically meaningful: enhancement-channel gaps, capacitor plate
gap, insulated-gate gap, and T junctions (base lead on base plate, Darlington
driver on the shared collector, dual-diode tap).

## 4. Arrowheads

An arrowhead is a filled, unstroked triangle defined by its **longitudinal
centre** (midpoint between tip and base), a direction and a length; half-angle
0.6 rad (legacy). Complementary devices reverse direction about the same
centre, so the footprint along the conductor is identical.

| Device | Anchor | Length |
|---|---|---|
| BJT, Darlington, IGBT emitter | 0.56 of the emitter diagonal run | 0.22 r |
| Multi-emitter BJT | 0.66/0.42 (two) or 0.70/0.56/0.32 (three), outermost first | 0.18 r |
| MOSFET body | midpoint between channel and terminal lines | 0.19 r |
| JFET gate | x = −0.55 r on the gate conductor | 0.19 r |

Direction: NPN and N-channel IGBT outward; PNP and P-channel IGBT inward;
N-channel MOSFET/JFET towards the channel; P-channel away from it.

## 5. Symbol proportions (ratios of circle radius r)

Circle `r = 0.80 ×` half the symbol frame (legacy `0.40 × min(rect)`); terminals
at 1.2 r. BJT: base plate x −0.25 r, half-height 0.70 r; collector/emitter
take-off ±0.30 r, knee (0.45 r, ±0.90 r); Darlington driver offset −0.30 r.
MOSFET: gate plate −0.55 r, channel −0.30 r, terminals 0.45 r, half-height
0.70 r, enhancement sections ±(0.367–0.70) r and ±0.167 r, drain/source at
±0.533 r. JFET channel −0.25 r. IGBT: insulated gate −0.55 r, channel −0.30 r,
bipolar output as BJT.

**Gate connection (legacy source offset).** A single insulated gate (MOSFET
enhancement and depletion, IGBT) is one mitred L: the lead enters at the
source/emitter end of the gate plate (−0.70 r) and the plate rises to +0.70 r.
The insulation gap to the channel is unchanged. Multiple independent gate
sections keep one centred lead per section.

**Multiple collectors or emitters.** Branches fan from distinct base-plate
take-offs (|y| = 0.15/0.62 r for two; 0.05/0.37/0.69 r for three) to distinct
knees on a 0.92 r arc (x = 0.70/0.30 r; 0.80/0.52/0.24 r) and drop to separate
terminals. The take-off nearest the centre feeds the outermost knee, so
branches never cross; conductors stay at least 0.2 r apart and knees stay inside
the enclosure. Each emitter carries its own full-size arrow at a staggered
anchor. A single branch keeps the legacy reference geometry.

**Darlington.** The compact Darlington is the owner's preferred established
drawing convention (owner decision, WP-04d), for NPN and PNP alike: one base
plate, the output stage running continuously to the shared collector, and a
parallel driver stage joining that collector conductor (double collector
line). It keeps complementary arrow symmetry, the shared stroke weights and
mitred joins. It is not replaced by a two-transistor schematic and carries no
compensating text annotation.

Diodes: half-height 0.42 of the half-frame, Zener wings 0.5 s back and 0.3 s
out, Schottky/tunnel hooks 0.6 s. Capacitor: plate half-gap 0.12 r, plate
half-height 0.55 r; polarised plates 0.16 r thick (hollow +, solid −, IEC 60617
S00568).

Electrically corrected content takes precedence over legacy: Darlington
second stage, PNP direction, multi-emitter, SCR/TRIAC cathode-side gate,
dual-diode topologies, polarised capacitor plates.

**Dual diodes** share one reusable element (triangle plus junction-specific
bar) and three topologies with a centre tap on the shared node: series
(A1 → K2, tap K1/A2), common cathode (tap K), common anode (tap A). A typed
`junction` (`pn` or `schottky`) selects the bar. Subtypes `dual_series`,
`dual_common_cathode`, `dual_common_anode`; `junction` is rejected elsewhere.
Plain duals: element half-height 0.28 r, shared-node half-gap 0.22 r. Schottky
duals keep the legacy 0.6 s hooks on 0.20 r elements; the shared node widens by
the hook plus 0.06 r so the tap stays distinct from both inner hooks, and the
outermost hook stays inside the frame.

**Polarised capacitor.** The hollow positive plate, solid negative plate and
explicit + marker are retained (owner decision).

## 6. Package illustration (Stage 3–4)

**Orientation.** Inline leaded semiconductors (TO-92, TO-126/225, TO-220,
TO-247, TO-218, TO-264, TO-243) are drawn horizontally, body left, leads right.
Geometry and terminal positions rotate together, preserving verified physical
pin identities. Each composer documents its viewing direction (front, top or
bottom view).

**Fonts.** Arimo Regular and Bold from one pinned upstream build (commit
`4a6255f`, version 1.33), embedded, with explicit weights and no system-font
use; provenance, licence and SHA-256 hashes in `assets/fonts/PROVENANCE.md`.
Bold for label text and regular for pin captions. PDFs start
on an embedded plan font, so no unembedded base-14 font is referenced.

**Pin captions.** Nominal 3.5 pt regular weight at k = 1, scaled with
typography. Caption at the lead end; centre caption on the centre-lead axis;
outer captions displaced symmetrically outward only as far as their measured
bounds require. One shared helper for 2–N inline terminals. No leaders or extra
legs. SOT and metal-can captions associate directly with their terminals.

**Scale.** Nominal 2.0 pt/mm (legacy), constrained by available space,
readability and caption fit; relative sizes within a family stay meaningful.
Documented enlargement for very small packages (0805/0603 chips, SOD, SOT)
preserves proportions.

**Materials (legacy palette).**

| Material | Colours |
|---|---|
| Epoxy body | 0.12 grey; SMD outline 0.2 |
| Tin leads / SMD terminals | 0.75 grey (SMD diode terminals 0.80) |
| Metal tab | 0.82 grey; mounting hole white |
| TO-225 metal pad | 0.25 grey |
| Metal can (TO-204/205) | fill 0.78/0.77/0.76, rim 0.68/0.67/0.66 at 1.0 pt; insulated pins ringed (ring 0.1/0.35/0.9, core 0.92) |
| Axial bodies | split gradient top → mid → bottom (already retained) |
| SMD diode (SMA/SMB/SMC) | moulded body 0.12, 0.2 outline, terminals 0.80, cathode stripe inside the body (0.60 grey, 15 % width) |
| Dipped ceramic | body `#e2ad58`, rim and sleeve ink `#c27f49`, tin leads at 0.75 grey |

**Capacitor package forms are distinct** and never conflated:

* *ceramic disc* — round dipped body with rim, splayed formed leads;
* *monolithic THT ceramic* — rectangular dipped body with formed leads
  (multilayer construction, leaded package);
* *SMD MLCC* — two-terminal chip with end terminations.

Multilayer construction does not determine physical geometry.

**Stage 3 implementation record.**

* *Inline leaded packages* (`helpers/leaded_side_view.py`): TO-92, TO-225,
  TO-220 (AB and AC slots), TO-218, TO-247, TO-264 and TO-243 share one
  horizontal construction. View: standard front view (marked face to the
  viewer, leads down) rotated 90° anticlockwise, so front-view left-to-right
  becomes bottom-to-top and **terminal 1 is the lowest lead**. Tab (0.82 grey)
  with white hole on the left for tabbed outlines; TO-220 uses the JEDEC
  nominal Ø3.8 mm hole. TO-92 leads are drawn up to twice the body length;
  tabbed outlines up to the body length (visual profile).
* *Pin captions*: one left-aligned column 0.8 pt right of the lead ends.
  Captions stay on their leads when the pitch clears the measured caption
  heights plus 0.5 pt; otherwise all spread symmetrically about the centre
  line to that minimum pitch, so an odd centre caption stays on the centre
  lead. Leader lines are removed from every caption helper. Captions are
  prepared once (`families/captions.py`) at 3.5 pt.
* *Metal cans* (`helpers/metal_can.py`): TO-204 restores the legacy flange
  (centre arc r, tangent sides, filleted tips) from the catalogue's existing
  corner and arc radii; nickel fill with rim, white holes, blue glass-seal
  rings (outer 3 × core), captions radially outside each pin and the case
  caption on the flange. TO-205/TO-206 use the same can material, dark seal
  rings (outer 2 × core) on every pin, and radial captions.
* *TO-205-AD / TO-206-AA lead arrangement* (owner decision; onsemi 206AA,
  TT Electronics 2N3053 p.3): underside view, leads on a 90° grid of the lead
  circle (Ø5.08 mm TO-205-AD, Ø2.54 mm TO-206-AA): pin 1 left (180°), pin 2
  above centre (90°), pin 3 right (0°); index tab at lower-left (225°).
  Terminal functions stay device-specific (2N3053: 1 E, 2 B, 3 C). The can
  is anchored low so the top caption shares the region height, and its scale
  is capped so every radial caption stays inside the package bounds.
* *SMD diodes*: epoxy 0.12 body with 0.3 pt outline (0.2 grey), 0.80
  terminations, 0.60 grey cathode stripe inside the body flush with the
  cathode end, 15 % of body length. Chip resistors and MLCCs are unchanged.
* *Dipped ceramics* (`helpers/dipped_radial.py`): disc and rectangular
  monolithic THT (`CAP-BEAD`, length × width face) share a 1 pt rim and a
  45° form to the specified pitch. The straight exposed sections extend
  by 24 % of the drawn body height below the bends. The ink coating
  covers the upper half of each bend and overlaps the body. The disc
  marking sits in the centre at up to 0.75 r in measured text height.
  The monolithic marking uses up to 60 % of the body height.
* *Scale*: transistor, diode and dipped-ceramic packages use
  `nominal_package_profile(k)` (2.0 × k pt/mm, reduced to fit). Documented
  small-package enlargement: dipped ceramics may enlarge to 1.5 × nominal
  when space allows so on-body codes stay legible. Radial cans, boxes, axial
  capacitors and chips keep their profiles.

**Package drawing review.** The illustrations use nominal front or underside
geometry scaled to fit the label. The shortened visible leads, pin caption
spacing, shoulder transitions, chamfers and recesses are illustration
choices where the catalogue does not record a sourced dimension.

| Package | Dimensions and design choices |
|---|---|
| TO-92 | Straight nominal 1.27 mm pitch, 4.8 mm body and equal leads. Formed leads vary by part. |
| TO-220 AB and AC | 10 mm tab width, Ø3.8 mm hole 2.8 mm from the tab top and 2.54 mm grid. AC uses the two outer positions with an empty centre slot, following [onsemi Case 221B](https://www.onsemi.com/pdf/datasheet/mbr735-d.pdf). |
| TO-225 | 7.8 × 11 mm face, 2.28 mm pitch and Ø3.2 mm hole at 3.75 mm, within the [Diodes TO-126 drawing](https://www.diodes.com/assets/Package-Files/TO126.pdf) ranges. The dark hole surround is illustrative. |
| TO-218 | The 15 × 20.3 mm outline, 5.45 mm pitch and Ø4.1 mm hole are within the [onsemi Case 340D](https://www.onsemi.com/download/data-sheet/pdf/tip35a-d.pdf) limits. The tab split, offset, chamfer and recess are nominal. The owner's TIP35C record uses the earlier TO-218 variant. |
| TO-247 | 15.9 × 20.9 mm face, 5.44 mm pitch and Ø3.6 mm hole, consistent with [Diodes TO247 Standard](https://www.diodes.com/assets/Package-Files/TO247_Standard.pdf) and the hole station of [Type WH](https://www.diodes.com/assets/Package-Files/TO247-Type-WH.pdf). The illustrated recesses are variant details. |
| TO-264 | 20 × 26 mm face, 5.45 mm pitch and Ø3.3 mm hole from the representative [Renesas TO-264A drawing](https://www.renesas.com/en/document/psc/package-drawing-264-3pin-prss0003zn). Hole offset and shoulder geometry are nominal. The [onsemi MJL21194 Case 340G](https://www.onsemi.com/pdf/datasheet/mjl21193-d.pdf) has a taller face. |
| TO-243 / SOT-89 | 4.5 × 2.5 mm moulded face and 1.5 mm lead pitch from the [Vishay SOT-89 outline](https://www.vishay.com/docs/72710/72710.pdf) and [Nexperia BCX56](https://assets.nexperia.com/documents/data-sheet/BCX56_SER.pdf). The tab is associated with pin 2. |
| TO-204, TO-205, TO-206 | The enlarged region holds the flange, ringed pins and radial captions. The TO-205/TO-206 lead circles follow [TT Electronics 2N3053](https://www.ttelectronics.com/TTElectronics/media/ProductFiles/Datasheet/2N3053.pdf) and [onsemi Case 206AA](https://www.onsemi.com/download/package-drawing/pdf/206aa.pdf). The TO-204 flange and seals retain the legacy appearance. |
| Round LED | Dome left and parallel tin leads right. The 5 mm lens, 8.6 mm body length, 2.54 mm pitch and roughly 5.9 mm flange follow the representative [Kingbright WP7113 drawing](https://www.kingbrightusa.com/images/catalog/spec/wp7113id5v.pdf). Displayed leads extend up to one body length. The flange depth and leadframe profile are illustrative. |

**LED material and polarity.** A clear lens reveals the internal metal and
uses a soft wavelength glow in the dome. A diffused lens uses a denser tint.
An explicit A/K assignment shows the shorter cathode and anvil, the longer
anode and post, and the captions in terminal order. Without an assignment
the leadframe has two equal shanks and the lead ends are uncaptioned. The 24
workshop LED records lack terminal assignments. The listed supplier part
number, wavelength and lens style do not establish the numbered terminal
mapping for the stock. For example, see the [Jaycar ZD0152 listing](https://www.jaycar.com.au/red-5mm-led-1200mcd-round-clear/p/ZD0152).

**Manufacturer-specific limitations.** The TO-225 hole surround, TO-218
chamfers and recesses, and TO-247 recess profiles depict representative
mouldings. TO-264 mounting-hole offsets and shoulder transitions vary by
manufacturer. Draft angles, seams and ejector marks are omitted. The
accepted semiconductor outlines depict package recognition features.

## 7. Markings and tags

* Capacitor dielectric and tolerance use knockout tags: white on black, pad
  x 0.22 × size, y 0.14 × size, optical lift 0.07 × size.
* A supplied physical marking takes precedence over the calculated code.
  A marking that fits below 3 pt on a capacitor body moves below the leads.
  A fixed external row uses 10 % of the illustration height. A marking's
  presence, length and placement leave the package scale and position fixed.
  On marked radial cans, body text fits in the area clear of the polarity
  stripe.
  Explicitly unmarked capacitor bodies stay blank, with any calculated code
  in the external row. Other unspecified capacitor packages also use the
  external code row. The external nominal size is 5.4 × k pt bold.
* Generic dipped ceramics may carry the calculated code directly. Below
  10 pF they use the legacy literal value in pF, so `1C` on an identification
  label means 1 pF ±0.25 pF. The default encoder supports the IEC form
  `1p0C`. From 10 pF both use the existing three-digit pF convention.
  The tolerance letter is emitted only for an exact match in the applicable
  unit. For example, F is absolute below 10 pF and relative from 10 pF.
  The compact spelling was recovered from `9aa1b63`. Its meaning is
  specific to these ceramic labels. Manufacturer codes can reuse the same
  characters. See [Vishay's IEC capacitance code table](https://www.vishay.com/docs/23140/geninfodcdiscrfisafe.pdf)
  and [TDK's ordering code examples](https://product.tdk.com/en/system/files/dam/doc/product/capacitor/ceramic/mlcc/catalog/mlcc_highreliability_general_en.pdf).
* Provenance is retained in `spec.marking` and
  `package_annotation_t.calculated_body_marking`. Calculated body ink is
  dark grey. The label uses no printed `REF.` annotation.
* SMD resistor markings stay on the body when they fit at 3 pt or larger.
  Otherwise the actual marking sits 1.5 pt above the chip. Calculated
  resistance-code references sit below the illustration, with any reference
  that exactly matches the actual marking omitted.

## 8. Stage 4 implementation record

* *Text* (`planning/label_text.py`): title 9 × k, designation 5.4 × k,
  specifications 5.4 × k pt, black; legacy advances (title 1.2, designation
  1.5, divider-to-spec 1.2, spec 1.25 × size) and legacy block centring, then
  nudged so the real ink extent stays inside the column (1.5 × k pt clearance).
  Divider 0.6 × k pt black at 75 % of the text column. Rows share one row box.
* *Fit*: a role shrinks only if one of its rows is wider than the column
  (specifications shrink together); the block shrinks uniformly only if it is
  taller than the column. Minimums 6.0 pt title, 4.5 pt others; below that
  preflight fails. Every reduction is a `W_TEXT_REDUCED labels[i]` warning.
* *Allocation*: horizontal inset 3.6 × k pt; text column 67 % of the usable
  width; illustration column with 2 × k pt vertical clearance, symbol in its
  top 60 %, package in its bottom 32 % at 90 % width (`families/api`).
  Capacitors use 52 % for the symbol and retain 32 % for the package, with
  the independent marking row below it. The radial can uses a full-width
  40 % package region and 44 % for the symbol. The taller region provides
  clearance for the can, leads and polarity captions.
* *Capacitor temperature*: use one unit for the range and an explicit sign
  on a positive upper limit, for example `T_op = −55…+125 °C`.
* *Generic resistor* (fixed, no package or additional specifications):
  one 13.5 × k pt value centred vertically in a 50 % column. The adjacent
  column stacks the available four- and five-band references using the
  nominal RES-AXIAL outline (6.3 × 2.5 mm). The bodies and SMD references
  are centred as one group. A supplied tolerance appears as a reduced-size
  knockout tag beside the value. Zero ohms uses one body with one black band.
  An unknown tolerance leaves its band position empty.
* *Package-specific resistor*: the detailed layout centres the physical
  package and reference codes together. RES-AXIAL and legacy axial
  outlines use the resolved body length and diameter. The visible
  designation is `Axial`. For a known configuration, set
  `spec.band_count` to `4` or `5` with a supported tolerance. The
  calculation must represent the specified resistance exactly. An explicit
  package body style selects the coating. With no band count, the available
  encodings remain identification references.
* *Shared axial resistor illustration*: both layouts use the axial
  cylindrical composer and one visual profile. The default coatings are
  warm cream for four-band and zero-ohm bodies and muted blue for
  five-band bodies. A soft three-stop gradient, rounded ends and a thin
  outline define the body. The tin-grey lead width targets 19 % of the
  body diameter with a 0.7 pt legibility minimum. The exposed leads
  each target 30 % of the body length. Bands occupy 9 % of body length
  with a larger gap before tolerance. Gold and silver use subdued
  highlight rows. Calculated references are separate from physical
  SMD markings.

* *Knockout tags*: `[[…]]` markup, white text on a black box (legacy padding);
  used for capacitor dielectric/material badges and the capacitance tolerance.
  A generic fixed capacitor places its tolerance beside the capacitance in the
  title at a reduced size; a part-numbered capacitor places it beside the `C =`
  value at specification size.
* *Leaded capacitor dimensions*: through-hole radial packages show lead pitch
  only when the job specifies it. Radial cans show the specified parts of pitch
  and body diameter × height on one specification line. Catalogue default sizes
  are never printed.
* *Outline*: 0.1 pt black at 50 % alpha, still controlled by `draw_outlines`.

**Fit exceptions on the shipped workshop jobs** (all four layouts verified):
the 12 six-line transistor labels reduce uniformly to 96 % of nominal on
L7144, L7157 and Avery 5260 (title 8.65 pt on L7144); no other workshop label
is reduced. EJ_RANGE_24 needs no reduction.

**Approved differences from the historical appearance**

* Metal cans use an enlarged illustration region and stay within the label
  bounds. Caption clearance constrains the printed diameter.
* Discs are drawn to their real diameter (with the 1.5 × enlargement);
  legacy used a 7 mm default diameter for every disc.
* On wide layouts (L7157, EJ_RANGE_24, 5260) the 67 % text column leaves
  open space between text and illustrations; the approved 1.35 cap and
  height-limited k keep text at legacy proportions rather than filling it.

## 9. Visual acceptance criteria

1. **Symbol connectivity:** every conductor reaches its terminal; connected
   runs are continuous mitred paths; gaps exist only where electrically
   meaningful; gate, tap and base junctions touch their conductor.
2. **Complementary geometry and arrow direction:** complementary pairs are
   identical except for arrow direction; arrow centres and footprints coincide;
   every arrow points in its absolute electrical direction (section 4).
3. **Terminal correspondence:** captions name the verified terminal functions
   in physical order and orientation; rotation never reorders pins.
4. **Caption legibility:** captions at nominal size or the documented fit
   minimum, no overlaps, centre alignment preserved.
5. **Marking provenance:** the typed route preserves actual, calculated,
   unknown and explicitly unmarked states. Visible placement follows §7.
6. **Consistent typography:** one nominal hierarchy per sheet; any reduction is
   an exception recorded by preflight.
7. **Bounds:** all primitives inside their planned rectangles and the label
   content area, with safe edge clearance.

Criteria 1, 2 and the symbol part of 7 are enforced by
`tests/test_symbol_geometry.py`. Regression tests cover package captions,
formed leads, markings and all shipped jobs on all supported layouts.
The [external archive](development.md#reproduce-historical-output) retains the close-out comparison under
`archive/wp04d-c741c85/closeout/` and the axial resistor comparison and full
L7144 proof under `archive/wp04d-c741c85/axial/`. The close-out compares
historical renderer `9aa1b63`, provisional revision `72c8326`, and the
close-out that preceded axial consolidation. For the historical LED crops,
the review used an overlay drawn by the original side-view helper because
the historical CLI left that package region empty. See
[development](development.md) for historical recovery.

## 10. Mechanical fastener labels

Stacked arrangement (see `mechanical-fasteners.md` §12): text uses the legacy
typography, is top-aligned at its content height, and the illustration takes
the remaining height. The side profile is drawn at 1:2 (otherwise at the largest
multiple of 5 % that fits, applied to the whole geometry, with an `NN%` mark
naming the actual scale; none at 50 %) on a common right-hand tip datum, with a V
thread profile at or above 1.2 pt drawn pitch and a simplified thread below.
There is no socket-depth hint line. The head end view, when it fits without
reducing the profile or touching the scale mark, sits immediately left of the
head at a 2 pt × k gap. Material and finish colours are unchanged.

WP-05c heads (`mechanical-fasteners.md` §13.3), screen-reviewed on all four
layouts including L7144:

- Button: a half-ellipse dome from the bearing face. The flanged form adds a
  collar of dc × c under the dome and an inner dk ring in the end view.
- Countersunk: a cone from dk at the top of the head to d at the bearing
  plane. The drawn length is the overall nominal length.
- Hexagon: across-corners side view (height e, face edges at ±e/4), and a
  corners-up hexagon end view. The bolt and the screw share it.
- Socket heads share the hexagon recess end view. The envelope height is the
  largest of dk, dc and e.

WP-05d.1 set screws (`mechanical-fasteners.md` §14), screen-reviewed on all four
layouts in `out/review/set-screws.pdf`:

- Headless: the threaded body is the whole side profile; the left end is flat.
- Flat and cup points end in a 45° chamfer to the tip face; the cup is a dark
  cutaway recess in the face. The cone is a 90° point (120° when short). The
  dog is a plain cylinder after a 45° chamfer.
- The end view is a circle of the major diameter, a thin thread-root circle
  and the hexagon socket in the recess colour.
- Specification lines no longer repeat coverage that follows from the
  subtype or standard (hexagon bolt, hexagon screw, set screws).

WP-05d.2 nuts (`mechanical-fasteners.md` §15), screen-reviewed on all four
layouts in `out/review/nuts.pdf`; awaiting owner visual acceptance:

- The primary view is the face view, corners up and down, right-aligned on
  the datum (its width is s). The across-corners side profile sits
  immediately to its left at one gap and the same scale, and is dropped
  rather than reducing the face view. Scale: nominal 50 %, 5-point steps,
  `NN%` mark, 10 % minimum, as for screws.
- Plain nut face: the hexagon, a thin bearing (chamfer) circle dw, the bore
  at D1 in the recess colour and a thin three-quarter arc at D, open
  upper-right (conventional internal thread). The arc is omitted when the
  drawn gap between D1 and D is under 0.3 pt.
- Side profile: a hexagon prism with face edges at ±e/4 and straight corner
  cuts for the 30° chamfers (both faces for plain nuts, the bearing face
  only for insert nuts).
- Nylon insert nuts are viewed from the insert side: metal collar, then the
  insert ring left unfilled (paper white) inside a thin outline, then the
  bore. No insert colour is claimed for stock. The side profile adds the
  collar with a crimped lip.
- Nut property classes print as `Class 8`; the wrench size `s = 10 mm`
  prints when printable, and a height `m = …` only when supplied.

WP-05d.3 washers (`mechanical-fasteners.md` §16), screen-reviewed on all four
layouts in `out/review/washers.pdf`; awaiting owner visual acceptance:

- Text is stacked, content-dependent and top-aligned: the nominal size title
  (`M6`), `ISO 7089 Plain Washer`, `ID = 6.4 mm · OD = 12 mm`,
  `Thickness = 1.6 mm`, then `Steel · Clear zinc · 200 HV`. No pitch. With a
  part number or supplier part number as the title the nominal size leads the
  first line (`M6 · ID = … · OD = …`).
- The primary view is the face view, a circle of the outside diameter
  right-aligned on the datum, with a clear open bore (paper white) at d1. The
  edge view (thickness × outside diameter) sits immediately to its left at one
  gap and the same physical scale. It is dropped rather than reducing the face
  view, and also when its drawn thickness is under two edge widths (M2
  washers), where it would read as a stroke. Scale: nominal 50 %, 5-point
  steps, `NN%` mark, 10 % minimum, as for screws and nuts.
- ISO 7090 adds a restrained chamfer: a thin circle inside the outside edge in
  the face view and straight corner cuts on the face-side corners of the edge
  view. The chamfer size is a drawing proportion (0.4 of the thickness, at
  most a quarter of the annulus) and is never printed.
- Colours are the existing material and finish colours. Only nominal values
  (explicit job values and the standards' nominal d1, d2, h) print;
  illustrative values never do.

WP-05e.1 imperial fasteners (`mechanical-fasteners.md` §17), screen-reviewed
on all four layouts in `out/review/imperial.pdf`; awaiting owner visual
acceptance:

- Titles `#6-32 × 1/2″`, `1/4-28 × 1″`, `1/4-20` (nut), `1/4″` and `#10`
  (washers), using the double prime ″ (Arimo covers it). The first line is
  the series (`UNC`, `UNF`, or `UNC-2A` with a stated class) in place of the
  metric pitch, then `Grade 5` when stated.
- Inch dimensions print as exact binary fractions (`s = 7/16″`) or decimal
  inches (`ID = 0.219″`); metric parts keep millimetres.
- Drawings reuse the metric composers and illustrative proportions at the
  same nominal 50 % scale, 5-point steps, right-hand datum and face-first
  nuts and washers; no new drawing elements.

WP-05e.2 ASME screws and bolts (`mechanical-fasteners.md` §18), screen-reviewed
on all four layouts in `out/review/asme.pdf`; awaiting owner visual
acceptance:

- The identity row names the standard and product (`ASME B18.3 Socket Head
  Cap Screw`, `ASME B18.3 Cup Point Set Screw`, `ASME B18.2.1 Hex Head Bolt`,
  `ASME B18.2.1 Hex Cap Screw`, `ASME B18.3 Half Dog Point Set Screw`); the
  edition is not printed.
- The first specification line shows the supplied series or thread form and
  class (`UNC`, `UNRC-3A`, `UNC · Grade 5`); the numbered-size parts carry no
  SAE grade.
- Illustration scale, 5-point steps, right-hand datum, fractional inch
  dimensions and optional secondary views are unchanged; no new drawing
  elements. The longest name (`ASME B18.3 Countersunk Head Socket Screw`)
  shrinks to 4.6 pt on L7144 by the existing text-fit rule.
- Standard-derived head and drive proportions replace the illustrative ones
  for these forms, so inch heads differ visibly from the generic imperial
  gallery. The four `fasteners_imperial.json` plans changed only by the
  UN basic minor diameter.


WP-05e.3 ASME nuts and washers reuse face-first drawings, optional adjacent
side or edge views, and the existing 50 % nominal scale with downward
5-point increments. Product names preserve ASME styles, including Type A
Narrow and Wide and Type B Narrow, Regular and Wide. Numbered Type A rows
with no width-series designation print as Type A. Nut labels retain the
supplied thread series and class, and show a supplied grade when present.
Washer labels show the nominal compatible size and basic or supplied
dimensions in inches. Maximum-only locknut wrench dimensions, insert
proportions and drawing-only thread spans stay out of specification text.

Screen review covered all four layouts in `asme-nuts.pdf` and
`asme-washers.pdf`, including the L7144 pages at close scale. The L7144
secondary text uses the existing text-fit reduction for longer style names.
The largest wide washers step down to 10% on L7144. Physical print
commissioning and owner acceptance remain open.
