# Engineering references and validation limits

Sample jobs illustrate supported inputs. Check ratings, package identity and
pinout against the exact manufacturer and ordering code before using a label
as a stock record. The [specification](SPEC.md), [package visual conventions](visual-design.md)
and [fastener contract](mechanical-fasteners.md) describe the supported behaviour.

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

## Mechanical fasteners

| Reference | Application and limits |
| --- | --- |
| ISO 261 and ISO 724 | Selected metric pitches and basic thread dimensions. |
| ASME B1.1-2003 (R2008), Tables 1 and 5 | Registered UNC/UNF series and basic UN profile. UN and UNR geometry have distinct bases. |
| [ISO 4762:2004](https://www.iso.org/standard/34460.html), AS 1420:2008, DIN 912:1983 | Selected socket-cap screw dimensions and thread coverage. The renderer uses the registered edition and applicable rules. |
| ISO 7380-1/-2, ISO 10642, ISO 4014/4017 and ISO 4026–4029 | Selected headed screw, bolt and set-screw profiles. Length and material rules apply only where corroborated. |
| ISO 4032/4033/4035/7040/10511 and ISO 7089/7090/7092/7093-1 | Selected metric nut and washer dimensions and material compatibility. |
| ASME B18.3-2012 and B18.2.1-2010 | Selected socket and hex fastener dimensions, with limited size and length coverage. |
| ASME B18.2.2-2015, [B18.16.6-2017 (R2022)](https://www.asme.org/codes-standards/find-codes-standards/b18-16-6-prevailing-torque-locknuts/2017/pdf) and B18.21.1-2009 | Selected inch nut and washer profiles. Table 5 distinguishes Style NU thickness from minimum hex height. Verification of the checked values used a rendered third-party copy, and grade applicability is a separate question. |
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
