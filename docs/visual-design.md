# PARTS Visual Design Specification (WP-04d)

Status: **screen-reviewed and accepted at `c741c85`**.
The v0.6.0 artwork was accepted on monochrome prints in December 2026. Its
colours were reviewed on screen, not on a colour print.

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

### Vacuum-tube labels

The same hierarchy as a semiconductor label: title (9 pt), one designation line
(class and base), divider, then `symbol = value` cells at one size and pitch.
Differences:

- The block is top-aligned, 3 × k pt below the cell top, so that every tube on a
  sheet starts at the same height.
- Cells share aligned columns where they fit, otherwise rows are filled by width.
  Text is reduced to no less than 85 % of nominal before a value is left off.
- Typical figures end in "typ"; limits and bounds have no mark.
- The rating system is a reversed tag on the title row, as a resistor shows its
  tolerance. A row with a tag (where the title has no room) has 0.2 × size more
  leading above it.
- Drawing columns are fixed for each layout: base view only on narrow cells,
  symbol beside base view on 24–26 mm cells, symbol above base view on cells of
  80 pt or more.
- A symbol envelope is as tall as the base outline where the box allows, and the
  two share a centre line.
  Envelope, leads and base outline use a 0.65 × k pt stroke (electrodes 1.8
  times that), finer than `BODY` because a tube symbol has many lines at a
  2 pt pitch.
- Base captions are 4.2 × k pt (at most 5.6 pt, at least 4 pt), with a nominal
  outline radius of 11 × k pt (12.5 × k where the symbol is beside the base).
  Bases are drawn from below and carry no view caption.
- A symbol beside a base view has pin numbers at its lead ends, between 4 pt and
  4.2 × k pt. Numbers that would touch part along the edge of the symbol, by at
  most 2.2 pt each. Every lead must still end within the span of its own number
  (tolerance 0.1 pt), and any other number must be at least 1.5 times as far from
  the lead end. Numbers must keep two word spaces of the larger type from every
  base caption, leave the base view as it is, cost no value and no title or
  designation size, and take at most 25 % of the symbol's height and 0.3 pt of
  the specification size. If they cannot, the symbol has none. These limits were
  accepted on monochrome prints.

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

A tube symbol has strokes of several weights. Strokes of one weight that meet end
to end are one path. Where the weights differ (cathode bar and lead, heater and
lead), each stroke keeps its weight and the outer corner is filled to the mitre
point (`src/families/vacuum_tube/joins.py`).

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
TO-247, TO-218, TO-264 and TO-243, which is SOT-89) are drawn horizontally, body left, leads
right. Geometry and terminal positions rotate together, preserving verified
physical pin identities. Each composer documents its viewing direction (front,
top or bottom view).

**Agreement with the symbol.** The body stays left whatever the pins do (owner
decision, December 2026), so that a row of labels reads alike. The upper lead
of an in-line outline is therefore not always the upper terminal of the symbol:
the pin captions say which is which.

A small metal can (TO-205, TO-206) has no such side. Where its pin functions
give one main pair and one control terminal (C/E with B or G, D/S with G, A/K
with G, and MT2/MT1, T2/T1 or A2/A1 with G), it takes the quarter turn of the
underside view nearest the symbol's layout with C, D, A or MT2 above E, S, K or
MT1. It is a true turn, never a mirror image; tab and pin numbers move with the
pins. Without a pinout, or with any other set of functions, the standard view
is kept.

SOT-23, SOT-323 and TO-204 never turn. `packages/orientation.py` makes the
choice.

**Fonts.** Arimo Regular and Bold from one pinned upstream build (commit
`4a6255f`, version 1.33), embedded, with explicit weights and no system-font
use; provenance, licence and SHA-256 hashes in `assets/fonts/PROVENANCE.md`.
Bold for label text and regular for pin captions. PDFs start
on an embedded plan font, so no unembedded base-14 font is referenced.

**Graphical standard.** These rules apply to current and future packages.

1. **Silhouette first.** Draw from a named maker or JEDEC drawing. Do not
   round, chamfer or taper without a basis in that drawing or a note that the
   value is illustrative.
2. **Signature features.** Each record names the features that identify it
   (table below), and a test checks that each is drawn. Simplification may drop
   seams, draft, ejector marks and texture, never these.
