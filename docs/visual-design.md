# PARTS Visual Design Specification (WP-04d)

Status: **approved design intent** (owner, Stage 1 acceptance with amendments).
Physical readability remains subject to WP-04b print commissioning.

Legacy values are recovered from the historical renderer `9aa1b63`, which
reproduces the owner reference sheets (`260803_*`, `260804_*`,
`example_output.pdf`). Retain the typed architecture, verified electrical data,
package identities, pinouts, polarity and quarantine behaviour; restore
appearance only. Do not restore legacy data, pin orders or architecture.

Each parameter is either a **nominal design value** (what a label uses when it
fits) or a **fit constraint** (the bounded mechanism applied only when content
would otherwise overflow).

Implementation stages: 1 audit (done) · 2 circuit symbols (provisionally
accepted) · 3 package geometry and pin annotations (provisionally accepted) ·
4 typography and composition (done, awaiting owner review) · 5 regression and
visual baseline acceptance (not started).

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
Bold for label text, regular for pin captions and the `REF.` label. PDFs start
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
| SMD diode (SMA/SMB/SMC) | moulded body 0.12, 0.2 outline, terminals 0.75, cathode stripe inside the body (0.60 grey, 15 % width) |
| Ceramic yellow / blue | body `#e2ad58` ink `#c27f49`; body `#00afd5` ink `#28638c`; formed leads 0.80 grey |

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
  monolithic THT (`CAP-BEAD`, length × width face) share one construction:
  1 pt ink rim, leads leaving the body bottom (disc ±0.28 r, block ±0.55
  half-length), a 45° form to the lead pitch, straight leads below, and an
  ink coating sleeve over the upper half of each form. Tan bodies use the
  legacy ink `#c27f49`; other bodies a 70 % darkened body colour.
* *Scale*: transistor, diode and dipped-ceramic packages use
  `legacy_package_profile(k)` (2.0 × k pt/mm, reduced to fit). Documented
  small-package enlargement: dipped ceramics may enlarge to 1.5 × nominal
  when space allows so on-body codes stay legible. Radial cans, boxes, axial
  capacitors and chips keep their profiles.

## 7. Markings and tags

* Capacitor dielectric and tolerance use knockout tags: white on black, pad
  x 0.22 × size, y 0.14 × size, optical lift 0.07 × size.
* Physical markings are drawn on the body when legible (disc
  `min(0.75 r, 0.22 × rect_h)`, bead/monolithic `min(0.60 body_h, 0.15 rect_h)`,
  ink 0.3 grey), otherwise outside.
* Provenance stays typed: actual, calculated, unknown, explicitly unmarked. A
  generic identification illustration may show a calculated code only when it
  is clearly a reference, never as a confirmed manufacturer marking.
* Marking spelling follows the verified current rules (for example `1p0C`),
  not legacy.
* *Marking provenance (owner decision, implemented):*

  | State | Body | Outside |
  |---|---|---|
  | Actual printed marking | marking, if at least 3.0 pt after fitting | marking below the leads otherwise; no calculated code |
  | Unspecified, dipped ceramic (disc, monolithic THT) | calculated code as generic identification, if legible | small `REF.` beside the body; `REF.` + code below if the code is not legible on the body |
  | Unspecified, other bodies | blank | `REF.` + code row |
  | Explicitly unmarked | blank | `REF.` + code row |

  `package_annotation_t.reference_label` marks a body marking as calculated;
  an unknown marking can never become a confirmed one. The `REF.` label is
  3.5 × k pt regular; the external code is 5.4 × k pt bold.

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
* *Generic resistor* (fixed, no package, specifications only repeating the
  value): one 13.5 × k pt value centred in a 50 % column; two lead-less band
  bodies side by side with the SMD codes beneath. Resistors with more data
  keep the detailed layout, so nothing is dropped.
* *Knockout tags*: `[[…]]` markup, white text on a black box (legacy padding);
  used for capacitor dielectric/material badges and the capacitance tolerance.
* *Outline*: 0.1 pt black at 50 % alpha, still controlled by `draw_outlines`.

**Fit exceptions on the shipped workshop jobs** (all four layouts verified):
the 12 six-line transistor labels reduce uniformly to 96 % of nominal on
L7144, L7157 and Avery 5260 (title 8.65 pt on L7144); no other workshop label
is reduced. EJ_RANGE_24 needs no reduction.

**Deviations from legacy appearance (open for owner review)**

* Metal cans are smaller than legacy: legacy drew them past their package
  rectangle, which the bounds rules forbid (TO-205 about 12 pt vs 19 pt).
* Discs are drawn to their real diameter (with the 1.5 × enlargement);
  legacy used a 7 mm default diameter for every disc.
* The round-lens LED package is still the front-view composer at physical
  scale; legacy drew a larger side view. Not in the Stage 3 package scope.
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
5. **Marking provenance:** actual, calculated, unknown and unmarked states stay
   distinguishable; calculated codes never appear as confirmed markings.
6. **Consistent typography:** one nominal hierarchy per sheet; any reduction is
   an exception recorded by preflight.
7. **Bounds:** all primitives inside their planned rectangles and the label
   content area, with safe edge clearance.

Criteria 1, 2 and the symbol part of 7 are enforced by
`tests/test_symbol_geometry.py`; the others are verified with Stages 3–5.
