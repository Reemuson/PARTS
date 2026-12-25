# Vacuum tubes

PARTS labels identify a tube and show its base and connections. They are not a
design reference: check ratings and pin numbers against the maker's sheet for
the exact type before use.

The [job schema](../schema/parts-job-v1.schema.json) defines the accepted JSON
shape and `capabilities()["vacuum_tubes"]` lists the vocabulary below. This
document owns vacuum-tube behaviour. Transmitting tubes are outside the scope.

## What the label shows

A tube label reads like a semiconductor label:

1. The type number, with any equivalent types beside it in smaller text and the
   rating system as a reversed tag, as a resistor shows its tolerance.
2. One designation line: class and base, for example "Double triode, B9A".
3. A divider, then aligned `symbol = value` cells: heater (`V_h`, `I_h`, or
   `V_f`, `I_f` for a filament), limits, behaviour values, typical figures, and
   any instruction to link pins outside the tube.
4. The drawings on the right. The base is drawn from below (see
   [Bases](#bases)); the label does not say so.

One quantity takes one row while the height allows; then aligned columns, then
rows filled by width, and last a modest reduction of the size. Two heater
arrangements share a row each, in the order the job gives them:
`V_h = 6.3 / 12.6 V` goes with `I_h = 0.3 / 0.15 A`. A section letter is part of
the symbol, as in `V_aT` and `P_g2P`. Five captions carry a qualifier after a
comma in the same subscript: `P_{a,tot}` (total of all sections), `I_{a,peak}`,
`I_{a,av}` (average), `I_{k,av}` and `I_{k,peak}`; a section letter comes before
the comma, as in `I_{kT,peak}`. These captions are PARTS naming, not quoted from
a standard. A condition that changes the meaning of a value follows the value, or
takes the next row.

A thyratron takes its currents as anode or as cathode current:
`average_anode_current` and `peak_anode_current`, or `average_cathode_current`
and `peak_cathode_current`. Use the one that the source states. The two are not
the same current, and PARTS converts neither into the other.

Every typical figure ends in "typ": all `characteristics`, and a single
`V_burn`, voltage drop or ionisation time. A value without it is a limit, or
says what it is by its "≤" or "≥" sign or its "range".

The tag is `DES CTR`, `DES MAX` or `ABS MAX`; there is none when the system is
not stated. Where the title row has no room it follows the designation, and
then takes a row. A condition common to the limits has a row above them.

Conditions print in a short form that keeps their meaning: "each section" and
"each section except Pa total" become "per section" (`P_{a,tot}` says itself
that it is a total), "each diode" becomes "per diode", "over 30 s max" becomes
"over ≤ 30 s", and electrode symbols take subscripts.

A symbol is `V`, `I`, `P` or `R` followed by `a`, `k`, `g` or `g1` to `g5`,
written as a whole word: `Vg2` prints with a subscript, `Rg1k` and `Vapour` do
not change. After a number, `Pa` is the pascal and stays as written; anywhere
else it is the anode dissipation, so "Pa max" reads as that. `Va` and `Ia` after
a number are still symbols; write volt-ampere as `VA`. No other part of a
condition is interpreted. The base drawing
captions a `jumper` pin "jmp"; the text-only pin table says "jumper". "Link pins
1+2 externally" is an instruction to the user, not a jumper in the tube.

### What stays off the label

These are reported as `I_DETAIL_NOT_PRINTED`, with the field's path:

| Detail | Path |
| --- | --- |
| Rating maker, including "not stated" | `spec.ratings.maker` |
| Rating system "not stated" | `spec.ratings.system` |
| Limits that do not say whether they are per section or total | `spec.ratings.conditions` |
| The full wording "except Pa total", printed as "per section" | `spec.ratings.conditions` |
| Heater arrangement words, such as "series" | `spec.heater.supplies[n].arrangement` |
| Inferred or unstated pin numbering, schematic positions | `base` |
| A link between pins that the sheet does not state | `pin_links` |
| Pin numbers on the symbol beside a base view, with the reason | `illustration` |

A value left off for lack of room is reported as `W_FIELD_NOT_PRINTED`.

## A label

```json
{
  "kind": "vacuum_tube",
  "subtype": "pentode",
  "part_number": "EL84",
  "base": "B9A",
  "pinout": {
    "1": "ic", "2": "g1", "3": "k,g3", "4": "h", "5": "h",
    "6": "ic", "7": "a", "8": "ic", "9": "g2"
  },
  "spec": {
    "equivalents": ["6BQ5"],
    "heater": {
      "type": "indirect",
      "supplies": [{"voltage": "6.3 V", "current": "0.76 A"}]
    },
    "ratings": {
      "maker": "Philips",
      "system": "design_centre",
      "values": {"anode_voltage": "300 V", "anode_dissipation": "12 W"}
    }
  }
}
```

The kind is `vacuum_tube`. `valve`, `tube` and `nixie` are rejected with that
hint. Invalid data is an error in both strict and compatibility mode. The subtypes are `diode`, `double_diode`, `rectifier`, `triode`,
`double_triode`, `tetrode`, `beam_tetrode`, `pentode`, `heptode`,
`triode_pentode`, `triode_hexode`, `triode_heptode`, `multi_section`,
`tuning_indicator`, `voltage_regulator`, `voltage_reference`,
`numeric_indicator` and `thyratron`.

The [collection job](../config/examples/vacuum_tube_collection.json) labels 14
tubes from the presets. The
[example job](../config/examples/vacuum_tubes.json) covers each class,
custom bases and the text-only fallback.

## Pinout

The keys are the maker's own pin identifiers and print unchanged. Each value
lists the electrodes on that pin, separated by commas.

| Token | Electrode |
| --- | --- |
| `a`, `k`, `g` | anode, cathode, the only grid of a section |
| `g1` to `g5` | numbered grids |
| `g'` | the grid that some tuning-indicator sheets print as g′ |
| `bp`, `s` | beam plates, internal shield |
| `h`, `hct` | heater end, heater centre tap |
| `f`, `fct` | filament end, filament centre tap (directly heated) |
| `d`, `target` | deflection electrode, fluorescent target |
| `pr` | primer or keep-alive electrode |
| `jumper` | link inside the base, isolated from the electrodes |
| `ic`, `nc` | internal connection (do not use), no connection |

Add `@` and one letter for a section: `a@A`, `g1@P`. Labels print it as `aA`
and `g1P`. A numeric indicator names each cathode by its numeral, `k@0` to
`k@9`, with `k@ldp` and `k@rdp` for the decimal points.

Pins that share an electrode are taken as joined inside the tube. Use
`pin_links` when they are not:

- `"link": "external"`: the sheet says to join the pins outside the tube. The
  label prints this instruction.
- `"link": "not_stated"`: the sheet does not say that the pins are joined. The
  symbol keeps them apart and the report says so.

A pinout must include every pin that the tube has. A base position, or a top cap
that a custom base declares, that is not in the pinout is not drawn, and
`I_PINS_OMITTED` lists it.

### Top caps

A top cap is a terminal on the envelope, not a pin of the base. Every standard
base accepts two, `cap` and `cap2`, and a pinout states one by naming it:

```json
"base": "OCTAL",
"pinout": {"2": "h", "3": "a", "4": "g2", "5": "g3", "7": "h", "8": "k", "cap": "g1"}
```

Use `cap` for a single cap. `cap2` is accepted only with `cap`
(`terminal-requires`). A cap that the pinout does not name is not drawn and is not
reported. A cap takes electrodes, sections and `pin_links` as a pin does, and
sorts after the pins. Any other identifier that the base lacks is still refused
(`pin-not-on-base`). A custom base declares its own caps in `top_caps`.

A filament can have more than two `f` pins. Pins that share another electrode are
the same end: 1T4 (DF91) has `f,g3` on pins 1 and 5 and `f` on pin 7, and its
symbol shows one end as "1,5". If more than two separate `f` pins remain, the
pinout does not say which belong together, and the tube takes the base view only.
A join between both heater ends, or between an anode and its own cathode, is an
error.

### Published rules

`capabilities()["vacuum_tubes"]` states the rules that validation applies, so
that an application can offer only suitable electrodes for a pin.

| Member | Contents |
| --- | --- |
| `electrodes.<token>` | `name`; `symbol`, where text after `_` is a subscript; `scope`, `section` (may take a section letter) or `tube`; `stands_alone` |
| `section_kinds.<kind>` | number of `grids` and the section `electrodes`; a single grid is `g` or `g1` |
| `subtypes.<subtype>` | accepted `electrodes`, `section_combinations` (`null` is any mix, `[]` none), `minimum_sections`, `section_letters`, `beam_plates_grid`, `numeral_cathodes` |
| `heating.<indirect or direct>` | `end` and centre-`tap` tokens, `minimum_pins` and `maximum_pins` of the end (`null` is no limit), `acts_as_cathode` |
| `maximum_sections` | the most sections in one tube |

`section_letters` are conventional, in order; other capital letters stay valid.
An accepted token must still make a complete pinout: a tap needs one pin and both
ends, a jumper needs two pins, and in a beam tetrode `beam_plates_grid` stands
for the beam plates only with `g1`, `g2` and no `bp`. Acceptance does not mean
that a symbol can be drawn.

## Bases

| Name | Pins | Positions |
| --- | --- | --- |
| `B7G` | 7 and a gap | 9.53 mm pin circle |
| `B9A` | 9 and a gap | 11.89 mm pin circle |
| `OCTAL` | 8 and a spigot | 17.45 mm pin circle |
| `B8A` (Rimlock) | 8 and a side nib | 11.5 mm pin circle |
| `NEO-EIGHTAR` | 8 and a spigot | 15.24 mm pin circle |
| `DUODECAL` | 12 and a spigot | 27 mm pin circle |
| `B13B` | 13 and a gap | 16.65 mm pin circle (interpreted from the ZM1020 sheet) |
| `UX4` | 4, pins 1 and 4 larger | 16.26 mm pin circle |
| `UX5` | 5 | 19.05 mm pin circle |
| `UX6` | 6, pins 1 and 6 larger | 19.05 mm pin circle |
| `UX7` | 7, pins 1 and 7 larger | 19.05 mm pin circle |
| `MAGNOVAL` | 9 and a gap | 17.45 mm pin circle |
| `DECAL` | 10 and a gap | 11.89 mm pin circle |
| `DUODECAR` | 12 and a gap | 19.05 mm pin circle |
| `E8-10` | 8 flexible leads and a gap | 5.97 mm lead circle |

`UX5`, `UX6` and `UX7` are common names for the small 5, 6 and 7-pin bases,
following `UX4`.

A job cannot give a custom base the name or the printed designation of a
standard base of version 0.6.0, in any letter case: `standard-name`. These are the
names in the table, which `capabilities()["vacuum_tubes"]["bases"]` lists as `id`;
choose another name. Bases added later (`B8A`, `NEO-EIGHTAR` and `DUODECAL`) do not
take a name from an existing job. Its own base under `B8A`, `RIMLOCK` or `DUODECAL`
is drawn, never the standard one, and `I_DETAIL_NOT_PRINTED` at `base` says so. In
such a job the name must be written in the same letter case. The
`designation` of a custom base is only printed text, so it may be a standard one,
also for a base written directly in a label.

The nib and the spigots show which way the tube is turned. Their size is not to
scale with the pin circle.

Every base is drawn from below, key, nib or gap down. This holds for every label and
every base, standard or custom. The label prints no view caption, so read pin
positions as seen from the pin side of the tube. It describes this drawing, not
the maker's sheet. B7G, B9A and octal pins are
numbered clockwise from the gap or key, seen from below, by convention;
`B8A`, `NEO-EIGHTAR`, `DUODECAL`, `MAGNOVAL`, `DECAL` and `E8-10` are read by the
same convention, although their base pages do not state the view either. For `B13B`, `UX4`,
`UX5`, `UX6`, `UX7` and `DUODECAR`, the order comes from sheets that do not state
their view, so the numbering is reported as inferred. For a custom base, set
`numbering_basis` to `stated` or `inferred`. Without it, the report says it is
not stated.

### Terminal map

Each entry of `capabilities()["vacuum_tubes"]["bases"]` has a `terminal_map`,
so that an application can draw a base and let a user pick a pin. The base view
is drawn from the same record. Its shape is not specific to tubes.

| Member | Meaning |
| --- | --- |
| `view` | side the component is seen from: `top`, `bottom`, `front` or `side`; `bottom` for tube bases |
| `positions` | `dimensioned` or `schematic` |
| `unit`, `scale` | `mm` and millimetres per coordinate unit for dimensioned positions, otherwise `null` |
| `outline` | `shape` (`circle` or `rectangle`), `width`, `height`, centred on the origin |
| `mark` | orientation mark: `shape` (`none`, `gap`, `spigot`, `dot` or `nib`) and `x`, `y` of the gap, dot, spigot rib or foot of the nib; `null` for `none` |
| `terminals` | in the order of the base's `terminals`: `id`, `x`, `y` and `size` relative to an ordinary pin |
| `external` | optional terminals outside the plane of the base, so without a position, in order: `id`, `kind` (`top_cap`), `name` in words, and `requires`, the `id` that must also be used, or `null` |

The origin is the centre of the outline, x points right and y up in the stated
view, and one unit is half the longer side of the outline. Only positions are
dimensioned; the outline and pin sizes are drawing conventions. Terminals may lie
outside the outline, and consumers should accept new shape, view and kind values.

The `terminals` of the base lists its physical pins only. A pinout may also name
any entry of `external`, and no others.

Custom bases have no terminal map in this release.

Define other bases in the job, by name, and use the name in any label. The same
object can be written directly in a label's `base`.

```json
"vacuum_tube": {
  "bases": {
    "MY_BASE": {
      "designation": "Custom 5-pin",
      "view": "bottom",
      "layout": "circle",
      "positions_from": "schematic",
      "position_count": 5,
      "numbering": "clockwise"
    }
  }
}
```

- `layout: "circle"` uses `position_count`, `numbering` and optional `pin_ids`
  (`null` for an empty position), `first_pin_angle_deg` and `pin_circle_mm`.
- `layout: "xy"` uses `pins` with `id`, `x`, `y` and optional `size`, and
  optional `outline`, `width_mm` and `height_mm`.
- `positions_from` is `mm` when the positions come from dimensions, or
  `schematic`. The second is reported, not printed.
- `termination` is `pins` or `flying_leads`. `key` is `none`, `gap`, `spigot`,
  `dot` or `nib`. `top_caps` lists up to 8 caps by identifier; unlike the optional caps
  of a standard base, one that the pinout leaves out is reported.

Each invalid definition has its own named message, for example
`view-not-bottom`, `duplicate-pin` or `coincident-pins`.

A top cap prints as a ringed dot with its identifier and electrodes, above the
base view and apart from the pin captions, because its position on the envelope is
not part of the bottom view.

## Illustration

| Mode | Label |
| --- | --- |
| `auto` | `symbol_base` if it fits, otherwise `base`, otherwise `text_only` |
| `symbol_base` | schematic symbol with pin numbers, if there is room for them, and base view |
| `base` | base view with every pin captioned |
| `symbol` | schematic symbol with pin numbers; undrawn pins are listed |
| `text_only` | identification, values and the full pinout as an aligned table |

Set `illustration` and `on_unfit` in the job's `vacuum_tube` object as defaults,
or in a label to override them. `on_unfit` is `error` or `text_only` and applies to
every illustration. Without it, `auto` falls back to text only, and a stated
illustration that does not fit is an error.
A report always contains `I_ILLUSTRATION_RESOLVED` with the request, where it
came from and what was drawn. A text-only label also gives
`W_ILLUSTRATION_TEXT_ONLY`.

The base view prints the pins of the heater or filament, its centre tap included,
in ochre. A pin that also carries another electrode counts as a heater pin. All
captions, and every other pin, stay black. For a printer that has only black, set
`"heater_pins": "black"` in the job's `vacuum_tube` object: such printers break a
coloured dot up. The default is `colour`. A label cannot override this setting.

Labels narrower than 55 mm take a base view or text, never a symbol. `auto`
draws the base view for a numeric indicator, because it names every pin.

Beside a base view, the pin numbers on the symbol repeat the pinout that the base
view shows. They are printed only if they cost no value and little size; the
symbol may lose up to a quarter of its height to them, but the title and the
designation lose no size. Each number must be at the end of its own lead and
clearly nearer to it than any other number. Otherwise the symbol has no numbers
and `I_DETAIL_NOT_PRINTED` at `illustration` gives the reason. Of the presets,
that is ECL82 and ECH81 on `AVERY_L7157` and `AVERY_5260`, 5636 on `AVERY_L7157`
and `EJ_RANGE_24`, and 6AK5 on all three. If `symbol_base` is requested, it is
also ZM1020 on `AVERY_L7157` and `AVERY_5260`, and ZM1040 on all three.
For a numbered symbol without the base view, set `illustration` to `symbol`.

The symbol is drawn from the pinout, not from a picture for each subtype:
electrodes that share a pin are drawn joined. PARTS then reads the connections
back from the symbol's lines, before these are joined into longer strokes for
drawing, and compares them with the pinout. If they differ, or if lines of
separate connections lie too close, there is no symbol: `auto` draws the base
view and says why, and an explicit request for a symbol is an error.

Text is never cut. Required text covers the type, base, heater, primary ratings,
rating tag and conditions, external links, and the pinout (on the base drawing,
or in the text-only table). If it does not fit, the label is an error.

The other values are all printed if they fit at no less than 85 % of the
specification size. Below that, values are left off, each with
`W_FIELD_NOT_PRINTED`, and those that still fit are kept. The order of
importance is: `I_k` or `I_a` limits, and a thyratron's peak anode current; other limits; an amplifier's `g_m` and `µ`;
total dissipation and heater-cathode limits; behaviour and typical figures.
A value never prints without the conditions given for its group.

A text-only label whose required text still does not fit takes a smaller title and
runs its groups together, and only then a smaller bottom margin: 0.39 mm at the
least, against 0.75 mm or more on other labels. Check such a label on a print of
your own label stock.

### Layouts

Each layout has one text size, one top margin and fixed drawing columns, so that
neighbouring labels line up. The specification size is the house 5.4 pt times the
layout scale (5.4 pt on `AVERY_L7144`). Where the fixed columns would lose a
value or some size, the symbol closes up to the base view, or the column shares
change. `EJ_RANGE_24` stacks the symbol above the base view; `AVERY_L7157` and
`AVERY_5260` put them side by side; `AVERY_L7144` shows the base view only.

Dense presets print smaller text, within 85 % of nominal except where the
required values need less (ECL82 on `AVERY_L7157`). On `AVERY_L7144`
6BL8, ECL82, ECH81 and the numeric indicators are printed as text only. These are
left off:

| Layout | Preset | Left off |
| --- | --- | --- |
| `AVERY_L7144` | ECL82 | triode `µ`, pentode `g_m` |
| `AVERY_L7144` | ECH81 | `g_m`, `µ`, typical conditions |
| `AVERY_L7144` | 5636, 6AK5, 6BL8, 6CM5 | all typical values |
| `AVERY_L7144` | EL34, 0D3, ZM1040, 2D21 | screen `µ`; burn range and ignition voltage; typical `V_burn`; ionisation time |
| `AVERY_L7157` | ECL82, ECH81 | ECL82 both `g_m`; ECH81 `g_m`, `µ`, typical conditions |
| `AVERY_5260` | ECL82, ECH81 | ECL82 both `g_m`; ECH81 `g_m`, `µ`, typical conditions |
| `AVERY_L7157`, `AVERY_5260` | 6BL8 | all typical values |
| `EJ_RANGE_24` | none | none |

## Ratings

`ratings` needs a `maker` and a rating `system`: `design_centre`,
`design_maximum`, `absolute_maximum` or `not_stated`. Limits from different
makers or systems are not interchangeable: the system prints as a tag above the
limits, and the maker stays in the job data and the report. Add `conditions` for
all values, or give one value its own condition:

```json
"output_current": {"value": "250 mA", "condition": "at 2×450 V rms"}
```

Maintaining, ignition and extinguishing voltages, voltage drop, ionisation times
and digit height describe the tube and are not limits. They print after the
limits; the tag does not cover them. `ignition_voltage` is the highest value that the sheet
gives and prints with "≤". Minimum values print with "≥".

If a tube has several sections and its limits name neither a section nor
`conditions`, the report says that the basis is not stated.

Text is limited to 200 characters, and numbers to the range 1e-12 to 1e12.

Use a list for a value with several conditions, and `"5 mA..30 mA"` for a
range. Put values for one section in `sections`, by section letter. Typical
figures such as transconductance belong in `characteristics` and print last.

## Presets

`vacuum_tube_presets()` lists the reference presets and
`label_from_vacuum_tube_preset(id)` returns an ordinary label that can be
edited. The label records its source in `metadata`; it has no live link to the
preset.

Every value was transcribed twice from the same scan of the named document.
That checks the transcription. It does not confirm the value against an
independent source. Two exceptions carry a note: the second reading of the ECL82
cathode currents was not blind, and the equivalent type numbers of ECC81, ECC82,
ECC83, EL34, EL84 and ECL82 were checked on another maker's sheet. A value with only one reading is listed as `pending` and is not in the
label.

"View" says whether the maker's sheet states a bottom view. "Not recorded" means
that the readers did not note a statement. It is provenance only and does not
change the label.

| Type | Maker | Document | Date | View |
| --- | --- | --- | --- | --- |
| ECC81 | Philips | [ECC81 data](https://frank.pocnet.net/sheets/010/e/ECC81.pdf) | 1969-12/1969-01 | not recorded |
| ECC82 | Philips | [ECC82 data](https://frank.pocnet.net/sheets/010/e/ECC82.pdf) | 1969-12/1969-01 | not recorded |
| ECC83 | Philips | [ECC83 data](https://frank.pocnet.net/sheets/010/e/ECC83.pdf) | 1970-01 | not recorded |
| 6SN7GTA | RCA | [6SN7-GTA tentative data](https://frank.pocnet.net/sheets/049/6/6SN7GTA.pdf) | 1954-06-14 | not recorded |
| 300B | Western Electric | [Bell System Practices AB46.300B issue 1](https://frank.pocnet.net/sheets/084/3/300B.pdf) | 1950-01 | inferred |
| EL34 | Philips | [EL34 data](https://frank.pocnet.net/sheets/010/e/EL34.pdf) | 1969-01 | not recorded |
| EL84 | Philips | [EL84 data](https://frank.pocnet.net/sheets/010/e/EL84.pdf) | 1969-12/1969-01 | not recorded |
| EF86 | Philips | [EF86 data](https://frank.pocnet.net/sheets/010/e/EF86.pdf) | 1970-01 | not recorded |
| 6L6GC | General Electric | [6L6-GC ET-T1515A](https://frank.pocnet.net/sheets/093/6/6L6GC.pdf) | 1959-03 | not recorded |
| 6V6GTA | RCA | [6V6GTA data](https://frank.pocnet.net/sheets/049/6/6V6GTA.pdf) | 1962-01 | not recorded |
| ECL82 | Philips | [ECL82 data](https://frank.pocnet.net/sheets/010/e/ECL82.pdf) | 1969-12/1969-01 | not recorded |
| ECH81 | Philips | [ECH81 data](https://frank.pocnet.net/sheets/010/e/ECH81.pdf) | 1969-12/1969-01 | inferred |
| EAA91 | Philips | [EAA91 data](https://frank.pocnet.net/sheets/010/e/EAA91.pdf) | 1972-02/1970-01 | inferred |
| EZ81 | Philips | [EZ81 data](https://frank.pocnet.net/sheets/010/e/EZ81.pdf) | 1970-01 | not recorded |
| GZ34 | Philips | [GZ34 data](https://frank.pocnet.net/sheets/010/g/GZ34.pdf) | 1970-01/1972-01 | not recorded |
| 5Y3GT | RCA | [5Y3GT data](https://frank.pocnet.net/sheets/049/5/5Y3GT.pdf) | 1961-07 | stated |
| EM34 | Mazda-Belvu (CIFTE) | [EM 34](https://frank.pocnet.net/sheets/020/e/EM34.pdf) | 1968-01 | inferred |
| EM80 | Philips | [EM80 Electronic Tube Handbook](https://frank.pocnet.net/sheets/030/e/EM80.pdf) | 1954-11-11 | inferred |
| EM84 | Philips | [EM84 data](https://frank.pocnet.net/sheets/010/e/EM84.pdf) | 1970-01 | inferred |
| EM87 | Philips | [EM87 data](https://frank.pocnet.net/sheets/010/e/EM87.pdf) | 1969-12/1969-01 | inferred |
| 0A2 | RCA | [0A2 data](https://frank.pocnet.net/sheets/049/0/0A2.pdf) | 1954-11-05 | stated |
| 0B2 | RCA | [0B2 data](https://frank.pocnet.net/sheets/049/0/0B2.pdf) | 1955-01-03 | stated |
| 0D3 | RCA | [0D3 data](https://frank.pocnet.net/sheets/049/0/0D3.pdf) | 1956-04 | stated |
| 85A2 | Siemens | [85 A 2 / 0G3, RoK 4501](https://frank.pocnet.net/sheets/190/8/85A2.pdf) | 1961-04-01 | inferred |
| ZM1020 | not stated | [ZM1020 data](https://frank.pocnet.net/sheets/013/z/ZM1020.pdf) | 1970-04/1969-03 | inferred |
| ZM1040 | not stated | [ZM1040 data](https://frank.pocnet.net/sheets/013/z/ZM1040.pdf) | 1970-04/1969-09 | inferred |
| 2D21 | RCA | [2D21 data](https://frank.pocnet.net/sheets/049/2/2D21.pdf) | 1948-06-15 | stated |
| 2050 | RCA | [2050 data](https://frank.pocnet.net/sheets/049/2/2050.pdf) | 1948-06-15 | stated |
| 26 | Tung-Sol | [26 triode amplifier](https://frank.pocnet.net/sheets/127/2/26.pdf) | 1946-11-01 | stated |
| 1T4 | Mazda-Belvu (CIFTE) | [1T4 / DF91](https://frank.pocnet.net/sheets/020/1/1T4.pdf) | 1968-01 | inferred |
| 5636 | Sylvania | [5636 engineering data service](https://frank.pocnet.net/sheets/137/5/5636.pdf) | 1957-02 | inferred |
| 6AK5 | RCA | [6AK5 data](https://frank.pocnet.net/sheets/049/6/6AK5.pdf) | 1955-09-01 | stated |
| 6AL5 | General Electric | [6AL5 ET-T882](https://frank.pocnet.net/sheets/093/6/6AL5.pdf) | 1954-08 | inferred |
| 6AM8 | Sylvania | [6AM8, 6AM8A, 5AM8 engineering data service](https://frank.pocnet.net/sheets/137/6/6AM8.pdf) | 1957-08 | inferred |
| 6BL8 | RCA | [6BL8 data](https://frank.pocnet.net/sheets/049/6/6BL8.pdf) | 1962-05 | stated |
| 6CM5 | Rogers Majestic Electronics | [6CM5, JETEC release 1737](https://frank.pocnet.net/sheets/201/6/6CM5.pdf) | 1956-08-14 | stated |
| 6F6G | Tung-Sol | [6F6, 6F6GT/G](https://frank.pocnet.net/sheets/127/6/6F6.pdf) | 1943-12-15 | inferred |
| 6H6 | RCA | [6H6, 6H6-GT/G](https://frank.pocnet.net/sheets/049/6/6H6.pdf) | 1942-08-01 | stated |
| 6U7G | Tung-Sol | [6U7G triple grid remote cut-off amplifier](https://frank.pocnet.net/sheets/127/6/6U7G.pdf) | 1939-08-14 | stated |
| KT66 | Marconi | [KT66 beam pentode](https://frank.pocnet.net/sheets/126/k/KT66.pdf) | 1956-06 | stated |

ZM1020 and ZM1040 name no maker on the sheet. The archive that holds the scans
files them under Philips, which is not verified.