3. **One view**, the one a person sorting parts sees: top view for SMD and
   top-view optoelectronics, side view for leaded cylinders, lamps and cans,
   face or underside view for transistor outlines. Depth is cued with tone
   bands on the real facet, not with a second view or perspective.
4. **Recesses, lobes and divots** are flat tone shapes inside the silhouette,
   at sourced stations, in the 0.34 recess grey (about 2:1 contrast with the
   body). Through holes are white and drawn last.
5. **Tabs and flanges** use their true width relative to the body and their
   true corner treatment.
6. **Leads** keep pitch, grid positions and terminal order exactly. Shoulders
   are shown where the drawing has them. Shorten leads before shrinking a body.
   Lead and pin widths come from drawings, with a minimum printed width.
7. **Minimum size** (illustrative): an identifying feature is at least 1 pt in
   its larger direction and 0.7 pt in its smaller, a lead 0.6 pt wide and a
   body 6 pt. Below that, enlarge the whole drawing, never one feature or the
   pitch alone.
8. **Priority:** recognition, then terminal legibility, then relative size
   within a family.
9. **Polarity** cues appear only when the terminal assignment is known and a
   drawing supports them. A part's physical cue may be symmetric or omitted when
   unknown; it is never guessed. No feature may suggest a polarity or pin 1
   that the real part lacks.
10. **Variant features** (lugs, divots, recess shape) show one documented
    representative variant, cited, held in that package's own definition or
    composer. Other makers may differ.
11. **Package-specific features are allowed.** They extend the shared helpers
    as typed parameters or catalogue data; composers hold no package-ID cases.

**Terminal captions.** Nominal 3.5 pt regular at k = 1, scaled with
typography. A caption's box is its capital height, so the ink is what gets
centred. One 0.8 pt gap separates a caption from its lead, pad or pin.

* Horizontal leaded outlines: one column beyond the lead ends, each caption
  centred on its lead. Where the drawn pitch is too small, the leads are
  shortened (to a stated floor per composer) so the drawing can be larger. Only
  if that is still not enough (names such as MT1 on TO-92 or TO-220) do the
  captions fan evenly about the centre lead, at least 0.65 pt apart.
* SOT: centred above or below its own pad. Axial parts: centred above the
  exposed lead. Chips, SMD diodes and MELF: level with the terminal, beyond it.
* Vertical leads: centred below the leads, fanned evenly if they would touch.
  One exception to the gap rule: a radial can's shorter negative lead does not
  raise its caption. Both captions share the row one gap below the longer
  lead, so the polarity signs stay level.
* Metal cans: radially outward from the pin; the case caption is on the flange.

No leaders or extra legs. Terminal order and pitch ratios are never changed.

**Scale.** Nominal 2.0 pt/mm (legacy) × k, reduced to fit the planned bounds.
As for fasteners,
catalogue dimensions stay in millimetres and one uniform scale draws them;
minimum stroke widths are set in points at the drawing step and never change the
dimensions, and a feature too small to print is dropped. Relative sizes within a family stay meaningful. These small packages may exceed
nominal, uniformly and only as far as the bounds allow:

| Package | Maximum, × nominal | Reason |
|---|---|---|
| TO-226-AA (TO-92) | 1.3 | captions centred on the 1.27 mm pitch |
| SOT-23, SOT-323 | 2 | recognition and captions |
| TO-243 | 1.3 | recognition, without drawing it taller than TO-220 |
| Dipped ceramics | 1.5 | legible on-body codes |

On L7144 the captions and region limit SOT to about 4 pt/mm.
No other package is enlarged. TO-247 and TO-264 draw leads of 0.55 and 0.4 of
the body height, so their bodies and edge features print larger and stay in
size order (TO-220, TO-247, TO-264).

**Materials (legacy palette).**

| Material | Colours |
|---|---|
| Epoxy body | 0.12 grey; SMD outline 0.2 |
| Tin leads / SMD terminals | 0.75 grey (SMD diode terminals 0.80) |
| Metal tab | 0.82 grey; mounting hole white |
| Moulding recess, lobe, divot | 0.34 grey |
| Bevelled moulded edge | 0.30 grey (TO-92 0.27) |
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
  on the left for tabbed outlines; TO-220 uses the JEDEC nominal Ø3.8 mm hole.
  TO-92 leads are drawn up to twice the body length; tabbed outlines up to the
  body length (visual profile). Captions follow the rules above.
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
  cathode end, 15 % of body length, with terminals folded over the ends and no
  end facet.
