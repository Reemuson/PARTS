# feat-capacitors baseline inventory

This is a characterization snapshot of the current registries and shipped JSON
files. Lists are sorted for deterministic review. It is not a support claim for
future schema-v1 behaviour.

Revision (WP-01d, 2026-11-27): the summary counts below are current. The SMD chip
resistor outlines (01005–2512, plus metric aliases) and MELF resistor outlines
were added after the original snapshot, raising `OUTLINES` to 148, aliases to
65 and directly renderable entries to 41. The detailed lists further down
describe the original `5dcab97` snapshot and do not include these additions.
WP-02 added the text-only capacitor outlines (`CAP-RADIAL`, `CAP-BOX`,
`CAP-AXIAL`) and the EIA tantalum chip outlines, raising the counts to 155
outlines, 69 aliases and 45 directly renderable entries.
The shipped diode and E12 jobs have also changed (TVS labels, one 0603 label,
datasheet package corrections).

## Deterministic summary

| Inventory item | Count |
|---|---:|
| Catalogue entries (`OUTLINES`) | 155 |
| Direct aliases (`PACKAGE_ALIASES`) | 69 |
| Variant lookup keys (`PACKAGE_VARIANTS`) | 49 |
| Registered package drawers | 18 |
| Directly renderable catalogue entries | 45 |
| Recognised catalogue entries without drawers | 110 |
| Shipped JSON files | 6 |
| Accepted-but-unsupported package references | 8 |

Directly renderable means a catalogue entry has a family ID present in the
package drawer registry. An alias or variant is a lookup key, not an additional
catalogue entry. A reference is accepted-but-unsupported when the legacy loader
accepts it but package resolution returns no package; these are distinct from
catalogue entries that resolve but have no drawer.

## Package catalogue

Canonical IDs in `src/packages/outline_db.py` (`OUTLINES`):

```text
5MM ROUND T/H, CAP-BEAD, CAP-DISC, DO-200, DO-201, DO-201-AA, DO-201-AD,
DO-202-AA, DO-203, DO-203-AB, DO-204, DO-204-AA, DO-204-AC, DO-204-AF,
DO-204-AG, DO-204-AH, DO-204-AL, DO-205, DO-208, DO-209, DO-211, DO-213,
DO-213-AB, DO-214, DO-214-AA, DO-214-AB, DO-214-AC, DO-215, DO-216, DO-217,
DO-218, DO-219, DO-220, DO-221, DO-222, R-6, SOT-23, SOT-323, T-18, TO-100,
TO-101, TO-200, TO-202, TO-204, TO-204-AA, TO-204-AB, TO-205, TO-205-AA,
TO-205-AB, TO-205-AC, TO-205-AD, TO-206, TO-206-AA, TO-206-AB, TO-208,
TO-209, TO-213, TO-213-AB, TO-213-AC, TO-215, TO-216, TO-218, TO-218-AA,
TO-219, TO-220, TO-220-AB, TO-225-AA, TO-232-AA, TO-233-AA, TO-236, TO-237,
TO-238, TO-240, TO-243, TO-243-AA, TO-244, TO-247, TO-250, TO-251, TO-252,
TO-253, TO-254, TO-256, TO-257, TO-258, TO-259, TO-260, TO-261, TO-262,
TO-263, TO-264, TO-265, TO-266, TO-267, TO-268, TO-269, TO-270, TO-271,
TO-272, TO-273, TO-274, TO-275, TO-276, TO-279, TO-280, TO-281, TO-282,
TO-37, TO-42, TO-66, TO-72, TO-73, TO-74, TO-75, TO-76, TO-77, TO-78, TO-79,
TO-80, TO-84, TO-85, TO-86, TO-87, TO-88, TO-89, TO-9, TO-90, TO-91, TO-92,
TO-94, TO-95, TO-96, TO-97, TO-99
```

Direct aliases and targets (`PACKAGE_ALIASES`):

