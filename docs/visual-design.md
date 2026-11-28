# PARTS Visual Design Specification (WP-04d, draft for owner approval)

Status: **Stage 1 audit — proposed, not yet approved.** Nothing in the renderer
has changed. Values marked *legacy* are recovered directly from the historical
renderer (`9aa1b63`, which reproduces the owner reference sheets
`260803_*`/`260804_*`). Values marked *new* are design decisions that need
owner approval.

Retain: typed architecture, verified electrical data, package identities,
pinouts, polarity, quarantine behaviour. Restore: appearance only.

## 1. Label composition (L7144 reference, 38.1 × 21.2 mm)

| Parameter | Legacy (recover) | Current | Proposal |
|---|---|---|---|
| Horizontal inset | 3.6 pt (0.05 in) each side, no vertical inset | 4 pt all sides | legacy |
| Text column | 67 % of usable width | 60 % (transistor/diode) | legacy |
| Text block vertical placement | block centred vertically | rows spread over ≥4 equal slots | legacy: centred, natural leading |
| Title | 9.0 pt fixed (0.125 in) | 12 pt shrink-to-fit, 6–12 pt per label | 9.0 pt; shrink only if width demands (min 6 pt) |
| Package designation | 5.4 pt, black | 8 pt fitted, grey 0.38 | legacy |
| Spec lines | 5.4 pt, pitch 1.25 × size | 8 pt fitted, pitch = slot height | legacy; shrink uniformly only when >5 lines don't fit |
| Title→designation→divider spacing | title 1.2×, designation 1.5×, gap 1.2× | slot based | legacy |
| Divider | 0.6 pt black, 75 % of text column | 0.45 pt grey 0.68, 100 % | legacy |
| Subscripts | 0.72 scale (both) | same | keep |
| Cell outline (draw_outlines) | 0.1 pt black @ 50 % alpha | 0.45 pt grey 0.48 | legacy |
| Symbol area | right column, top 60 % of label height | top 45 % of drawing area | legacy |
| Package area | right column, bottom 32 %, 90 % width | bottom 55 % | legacy |

Fixed hierarchy is the single largest regression: current labels change title
and spec sizes from label to label (e.g. BC327 title 6.6 pt vs BD139 ≈ 12 pt),
so a sheet no longer reads as one system.

*New:* On larger layouts (L7157, EJ_RANGE_24, 5260) scale these sizes by
`min(cell_h / 60.1 pt, 1.35)` so labels do not look sparse. Needs approval.

## 2. Strokes and joins

| Element | Legacy | Current | Proposal |
|---|---|---|---|
| Symbol body / leads / circle | 1.2 pt | 1.2 pt (but symbol ~55 % of legacy size, so it reads heavy) | 1.2 pt at legacy symbol size |
| BJT base bar | 2.0 pt | `DOUBLE_STROKE` 2.4 pt | 2.0 pt |
| Diode / thyristor cathode bar | 1.6 pt (SCR/TRIAC 1.4) | 2.4 pt | 1.6 pt everywhere |
| Capacitor plates | 1.2 pt | `TRIPLE_STROKE` 3.6 pt | 1.2 pt (recover thin symbol) |
| Arrow shaft | 1.0 pt | 1.2 pt | 1.0 pt |
| Package leads (axial) | 1.0 pt black | lead rectangles | legacy |

Shared constants (one module, `symbols/composers/common.py`): `BODY = 1.2`,
`BAR = 2.0`, `CATHODE = 1.6`, `ARROW_SHAFT = 1.0`, `THIN = 0.9`.
*New:* every connected run (lead→knee→terminal, Zener/Schottky hooks, gate
take-offs) is one polyline with **mitre** joins and **butt** caps; separate
segments only where a gap is electrically meaningful (enhancement channel,
capacitor plate gap).

## 3. Arrowheads

Legacy head: length 0.2·s with half-angle 0.6 rad (≈34°), s = 0.7 r (BJT/IGBT),
0.5 r (FET/JFET). Legacy complementary devices swap shaft endpoints, so head
positions differ — not to be recovered. The current composer has the same flaw
(`transistor.py` swaps `arrow()` endpoints; NPN tip at 0.74, PNP tip at 0.38 of
the emitter run).

*New (required by brief):* an arrow is defined by **head centre** and direction.
Complementary pairs (NPN/PNP, N/P MOSFET, N/P JFET, N/P IGBT) share every
coordinate; only direction flips about the same centre (emitter: 0.56 of the
run). Head geometry: legacy length/angle.

