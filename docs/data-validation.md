# Engineering references and validation limits

Sample jobs illustrate supported inputs. Check ratings, package identity and
pinout against the exact manufacturer and ordering code before using a label
as a stock record. The [specification](SPEC.md), [package visual conventions](visual-design.md)
[fastener contract](mechanical-fasteners.md) and [vacuum-tube contract](vacuum-tubes.md)
describe the supported behaviour.

## Electrical components

| Reference | Application |
| --- | --- |
| IEC 60062:2016 and EIA-198 | Resistor and capacitor marking conventions. |
| [Vishay BPW34](https://www.vishay.com/docs/81521/bpw34.pdf) | Package geometry for the BPW34 sample. |
| [Nexperia BAV99](https://assets.nexperia.com/documents/data-sheet/BAV99_SER.pdf) | Dual-series SOT-23 topology and pin assignment. |
| [Vishay P4KE](https://www.vishay.com/docs/88365/p4ke.pdf) | Manufacturer-specific examples of TVS ratings and suffixes. |
| [Microchip 1N4148UR-1](https://www.microchip.com/content/dam/mchp/documents/HRDS/ProductDocuments/DataSheets/1n4148ur-1.pdf) | Example ratings and DO-213AA package identity. |
| [IEC 60617](https://webstore.iec.ch/en/publication/2723) | Reference for conventional schematic symbol forms. |

The 96 E96 base values independently match rounding
`100 × 10^(i/96)` for `i` from 0 through 95. Multiplier letters and accepted
aliases follow the marking conventions cited in the resistor encoder.

## Vacuum tubes

| Item | Evidence and limits |
| --- | --- |
| Presets | Two transcriptions of the same scanned maker's sheet. This checks the transcription, not the sheet. Sources are listed in the [guide](vacuum-tubes.md#presets) and in `presets.json`. |
| ECL82 cathode currents | The second reading was not blind. |
| Pending values | One reading, or not printed on the sheet. Listed by the preset, absent from its label. |
| B7G, B9A and octal pin circles | RCA HB-3 handbook, BASES 8 (5-55), 18 (7-61) and 12 (10-56). |
| B13B pin circle | The 16.65 mm dimension on the ZM1020 and ZM1040 sheets. Reading it as the pin circle is an interpretation. |
| UX4 geometry | RCA HB-3 handbook, BASES 2 (8-56): the 0.640 in gauge circle, pin spacings of 0.468 and 0.437 in, and pin diameters of 0.156 and 0.125 in. |
| UX5, UX6 and UX7 geometry | RCA HB-3 handbook, BASES 5 (3-55), 6 (3-55) and 8 (5-55). |
| Magnoval, Decal and Duodecal geometry | Philips Data Handbook, Electron Tubes Part 4, "Dimensions of bases", January 1969, page 3. |
| Rimlock (B8A) and Neo Eightar geometry | The same, page 2. The nib projects at most 1.6 mm; its width and the body diameter are not dimensioned and were measured on the drawing. |
| Duodecar and E8-10 geometry | RCA HB-3 handbook, BASES 20qA (3-62) and 11 (4-58). |
| Status of base sources | Dated handbooks, not the standards themselves. IEC 67 was not opened. |
| Pin order | B7G, B9A and octal follow the usual convention, and Rimlock, Neo Eightar, Duodecal, Magnoval, Decal and E8-10 are read by it, although their base pages do not state the view. B13B, UX4, UX5, UX6, UX7 and Duodecar are reported as inferred. Each preset records what its sheet states. |

The labels are not a design reference. Scans, maker diagrams and logos are not
part of this repository.

## Mechanical fasteners

| Reference | Application and limits |
| --- | --- |
| ISO 261 and ISO 724 | Selected metric pitches and basic thread dimensions. |
| ASME B1.1-2003 (R2008), Tables 1 and 5 | Registered UNC/UNF series and basic UN profile. UN and UNR geometry have distinct bases. |
| [ISO 4762:2004](https://www.iso.org/standard/34460.html), AS 1420:2008, DIN 912:1983 | Selected socket-cap screw dimensions and thread coverage. The renderer uses the registered edition and applicable rules. |
| ISO 7380-1/-2, ISO 10642, ISO 4014/4017 and ISO 4026–4029 | Selected headed screw, bolt and set-screw profiles. Length and material rules apply only where corroborated. |
| ISO 4032/4033/4035/7040/10511 and ISO 7089/7090/7092/7093-1 | Selected metric nut and washer dimensions and material compatibility. |
| ASME B18.3-2012 and B18.2.1-2010 | Selected socket and hex fastener dimensions, with limited size and length coverage. |
| ASME B18.2.2-2015, [B18.16.6-2017 (R2022)](https://www.asme.org/codes-standards/find-codes-standards/b18-16-6-prevailing-torque-locknuts/2017/pdf) and B18.21.1-2009 | Selected inch nut and washer profiles. The Style NU illustration uses the overall thickness and minimum hex height from B18.16.6 Table 5. |
| ISO 898 and 3506 series, SAE J429/J995 | Applicable properties for selected materials and forms. |

The code records source and edition at the profile or dimension that uses it.
A designation selects available identification and geometry rules. Missing
limits remain undisclosed, and illustrative dimensions carry their own
provenance. Model and print checks verify PARTS behaviour for the supported
inputs. They do not certify that a physical part conforms to a standard.

### Supplier dimensions

Identify a supplier part independently of a standard designation. Use the
supplier's explicit dimensions when provided, and record any standard the
supplier declares. The public fixtures use synthetic supplier identifiers.
