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
accepted, refinements done) · 3 package geometry and pin annotations (done,
awaiting owner approval) · 3 package geometry and pin annotations · 4 component
appearance and label composition · 5 regression and baseline acceptance.

## 1. Layout scale

L7144 (38.1 × 21.2 mm) is the reference cell. Every other layout scales nominal
typography **and symbol stroke weights** by

```text
k = min(cell_width / 38.1 mm, cell_height / 21.2 mm, 1.35)
```

Extra space on larger labels may improve composition (spacing, illustration
size) rather than only enlarging text. *Stage 2 note:* symbol stroke constants
are defined at k = 1; applying k needs the layout scale to reach the symbol
composers and lands with the Stage 4 allocation change.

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

**Darlington.** PARTS draws a compact Darlington: one base plate, the output
stage running continuously to the shared collector, and a parallel driver
stage joining that collector conductor. IEC 60617 defines no separate
Darlington glyph; established references draw two nested transistors in one
envelope or a BJT symbol with a note. The compact form is retained as a PARTS
identification convention for small labels. It shows the shared collector and
two stages but not the internal driver-emitter-to-output-base connection. Diodes: half-height 0.42 of the half-frame, Zener
wings 0.5 s back and 0.3 s out, Schottky/tunnel hooks 0.6 s. Capacitor: plate
half-gap 0.12 r, plate half-height 0.55 r; polarised plates 0.16 r thick
(hollow +, solid −, IEC 60617 S00568).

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
  `LEGACY_PACKAGE_PROFILE` (2.0 pt/mm, never enlarged, reduced to fit).
  Radial cans, boxes, axial capacitors and chips keep their profiles.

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
* *Stage 3 implementation:* dipped ceramics draw an actual marking on the body
  (contrast ink from the family) when it stays at least 3.0 pt after fitting
  the legacy marking box; otherwise it is drawn below the leads at its
  prepared size. Calculated reference codes remain in the separate reference
  row; showing them on the body needs an owner-approved reference style.

## 8. Visual acceptance criteria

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
