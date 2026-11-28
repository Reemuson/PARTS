# Shipped data validation record (DATA-001)

Revised: 27 November 2026 (WP-02e)

`config/workshop/` represents owner-reported workshop stock. A record there is
not proof of its manufacturer or exact ordering code. `config/examples/` is
illustrative sample data; it does not describe held inventory. The frozen jobs
under `tests/fixtures/jobs/` remain regression inputs and are not stock records.

This record documents manufacturer-supported corrections and unresolved
identity questions. Metadata in example jobs names the manufacturer and source
for that sample. Metadata in workshop jobs marks an identity that still needs
owner evidence; it does not assert a manufacturer.

## Corrected and sourced

| Part | Job | Correction or sample basis | Manufacturer source |
|---|---|---|---|
| SM4004 | workshop/diodes, examples | DO-214-AC changed to MELF DO-213-AB; standard rectifier subtype | Diotec SM4001–SM4007 |
| SM5819 | workshop/diodes | DO-214-AC changed to MELF DO-213-AB | Diotec SM5817–SM5819 |
| BY229, MBR735 | workshop/diodes, examples | TO-220-AB changed to TO-220-AC (two leads; 1 K, 2 A, tab K) | onsemi MBR735, Case 221B Style 1 |
| 2N3055A, MJ2955, MJ15003, MJ10012, 2N3773 | workshop/transistors, examples | TO-3 pinout re-keyed to pins `1` B, `2` E, `case` C | onsemi CASE 1-07 Style 1 |
| C106D | examples | TO-220-AB changed to TO-225-AA; pinout 1 K, 2 A, 3 G | Littelfuse/onsemi C106 |
| BT136-600E, C106D | examples | MOSFET fields replaced by V_DRM, I_T(RMS), I_GT | NXP/WeEn BT136; Littelfuse C106 |
| SMBJ58CA | examples | Unidirectional changed to bidirectional; 58 V is stand-off V_WM | Littelfuse SMBJ naming |
| SMBJ24A | examples | 24 V is stand-off V_WM, not V_R | Littelfuse SMBJ |
| P4KE6.8 | workshop/diodes | V_BR retained at 6.12–7.48 V for the reported no-`A` 10% grade; the maker and the other ratings remain unverified. | [Littelfuse P4KE datasheet](https://www.littelfuse.com/~/media/electronics/datasheets/tvs_diodes/littelfuse_tvs_diode_p4ke_datasheet.pdf.pdf) |
| BPW34 | examples | Removed the incorrect TO-18 assumption. The Vishay outline is a clear, top-view leaded package, 5.4 × 4.3 × 3.2 mm; a package illustration is now present. | [Vishay BPW34 datasheet 81521](https://www.vishay.com/docs/81521/bpw34.pdf) |
| BAV99 | examples | Dual-series SOT-23; pins `1` A1, `2` K2, `3` K1/A2. Corrected sample ratings to 100 V reverse voltage and 215 mA forward current per diode (single diode loaded). | [Nexperia BAV99 series datasheet](https://assets.nexperia.com/documents/data-sheet/BAV99_SER.pdf) |
| P4KE6.8A | electrical_coverage example | Replaced the unsuffixed sample and mixed-grade values with a sourced Vishay unidirectional `A`-grade sample: V_WM 5.8 V, V_BR 6.45–7.14 V, V_C 10.5 V, I_PP 38.1 A. | [Vishay P4KE datasheet 88365](https://www.vishay.com/docs/88365/p4ke.pdf) |
| P4KE15CA | electrical_coverage example | Replaced `P4KE15AC` with the documented bidirectional spelling and matching `CA`-grade sample values. | [Littelfuse P4KE datasheet](https://www.littelfuse.com/~/media/electronics/datasheets/tvs_diodes/littelfuse_tvs_diode_p4ke_datasheet.pdf.pdf) |
| 1.5KE15A, 1.5KE16CA | electrical_coverage example | Samples now use explicit documented suffixes and their matching 5% ratings; `A` is unidirectional, `CA` bidirectional. | [Littelfuse 1.5KE datasheet](https://www.littelfuse.com/~/media/electronics/datasheets/tvs_diodes/littelfuse_tvs_diode_1_5ke_datasheet.pdf.pdf) |
| 1N4148UR-1 | electrical_coverage example | Replaced the generic MELF `1N4148` example with a sourced Microsemi part: DO-213AA, 75 V working peak reverse, 200 mA average rectified current at T_A = 75 °C, and 5 ns reverse recovery. The package is not drawn until DO-213AA has a typed package definition. | [Microsemi 1N4148UR-1 datasheet](https://www.microchip.com/content/dam/mchp/documents/HRDS/ProductDocuments/DataSheets/1n4148UR-1.pdf) |
| SM4934 | electrical_coverage example | Explicit Micro Commercial Components sample: DO-214AC, 100 V, 1 A, 200 ns. This is sample provenance, not the presumed identity of workshop stock. | [MCC SM4933–SM4937 datasheet](https://media.digikey.com/pdf/Data%20Sheets/Micro%20Commercial%20PDFs/SM4933-SM4937_RevB_01-01-13.pdf) |
| BB112 | examples | Corrected reverse voltage from 30 V to 12 V for the cited Philips version. The SOD69 package is not assigned to a different typed package or drawn without a matching definition. | [Philips BB112 product specification (1996, archived copy)](https://www.spelektroniikka.fi/kuvat/bb112.pdf) |
| Y5V parts | workshop/capacitors | Dielectric `Y5 V` changed to `Y5V` (EIA class 2 code; −30…+85 °C). | EIA-198 |

The examples are sourced representative products, not assertions that those
manufacturers supplied the physical parts in `config/workshop/`.

## Confirmed

- TO-92/TO-126/TO-220/TO-247/TO-264 transistor pinouts in
  `workshop/transistors` (C-B-E, E-C-B, B-C-E as shipped).
- MBR20100CT TO-220AB A1-K-A2 with tab K; SM5822 SMC (DO-214-AB).
- BCX56 SOT-89 1 E, 2 C, 3 B (Nexperia); 2N7002 SOT-23 1 G, 2 S, 3 D;
  BAT54 SOT-23 1 A, 2 n.c., 3 K (coverage example).
- BAV99 terminal functions and BPW34 package drawing are now covered by the
  acceptance suite and the regenerated symbol/package galleries.

## Workshop records requiring owner evidence

These identifiers are preserved as reported. A missing package or rating is
intentional when the exact stock item cannot be established from the record.

| Part | Current handling | Evidence needed from owner |
|---|---|---|
| SM4934 | Workshop label keeps the identifier and fast-recovery subtype; package and numeric ratings are omitted. [MCC](https://media.digikey.com/pdf/Data%20Sheets/Micro%20Commercial%20PDFs/SM4933-SM4937_RevB_01-01-13.pdf) documents an SM4934 in DO-214AC, while [DC Components](https://imrad.com.ua/userdata/modules/productFiles/6m4HV7Wp_SM4934_dc.pdf) documents SM4934 in SM-1/DO-213AB; neither establishes this stock's source. | Manufacturer or supplier order code, complete body marking, and a photo showing body and polarity band. |
| 1N4148 (MELF record) | Workshop label keeps the identifier and signal subtype; package and numeric ratings are omitted. Sources distinguish Microsemi `1N4148UR-1`/DO-213AA from onsemi [`LL4148`](https://www.onsemi.com/download/data-sheet/pdf/ll4148-d.pdf)/SOD-80 (DO-213AC); neither identifies this stock. | Full manufacturer/order code, body marking and dimensions (body length and diameter), plus a clear polarity-band photo. |
| P4KE15AC, P4KE16AC, P4KE400AC | The `AC` spellings do not match the `A`/`CA` codes in the checked Littelfuse and Vishay documents. The labels keep only the reported identifiers; the package, electrical fields, symbol and polarity are omitted. The former P4KE400AC stand-off value of 12.9 V was invalid for its nominal voltage. | Datasheet or maker/order code, exact body marking (including suffix), package dimensions, and polarity marking. |
| P4KE6.8, P4KE15, P4KE16 | Workshop ratings are retained as previously reported and flagged as unverified stock identity. Manufacturer tables differ, and no maker is established for these pieces. In Littelfuse's P4KE family, a code without `A` uses ±10% V_BR and V_C 5% above the corresponding `A` part. | Maker/order code and complete suffix from the body or supplier record, plus polarity-band photo. Confirm ratings against that exact maker's datasheet. |
| 1.5KE15, 1.5KE16 | Workshop labels keep the ID and reported DO-201-AA package, but omit the numeric ratings because the former values matched a 5% `A`-grade table while these identifiers lack that suffix. Littelfuse specifies ±10% V_BR and V_C 5% higher for parts without `A`. | Exact suffix/marking and manufacturer or supplier order code; confirm numeric ratings against that maker's datasheet. |
| 1.5KE16CA, 1.5KE36CA, 1.5KE400CA | The identifiers and ratings are retained; those values match the published Littelfuse `CA` entries. The maker of the physical stock remains unverified. | Confirm manufacturer/order code and the full marking on the physical parts. |
| BB112 physical stock | Only the example is documented against the Philips part. No BB112 is established in current workshop inventory. The cited version is SOD69 (TO-92 variant), not a glass DO-204-AH body. | If BB112 stock is added, provide exact maker/marking and package photo before selecting package geometry. |
| Capacitor parametric dimensions | Default radial-can, box and axial sizes are typical values, not measured stock. | Measure body and lead dimensions for production-critical labels. |

Littelfuse's published family sheets identify `A` as unidirectional and `CA` as
bidirectional for the cited TVS families, and explicitly describe the tolerance
change for codes without `A` ([P4KE](https://www.littelfuse.com/~/media/electronics/datasheets/tvs_diodes/littelfuse_tvs_diode_p4ke_datasheet.pdf.pdf), [1.5KE](https://www.littelfuse.com/~/media/electronics/datasheets/tvs_diodes/littelfuse_tvs_diode_1_5ke_datasheet.pdf.pdf)). Those rules support the sample configurations; they do not identify the source of physical workshop stock.

## Mechanical fasteners (WP-05b)

| Data | Source and edition | Meaning | Limitation |
|---|---|---|---|
| ISO 4762:2004 M3–M6 dk, k, s, t, b | [fasten.it DIN EN ISO 4762 (06-2004)](https://www.fasten.it/en/Norms/Norm/DIN_EN_ISO_4762), [torqbolt](https://torqbolt.com/iso-4762-socket-head-cap-screws-dimensions-standards-specifications), [whole-spec](https://whole-spec.com/en/bolt/socket-head-cap-screw); values agree | dk max (plain head), k max, s nominal, t min, b reference | Secondary sources; not checked against an owner-held ISO 4762. Length ranges and full-thread limits not corroborated and not encoded |
| AS 1420-2008 equivalence | AS 1420-2008 preface: identical adoption of ISO 4762:2004 ([Standards Australia](https://store.standards.org.au/product/as-1420-2008), [preview](https://store.accuristech.com/products/preview/2068031)) | Shared geometry profile; AS identity kept | Owner-reviewed evidence |
| ISO 261 pitches M3–M6 | [Wikipedia ISO 261 table](https://en.wikipedia.org/wiki/ISO_metric_screw_thread), [Fuller Fasteners](https://fullerfasteners.com/tech/basic-metric-thread-chart-m1-m100-2/), [induspecs](https://induspecs.com/metric-thread-chart/) | Coarse 0.5/0.7/0.8/1; first-choice fine 0.35/0.5/0.5/0.75 | Secondary sources; additional fine pitches not registered |
| Thread minor diameters | ISO 724 basic profile (H = 0.866025 P): internal D1 = D − 1.082532 P; external design-profile d3 = d − 1.226869 P | Calculated reference; screws use d3, nuts will use D1 | Drawing only; formulae corroborated, not a measured or toleranced dimension |
| ISO 4762:2004 corrected version 2024-08 | [ISO 4762:2004 listing](https://www.iso.org/standard/34460.html) | Corrected version exists (marked fr; edition confirmed 2023) | Content of the correction not seen; registered profile and AS 1420 equivalence unchanged pending a primary copy |

## Mechanical fasteners (WP-05c)

The research for this package was delegated and its retrieval relayed page
summaries. Values are therefore as relayed from at least two independent
public sources, not checked against standard text. Single-source values are
not encoded.

| Data | Source and edition | Meaning | Limitation |
|---|---|---|---|
| ISO 261 pitches M2–M12 | [Wikipedia ISO metric thread](https://en.wikipedia.org/wiki/ISO_metric_screw_thread), [Engineering Toolbox](https://www.engineeringtoolbox.com/metric-threads-d_777.html) | Coarse 0.4/0.45/0.5/0.7/0.8/1/1.25/1.5/1.75; fine as listed in `threads.py` | Series 1 versus series 2 status of each fine pitch not corroborated; "first-choice" wording withdrawn |
| ISO 4762:2004 M2, M2.5, M8, M10, M12 | [fasteners.eu](https://www.fasteners.eu/standards/ISO/4762/), [lz-engineering](https://lz-engineering.com/engineering-center/iso-4762/), [ISO preview](https://cdn.standards.iteh.ai/samples/34460/06335046afaf46fb8e84d91a3eda001d/ISO-4762-2004.pdf) | As WP-05b | Plain head only |
| ISO 7380-1:2022 M3–M12 dk, k, s, t, b | [ISO preview Table 1](https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf), [fasteners.eu](https://www.fasteners.eu/standards/iso/7380/), [Fuller](https://fullerfasteners.com/tech/iso-7380-1-specifications-hex-socket-button-head-screws/), [normtorial](https://normtorial.com/screws/iso-7380-1/) | dk, k max; s nominal; t min; b reference | Full-thread length rule single-source, not encoded. Scope M3–M16; no M2/M2.5 |
| ISO 7380-2:2022 M3–M12 dk, dc, c, k, s, t | [ISO preview Table 1](https://cdn.standards.iteh.ai/samples/78700/6911ac6c6b9a46d7b3dfbc7da3b63459/ISO-7380-2-2022.pdf), [fasteners.eu](https://www.fasteners.eu/standards/ISO/7380-FL/), [Aspen](https://www.aspenfasteners.com/content/pdf/Metric_ISO_7380_spec.pdf), [Fuller](https://fullerfasteners.com/tech/iso-7380-2-specifications-hex-socket-button-head-screws/) | dk, dc, c, k max; s nominal; t min | dk differs from 7380-1. b single-source, not encoded. A conflicting dc min (ITA, Westfield) is unexplained and unused. Steel only (2022 scope) |
| ISO 10642:2004 M3–M12 dk, k, s, t | [Engineers Edge BS EN ISO 10642:2004](https://www.engineersedge.com/hardware/bs_en_iso_10642_14583.htm), [Fuller](https://fullerfasteners.com/tech/iso-10642-specifications-hex-socket-countersunk-head-screws/), [normtorial](https://normtorial.com/screws/iso-10642/) | dk theoretical max; k max; s nominal; t min | Superseded by :2019 (M2–M20) and :2026; tables not seen. normtorial t min differs at M4/M5/M10. b, the 90° angle and the "l includes head" wording are single-source; the convention is the owner's requirement |
| ISO 4017:2014 M2–M12 s, k, e | [lz-engineering](https://lz-engineering.com/engineering-center/iso-4017/), [fasteners.eu](https://www.fasteners.eu/standards/iso/4017/) | s max; k nominal; e min (grade A) | Superseded by :2022, not seen. ISO s 16/18 at M10/M12 versus DIN 17/19 |
| ISO 4014:2011 M3–M12 s, k, e | [fasteners.eu](https://www.fasteners.eu/standards/iso/4014/) head rows, matching the ISO 4017 head table | As ISO 4017 | M2/M2.5 and b (2d + 6) are single-source and not encoded. Superseded by :2022 |
| AS 1110.1:2015 equivalence | [Intertek Inform](https://www.intertekinform.com/en-au/standards/as-1110-1-2015-101316_saig_as_as_212843/), [ANSI webstore](https://webstore.ansi.org/standards/sai/11102015) | Identical adoption of ISO 4014:2011 | Superseded by AS/NZS 1110.1:2026 (single source: IDT ISO 4014:2022), not registered |
| AS 1110.2:2015 equivalence | [Intertek Inform](https://www.intertekinform.com/en-us/standards/as-1110-2-2015-101315_saig_as_as_212841/), [codehub](https://codehub.building.govt.nz/resources/as-1110-2-2015) | Identical adoption of ISO 4017:2014 | Superseded by AS/NZS 1110.2:2026; edition unknown, not registered |
| ISO 7380-1/-2, ISO 10642 AS equivalents | None found | — | Standards Australia sells the ISO documents directly |
| ISO 4026/4027/4028/4029:2003 Table 1, M2–M12 | iTeh ISO previews of the third editions ([4026](https://cdn.standards.iteh.ai/samples/36431/f53ced64ab1946679bd80f0a0e6cac63/ISO-4026-2003.pdf), [4027](https://cdn.standards.iteh.ai/samples/36430/dfcea24c694e460ea6b659cfc216c6c1/ISO-4027-2003.pdf), [4028](https://cdn.standards.iteh.ai/samples/36432/747ac323337a46f7a02c6211e6675ce6/ISO-4028-2003.pdf), [4029](https://cdn.standards.iteh.ai/samples/36433/631453640d214e7682ed5a23ddee05b5/ISO-4029-2003.pdf); text and rendered table) and [fasteners.eu](https://www.fasteners.eu/standards/ISO/4026/); values agree | dp (flat, dog), dt (cone), dz (cup) maxima; s nominal; t min (short-screw case); dog z long and short minima as references | The 2003 editions were withdrawn 2026-02-18 and replaced by the 2026 editions (M1,6–M30 steel; ISO 4027 retitled truncated cone point); 2026 tables not seen. t, the cone angle (90°/120°) and the dog case depend on length through a graphical shaded table region that is not encoded. dp/dt/dz minima, e, s limits and masses not encoded |
| Set screw hardness classes | ISO 4026–4029:2003 Table 2 (45H steel; A1-12H, A2-21H, A3-21H, A4-21H, A5-21H stainless); ISO 898-5 summaries (iTeh, torqbolt, boltport): 14H, 22H, 33H, 45H, with 14H–33H not for hexagon socket set screws | 45H and the stainless classes accepted; tensile classes rejected for set screws and the reverse | ISO 898-5:2012 and ISO 3506-3 text not seen. 14H/22H/33H are not in the schema. Groups A1, A3, A5 are not modelled materials, so none is stated or inferred with them |
| ISO 4032/4033/4035:2012 Table 1, M2–M12 (4033 M5–M12) | iTeh ISO previews ([4032](https://cdn.standards.iteh.ai/samples/61668/93b89b8502a943499386155c44018aaa/ISO-4032-2012.pdf), [4033](https://cdn.standards.iteh.ai/samples/61669/dee6cc6e9db54e16947b111a29915eed/ISO-4033-2012.pdf), [4035](https://cdn.standards.iteh.ai/samples/61671/80e6085c74a64e5bb25f5198a1356852/ISO-4035-2012.pdf)), [fasten.it DIN EN ISO 4033](https://www.fasten.it/en/norms/norm/din_en_iso_4033) and [4035](https://www.fasten.it/en/norms/norm/din_en_iso_4035), [fasteners.eu ISO 4035](https://www.fasteners.eu/standards/ISO/4035/); 4032 also engineersedge/fasteners.eu (search results only) | s max; m max; e min and dw min (2012) | All replaced by the 2023 editions (4032 scope M5–M39 with sizes below M5 in an annex; 4033 M5–M39). The 2023 previews show unchanged s, e, m for M5–M12 but dw min = s min × IT15 (M5 7.20 … M12 16.63, single-source); annex rows for M2–M4 not seen, so 2023 is not registered. fasteners.eu 4035 M5 e and M10/M12 s, e, dw are DIN values and were rejected; fasten.it 4032 M6 m 5 is the DIN 934 value. 4033 has no M2–M4 |
| ISO 7040/10511:2012 Table 1, M3–M12 | iTeh ISO previews ([7040](https://cdn.standards.iteh.ai/samples/61363/a60b58fa5c3b449e81910d0a4b47c7e4/ISO-7040-2012.pdf), [10511](https://cdn.standards.iteh.ai/samples/61369/9332a361b820448895a2594727485014/ISO-10511-2012.pdf)) and [fasten.it DIN EN ISO 7040](https://www.fasten.it/en/norms/norm/din_en_iso_7040) (lead-verified: s, e, h, m min agree) and [10511](https://www.fasten.it/en/norms/norm/din_en_iso_10511) | s max; e min; h max; dw min (single-source: preview, and the ISO/DIS 7040 draft) | Replaced by ISO 7040:2025 and ISO 10511:2025, whose tables were not seen; the 7040 FDIS foreword says M5 h max and dw (D ≥ M5) changed. m min (wrenching height) is not encoded, so the collar height is illustrative. fasteners.eu and lz-engineering 10511 pages carry DIN 985 values and were rejected. Insert material "for example, polyamide"; no colour or temperature in the standards |
| AS 1112.1:2015 equivalence | Intertek Inform, ANSI webstore listings (search results) | Identical adoption of ISO 4032:2012 | Superseded by AS/NZS 1112.1:2026 (IDT ISO 4032:2023), not registered. AS 1112.2/1112.4:2015 adopt ISO 4033/4035:2012 but identity of adoption is not confirmed, so not registered. No AS adoption of ISO 7040 or 10511 found |
| Nut property classes | ISO 898-2:2022 preview (5, 6, 8, 10, 12; thin 04, 05; class 9 deleted); ISO 3506-2:2020 (50/70/80; thin 025/035/040); ISO 4032/4033/4035:2023 Table 3; ISO 7040:2012 Table 2 (5, 8, 10); ISO 10511:2012 (04, 05) | Nut classes accepted only for regular/high nuts, thin classes only for thin nuts; 7040 and 10511 lists checked | 4032/4033/4035:2012 class clauses not in the previews, so not checked per standard. Duplex D4/D6 not modelled. A2-70 etc. exist in both ISO 3506-1 (screws) and 3506-2 (nuts) and are accepted for each part type |
| Property classes | ISO 7380-2:2022 preview (steel only) and fasteners.eu (8.8, 10.9, 12.9); ISO 10642:2004 Fuller and fasteners.eu (8.8, 10.9, 12.9) | Checked lists | Other standards' lists conflict between catalogues and are not checked. ISO 7380 2022 reduced-loadability marking (08.8 …) is not modelled |
| ISO 7089/7090/7092/7093-1:2000 Table 1 (preferred sizes), M2–M12 | iTeh ISO previews, text extracted and read in full ([7089](https://cdn.standards.iteh.ai/samples/13666/bd926567c06846afbe5fef5c514ba406/ISO-7089-2000.pdf), [7090](https://cdn.standards.iteh.ai/samples/13669/55fc98ca900d4f729ce2e7e0092c58e1/ISO-7090-2000.pdf), [7092](https://cdn.standards.iteh.ai/samples/13674/95f610684c2649df8c45073e2ed6d085/ISO-7092-2000.pdf), [7093-1](https://cdn.standards.iteh.ai/samples/13677/a0dc4c7265a048bcb627747f4d7cadf2/ISO-7093-1-2000.pdf)); agree with [fasteners.eu ISO 7092](https://www.fasteners.eu/standards/ISO/7092/), [fasteners.eu ISO 7089](https://www.fasteners.eu/standards/ISO/7089/) (DIN 125 table) and a multi-source 7093-1 M3–M12 summary | Nominal d1 (nom. = min.), d2 (nom. = max.), h nominal; d1 max, d2 min, h max and min as tolerance bounds for explicit values | All second editions, dated 2000-06-01; none seen withdrawn, but no ISO lifecycle page was reached. Scope: 7089 M1.6+, 7090 M5+, 7092 M1.6+, 7093-1 M3+; sizes above M12, M1.6 and the non-preferred Table 2 are not encoded. The ISO 7090 chamfer figure is graphical and was not readable: its size is a drawing proportion |
| Washer hardness classes (corrected WP-05e.1) | The same previews, Table 3, re-read in all four: steel 200 HV (200–300 HV) and 300 HV (hardened and tempered, 300–370 HV); stainless A2, F1, C1 **and A4, C4** 200 HV (the second line of the cell was missed in WP-05d.3); other metallic materials as agreed | 200 HV accepted with steel, alloy steel, A2 and A4; 300 HV with steel and alloy steel only; edition table checked separately from the generic rule | Brass and nylon rejected; F1, C1, C4 not modelled materials. "Alloy steel" is accepted as steel. ISO 3506-7:2024 (stainless washers) not seen: evidence backlog |
| Australian washer equivalents | [AS 1237.1-2002](https://www.intertekinform.com/en-us/standards/as-1237-1-2002-r2015--128368_saig_as_as_271359/) is identical to ISO 887:2000 (general plan); [AS 1237.2](https://www.intertekinform.com/en-us/standards/as-1237-2-2016-100755_saig_as_as_211706/) is identical to ISO 4759-3:2000 (tolerances) | No equivalence registered | Neither adopts ISO 7089, 7090, 7092 or 7093-1; no other AS adoption found (Transport for NSW cites ISO 7089/7090 directly). Search results only |

## Mechanical fasteners (WP-05e.1)

| Data | Source and edition | Meaning | Limitation |
|---|---|---|---|
| Unified UNC/UNF series, #0–#12 and 1/4–1/2 in | ASME B1.1-2003 (R2008) Table 1 (public copy, text extracted), corroborated by [flangeboltchart](https://www.flangeboltchart.com/thread/dimensions) and [machiningdoctor](https://www.machiningdoctor.com/charts/unified-inch-threads-charts/) | Basic major diameter (in), UNC and UNF TPI; #0 has no UNC; #1, #3, #12 secondary; #7, #9, #11 not defined | 2003 edition superseded (2019, 2024 listed by [ANSI webstore](https://webstore.ansi.org/standards/asme/asmeb12019), not consulted); no owner-held copy |
| Unified thread form | ASME B1.1-2003 Table 5: 2hn = 1.08253175 P, 2hs (UNR) = 1.19078493 P, 2has = 0.64951905 P; flangeboltchart #4-40, #6-32, #8-32, #10-24 basic values agree | D1 = D − 1.08253175 P (internal), UNR d3 = D − 1.19078493 P (external), basic | Reference geometry before allowance; no class tolerance encoded |
| Inch strength grades | SAE J429 (bolts, screws), SAE J995 (nuts) grade designations 2, 5, 8 | Identification only; steel inferred | Standard text not consulted; no proof loads or markings encoded |