* *Chips* (`composers/smd_two_terminal.py`): resistors have a light ceramic
  margin (7 % of body height, illustrative) above and below the overcoat;
  resistor and ceramic capacitor terminations have a thin edge. A tantalum with
  a known polarity has a bevel at the positive end (16 % of body height,
  illustrative) with its band inboard; without one it is a plain moulding.
  Chip resistors too long for the region are compressed above 80 % of its
  width, so that drawn length still orders them.
* *Axial parts* (`composers/axial.py`): diodes keep nominal scale by shortening
  the shown leads first, to 0.2 of body length. Lead diameter comes from the
  catalogue. End radius is 0.3 of diameter for glass and 0.04 otherwise, and
  the cathode band is inset 8 % or 7 % of body length (all illustrative). An
  axial electrolytic with a known polarity has its rolled groove near the
  positive end (Vishay 28325, Fig. 2).
* *Radial cans, box and bead capacitors*: cans show a vented top, a seal crimp
  and, with a known polarity, the stripe and a shorter negative lead. Dipped
  rectangular bodies lengthen their legs into spare height.
* *Dipped ceramics* (`helpers/dipped_radial.py`): disc and rectangular
  monolithic THT (`CAP-BEAD`, length × width face) share a 1 pt rim and a
  45° form to the specified pitch. The straight exposed sections extend
  by 24 % of the drawn body height below the bends; rectangular bodies
  lengthen them into spare height, up to 1.2 × body height. The ink coating
  covers the upper half of each bend and overlaps the body. The disc
  marking sits in the centre at up to 0.75 r in measured text height.
  The monolithic marking uses up to 60 % of the body height.
* *Scale*: transistor, diode and dipped-ceramic packages use
  `nominal_package_profile(k)` (2.0 × k pt/mm, reduced to fit), with the small
  package enlargements tabled above. Radial cans, boxes, axial capacitors and
  chips keep their own profiles.

**Signature features and source status.** All 54 catalogue records.
*Sourced*: dimensions follow a cited maker or JEDEC drawing. *Representative*:
one cited maker variant; others differ. *Family*: a drawing for the family or a
nominal case code, not this exact record. *Illustrative*: no drawing
establishes the values. Nothing here is verified by physical printing.