## 4. Symbol size and proportions

Legacy circle radius `r = 0.40 × min(symbol rect)` in a 33 %-width × 60 %-height
rect → ~4.7 mm radius on L7144. Current ≈ 2.6 mm. Recover legacy rect and r.
Legacy BJT geometry (bar at cx−0.25r, ±0.70r tall, C/E take-off ±0.30r, outer
knee 0.45r/±0.90r) is directly reusable. Retain current electrically corrected
content legacy got wrong or lacked: Darlington second stage (legacy drew a plain
BJT for TIP122), PNP direction (legacy BC327 showed NPN arrow), multi-emitter,
SCR/TRIAC gate topology, dual-diode topologies.

## 5. Package illustration

**Orientation (legacy):** inline leaded semiconductors (TO-92, TO-126/225,
TO-220, TO-247, TO-218, TO-264, TO-243) drawn **horizontally**, body left, leads
right. Current draws them upright with leader legs to a caption row; this costs
illustration height and creates artificial leaders.

**Pin captions (legacy, already matches brief):** caption at the lead end,
`x = lead_end + 0.5 fs`; centre caption on the centre-lead axis; outer captions
displaced symmetrically outward by `0.5 fs` only. Generalise as one helper
(`inline_terminal_captions(n, pitch, fs)`) for 2–N leads. Terminal order is
taken from the verified current topology, never from legacy.
Caption size: legacy `0.18–0.20 × package rect height`, min 0.10; Helvetica
regular. *New:* fixed 3.5 pt regular weight on L7144 for consistency.

**Materials (legacy palette, retained or recovered):**

| Material | Colours |
|---|---|
| Epoxy body | 0.12 grey; SMD outline 0.2 |
| Tin leads / SMD terminals | 0.75 grey (SMD diode legacy pads 0.80) |
| Metal tab | 0.82 grey; mounting hole white |
| TO-225 metal pad | 0.25 grey |
| Metal can (TO-204/205) | fill 0.78/0.77/0.76, rim 0.68/0.67/0.66, 1.0 pt; pins as ringed cores (ring 0.1/0.35/0.9, core 0.92) for insulated pins |
| Axial bodies | 3-stop split gradient top→mid→bottom (epoxy 0.45/0.30/0.06; glass orange; metallic; blue) — already retained |
| SMD diode (SMA/SMB/SMC) | dark body 0.12 with 0.2 outline, pads 0.75, **cathode stripe inside body** 0.60 grey, 15 % width |
| Ceramic disc / bead | body `#e2ad58`, rim/ink `#c27f49` (blue `#00afd5`/`#28638c`), formed splayed leads 0.80 grey |

Current SMD diodes place the cathode bar outside the body as a black line and
lose the moulded-body look; current disc/MLCC lose rim, kinked leads and
on-body marking, and the MLCC is drawn as a disc on wide pads instead of a
rectangular dipped body.

**Scaling:** legacy `2.0 pt/mm` nominal, clamped to fit, no upscale — equal
physical scale within a family. Keep current per-composer profiles but set
nominal 2.0 pt/mm for leaded semiconductors and SMD diodes; allow documented
exaggeration for tiny parts (0805, SOD) to keep captions readable.

## 6. Markings and knockout tags

* Capacitor dielectric and tolerance: legacy **knockout tags** (white on black;
  pad x 0.22·size, y 0.14·size, optical lift 0.07·size). Recover.
* Body markings: on-body when legible (disc: `min(0.75 r, 0.22 rect_h)`,
  bead/MLCC `min(0.60 body_h, 0.15 rect_h)`, ink 0.3 grey); otherwise below.
  Provenance (actual, calculated reference, unknown, unmarked) stays as
  currently typed. Current EIA spelling `1p0C` vs legacy `1C` follows the
  verified marking rules, not legacy.

## 7. Where legacy is recovered vs where decisions are new

Recoverable exactly: text sizes/leading/divider, outline, area split, symbol r
and stroke weights, BJT/FET proportions, horizontal leaded orientation, caption
placement rule, material palette, knockout tags, disc/bead geometry.

New decisions needed: complementary arrow centring, mitred continuous paths,
larger-layout scale factor, caption size policy, SMD resistor marking-on-body
fallback rule, dual-diode common-anode/cathode/series layout, small-part
exaggeration limits.

Not restored: legacy data (single hFE values, DO-214-AC for SM4004, glass
colours), legacy pin orders, legacy architecture.