```text
5MMLED→5MM ROUND T/H; LED5MM→5MM ROUND T/H; DO-15→DO-204-AC;
DO-201→DO-201-AD; DO-27→DO-201-AA; DO-29→DO-204-AF; DO-35→DO-204-AH;
DO-41→DO-204-AL; MELF→DO-213-AB; MMB→DO-213-AB; R6→R-6; SC-70→SOT-323;
SMA→DO-214-AC; SMB→DO-214-AA; SMC→DO-214-AB; SOD-106→DO-213-AB;
SOT-23-3→SOT-23; SOT-23F→SOT-23; SOT-323-3→SOT-323; SOT-89→TO-243-AA;
SOT23→SOT-23; SOT23-3→SOT-23; SOT323→SOT-323; SOT323-3→SOT-323;
SOT89→TO-243-AA; T18→T-18; TO-126→TO-225-AA; TO-18→TO-206-AA;
TO-205→TO-205-AD; TO-206→TO-206-AA; TO-218→TO-218-AA; TO-220→TO-220-AB;
TO-236→SOT-23; TO-236AA→SOT-23; TO-264AA→TO-264; TO-3→TO-204-AA;
TO-39→TO-205-AD; TO-3P→TO-264; TO126→TO-225-AA; TO18→TO-206-AA;
TO205→TO-205-AD; TO206→TO-206-AA; TO220→TO-220-AB; TO243→TO-243-AA;
TO247→TO-247; TO264→TO-264; TO3→TO-204-AA; TO39→TO-205-AD; TO92→TO-92
```

Six catalogue IDs are also direct alias keys. The alias wins during current
resolution, so the raw catalogue spelling resolves to a different target:

| Raw catalogue/alias key | Current target |
|---|---|
| `DO-201` | `DO-201-AD` |
| `TO-205` | `TO-205-AD` |
| `TO-206` | `TO-206-AA` |
| `TO-218` | `TO-218-AA` |
| `TO-220` | `TO-220-AB` |
| `TO-236` | `SOT-23` |

Variant lookup keys (`PACKAGE_VARIANTS`) resolve as follows; keys on one line
share the target: `SOT-23-4, SOT-23-4L, SOT23-4, SOT23-4L→SOT-23-4`;
`SOT-23-5, SOT-23-5L, SOT23-5, SOT23-5L→SOT-23-5`;
`SOT-23-6, SOT-23-6L, SOT23-6, SOT23-6L→SOT-23-6`;
`SOT-23-8, SOT-23-8L, SOT23-8, SOT23-8L→SOT-23-8`;
`SOT-89-2, SOT89-2→TO-243-AB`; `SOT-89-6, SOT89-6→TO-243-6`;
`TO-218-5→TO-218-5`; `TO-220-AA→TO-220-AA`; `TO-220-AC→TO-220-AC`;
`TO-220-F, TO220F→TO-220-F`; `TO-220-AB-5L, TO-220-5, TO-220-5L, TO220-5→TO-220-AB-5L`;
`TO-220-AB-6L, TO-220-6, TO-220-6L, TO220-6→TO-220-AB-6L`;
`TO-220-AB-7L, TO-220-7, TO-220-7L, TO220-7→TO-220-AB-7L`;
`TO-243-AB, TO243AB→TO-243-AB`; `TO-243-6, TO243-6→TO-243-6`;
`TO-247-4→TO-247-4`; `TO-264-2, TO-264-2L, TO264-2→TO-264-2`;
`TO-264-5, TO-264-5L, TO264-5→TO-264-5`.

## Package drawers

Registered callable families: `axial_round_body`, `capacitor_bead`,
`capacitor_disc`, `led_tht_round`, `melf`, `smd_2pad`, `smd_3lead`,
`smd_4lead`, `to204_diamond`, `to205_package`, `to206_package`, `to218_tab`,
`to220_tab`, `to225_tab`, `to243_tab`, `to247_tab`, `to264_body`,
`to92_moulded`.

Recognised catalogue IDs without a registered drawer are:

```text
DO-200, DO-201, DO-202-AA, DO-203, DO-203-AB, DO-204, DO-204-AA, DO-204-AG,
DO-205, DO-208, DO-209, DO-211, DO-213, DO-214, DO-215, DO-216, DO-217,
DO-218, DO-219, DO-220, DO-221, DO-222, TO-100, TO-101, TO-200, TO-202,
TO-204, TO-204-AB, TO-205, TO-205-AA, TO-205-AB, TO-205-AC, TO-206,
TO-206-AB, TO-208, TO-209, TO-213, TO-213-AB, TO-213-AC, TO-215, TO-216,
TO-218, TO-219, TO-220, TO-232-AA, TO-233-AA, TO-236, TO-237, TO-238,
TO-240, TO-243, TO-244, TO-250..TO-263, TO-265..TO-282, TO-37, TO-42,
TO-66, TO-72..TO-80, TO-84..TO-89, TO-9, TO-90, TO-91, TO-94..TO-99
```

The ranges above are inclusive and are shorthand for the exact canonical IDs
listed in the catalogue section.

## Symbols

The current symbol registries are:

| Kind | subtype-to-symbol drawer keys |
|---|---|
| diode | `standard`, `diode`, `rectifier`, `zener`, `schottky`, `led`, `photodiode`, `photo`, `tvs-bi`, `tvs-uni`, `tvs`, `tunnel`, `varicap`, `varactor` |
| transistor | `npn`, `pnp`, `bjt_npn`, `bjt_pnp`, `darlington_npn`, `darlington_pnp`, `nmos`, `pmos`, `nmos_enh`, `pmos_enh`, `nmos_dep`, `pmos_dep`, `jfet_n`, `jfet_p`, `igbt_n`, `igbt_p`, `scr`, `triac`, `default` |
| capacitor | `standard`, `ceramic`, `film`, `mica`, `paper`, `variable`, `trimmer`, `electrolytic`, `tantalum`, `polymer`, `supercap`, `default` |

Diode, transistor, and capacitor unknown subtypes currently fall back to their
kind's default drawer. Resistors and active labels have no symbol registry.

## Shipped JSON configurations

Files, kinds, and package references (label indexes are zero-based):

- `config/capacitors_config.json`: capacitor labels 0–55. References are
  `CAP-DISC@p5`, `CAP-DISC@p5@d4.5`, `CAP-DISC@p5d4.5`, `CAP-DISC@p5d@4.5`,
  `CAP-DISC@p5@d5`, `CAP-DISC@p5@d6`, `CAP-DISC@p5@d7`, `CAP-DISC@p5@d8`,
  `CAP-DISC@p5@d10`, and `CAP-BEAD@w4@h3@p5`; all currently resolve.
  Irregular qualifier spelling `CAP-DISC@p5d@4.5` occurs at indexes 10 and
  13–20. The resolver accepts it as opaque qualifier tokens (`p5d` and `4.5`)
  rather than
  decoding pitch and diameter.
- `config/diodes_config.json`: diode labels 0–68. References are
  `DO-201`, `DO-201-AA`, `DO-204-AL`, `DO-213-AB`, `DO-214-AB`, `DO-214-AC`,
  `DO-27`, `DO-35@blue`, `DO-35@glass`, `DO-41`, `DO-41@glass`,
  `DO-41@metallic`, `R-6`, `T-18`, `TO-220`, and `TO-220-AC`; all resolve.
- `config/example_config.json`: diode labels 0–21, resistor labels 22–25,
  transistor labels 26–37, and capacitor labels 38–45. Diode/transistor
  references resolve. Unsupported capacitor references are `disc` (38),
  `0805` (39), `radial` (40), `1206` (41), `SMD_7343` (42), `COIN_21MM`
  (43), `SMD_3MM` (44), and `AIR_DIELECTRIC` (45).
- `config/leds_config.json`: diode labels 0–26; `LED5MM` resolves for all.
- `config/resistors_e12_config.json`: resistor labels 0–162; no package field.
- `config/transistors_config.json`: transistor labels 0–47. References are
  `to92`, `to126`, `to220`, `to-204-aa`, `to-218`, `to-220-ab`, `to-247`,
  `to-264`, `to3`, and `to39`; all resolve through aliases or canonical IDs.

## Known defects and limitations

- `example_config.json` contains eight capacitor package references that are
  not in the current catalogue; the loader accepts them and rendering silently
  skips them through the package API.
- Many canonical catalogue IDs intentionally have no drawer; this is recorded
  above and is not repaired here.
- The legacy configuration loader does not reject unknown package references.
- No schema-v1 validation or explicit unsupported-package diagnostic exists in
  this baseline.