| Record | Signature features to keep | Source status |
|---|---|---|
| DO-201-AA | large moulded cylinder, thick leads, inset band | Illustrative: no drawing under this name; lead assumed from DO-201AD |
| DO-201-AD | large moulded cylinder, thick leads, inset band | Sourced: onsemi 267-05, Diodes DO-201AD |
| DO-204-AH | orange glass, rounded shoulders, black band | Sourced: onsemi 017AG; some makers are shorter |
| DO-204-AL | small moulded cylinder, silver band | Sourced: Diodes DO-41 |
| R-6 | short drum, length about diameter, thick leads | Sourced: Vishay P600, 88692 |
| T-18 | long slim moulded body | Illustrative: no drawing under this name; values fit onsemi 017AA |
| DO-213-AB | glass between two metal end caps, band | Sourced: Vishay ZM4728A, 85786 (glass); moulded variants not drawn separately |
| DO-214-AA, AB, AC | moulded block, stripe, narrower terminals folded over the ends | Sourced: Diodes SMA/SMB/SMC |
| 01005, 0201 | black top, end terminations | Family: Vishay flat chips, nominal case codes |
| 0402, 0603, 0805, 1206, 1210, 1812 | ceramic margin, overcoat, terminations, marking | Family: Vishay flat chips |
| 2010, 2512 | as above; drawn lengths differ | Family: Vishay flat chips |
| MELF-0102, 0204, 0207 | ceramic cylinder, end caps, colour bands | Sourced: Vishay MMU/MMA/MMB 28963, nominal L, D and cap length |
| RES-AXIAL | axial cylinder, colour bands | Illustrative generic 0.25 W body |
| SOT-23, SOT-323 | one lead opposite two, two-tone bevelled body, no pin-1 dot | Sourced outline (onsemi 318, 419 SC-70 viewed); bevel illustrative |
| LED-3MM | dome, flange; with A/K, shorter cathode lead, anvil and post | Representative: Kingbright WP710A10 |
| LED-5MM, LED-8MM | dome, flange; with A/K, cathode flat, shorter cathode lead, anvil and post | Representative: Kingbright WP7113, WP793 |
| LED-10MM | dome, round flange; with A/K, shorter cathode lead, anvil and post | Representative: Kingbright WP813 |
| LED-5MM-FLAT | flat top, flange; with A/K, cathode flat | Representative: Kingbright WP483 |
| LED-RECT-2X5 | flat top, no flange; with A/K, shorter cathode lead | Representative: Kingbright WP113; 2 mm thickness not seen |
| BPW34 | clear square top view, die, side leads, cathode mark | Sourced: Vishay 81521; mark size illustrative |
| CAP-DISC | dipped disc, formed splayed leads, coating run-down, code | Illustrative |
| CAP-BEAD | dipped rectangular body, long formed legs | Family: Vishay K series |
| CAP-RADIAL | vented top, crimp, stripe, longer positive lead | Family: Nichicon UPW; default size parametric |
| CAP-BOX | square-shouldered box, two straight leads | Family: WIMA MKS 2 |
| CAP-AXIAL | sleeve, end groove, polarity captions, axial leads | Family: Vishay 021 ASM |
| CAP-TANTALUM | dipped body narrowing to two straight leads; `+` beside the positive lead when polarity is known | Family: Vishay 199D (40020); default size case B; body curve illustrative |
| EIA-3216-12, 3216-18, 3528-12, 3528-21, 6032-15, 6032-28, 7343-20, 7343-31, 7343-43, 7360-38 | moulded block, folded terminals; positive-end bevel and band when polarity is known | Sourced: KEMET T491; EIA-535-BAAC sizes |
| TO-204-AA | diamond flange, rim, two holes, two sealed pins | Sourced outline with legacy compensation (see catalogue) |
| TO-205-AD | round can, rim, index tab, 90° lead circle | Sourced: TT Electronics 2N3053 p.3 |
| TO-206-AA | small can, longer tab, tight lead circle | Sourced: onsemi 206AA |
| TO-226-AA | flat face, near-square, narrow moulded edge, three close leads | Sourced outline: onsemi 29-11; edge width illustrative |
| TO-218-AA | chamfered metal tab, hole, half-round side recesses | Representative: onsemi 340D; chamfer and recess nominal |
| TO-220-AB | full-width tab, large hole, three shouldered leads | Sourced: onsemi 221A |
| TO-220-AC | as AB with the two outer leads | Sourced: onsemi 221B-04 |
| TO-225-AA | three lugs round the hole, narrow tall body | Representative: legacy lobes; onsemi 77-09 makes lug form optional |
| TO-243-AA | chamfered tab, wider centre lead, bevelled flat body | Sourced: Vishay 72710; chamfer and bevel sizes illustrative |
| TO-247 | side recesses at the hole station, large hole, long leads | Representative: Diodes TO247 Standard |
| TO-264 | large and small edge divots, wide body, small hole | Representative: Renesas PRSS0003ZN-A, onsemi 340G widths; depths measured from the figure |
| PLCC-2-3528 | white body, round 2.4 mm cavity in the emission colour; corner mark at the cathode when it is known | Sourced: Kingbright AA3528; terminal projection from the figure |
| LED-2835 | white body, nearly full-size window; corner mark at the cathode when it is known | Sourced outline: Bridgelux DS544-2; window from the figure |
| DO-200-AA, AB, AC | side view: pole faces, ribbed ceramic, wide flange at the cathode end | Sourced: Vishay 95248, 95246, 95247; ribs schematic |
| DO-200, DO-200-AD | text only | No illustration; no dimensioned outline |

Drawing notes:

| Package | Dimensions and design choices |
|---|---|
| TO-226-AA (TO-92) | Straight nominal 1.27 mm pitch, 4.8 mm face and equal leads. The onsemi Case 29-11 flat face; each edge band is 7 % of the width, less than the drawing's flank, by owner choice. No end view or curved flank. Formed leads vary by part. |
| TO-220 AB and AC | 10 mm body and tab width, Ø3.8 mm hole 2.8 mm from the tab top and 2.54 mm grid. AC uses the two outer positions with an empty centre slot, following [onsemi Case 221B](https://www.onsemi.com/pdf/datasheet/mbr735-d.pdf). |
| TO-225 | 7.8 × 11 mm face, 2.28 mm pitch and Ø3.2 mm hole at 3.75 mm, within the [Diodes TO-126 drawing](https://www.diodes.com/assets/Package-Files/TO126.pdf) ranges. Three lugs of 0.65 hole radius. |
| TO-218 | The 15 × 20.3 mm outline, 5.45 mm pitch and Ø4.1 mm hole are within the [onsemi Case 340D](https://www.onsemi.com/download/data-sheet/pdf/tip35a-d.pdf) limits. The tab split, offset, chamfer and recess are nominal. The owner's TIP35C record uses the earlier TO-218 variant. |
| TO-247 | 15.9 × 20.9 mm face, 5.44 mm pitch and Ø3.6 mm hole, consistent with [Diodes TO247 Standard](https://www.diodes.com/assets/Package-Files/TO247_Standard.pdf) and the hole station of [Type WH](https://www.diodes.com/assets/Package-Files/TO247-Type-WH.pdf). |
| TO-264 | 20 × 26 mm face, 5.45 mm pitch and Ø3.3 mm hole from the [Renesas TO-264A drawing](https://www.renesas.com/en/document/psc/package-drawing-264-3pin-prss0003zn). Large divots 4.35 × 3.0 mm at 6.0 mm, small 2.25 × 2.0 mm at 15.0 mm from the top; widths from the [onsemi Case 340G](https://www.onsemi.com/pdf/datasheet/mjl21193-d.pdf) references. |
| TO-243 / SOT-89 | 4.5 × 2.5 mm moulded face, 1.5 mm lead pitch, 0.42 mm outer and 0.5 mm centre leads from the [Vishay SOT-89 outline](https://www.vishay.com/docs/72710/72710.pdf). The tab is associated with pin 2. |
| TO-204, TO-205, TO-206 | The enlarged region holds the flange, ringed pins and radial captions. The TO-205/TO-206 lead circles follow [TT Electronics 2N3053](https://www.ttelectronics.com/TTElectronics/media/ProductFiles/Datasheet/2N3053.pdf) and [onsemi Case 206AA](https://www.onsemi.com/download/package-drawing/pdf/206aa.pdf). The TO-204 flange and seals retain the legacy appearance. |
| Through-hole LEDs | Emitting end left and parallel tin leads right, 2.54 mm pitch, 0.5 mm square lead. Lens, length, flange and cathode flat follow page 1 of the Kingbright drawings [WP710A10ID](https://www.kingbrightusa.com/images/catalog/SPEC/WP710A10ID.pdf) (DSAL0505 V.12A), [WP7113ID](https://www.kingbrightusa.com/images/catalog/SPEC/WP7113ID.pdf) (DSAF0012 V.14A), [WP793ID](https://www.kingbrightusa.com/images/catalog/SPEC/WP793ID.pdf) (DSAF2465 V.10A), [WP813ID](https://www.kingbrightusa.com/images/catalog/SPEC/WP813ID.pdf) (DSAE9418 V.10A), [WP483IDT](https://www.kingbrightusa.com/images/catalog/SPEC/WP483IDT.pdf) (DSAF2548 V.10A) and [WP113IDT](https://www.kingbrightusa.com/images/catalog/SPEC/WP113IDT.pdf) (DSAF1525 V.10A). Displayed leads are shortened: up to 5 mm, 0.6 of body length, from 3.5 to 5.16 mm, and no longer in total than the 5 mm dome; above 5 mm, 2 mm. Lamps above 5 mm are fitted as the 10 mm lamp would be, so 8 and 10 mm keep their ratio, and a 5 mm lamp is at most 1.16 times their scale. Small region sizes therefore compress the ratios, but body height and length always rise with lamp size. The leadframe profile is illustrative. |

**Chip LEDs.** Sizes 0402 to 1206 share the chip outline of resistors and
capacitors. An LED there has a white substrate, a lens in the emission colour and
a dark bar at the cathode end when the job names it. Makers mark chip LEDs in
several ways (a bar, a T, a green line), so the bar is illustrative. An LED with no
wavelength or lens has a neutral lens.

**LED material and polarity.** A clear lens reveals the internal metal and
uses a soft wavelength glow in the dome. A diffused lens uses a denser tint.
A water-clear lens is named `waterclear`, `water clear`, `water-clear` or
`clear`; other lens text is drawn diffused. An explicit A/K assignment shows
the flange flat on the cathode side, the shorter cathode and anvil, the longer
anode and post, and the captions in terminal order. Without an assignment the
flange is symmetric, the leadframe has two equal shanks and the lead ends are uncaptioned. The 24
workshop LED records lack terminal assignments. The listed supplier part
number, wavelength and lens style do not establish the numbered terminal
mapping for the stock. For example, see the [Jaycar ZD0152 listing](https://www.jaycar.com.au/red-5mm-led-1200mcd-round-clear/p/ZD0152).

**Manufacturer-specific limitations.** The TO-225 lugs, TO-264 divots, TO-218
chamfers and recesses and TO-247 recess profiles depict representative
mouldings. Lead shoulder transitions vary by manufacturer. Draft angles, seams
and ejector marks are omitted.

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
  five-band bodies. Band colours are muted, after lacquer in maker photographs;
  brown, yellow, violet, grey, white and silver are adjusted so that similar
  pairs stay apart in print. They are illustrative, not colour standards. A soft three-stop gradient, rounded ends and a thin
  outline define the body. The tin-grey lead width targets 19 % of the
  body diameter with a 0.7 pt legibility minimum. The exposed leads
  each target 30 % of the body length. The tolerance band is
  1.5 times as wide as the others (IEC 60062). In ordinary band widths, the
  gaps are 0.65, and 1.15 before tolerance. The end margins are 0.80 at the
  reading end and 0.90 at the far end, clear of the rounded ends, and 0.55
  and 0.70 between MELF caps. The zero-ohm band is 9 % of the length. Gold
  and silver are shaded top to bottom like the body, with one soft highlight
  that stays darker than the tan and blue coatings. MELF bodies share these
  bands, coatings and metals, within the exposed body between the caps.
  Calculated references are separate from physical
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
4. **Caption legibility and association:** captions at nominal size or the
   documented fit minimum, no overlaps, each centred on its terminal or fanned
   evenly as section 6 allows.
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

Stacked arrangement (see the [mechanical contract](mechanical-fasteners.md)): text uses the legacy
typography, is top-aligned at its content height, and the illustration takes
the remaining height. The side profile is drawn at 1:2 (otherwise at the largest
multiple of 5 % that fits, applied to the whole geometry, with an `NN%` mark
naming the actual scale; none at 50 %) on a common right-hand tip datum, with a V
thread profile at or above 0.9 pt of actual drawn pitch after illustration
fitting and a simplified thread below. The accepted WP-05k side-thread
outline is 0.20 pt and its internal marks are 0.14 pt at layout scale 1.
The V notch uses 75% of the radial crest-to-root depth. Physical print verification of the mechanical workshop labels remains
outstanding after v0.3.0.
There is no socket-depth hint line. The head end view, when it fits without
reducing the profile or touching the scale mark, sits immediately left of the
head at a 2 pt × k gap. Material and finish colours are unchanged.

Head profiles:

- Button: a half-ellipse dome from the bearing face. The flanged form adds a
  collar of dc × c under the dome and an inner dk ring in the end view.
- Countersunk: a cone from dk at the top of the head to d at the bearing
  plane. The drawn length is the overall nominal length.
- Hexagon: across-corners side view (height e, face edges at ±e/4), and a
  corners-up hexagon end view. The bolt and the screw share it.
- Socket heads share the hexagon recess end view. The envelope height is the
  largest of dk, dc and e.

Set screw views:

- Headless: the threaded body is the whole side profile; the left end is flat.
- Flat and cup points end in a 45° chamfer to the tip face; the cup is a dark
  cutaway recess in the face. The cone angle follows the resolved point geometry. The
  dog is a plain cylinder after a 45° chamfer.
- The end view is a circle of the major diameter, a thin thread-root circle
  and the hexagon socket in the recess colour.

Nut views:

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

Washer views:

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

Metric and inch parts share these drawing conventions. Registered profiles may
supply different head and point proportions. The text-fit rules also apply to
long standard and style names on L7144.

The mechanical galleries cover all four layouts. See the [gallery command](development.md)
and the [release roadmap](TODO.md) for physical commissioning status.
