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

## Mechanical fasteners (WP-05e.2)

The research was delegated; the full per-value tables are development evidence
kept outside Git (`.tmp/scratch/evidence/`). Two public sources must agree
before a value is encoded. The standards' own text was read only for the
editions named; no owner-held copy.

| Data | Source and edition | Meaning | Limitation |
|---|---|---|---|
| ASME B18.3 socket cap, flat countersunk and button head (A, H, J, T, LT, LTT) | [ASME B18.3-2012 public copy](https://v6-file.globalso.com/file_manage/1639/20250307/asme-b18-3-2012.pdf) Tables 1, 8, 11 (an unlicensed mirror, used as evidence), [Stanley Socket Screw Tech Manual Rev2024](https://www.stanleyengineeredfastening.com/-/media/Web/SEF/Resources/Docs/Other/Socket_Screw_Tech_Manual_Rev2024.pdf) (edition unstated), [Unbrako 1960 series](https://www.unbrakousa.com/images/pdf/Socket_Head_Cap%20Screw_1960_Series_%20Inch_Spec_Sheet.pdf), [Brighton-Best flat head](https://www.brightonbest.com/download/pds/Socket_Flat_Countersunk_Head_Cap_Screws_2019.pdf), Global Supply [button](https://globalsupplyinc.com/wp-content/uploads/2022/06/Hex_Socket_Button_Head_Cap_Screws_PDS.pdf) and [flat](https://globalsupplyinc.com/wp-content/uploads/2022/06/Hex_Socket_Flat_Countersunk_Head_Cap_Screws_PDS.pdf) | A and H maximum (flat: A theoretical sharp maximum, H reference); J nominal; T and LT minimum; LTT maximum | 2012 edition only. #12 (cap, flat) and button 7/16 single-source, not encoded. Cap screw A minimum differs between 2012 and older sources, not encoded. Flat #3 LTT conflicts (.93 versus .83), not encoded. Stanley prints #0 LT ".05" and the 7/16 diameter 0.4370 (typos) |
| ASME B18.3 set screw Table 14 | The 2012 copy, Stanley Table I-24, [Brassland](https://brassland.com/resources/tools/asme-b18-3-set-screw-dimensions/) (#4–1/2) | J nominal; T and B minimum engagement and length; C and P maximum; Q maximum and minimum; Y cone angle length (90° from Y, 118° below) | 2012 only. #12 not listed. Key engagement for short screws (Table 15) not cleanly read, not encoded. Cone apex 10 % D encoded as a maximum. Only a half dog point is standardised. Manufacturer sources derive from the standard (moderate independence) |
| B18.3 countersunk angle and length | 2012 Table 8 and note 1; Brighton-Best and Global Supply datasheets | 82° ± 2°; L includes the head | A test compares the tabulated geometry with the stated angle (ISO 10642 90° likewise) |
| ASME B18.3 thread series | 2012 Table 1 note 17 (UNRC/UNRF 3A to 1 in), Table 11 note 12, Table 8 note 17; Table 14 (UNC/UNF 3A); Stanley, Unbrako, ASTM A574 | Stated series, form and class | Stanley's set screw note still reads UNRC/UNRF. The 2012 requirements are enforced in WP-05e.3 |
| ASME B18.2.1 hex bolt Table 2 and cap screw Table 6 (1/4–1/2) | [ASME B18.2.1-2010 copy](https://ssmalloys.com/wp-content/uploads/2024/10/ASME-B18.2.1.pdf), [Boltport hex bolts](https://boltport.com/standards/asme-b18.2.1/hex-bolts/) and [hex cap screws](https://boltport.com/standards/asme-b18.2.1/hex-cap-screws/) | F and H maximum, G minimum, LT reference (2D + 1/4 in for L ≤ 6 in, 2D + 1/2 in above); no numbered sizes | The 2010 edition; the current 2012 (R2021) text was not obtained. Boltport names no edition and may share the table. Cap screw H and J columns interleave in the text layer and were assigned by order. Washer face (0.015–0.025 in), body and fillet not encoded. 8UN not registered |
| ASME B1.1-2003 (R2008) para 10.1, Table 5 | [ASME B1.1-2008 copy](https://fpg-co.com/Standards/ASME%20B1.1%202008.pdf), [Engineers Edge](https://www.engineersedge.com/calculators/un_external_screw_threads_15873.htm), ThreadSpec | UN basic 1.08253175 P; UNR 2hs 1.19078493 P | **B1.1-2024 outstanding**: the [front-matter change list](https://www.asme.org/wwwasmeorg/media/codes-standards/find-codes/c-t_b1_1_2024.pdf) says the UNR constant becomes 1.22686932 P. B1.1-2019 and the 2024 body not seen |
| SAE J429 sizes | [J429 Jan 1999](https://www.finesz.com/pic/SAE%20J429-1999.pdf) Table 1, [California Fastener](https://www.californiafastener.com/spec-library/sae-j429) | Grade 2 1/4–3/4 (≤ 6 in) and over 3/4–1 1/2; Grade 5 1/4–1 and over 1–1 1/2; Grade 8 1/4–1 1/2; scope to 1 1/2 in; # sizes only for Grade 5.1 sems | J429_201405 reported current; its Table 1 not obtained. The 6 in note is single-source (1999) |
| SAE J995 | [J995:2017 excerpt](https://img.antpedia.com/standard/files/pdfs_ora/20221211/sae/SAE%20J995-2017.pdf) | Grades 2, 5, 8; sizes 1/4–1 1/2 in; machine screw nuts excluded | See the WP-05e.3 source and applicability update below |
| ASTM A574, F835, F912, F880 | ASTM store and distributor pages | Scope and size ranges (A574 #0–4 in; F835 button to 5/8, flat to 1 1/2, low head 0.112–0.625; F912 0.060–2 in, 45–53 HRC) | Search summaries; standard text not read; properties not catalogued |
| Newer editions | [ASME B18.3 listing](https://store.accuristech.com/standards/asme-b18-3-2026?product_id=3131825), [ASME B18.2.1 page](https://www.asme.org/codes-standards/find-codes-standards/b18-2-1-square-hex-heavy-hex-askew-head-bolts-hex-heavy-hex-hex-flange-lobed-head-lag-screws) | B18.3-2026 published 2026-09-08 (supersedes 2012); B18.2.1-2012 (R2021) current | Tables not obtained; not registered. The B18.3 ASME URL in the work order returned 404 |


## Mechanical fasteners (WP-05e.3)

| Evidence | Published basis and corroboration | Scope of registration |
|---|---|---|
| B18.2.2 nuts | [B18.2.2-2015 incorporated edition](https://law.resource.org/pub/us/cfr/ibr/inc/asme/asme.b18.2.2.2015.pdf) §3.10, Tables 1-1, 4, 10 and A-1, [regular and jam technical table](https://www.globalfastener.com/standards/detail_4547.html), [machine screw nut catalogue](https://www.fasteneref.com/custom/hex-nuts/asme-b18-2-2), [heavy hex manufacturer table](https://www.aftfasteners.com/heavy-hex-nuts-dimensions-technical-information/) | Selected 2015 rows. The [2022 publisher preview](https://www.asme.org/getmedia/a5d59a0e-7d26-4b87-aa17-d45e8fcf48e4/B18-2-2_2022_ToC.pdf) confirms scope and style names. Full dimensional verification is pending. Small-pattern machine screw nuts have multiple wrench widths at the same thread size and are deferred. A basic wrench fraction may differ from the rounded decimal maximum. For #6 standard-pattern machine screw nuts these are 5/16 in and .312 in respectively. |
| B18.16.6 nylon insert locknuts | [ASME B18.16.6-2017 (R2022)](https://www.asme.org/codes-standards/find-codes-standards/b18-16-6-prevailing-torque-locknuts/2017/pdf), §5.1, §9 and Tables 3–8 and 12–13, [Lindstrom Technical Manual](https://www.lindstromfasteners.com/wp-content/uploads/2018/01/Updated-Lindstrom-Technical-Manual-2017.pdf) pp. 84–86 (2014 basis), [Fastenal NM](https://www.fastenal.com/content/product_specifications/NYLK.NM.N2.Z.04.pdf) and [2017 NTU](https://www.globalfastener.com/standards/detail_4856.html), [NTE](https://www.globalfastener.com/standards/detail_4858.html) and [NTM](https://www.globalfastener.com/standards/detail_4854.html) catalogue rows | Selected sizes only. WP-05k adds NU 1/4 using the Table 5 reproduction reconciled in section L. Overall thickness, across flats and minimum hex height retain their table meanings. Insert proportions are illustrative. Grades N2, N5 and N8 are carbon steel classifications with different loads by style. Other prevailing-torque products and property values are unregistered. |
| B18.21.1 plain washers | [ASME B18.21.1-2009 (R2016)](https://www.asme.org/codes-standards/find-codes-standards/b18-21-1-washers-helical-spring-lock-tooth-lock-plain-washers/2009/print-book) §4, [tables identified in publisher preview](https://www.asme.org/getmedia/9a1bbfb1-e1e5-4b02-b96a-c96f90194dca/22284.pdf), Machinery's Handbook 31st ed. [Table 11 basis](https://online.flippingbook.com/view/954046886/225/) and [Table 12 basis](https://online.flippingbook.com/view/954046886/227/), [Northwest Fastener Type A](https://www.northwestfastener.com/files/sae-uss-washer-dimensions-northwest-fastener.pdf), [ASMC Type B Narrow](https://www.asmc.net/product_images/ASMC_reference_full/washer_tyb_n.pdf), [Regular](https://www.asmc.net/product_images/ASMC_reference_full/washer_tyb_r.pdf) and [Wide](https://www.asmc.net/product_images/ASMC_reference_full/washer_tyb_w.pdf) and [MF Supply Type B Narrow](https://www.mfsupply.com/v/vspfiles/assets/26-WF2X.188X.028ANSIBN-Type-B-Narrow-Washer-Flat.pdf) | Basic bore, outer diameter and thickness plus both tolerance limits. Nominal size identifies a compatible fastener. The selected Type A numbered rows have no width series. Hardware outside the registered profiles and material specifications such as ASTM F844 and F436 remain unregistered. |
| SAE J995 steel nuts | [SAE J995_201707 publisher](https://saemobilus.sae.org/standards/j995_201707-mechanical-material-requirements-steel-nuts) §5.1 and Table 2, [STS Industrial grade tables](https://www.stsindustrial.com/services-resources/fastener-specifications/sae-j995-technical-data) | Grades 2, 5 and 8 apply to regular, jam and heavy hex nuts within the specified diameter range. Machine screw nuts are excluded. The B18.16.6 grades use a separate system. |
| B18.3-2012 screw threads and coverage | [ANSI edition preview](https://webstore.ansi.org/preview-pages/asme/preview_b18-3_2012_w_cprt.pdf), Tables 1, 8, 11 and 14 thread notes, and Tables 4 and 9 general note (d), Tables 5 and 10, [RC Fastener cap data](https://www.rcfastener.com/documents/RC_Specs/Socket_Cap_Screw.pdf), [flat data](https://www.rcfastener.com/documents/RC_Specs/Socket_Cap_Screw_Flat_Hd.pdf), [Unbrako cap data](https://www.unbrakousa.com/images/pdf/Socket_Head_Cap%20Screw_1960_Series_%20Inch_Spec_Sheet.pdf), [Innovation Fasteners button lengths](https://www.innovationfasteners.com/products/socket-products/button-cap-screws) and [Machinery's Handbook button notes](https://online.flippingbook.com/view/954046886/385/) | Final populated grip lengths read from the 2012 edition and independently checked. Supplier extracts corroborate selected entries and omit some size and length combinations. The transition gates the verified LT minimum. The heavy-line threshold and applicable grip rows within the table are not implemented. Long button minimum and short button two-pitch condition include their edition-specific applicability. B1.1-2024 UNR geometry remains pending. |

## Supplementary mechanical standards research

The records below preserve the evidence and source limitations from the mechanical design work. See the [current mechanical contract](mechanical-fasteners.md) for supported behaviour. Edition currency statements describe the original review.

### Source assessment at WP-05a

| Source | Content | Reuse limitation |
|---|---|---|
| ISO 4762 (current edition believed to be 2004; *verify*) | Normative socket head cap screw dimensions | Copyrighted. Individual dimensional facts may be recorded with citation; do not reproduce tables or figures verbatim. Needs an owner-held copy |
| AS 1420 (ISO metric hexagon socket head cap screws; edition and current or withdrawn status *to verify*) | Australian equivalent | Standards Australia copyright. Equivalence to ISO 4762 must be confirmed from the AS text itself |
| ISO 261 / ISO 262 / ISO 68-1 / ISO 965-1 | Metric sizes and pitches, basic profile, tolerances | Copyrighted. Coarse pitches for M3–M6 are widely republished but still need a cited check |
| ISO 898-1, ISO 3506-1 | Property classes (steel, stainless) | Class names are identifiers, not dimensions, so low risk |
| Manufacturer and distributor catalogues (for example Bossard, Würth, Fastenal, Unbrako technical pages) | Republished ISO 4762 tables | Secondary sources, which may round values or mix editions. Acceptable as provenance `standard_derived` only with the citation, page and the edition they state. Two independent agreeing sources are preferred where the primary standard is unavailable |
| Supplier listings (for example Jaycar, Bunnings, McMaster-Carr) | Part numbers, material, finish | Identity and attributes only, not dimensions (consistent with `data-validation.md` practice) |
| ASME B18.3 (later) | Inch socket screws | Copyrighted. Same policy |

Recommendation: add `docs/data-validation.md` entries for each table row.
Each entry gives the source, edition, page, the person who checked it and the
date. CI checks only structural rules; the numeric values are verified by
people.

### ISO 4762 proof-slice dimensional record

ISO 4762:2004, plain head, M3/M4/M5/M6:

| Dimension | Meaning | M3 | M4 | M5 | M6 |
|---|---|---|---|---|---|
| dk | maximum | 5.5 | 7 | 8.5 | 10 |
| k | maximum | 3 | 4 | 5 | 6 |
| s | nominal | 2.5 | 3 | 4 | 5 |
| t | minimum | 1.3 | 2 | 2.5 | 3 |
| b | reference | 18 | 20 | 22 | 24 |

These values are corroborated by fasten.it (DIN EN ISO 4762, 06-2004),
torqbolt.com and whole-spec.com, which agree. No owner-held copy of the
standard was available.

**Not encoded:** the nominal length range per size and the length limit for
full threading. No reliable corroborated source was found, so neither length
range nor default thread coverage is validated or claimed. When coverage is
unspecified, the drawn thread length is illustrative (`min(l, b)`) and is
never printed.

ISO 261 pitches: coarse 0.5/0.7/0.8/1; fine 0.35/0.5/0.5/0.75. These are
corroborated by several thread charts.

### ISO 4762 corrected version

ISO lists a corrected version of ISO 4762:2004 dated 2024-08 (edition 4,
confirmed 2023; the EN adoption is titled "ISO 4762:2004, Corrected version
2024-08"). The listing marks it "(fr)", which suggests a French-text
correction, but this is not confirmed and the changed content has not been
seen. No change is made to the registered dimensional profile or the
AS 1420-2008 equivalence. Re-check both against a primary copy when one is
available. Preferred lengths are not encoded as limits.

### Metric headed screw and bolt tables

The threads are ISO 261 coarse pitches and listed fine pitches for M2, M2.5,
M3, M4, M5, M6, M8, M10 and M12. Fine pitches are catalogue entries
independent of product standards. All registered standards are coarse only.

| Standard | Edition | Rows | Encoded | Not encoded |
|---|---|---|---|---|
| ISO 4762 / AS 1420 | 2004 / 2008 | M2–M12 | dk, k max; s; t min; b ref | length ranges, full-thread limits |
| ISO 7380-1 | 2022 | M3–M12 | dk, k max; s; t min; b ref | full-thread length rule |
| ISO 7380-2 | 2022 | M3–M12 | dk, dc, c, k max; s; t min | b (single source) |
| ISO 10642 | 2004 | M3–M12 | dk theoretical max, k max; s; t min | b (single source); 2019/2026 tables |
| ISO 4014 / AS 1110.1 | 2011 / 2015 | M3–M12 | s max, k nominal, e min (A) | b (single source); M2, M2.5 |
| ISO 4017 / AS 1110.2 | 2014 / 2015 | M2–M12 | s max, k nominal, e min (A) | 2022 tables |

- A standard rejects a diameter outside its registered rows. The same
  diameter as a generic part is accepted.
- Preferred lengths are never constraints.
- Later editions exist: ISO 4014:2022, ISO 4017:2022, and ISO 10642:2019 and
  :2026. Their tables were not seen, so the registered editions are the ones
  whose tables are corroborated. Re-check against primary copies.
- The ISO 7380 2022 editions specify reduced loadability, marked with a
  leading zero (08.8, 010.9). Labels print the class as written in the job.
- **Property classes.** A class is rejected only where a corroborated list
  excludes it: ISO 7380-2:2022 (steel only) and ISO 10642:2004 (8.8, 10.9,
  12.9). The other lists conflict between sources and are not checked.
  Material is never inferred from geometry, and a standard does not check
  material without a class.
- Sources and limitations are listed in `data-validation.md`.

### Metric set screw tables

Table 1 of ISO 4026, 4027, 4028 and 4029 (2003) was read from the iTeh
previews (text and rendered table) and agrees with fasteners.eu. Encoded: dp,
dt and dz maxima; s nominal; t minimum (short-screw case, the lower limit); dog
z long and short minima as references. Not encoded: the shaded short-length
region, which sets t, the 90°/120° cone angle and the short or long dog. The
drawing uses 90° for a cone unless the point would exceed half the length, then
120°, and a long dog when it fits within half the length, else a short dog.
Those dog lengths are illustrative (sources kept) and never printed. The 2003
editions were withdrawn 2026-02-18 and replaced by 2026 editions whose tables
were not seen (backlog in `TODO.md`). Registering the 2026 editions is for the
owner once tables are available.

### Metric nut editions

The 2012 editions are registered from their ISO preview tables, corroborated
as recorded in `data-validation.md`. All five are withdrawn: ISO 4032, 4033
and 4035 by 2023 editions (unchanged s, e, m for M5–M12; changed dw; sizes
below M5 moved to annexes not seen) and ISO 7040 and 10511 by 2025 editions
(M5 h and dw changed; tables not seen). AS 1112.1:2015 is registered as an
identical adoption of ISO 4032:2012. Dimensional agreement with these tables
is not a claim of full standards compliance.

### Metric washer editions

All four standards are registered as their 2000 editions from the iTeh
previews (tables read in full from extracted text) and corroborated by
fasteners.eu (`data-validation.md`). No Australian equivalent is registered:
AS 1237.1 is ISO 887 and AS 1237.2 is ISO 4759-3. The ISO 7090 chamfer
geometry was not in readable text, so its size is a drawing proportion.
Dimensional agreement is not a claim of full standards compliance.

### Washer hardness source amendment

Table 3 of ISO 7089, 7090, 7092 and 7093-1:2000 was re-read from the previews:
stainless grades A2 F1 C1 / A4 C4 at 200 HV in all four. The generic rule
(`models.HARDNESS_MATERIALS`: 200 HV for steel, alloy steel, A2, A4; 300 HV
for steel and alloy steel) is now independent of the edition table
(`geometry_profile_t.hardness_materials`), which is checked in addition when a
standard is selected. ISO 3506-7:2024 is recorded in the evidence backlog.

### Candidate ASME evidence

From search summaries only (delegated); no table seen, editions to confirm:

| Forms | Dimensional standard | Properties |
|---|---|---|
| Socket cap, button, flat, set screws | ASME B18.3 (2012; a 2026 edition is listed) | ASTM A574, F835, F912 |
| Hex cap screws, hex bolts | ASME B18.2.1-2012 (R2021) | SAE J429 |
| Hex, jam, machine screw nuts | ASME B18.2.2-2022 | SAE J995, ASTM A563 |
| Nylon insert lock nuts | ASME B18.16.6-2017 (R2022) | grades within B18.16.6 |
| Plain washers (types A N/W, B) | ASME B18.21.1-2009 (R2016), superseding B18.22.1 | ASTM F436 (hardened) |

Needed: head diameter/height, key size and socket depth (B18.3), across flats
and head/nut heights (B18.2.1/2), washer ID/OD/thickness by series (B18.21.1),
each corroborated by two public sources, and the current ASME B1.1 (2019 and
2024 editions are listed; 2003 seen).

### ASME screw dimensional records and coverage

Editions registered are those whose tables were read: **ASME B18.3-2012**
(Tables 1, 8, 11, 14) and **ASME B18.2.1-2010** (Tables 2 and 6, paras 2.2,
3.7, 4.7). The current **B18.3-2026** (published 2026-09-08) and
**B18.2.1-2012 (R2021)** were not obtained and are rejected by name when
requested; no older table is attributed to them. A table value is encoded
only when two public sources agree (docs/data-validation.md WP-05e.2).

| Standard | Forms | Rows | Dimensions (meaning) |
|---|---|---|---|
| B18.3-2012 | socket cap | #0–#10, 1/4–1/2 | A max, H max, J nominal, T min, LT min, LTT max |
| | flat countersunk | #0–#10, 1/4–1/2 | A theoretical sharp max, H reference, J, T, LT, LTT (#3 LTT unencoded) |
| | button head | #0–#10, 1/4, 5/16, 3/8, 1/2 | A max, H max, J, T, longest fully threaded length, 2D + 0.50 in minimum |
| | flat, cone, half dog, cup point set screws | #0–#10, 1/4–1/2 | J, T min (from length B), C max (flat, cup), P max and Q max/min (dog), cone apex ≤ 0.1 D, angle 90°/118° from Y |
| B18.2.1-2010 | hex bolt, hex cap screw | 1/4–1/2 | F max, G min, H max, LT (reference) |

Not encoded: #12 (single-source), button 7/16 (single-source), the socket
cap A minimum (2012 and older catalogues differ), flat head #3 LTT (sources
conflict), the short-screw key engagement table (Table 15, not cleanly read),
tolerance and fillet columns, hex bolt body, washer face and fillet
dimensions, standard length ranges and increments. Normative limits (maximum,
minimum) reject contradicting explicit values; nominal and reference values do
not under the mechanical contract. A hex cap screw prints as `ASME B18.2.1 Hex Cap Screw` (the
form's subtype remains `hex_screw`); ASME standardises only a half dog point.
The catalogue ends at 1/2 in, though B18.3 and B18.2.1 continue to larger
sizes.

### ASME thread coverage evidence

| Product | Default drawing | Validation of supplied complete thread span |
|---|---|---|
| B18.3 socket cap and flat | Full up to LT, otherwise seeded from LT | Tables 5 and 10 LT minimum after the applicable Table 4 or 9 grip-table range |
| B18.3 button | Full through the Table 11 nominal length cutoff | Short screws within two pitches, with allowance for nominal length tolerance. Longer screws have minimum span 2D + 0.50 in |
| B18.2.1 bolt and cap screw | LT reference, including the existing bolt pitch allowance for drawing | Physical span and agreement with explicit coverage |

A drawing default yields to explicit coverage or a supplied span. The B18.3
heavy-line cutoff for cap and flat screws and B18.2.1 grip relationships remain
evidence backlog. The cap and flat minima are gated on the final populated
nominal lengths in Tables 4 and 9 per general note (d). LTT uses the end of
thread runout, which the job does not measure. For flat heads LT measures from
the tip to the last complete thread. The physical span is bounded by overall
length minus head height. Set screws retain full body coverage to the point.
Default drawing coverage is omitted from the label.

### SAE grade and ASTM scope evidence

Geometry is independent of mechanical properties. `grade_scope_t` validates a
SAE grade against component form and nominal diameter: SAE J429 (bolts and
screws, sizes to 1 1/2 in) and J995 (nuts, 1/4 to 1 1/2 in, machine screw nuts
excluded) define their grades from **1/4 in**, so a numbered-size part with a
grade is rejected, with a hint to omit it; generic numbered hardware without a
grade is unchanged. Grade 2 additionally applies only to bolts and screws up
to 6 in long for diameters up to 3/4 in (J429 Jan 1999 Table 1 note; longer
parts fall under Grade 1). Evidence is the J429 1999 text, California
Fastener's ranges and the J995:2017 excerpt; the current J429 table and J995
currency were not obtained. The imperial gallery examples that gave Grade 5 to
numbered-size screws and nuts are corrected.

Not supported (documented, not catalogued): ASTM A574 (socket head cap, #0–4
in, 39–45 HRC to 1/2 in), ASTM F835 (button #0–5/8, flat #0–1 1/2, low head),
ASTM F912 (alloy steel socket set screws, 45–53 HRC, 0.060–2 in), ASTM F880
(corrosion-resistant set screws). Their scope and size summaries come from
search and distributor pages, not the standard text. An inch grade is rejected
for every socket screw form; an ISO property class is rejected for any inch
thread.

### Unified thread profile evidence

Evidence: B1.1-2003 (R2008) para 10.1 and Table 5 read in full, with the
Engineers Edge and ThreadSpec formulae. **B1.1:2024 verification is
outstanding**: only its front matter was obtained, and its change list states
that the UNR 2hs constant changed from 1.19078493 P to 1.22686932 P (d3 = d −
1.226869 P). The UNR value used here is therefore the 2003 one; the
difference is 0.036 P, below drawing resolution. UN basic 1.08253175 P is not
in the 2024 change list but the 2024 body was not read. B1.1:2019 was not
obtained.

ASME B18.3-2012 states **Class 3A UNRC/UNRF** for socket head cap, flat
head and button head screws (sizes up to 1 in; 2A above) and **Class 3A UNC
and UNF** for set screws; Stanley Rev2024 still prints UNRC/UNRF for set
screws (older wording). ASME B18.2.1-2010 states only that threads meet B1.1
(series UNC, UNF or 8UN, class 2A before coating); 8UN is not registered.
WP-05e.3 enforces the B18.3-2012 requirements. On headed socket screws,
`1/4-20 UNC` and `1/4-20 UNRC` both resolve to effective `UNRC-3A` geometry.
The supplied designation is retained for the label. An explicit class other
than 3A is incompatible. Set screws resolve to UNC/UNF Class 3A and reject
an explicit UNR designation under this edition.

### ASME nut and washer dimensional coverage

| Standard | Subtype | Style | Registered sizes |
|---|---|---|---|
| B18.2.2-2015 | hex_nut | hex, heavy_hex | 1/4, 5/16, 3/8, 7/16, 1/2 |
| B18.2.2-2015 | thin_hex_nut | hex_jam | 1/4, 5/16, 3/8, 7/16, 1/2 |
| B18.2.2-2015 | hex_nut | machine_screw_hex | #6, #8, #10, 1/4, 5/16, 3/8 |
| B18.16.6-2017 (R2022) | nylon_insert_lock_nut | NE, NU, NM | NE and NU 1/4 and 3/8, NM #6 and #8 |
| B18.16.6-2017 (R2022) | thin_nylon_insert_lock_nut | NTE, NTU, NTM | NTE and NTU 1/4 and 3/8, NTM #6 and #8 |
| B18.21.1-2009 (R2016) | plain_washer | type_a | #6, #8, #10, #12 |
| B18.21.1-2009 (R2016) | plain_washer | type_a_narrow, type_a_wide | 1/4, 5/16, 3/8, 7/16, 1/2 |
| B18.21.1-2009 (R2016) | plain_washer | type_b_narrow, type_b_regular, type_b_wide | #6, #8, #10, #12, 1/4, 5/16, 3/8, 7/16, 1/2 |

See the WP-05e.3 evidence above for source limitations.

### Metric nut property clauses

ISO 7040:2012 lists classes 5, 8 and 10. ISO 10511:2012 lists 04 and 05.
The ISO 4032, 4033 and 4035:2012 lists were not obtained and remain unchecked.

### Countersunk head angle evidence

ASME B18.3-2012 Table 8 gives 82° ± 2°, corroborated by Brighton-Best and
Global Supply datasheets. ISO 10642 uses 90°. B18.3 Table 8 note 1 gives
overall length including the head, also used by ISO 10642.

### Workshop supplier fastener dimensions

The invoice supplies the product designation without an edition. The
reference editions below supply drawing geometry for the covered coarse
sizes. Supplier material and property class stay independent of these tables.

| Reference and coverage | Dimensions used and limitations |
| --- | --- |
| ISO 7380:2004, M3–M5 | Table 1 agrees with the 1997 and ISO 7380-1:2022 tables for the four reused fields. In M3/M4/M5 order, head diameter maximum is 5.7/7.6/9.5 mm, head height maximum is 1.65/2.20/2.75 mm, nominal socket size is 2/2.5/3 mm, and socket depth minimum is 1.04/1.30/1.56 mm. The separate legacy profile carries no successor reference thread length, reduced-loadability rules, or socket tolerance assumptions. [2004 preview](https://cdn.standards.iteh.ai/samples/34453/fd30e1ad4e5a4bc7af268c2f57c8d783/ISO-7380-2004.pdf) · [1997 preview](https://cdn.standards.iteh.ai/samples/14081/24316d2d94e14b74884f5612cc2207b5/ISO-7380-1997.pdf) · [2022 Part 1 preview](https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf) |
| DIN 912:1983-12, M4/M5 | The plain-head rows agree with the five fields used by the ISO 4762 profile at these sizes. Head diameter maxima are 7/8.5 mm, head height maxima 4/5 mm, nominal socket sizes 3/4 mm, socket depth minima 2/2.5 mm and reference thread lengths 20/22 mm. The drawing uses the plain-head envelope. The larger diameter limits in the historical table apply to the alternate head surface. Actual grip and thread coverage remain unverified. DIN Media describes this edition as a modified version of ISO 4762. [DIN catalogue](https://www.dinmedia.de/en/standard/din-912/1078263) · [Historical table copy](https://www.scribd.com/document/891840182/Din-912-Decembre-1983) · [Böllhoff A2 dimensional sheet](https://de.misumi-ec.com/pdf/ds/AAU1/AAU1_DIN_912_Edelstahl_A2_data_sheet_de1.pdf) |
| DIN 985:1987-05, M5 | Böllhoff A2 and Nufast agree on 7.78–8 mm width across flats, 8.79 mm minimum across corners, 6.9 mm minimum bearing diameter, 4.7–5 mm overall height and 3.2 mm minimum hex body height. Hobson confirms the nominal wrench size for NN04PCM05. The 1.8 mm drawing collar is calculated from the selected 5 mm overall height and 3.2 mm minimum body height. Its ring and collar diameters remain illustrative. [DIN catalogue](https://www.dinmedia.de/en/standard/din-985/1347121) · [Böllhoff A2 sheet](https://eshop.boellhoff.de/out/media/pdf/DIN_985_Edelstahl_A2___de.pdf) · [Nufast drawing](https://www.nufast.co.uk/uploads/DIN985.pdf) · [Hobson M5 stock code](https://www.hobson.com.au/part/NN04PCM05) |
| DIN 934:1987-10, M4/M5 | Table 1 and Böllhoff agree on 7/8 mm maximum across flats, 7.66/8.79 mm minimum across corners, 5.8/6.8 mm minimum bearing diameter and 2.9–3.2/3.7–4 mm nut height. The 4 mm M5 maximum differs from the registered ISO 4032 value of 4.7 mm. The DIN drawing retains the supplier's regular hex form and declared A2-70. [DIN catalogue](https://www.dinmedia.de/en/standard/din-934/3074472) · [DIN Table 1 copy](https://www.plaraditaly.it/sites/default/files/download/DIN934.pdf) · [Böllhoff dimensional sheet](https://eshop.boellhoff.de/out/media/pdf/DIN_934_Stahl_10_gv___en.pdf) |

The existing composers continue to draw their established head and chamfer
outlines. Catalogue limits are drawing inputs and do not establish the
actual dimensions or manufacturing tolerances of the purchased parts.

## WP-05i primary-source verification

### Prioritised backlog

The queue starts with rules shared across the catalogue, then targets known conflicts,
rules that can accept or reject a job, and edition changes relevant to workshop stock.
The editions below are the registered or comparison editions recorded in the catalogue
and evidence entries above. Check the exact edition in the authorised viewer before
starting each worksheet. Treat the paired and grouped entries as queues of individual
documents.

| Order | Standard and evidence gap | Verification target |
|---|---|---|
| 1 | ISO 68-1:2023, then ISO 724:2023. The current formula citation conflates basic and design profiles and has no edition. | Basic profile, diameter equations and spot checks confirmed below. Carry Clause 6 radius and root-form applicability forward. |
| 2 | ASME B1.1-2024 against B1.1-2003 (R2008). The foreword confirms the revised UNR factor. | Verify the remaining normative details and which edition the product standard invokes before changing the illustration basis. |
| 3 | ISO 261:1998, ISO 262:2023, then the applicable ISO 965 parts. The JIS adoptions establish the historical distinction. The public previews confirm the registered ISO 261 pairs and ISO 262:2023 subset. | Use ISO 965 where a product rule depends on thread class or root limits. |
| 4 | ISO 4762:2004 and AS 1420-2008. The adoption already has owner-reviewed evidence. | Registered staircase transitions and product requirements verified via the identical adoption. Assess preferred-length policy separately and establish whether the French correction affects relevant fields. |
| 5 | ISO 10642:2004 before any 2019/2026 comparison, then ISO 7380-1:2022 and ISO 7380-2:2022. | Base countersunk geometry and disputed depths reconciled below. For button heads check full-thread thresholds, flange diameter limits and detailed material and marking conditions. |
| 6 | ISO 4026/4027/4028/4029:2003, with 2026 comparison where used. Then ISO 898-5:2012 and ISO 3506-3. | Check length-dependent socket engagement, cone angle and short/long dog-point cases. Confirm 45H and modelled stainless classes, size limits and material exceptions, including the accepted A1/A3/A5 hardness designations without matching material entries. |
| 7 | ISO 898-1 and ISO 3506-1 for headed fasteners, ISO 898-2:2022 and ISO 3506-2:2020 for nuts. | Check accepted tensile, proof-load and thin-nut classes against size, material, style and reduced-loadability restrictions. Establish which product tables impose narrower limits than the generic class lists. |
| 8 | ISO 4032/4033/4035:2012 before 2023 comparisons, then ISO 7040/10511:2012 before 2025 comparisons. | Check nut across-flats maxima, height maxima, across-corners and bearing minima, the small-size annex, and class/style applicability. Prioritise M5 locknut height, bearing diameter changes and wrenching height. Keep the collar and insert proportions illustrative where only envelope limits are given. |
| 9 | ISO 4014:2011 and ISO 4017:2014 before 2022 comparisons, then AS 1110.1/.2:2015 and AS/NZS 1110.1/.2:2026 where applicable. AS 1112 adoptions follow their ISO nut checks. | Confirm M10/M12 wrench widths, product grades, hex bolt reference thread length by length band, and each adoption's edition and equivalence. |
| 10 | ASME B18.3-2012 before the successor edition, then B18.2.1-2010 before the 2012 comparison. | Confirm UNR/UN product notes, 3A applicability, the disputed flat-head fully threaded threshold, grip table boundaries, short-screw engagement, bolt/cap-screw lengths and class defaults. |
| 11 | ASME B18.2.2, B18.16.6 and B18.21.1, then SAE J429 and J995. | Check selected nut/washer rows and dimension meanings, disputed NU 1/4 width, style-specific N2/N5/N8 classes, and SAE grade restrictions. Prioritise the Grade 2 length exception and numbered-size exclusions. ASTM material standards follow only where a registered product or classification depends on them. |
| 12 | ISO 7089/7090/7092/7093-1:2000, then ISO 3506-7:2024. | Check nominal versus limiting bore/outer diameter/thickness, size scope, ISO 7090 chamfer and Table 3 material and hardness applicability, including 200 HV A2/A4 and 300 HV steel. |
| Stock-triggered | ISO 7380:2004, DIN 912:1983-12, DIN 934:1987-10 and DIN 985:1987-05. | Keep the edition-specific profiles and supplier declarations. Check the cited stock sizes first, especially DIN 934 M5 height and DIN 985 M5 wrenching height. Earlier ISO 68-1 and ISO 724 editions enter the queue if a relevant product or supplier cites them. |

### Historical metric-thread findings from JIS B 0205:2001

The owner supplied targeted primary-source findings from four identical
national adoptions. These findings are scoped to the adopted editions shown.

| JIS adoption and ISO edition | Locator (printed page) | Owner-confirmed finding |
|---|---|---|
| JIS B 0205-1:2001, ISO 68-1:1998 | Figure 1 and Clause 4 (96) | 60° included angle; fundamental triangle height H = (√3/2)P ≈ 0.866025404P; basic profile height 5H/8; crest truncation H/8; root truncation H/4; pitch diameter offset 3H/8 radially from the major diameter. |
| JIS B 0205-2:2001, ISO 261:1998 | Table 2 (100) | General diameter/pitch combinations. See worksheet D for the public-preview cross-check of registered pairs. |
| JIS B 0205-3:2001, ISO 262:1998 | Table 1 (104) | Selected fastener subset. Absence from this subset does not invalidate an ISO 261 combination. Product-specific permission is a separate check. |
| JIS B 0205-4:2001, ISO 724:1993 | Figure 1 and Table 1 (106) | Basic pitch diameters D2 = D − 3H/4 and d2 = d − 3H/4. Basic minor diameters D1 = D − 5H/4 and d1 = d − 5H/4. The internal deduction 5H/4 agrees with the implemented 1.082532P coefficient to its stated precision. |

| Owner-checked sample | Basic pitch diameter (mm) | Basic minor diameter (mm) |
|---|---:|---:|
| M3 × 0.5 | 2.675 | 2.459 |
| M4 × 0.7 | 3.545 | 3.242 |
| M5 × 0.8 | 4.480 | 4.134 |

The historical external basic minor diameter is d1. PARTS draws an external
design root using d3 = d − 1.226869P. The JIS findings establish d1. The current ISO 724 preview below confirms
the d3 coefficient. Keep each finding tied to its edition.

### Evidence and decision record

Start with one document. Ask for a correction or confirmation and the closest
clause, figure, equation or table locator. If access is pending, record that and
move to the next available document. Store only targeted findings and locators
from the authorised viewer. A public publisher listing establishes edition and scope.
The earlier evidence rows separately identify preview, secondary and owner-reviewed
evidence. Use the following record for each result.

| Standard, edition and correction if any | Item and locator | Owner finding and date | Applicability and remaining uncertainty | Decision |
|---|---|---|---|---|
| ISO 68-1:2023 | Clauses 4–5 and Figure 1, pp. 1–2 | Owner findings checked against public primary-source preview | Symbols and basic profile confirmed. Clause 6, R1 and applicability open | Partial |
| ISO 724:2023 | Clause 5, Figure 1 and Table 1, pp. 2–4 | Owner findings checked against public primary-source preview | Design-profile dimensions and rounding confirmed. Five sampled rows agree | Retain numeric coefficients |
| ASME B1.1-2019 | Section 10, Figure 8 and Table 5 notes | Owner-verified primary source | Historic UN/UNR geometry and Class 3A root bounds | Retain historical coefficient and provenance |
| ASME B1.1-2024 | Foreword (c), (e), (j), pp. vi–vii | Coefficient change confirmed against preview | Figure 8, Tables 2A, 5 and 6, Section 10 and product edition applicability open | Retain historical illustration basis pending edition resolution |
| ISO 4762:2004 via GOST R ISO 4762-2012 (IDT) | Table 1, notes (b), (g) and staircase, Clause 4 Table 2 | M4/M5 owner-confirmed and remaining registered sizes checked against rendered table | Preferred-length transitions, grip and class rules established. French correction and historical DIN 912 separate | Worksheet closed |
| ISO 10642:2004 and Amd 1:2012 | Base Table 1, printed p. 4; amendment p. 1 | Owner verified rendered original for M6/M8 and amendment | Socket depths agree with PARTS. Amendment applies to M20 actual minimum head diameter | Discrepancy closed |
| ISO 7380-1:2022 | Figure 1, p. 2; Table 2 transcription, p. 5 | Figure owner-verified from primary preview; transitions supported by secondary transcription and grip calculation | Rendered Table 2 staircase pending. Fully threaded alternatives by agreement | Provisional; rendered check deferred |
| ISO 7380-2:2022 | Clause 5 Tables 3–4 transcription and foreword p. v | Owner findings corroborated by catalogue summary and secondary reference | 8.8 and 10.9 with reduced-loadability symbols; rendered Table 3 pending | Candidate correction recorded |
| ISO 4027:2003 via GOST R ISO 4027-2013 (IDT) | Figure 1 and rendered Table 1 | Shaded length cases and both socket minima checked | Applies to listed 2003 configurations | Evidence established |

Record partial findings by item. Mark sampled rows as sampled and identify any
exception that needs a follow-up. Keep historical supplier evidence attached to
the identified stock and edition. A verified standard dimension does not establish
that a particular stock item meets it. Update catalogue data and regression fixtures
only after the evidence supports a specific change.

### A. ISO 68-1:2023, edition 2, October 2023

- **Primary-source preview.** Clause 4 (printed pp. 1–2) distinguishes d1
  (external basic minor diameter) from d3 (external design minor diameter),
  and H1 (internal or external basic-profile height) from h3 (external
  design-profile height). R denotes the full root radius and R1 the
  root-corner radius. Clause 5 and Figure 1 (printed p. 2) confirm the
  basic-profile relationships H, 5H/8, 3H/8, H/4 and H/8.
  [ISO 68-1:2023 preview](https://cdn.standards.iteh.ai/samples/85107/2562fb7b223244f5a95c287e78f257a6/ISO-68-1-2023.pdf)
- **Geometric derivation.** For the fully rounded design profile in ISO 724
  Figure 1, h3 = 17H/24 ≈ 0.613434661P. A circular arc tangent to the 60° V
  places the root one radius above the sharp apex, so R = 7H/8 − 17H/24 =
  H/6 ≈ 0.144337567P. These describe design geometry.
  [ISO 724:2023 preview](https://cdn.standards.iteh.ai/samples/85104/9815392ad8904c9aa23cf7727e7b1dde/ISO-724-2023.pdf)
- **Secondary corroboration for the standard.** Andó reports the same
  fully rounded height and radius in equations (1) and (2).
  [Scientific Reports manuscript](https://www.nature.com/articles/s41598-026-53095-1_reference.pdf)
- **Clause 6 corroboration.** The supplementary report records a fully
  rounded external design root and a partially rounded alternative with
  R1 corner arcs tangent to the flank and root flat. Its technical sources
  and the modified GB/T 192 adoption support a default minimum R1 of
  0.125P subject to the applicable product specification. ISO 68-1
  distinguishes external basic-profile d1 = d − 5H/4 from fully rounded
  design-profile d3 = d − 17H/12. The report also records the French
  correction from internal to external threads in Clause 6.
- **Residual limitation.** The complete Clause 6 text and figures were
  unavailable in the ISO or identical adoption previews. Exact R1
  wording, exceptions and applicability remain deferred. ISO 965 and
  applicable product standards govern manufacturing limits.
  [Supplementary research](deep-research-report.md#iso-68-12023--basic-and-design-metric-profiles)

The screw side view switches to a stylised V at 0.9 pt actual drawn pitch and places
its valley 25% of the radial depth above the calculated root, measured toward
the crest. The simplified representation uses the calculated minor radius.
The ordinary screw tip chamfer is drawn over one pitch, capped at half the
drawn threaded span. The nut face uses a D1 bore and a three-quarter arc at D
when legible. These are drawing choices, including use of D1 for the insert
bore. A1–A3 concern the underlying geometry. See [side_profile.py](../src/mechanical/side_profile.py)
and [nut_drawing.py](../src/mechanical/nut_drawing.py).

### B. ISO 724:2023, edition 3, April 2023

**B1 — Confirmed directly from the public primary-source preview.** Clause 5
and Figure 1 (printed p. 2) give basic dimensions on the design profiles.
D and d denote the nominal major diameter. D2 = d2 = d − 0.649519P is the
basic pitch diameter. D1 = d − 1.082532P is the basic internal minor
diameter at the flat crest. d3 = d − 1.226869P is the basic external minor
diameter at the rounded design root. Both minor-diameter coefficients match
PARTS, which uses them as illustration references. PARTS does not compute
pitch diameter or manufacturing limits.
[ISO 724:2023 preview](https://cdn.standards.iteh.ai/samples/85104/9815392ad8904c9aa23cf7727e7b1dde/ISO-724-2023.pdf)

**B2 — Confirmed spot checks.** Table 1 (printed pp. 3–4), in mm. Clause 5
specifies rounding calculated diameters to three decimal places. The first
three rows are the owner-supplied checks. The last two retain cases from the
original worksheet, checked against the same preview.

| Sample | D = d | D2 = d2 | D1 | d3 | Printed page |
|---|---:|---:|---:|---:|---:|
| M3 × 0.5 | 3 | 2.675 | 2.459 | 2.387 | 3 |
| M4 × 0.7 | 4 | 3.545 | 3.242 | 3.141 | 3 |
| M5 × 0.8 | 5 | 4.480 | 4.134 | 4.019 | 3 |
| M6 × 0.75 | 6 | 5.513 | 5.188 | 5.080 | 3 |
| M12 × 1.75 | 12 | 10.863 | 10.106 | 9.853 | 4 |

**B3 — Scope.** ISO 724 covers basic dimensions for ISO 261 metric fastening
threads. Pitch selection, product permission, tolerance limits and root-form
applicability remain distinct backlog items. The equations and sampled rows
support retaining the current PARTS coefficients.

### C. ASME B1.1 — Unified external UNR design root

**Owner-verified primary source — ASME B1.1-2019.** These findings confirm
the historical basis alongside the implemented B1.1-2003 (R2008) source.

| Locator | Verified finding | Meaning |
|---|---|---|
| Section 10(a), (d) | Included angle 60° and H = 0.86602540P | Fundamental profile geometry |
| Section 10(e) | External UNR height hs = 0.59539247P = 11H/16 | Radial design height, consistent with the historical diametrical factor 1.19078493P at the stated precision |
| Section 10(f) | External and internal UN height = 0.54126588P = 5H/8 | Radial basic-profile height |
| Section 10(j) | External UNR root truncation Srs = 0.16237976P = 3H/16 | Design geometry measured from the fundamental profile |
| Figure 8 | Class 3A external UNR root has a continuous rounded contour. Minimum radius 0.10825318P and theoretical maximum full radius 0.14433757P. | Edition- and class-specific contour requirement and minimum, plus theoretical full-radius bound |
| Table 5 notes | Use the pitch-based constants in calculations. H-based relationships are provided for reference. | Use the published diametrical factor at its stated precision rather than doubling the separately rounded hs value. |

The Figure 8 minimum radius is a manufacturing requirement in its stated
2019 context. The ideal full radius and calculated design diameter serve
different purposes. The applicability of these provisions in 2024 remains
open pending the revised normative text.

**Confirmed from the published foreword, printed pp. vi–vii.** Change item
(j) records the revision of UNR hs in paragraph 10(f) from 0.59539247P to
0.61343466P, and of 2hs in paragraph 10(r) from 1.19078493P to 1.22686932P.
Item (c) records consequential changes to the maximum UNR minor diameters
in Table 2A, column 13. Item (e) identifies revised UNR notes in Figure 8.
[Published foreword preview](https://www.stdhive.com/pdf_preview/asme-b11-2024-pdf/)

| 1/4-20 UNRC arithmetic comparison | Diametrical deduction | Diameter before allowance (in) |
|---|---:|---:|
| Implemented B1.1-2003 (R2008) | 1.19078493P | 0.1904607535 |
| B1.1-2024 coefficient | 1.22686932P | 0.1886565340 |

Both values are calculated as 0.2500 in less the deduction at P = 0.05 in,
before allowance or tolerance. The change is about 0.00180422 in
(0.04583 mm) in diameter. Figure 8, Table 2A, Table 5 (printed p. 106),
Table 6 (printed p. 126) and Section 10 remain pending full-document access.
The 2024 foreword ties the revised coefficient to the UNR external maximum
minor-diameter calculation. The supplementary report records that ASME
B1.30-2024 describes the constants as corrected. The calculation alone
leaves the drawable root contour and radius undetermined. The revised
Figure 8 notes, class-specific radius limits and the governing B18.3
product reference remain deferred. The arithmetic above omits allowance
and tolerance and establishes no acceptance limit.
[Supplementary research](deep-research-report.md#asme-b11-2024--unr-external-root-geometry) [ASME public contents](https://www.asme.org/wwwasmeorg/media/codes-standards/find-codes/c-t_b1_1_2024.pdf)

**Edition-aware assessment.** The resolver currently selects the effective
UN/UNR form and class, then passes the designation to thread geometry,
where the UNR factor is shared across all UNR jobs. Replacing that factor
globally would change explicit UNRC/UNRF jobs and the illustrations for
registered B18.3-2012 headed socket screws whose effective form is UNR.
Keep the existing 2003 (R2008) drawing basis for those jobs pending the
product reference check. If an explicit 2024 basis is established, resolve
the thread geometry edition alongside the effective form before preflight
and carry the selected source with the calculated diameter. Any use of the
2024 dimensional-limit coefficient as a drawing input requires a separate
illustration decision.
The thread form and nominal dimensions alone do not identify the edition.
The UN basic factor is outside the confirmed foreword change. The stylised V uses a single vertex per valley, raised 25% of the radial
depth above the calculated root. The simplified lines use the calculated
minor radius. Neither representation depicts the Figure 8 contour or its
radius. Retain the label illustration. If a detailed profile is needed,
resolve the edition and verified contour first and use a continuous arc
in the drawing without introducing tolerance modelling into preflight.

### D. ISO 261:1998 and ISO 262:2023 — Pitch applicability

**ISO 261:1998.** Table 2 (printed p. 3) supports all currently registered
M2–M12 coarse and fine pairs. It also lists M6 × 0.5 and M12 × 0.75,
which PARTS does not register. Clause 5.1 ranks nominal diameter columns.
Coarse and fine are separate pitch headings. Clause 5.4 addresses still
finer pitches where needed, subject to its listed pitches and diameter
guidance. Preserve PARTS' explicit supported subset.
[ISO 261:1998 preview](https://cdn.standards.iteh.ai/samples/4165/ec50482690954e82931c52fdce3bc8bb/ISO-261-1998.pdf)

**ISO 262:2023.** Clause 4 and Table 1 (printed pp. 1–2) show all nine
registered coarse pairs in the selected commercial fastener subset. Among
registered fine pairs, the subset includes M8 × 1, M10 × 1.25 and M12 ×
1.5. The remaining registered fine pairs are supported by ISO 261 Table 2.
Keep the 1998 JIS adoption evidence tied to its historical edition. Product
permission and tolerance applicability remain product-specific checks.
[ISO 262:2023 preview](https://cdn.standards.iteh.ai/samples/85105/41945f5384e447fe8c9492f4e23251a3/ISO-262-2023.pdf)

### E. ISO 4762:2004, edition 4 — Socket cap screw thread coverage

The public ISO preview covers Clause 1, Figure 1 and the M2–M12 head
rows and part of the grip grid in Table 1 (printed pp. 4–5). The
catalogue's plain-head dimensions are supported. AS 1420-2008 remains an
owner-verified identical adoption. Its public preview was inaccessible
during this pass. GOST R ISO 4762-2012 explicitly adopts ISO 4762:2004
identically and supplies the Table 1 notes and Clause 4, Table 2. The
Russian adoption is evidence for the 2004 technical provisions. It
does not establish the contents of the August 2024 French correction.
[ISO 4762:2004 preview](https://cdn.standards.iteh.ai/samples/34460/06335046afaf46fb8e84d91a3eda001d/ISO-4762-2004.pdf) · [GOST R ISO 4762-2012 text](https://meganorm.ru/mega_doc/norm/gost-r_gosudarstvennyj-standart/3/gost_r_iso_4762-2012_natsionalnyy_standart_rossiyskoy.html) · [Rosstandart catalogue](https://protect.gost.ru/gost/details/8b9ac7c2-f4a8-4d12-8bd8-12cc2919db9f)

| Sample | P | dk max, plain | k max | s nominal | t min | b reference |
|---|---:|---:|---:|---:|---:|---:|
| M4 | 0.7 | 7 | 4 | 3 | 2 | 20 |
| M5 | 0.8 | 8.5 | 5 | 4 | 2.5 | 22 |

Dimensions are in mm. The nominal socket designation s and the socket's
permitted width interval are separate. PARTS depicts unspecified coverage
using the lesser of nominal under-head length and reference b.

**E1 — Coverage rule established through the identical adoption.**
Table 1 notes (b) and (g) tie reference b to the preferred-length region
below the heavy dashed staircase. The shorter lengths above the dashed
boundary have thread to within 3P of the head. For lengths below it,
the note gives maximum grip l_g,max = l_nom − b and minimum plain shank
l_s,min = l_g,max − 5P. These are two different limits around the
incomplete-thread region. Figure 1 note (c) also identifies the incomplete
thread dimension u and caps it at 2P in the depicted case.

**E2 — Product requirements established through the identical adoption.**
Clause 4, Table 2 specifies thread tolerance 5g6g for steel class 12.9
and 6g for the other listed steel and stainless classes. At M4 and M5 the
listed steel classes are 8.8, 10.9 and 12.9, and the listed stainless
classes are A2-70, A3-70, A4-70 and A5-70. Footnote (a) permits A1-70
for these sizes when made by machining stainless bar and marked
accordingly. Steel below M3 is by agreement, as are the non-ferrous
requirements identified in the table. PARTS' generic tensile-class
validation alone does not encode those product conditions. Assess a
product-specific class check separately from any thread illustration work.

**E3 — Staircase transitions verified.** The owner confirmed M4 and M5
against rendered Table 1 in GOST R ISO 4762-2012 (IDT ISO 4762:2004).
The 30 mm grip entries also agree with the ISO preview, Table 1, printed
p. 5. Direct inspection of the rendered adoption's same table established
the other seven registered boundaries. The last thread-to-head row still
allows incomplete coverage near the head under the 3P rule.

| Size | Last listed thread-to-head length (mm) | First longer preferred length (mm) | First longer l_s,min / l_g,max (mm) |
|---|---:|---:|---:|
| M2 | 16 | 20 | 2 / 4 |
| M2.5 | 20 | 25 | 5.75 / 8 |
| M3 | 20 | 25 | 4.5 / 7 |
| M4 | 25 | 30 | 6.5 / 10 |
| M5 | 25 | 30 | 4 / 8 |
| M6 | 30 | 35 | 6 / 11 |
| M8 | 35 | 40 | 5.75 / 12 |
| M10 | 40 | 45 | 5.5 / 13 |
| M12 | 50 | 55 | 10.25 / 19 |

These are transitions within the preferred lengths. They do not by
themselves establish rejection rules for nonpreferred or special-order
lengths. Apply this evidence only to ISO 4762:2004 and its identical
adoptions. Historical DIN 912 requires its own edition-specific evidence
before any coverage rule is assigned.
[Owner's adoption source](https://internet-law.ru/documents/prod/gost-r_gosudarstvennyj-standart/8/gost_56836.html) ·
[Owner's table image](https://internet-law.ru/documents/prod/gost-r_gosudarstvennyj-standart/8/gost_56836_/normprod_405053.png) ·
[Rendered table inspected for all registered sizes](https://meganorm.ru/mega_doc/norm/gost-r_gosudarstvennyj-standart/3/gost_r_iso_4762-2012_natsionalnyy_standart_rossiyskoy_/meganorm_262683.png)

### F. ISO 10642:2004, edition 2 — Countersunk socket depth

The ISO preview and the identical GOST R ISO 10642-2012 adoption agree
on the disputed M4, M5 and M10 minimum socket depths of 1.5, 1.9 and
3.6 mm. Figure 1 note (d) specifies a 90°–92° head angle and Figure 1
shows overall length including the head. Table 1 distinguishes the
theoretical sharp-edge maximum head diameter from the actual minimum.
The 90° PARTS illustration uses the lower endpoint. Clause 4, Table 2
in the adoption lists steel classes 8.8, 10.9 and 12.9, with 6g for
8.8 and 10.9 and 5g6g for 12.9. Reduced loadability is a product
requirement in Tables 2 and 3. Treat the 2004 base edition, later
amendment and successor editions separately.
[ISO 10642:2004 preview](https://cdn.standards.iteh.ai/samples/34454/32dec7e84d974361b85f744935ab2175/ISO-10642-2004.pdf) ·
[Identical adoption and Table 2](https://meganorm.ru/mega_doc/norm/gost-r_gosudarstvennyj-standart/18/gost_r_iso_10642-2012_natsionalnyy_standart_rossiyskoy.html)

**Socket-depth discrepancy closed.** The owner visually checked the
rendered original ISO 10642:2004 Table 1, printed p. 4. It gives
t minimum = 2.2 mm for M6 and 3.0 mm for M8. Both agree with the
identical adoption and PARTS. The extracted 2.1 and 3.1 mm values
were transcription errors in the text extraction.
[ISO 10642:2004 preview](https://cdn.standards.iteh.ai/samples/34454/32dec7e84d974361b85f744935ab2175/ISO-10642-2004.pdf)

**Amendment scope verified.** ISO 10642:2004/Amd 1:2012, printed p. 1,
amends Table 1 on base-edition p. 4. Its only technical change reduces
the M20 actual minimum head diameter dk from 36.05 mm to 35.4 mm.
M20 is outside the PARTS profile. The amendment leaves the registered
socket depths intact, and the evidence supports retaining their values.
[Amendment 1 preview](https://cdn.standards.iteh.ai/samples/61325/60bafad4da5d4f269d963874f84417a5/ISO-10642-2004-Amd-1-2012.pdf)

### G. ISO 7380-1:2022, edition 2 — Button-head coverage

The current PARTS profile covers coarse-pitch M3–M12. ISO Clause 1
covers coarse-pitch M3–M16, product grade A, in steel and stainless
steel. Its scope note establishes the leading-zero reduced-loadability
marking. PARTS has no separate reduced-loadability marking field.
The DS/ISO 7380-1:2022 preview explicitly identifies its adoption as
identical and its foreword records changes to the shortest and longest
standard lengths in Table 2. The ISO preview reaches Table 1 on printed
p. 4 and confirms the distinction between reference b and the shank/grip
limits. Figure 1 gives l_g,max = l_nom − b and l_s,min = l_g,max − 5P
where applicable. The ISO and Danish previews consulted do not show the
rendered Table 2 grid. The 2011 edition and draft cannot establish that
grid for the 2022 edition.
[ISO 7380-1:2022 preview](https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf) ·
[Identical Danish adoption preview](https://webstore.ansi.org/preview-pages/DS/preview_M356606CURES.pdf)

| Sample | Coarse P (mm) | Implemented b reference (mm) | Current drawing when coverage is unspecified |
|---|---:|---:|---|
| M4 | 0.7 | 20 | min(l_nom, 20 mm) |
| M5 | 0.8 | 22 | min(l_nom, 22 mm) |

**G1 — Provisional.** The owner supplied a secondary transcription of
Table 2 (printed p. 5). It supports the following transitions. The
rendered primary-source staircase remains outstanding. Owner access through
UON is unavailable, so visual confirmation is deferred.

| Size | Last listed thread-to-head length (mm) | First listed partly threaded length (mm) | At 30 mm, l_s,min / l_g,max (mm) |
|---|---:|---:|---:|
| M4 | 25 | 30 | 6.5 / 10 |
| M5 | 25 | 30 | 4.0 / 8 |

The owner visually checked Figure 1 (printed p. 2) in the public ISO
preview. Its formulas independently reproduce both 30 mm grip and shank
pairs using the implemented b and P. That agreement supports the
transcription without establishing the staircase placement.

Figure 1 places incomplete thread u ≤ 2P at the tip of the partially
threaded form. The separate Table 2 note allows a fully threaded screw to
reach the head within 3P. The 5P term in the shank/grip relationship is
another independent quantity. The existing ISO button-head profile uses
a reference-b illustration and has no Table 2 coverage classifier.

The Table 2 transcription describes b as informative for partially
threaded screws, allows fully threaded alternatives by purchaser–supplier
agreement, and permits incomplete coverage within 3P of the head for fully
threaded screws. Treat the boundary as a description of listed
configurations. A longer, fully threaded configuration can still be agreed.
[Owner-supplied secondary transcription](https://www.studocu.com/row/document/donghua-university/iso-7380-12022e/112906636) ·
[ISO 7380-1:2022 Figure 1 preview](https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf)

### H. ISO 7380-2:2022, edition 2 — Collar dimensions and property classes

The ISO public preview confirms coarse-pitch M3–M16 steel scope, product
grade A and the leading-zero marking principle for reduced loadability.
The scope gives head loadability as 80% of thread loadability. This
statement, underlying ISO 898-1 class, reduced-loadability symbol and
Table 4 tensile loads serve distinct purposes. PARTS covers M3–M12.
Table 1 (printed p. 4) confirms that the registered
collar diameter and thickness values are maxima. The collar diameter
also has its own minimum, and Table 1 gives the bearing-face minimum as
0.90 times the collar minimum. The collar and bearing face are separate
dimensions. PARTS uses the specified maxima for the drawn envelope.

| Example | PARTS collar diameter maximum (mm) | ISO collar diameter minimum (mm) | ISO bearing-face diameter minimum (mm) |
|---|---:|---:|---:|
| M4 | 9.4 | 8.82 | 7.94 |
| M5 | 11.8 | 11.10 | 9.99 |

The iTeh and ANSI previews consulted do not supply the normative
property-class row. The NSAI catalogue lists DS/ISO 7380-2:2022 as
identical. Its normative table was not available in the public material
consulted. A secondary transcription of Table 3 lists 8.8 and 10.9
with reduced-loadability symbols 08.8 and 010.9. PARTS presently accepts
8.8, 10.9 and 12.9, based in part on secondary catalogue data. The
disagreement could affect job validation.
[ISO 7380-2:2022 preview](https://cdn.standards.iteh.ai/samples/78700/6911ac6c6b9a46d7b3dfbc7da3b63459/ISO-7380-2-2022.pdf) ·
[ANSI preview](https://webstore.ansi.org/preview-pages/iso/preview_iso%2B7380-2-2022.pdf) ·
[NSAI adoption listing](https://shop.standards.ie/en-ie/standards/iso-7380-2-2022-599075_saig_iso_iso_3209096/) ·
[Secondary transcription](https://www.scribd.com/document/744036093/ISO-7380-2-Hexagon-Socket-Button-Head-Screws-With-Collar)

**H1 — Strongly corroborated, pending rendered Table 3.** The supplied
Clause 5 transcription lists steel classes 8.8 and 10.9, with
reduced-loadability symbols 08.8 and 010.9. The footnote points to the
reduced ultimate tensile loads in Table 4. The owner found no provision
for 12.9. The publisher catalogue summary corroborates the two classes,
and the owner inspected the original preview foreword (printed p. v),
which discusses revised loads for them. The owner also supplied an
independent engineering reference. The foreword alone does not establish
the exhaustive normative class list. Direct inspection of rendered
Table 3 and its footnote remains pending. The supplementary report records
an identical EN/SIST adoption route, with the relevant table still
unseen. The two listed classes and symbols are strongly corroborated.
Authorised Table 3 and Clause 7 inspection remain the gates for changing
accepted classes or printed designations.
[Supplementary research](deep-research-report.md#iso-7380-22022--button-head-screws-with-collar)
[ISO preview](https://cdn.standards.iteh.ai/samples/78700/6911ac6c6b9a46d7b3dfbc7da3b63459/ISO-7380-2-2022.pdf) ·
[Catalogue summary](https://www.iteh.asia/catalog/standards/iso/4b5e82e4-6e22-42c9-acab-2eefc6b2d60f/iso-7380-2-2022) ·
[Secondary transcription](https://www.scribd.com/document/744036093/ISO-7380-2-Hexagon-Socket-Button-Head-Screws-With-Collar) ·
[Engineering reference](https://www.globalfastener.com/standards/detail.php?sid=MjQ2Nzk%3D)

**Candidate correction.** Once the normative row is established,
restrict conformity validation for the ISO 7380-2:2022 profile to the
verified steel classes. Preserve generic collar-screw identification
and the original supplier declaration. Model reduced loadability
independently of the underlying property class and derive the printed
designation from both. An existing supplier-declared 12.9 requires
explicit reconciliation. Verify ISO 7380-1 and ISO 10642 independently
before extending this policy to either profile.

### I. ISO 4027:2003, edition 3 — Cone-point length cases

Figure 1, printed p. 2, specifies a 120° included cone angle for the
shaded nominal-length cases and 90° for other lengths. The point-angle
requirement applies to the portion below the thread root. Table 1,
printed p. 3, assigns the two socket depth minima by shading. The
rendered Table 1 of GOST R ISO 4027-2013, which declares identical
adoption of ISO 4027:2003, was inspected directly for the registered
sizes. The limits below are scoped to the listed configurations.

| Size | Shaded listed lengths (mm) | First listed below shading (mm) | Shaded / below-shading t minimum (mm) |
|---|---:|---:|---:|
| M2 | 2, 2.5, 3 | 4 | 0.8 / 1.7 |
| M2.5 | 2.5, 3 | 4 | 1.2 / 2 |
| M3 | 3, 4 | 5 | 1.2 / 2 |
| M4 | 4, 5 | 6 | 1.5 / 2.5 |
| M5 | 5, 6 | 8 | 2 / 3 |
| M6 | 6 | 8 | 2 / 3.5 |
| M8 | 8 | 10 | 3 / 5 |
| M10 | 10 | 12 | 4 / 6 |
| M12 | 12 | 16 | 4.8 / 8 |

The current cone-point profile uses the short-case socket minima and
a representative 90° point. An edition-specific update would need to
resolve angle and socket depth together by listed nominal length. The
commercial-length grid does not independently establish rejection
rules for non-listed lengths. Table 2 lists 45H steel and stainless
A1-12H, A2-21H, A3-21H, A4-21H and A5-21H. Keep the 2003 geometry
separate from the 2026 successor and from the other point styles.
Sections J and K record the related dog, flat and cup cases.
[ISO 4027:2003 preview](https://cdn.standards.iteh.ai/samples/36430/dfcea24c694e460ea6b659cfc216c6c1/ISO-4027-2003.pdf) ·
[Identical adoption](https://base.garant.ru/71100874/) ·
[Rendered adoption Table 1](https://meganorm.ru/mega_doc/norm/gost-r_gosudarstvennyj-standart/3/gost_r_iso_4027-2013_natsionalnyy_standart_rossiyskoy_/meganorm_535569.png)

### J. ISO 4028:2003, edition 3 — Dog-point length and socket engagement

ISO Table 1, printed p. 3, labels the short dog and short socket minimum
with note (d) for shaded cells. Note (e) applies to the case below the
shading. GOST R ISO 4028-2013 declares identical adoption. Its rendered
Table 1 was read directly. Each entry below is in mm. The z ranges are
manufacturing minima and maxima. A drawing may use a representative
length selected within the verified case.

| Size | Shaded listed lengths | First listed longer | Socket t min, shaded / longer | Dog z, short / long |
|---|---|---:|---:|---|
| M2 | 2.5, 3 | 4 | 0.8 / 1.7 | 0.50–0.75 / 1.00–1.25 |
| M2.5 | 3, 4 | 5 | 1.2 / 2 | 0.63–0.88 / 1.25–1.50 |
| M3 | 4, 5 | 6 | 1.2 / 2 | 0.75–1.00 / 1.50–1.75 |
| M4 | 5, 6 | 8 | 1.5 / 2.5 | 1.00–1.25 / 2.00–2.25 |
| M5 | 6 | 8 | 2 / 3 | 1.25–1.50 / 2.50–2.75 |
| M6 | 8 | 10 | 2 / 3.5 | 1.50–1.75 / 3.00–3.25 |
| M8 | 8, 10 | 12 | 3 / 5 | 2.00–2.25 / 4.00–4.30 |
| M10 | 10, 12 | 16 | 4 / 6 | 2.50–2.75 / 5.00–5.30 |
| M12 | 12, 16 | 20 | 4.8 / 8 | 3.00–3.25 / 6.00–6.30 |

PARTS currently chooses an illustrative dog length to fit and uses the
short socket data. Resolve both dimensions from the same edition and
listed length case in a future change. Keep out-of-grid cases explicit
as unsupported by this table or illustrative under the generic form.

[ISO preview](https://cdn.standards.iteh.ai/samples/36432/747ac323337a46f7a02c6211e6675ce6/ISO-4028-2003.pdf) ·
[Identical adoption](https://base.garant.ru/71100864/) ·
[Rendered Table 1](https://meganorm.ru/mega_doc/norm/gost-r_gosudarstvennyj-standart/3/gost_r_iso_4028-2013_natsionalnyy_standart_rossiyskoy_/meganorm_939179.png)

### K. ISO 4026:2003 and ISO 4029:2003 — Flat and cup socket depth

Rendered Table 1 of each identical adoption confirms the shaded cases
below. The two minimum engagement rows agree with J for the registered
sizes. The shading differs by form. First longer values below refer to
the first populated row below the shaded cells.

| Size | ISO 4026 shaded → first longer (mm) | ISO 4029 shaded → first longer (mm) |
|---|---|---|
| M2 | 2, 2.5, 3 → 4 | 2, 2.5 → 3 |
| M2.5 | 2.5, 3 → 4 | 2.5, 3 → 4 |
| M3 | 3 → 4 | 3, 4 → 5 |
| M4 | 4 → 5 | 4, 5 → 6 |
| M5 | 5 → 6 | 5 → 6 |
| M6 | 6 → 8 | 6 → 8 |
| M8 | 8 → 10 | 8 → 10 |
| M10 | 10 → 12 | 10 → 12 |
| M12 | 12 → 16 | 12 → 16 |

[ISO 4026 rendered adoption Table 1](https://meganorm.ru/mega_doc/norm/gost-r_gosudarstvennyj-standart/3/gost_r_iso_4026-2013_natsionalnyy_standart_rossiyskoy_/meganorm_564236.png) ·
[ISO 4029 rendered adoption Table 1](https://meganorm.ru/mega_doc/norm/gost-r_gosudarstvennyj-standart/3/gost_r_iso_4029-2013_natsionalnyy_standart_rossiyskoy_/meganorm_803259.png)

### L. Remaining registered profile audit

| Scope | Confirmed or corroborated | Pending and disposition |
|---|---|---|
| ISO 68-1, 724, 261, 262 and 965 | Sections A, B and D establish basic geometry and registered pitch applicability. The ISO 965-1:2026 preview establishes edition and scope. | Detailed ISO 68-1 Clause 6 and applicable ISO 965 root/class limits remain open. Defer manufacturing-limit modelling. |
| ISO 4762:2004 / AS 1420-2008 and DIN 912 | E establishes the preferred-length staircase and class rules. The supplier job already gives explicit coverage for the ISO M5 × 80 entry. | Determine if the French correction changes a relevant field only if that language edition is used. Historical DIN coverage remains stock-triggered. |
| ISO 10642:2004, ISO 7380:2004, ISO 7380-1/-2:2022 | F–H track the original countersunk data, legacy button provenance and separate 2022 evidence. ISO 10642:2026 preview now shows selected M2–M6 head rows and describes corrections relative to 2019. | Keep successor editions separate. Defer 7380-1 rendered grid and 7380-2 property-class enforcement and coverage. No class inference from the legacy supplier label. |
| ISO 4014:2011 / ISO 4017:2014 and AS 1110.1/.2:2015 | ISO 4014 Table 1 supports reference b = 2d+6, 2d+12 and 2d+25 in its ≤125, >125–200 and >200 mm bands, subject to listed size/length scope. Across-flats maximum and nominal, head height nominal and grade A across-corners minimum are separate. The 4017 scope confirms grade A through the shorter of 10d and 150 mm for sizes in scope through M24, then grade B. | Reconcile the rendered grip grid and grade-dependent e before enforcing any limits. Preserve existing AS adoption mappings and check 2026 mappings only for a requested successor profile. |
| ISO 4026–4029:2003; ISO 898-5:2012 and ISO 3506-3 | I–K establish the four length cases. The product tables provide the 45H and stainless lists. ISO 898-5 Tables 1–3 verify the four generic hardness designations and that 45H has 450 HV minimum. ISO 3506-3:2009 preview confirms 12H and 21H designations. | Use the product table for socket set screw acceptance. ISO 3506-3:2025 adds material grades and does not retroactively change the 2003 product profiles. The ISO 4028:2026 foreword confirms dimensional tolerance changes for small points. Defer 2026 registration to a separate edition review. |
| ISO 4032/4033/4035:2012 and AS 1112.1:2015; ISO 898-2 / ISO 3506-2 | Existing Table 1 values and dimension meanings remain documented above. The 2023 previews establish changed bearing basis and ISO 4032 small-size annex structure. Stainless nut classes and thin-nut scope must be checked separately from screw classes. | Defer missing 2012 per-product class tables and 2023 annex/edition migration until evidence is available. Do not replace a DIN 934 stock declaration with ISO geometry. |
| ISO 7040/10511:2012 and DIN 985 | ISO 7040 Table 1 lists m minimum separately from m_w minimum. For M5, m min is 4.40 mm and m_w min is 3.52 mm. Table 2 gives steel 5/8/10 at M5 and larger, with classes by agreement below M5. The 2025 preview gives M5 h max 6.95 and d_w min 7.20, versus 6.80 and 6.88 in 2012. ISO 10511 uses reduced-loadability thin-nut classes as documented above. | Review ISO 10511 m and m_w independently for any collar drawing. Keep 2025 dimensions separate and retain the supplier-declared DIN 985 identity and illustration caveat. |
| ISO 7089/7090/7092/7093-1:2000 and ISO 3506-7:2024 | Existing Table 1 and Table 3 evidence establishes nominal/bound meanings and steel/A2/A4 hardness applicability. ISO 7090 Figure 1 public preview identifies chamfer callouts with h/2, h/4, 45° and 30°. ISO 3506-7 scope covers stainless flat washers 0.2–6 mm thick. | Verify Figure 1 callout placement before changing the chamfer. Apply ISO 3506-7 grade/class and thickness rules only where that separate specification is claimed. Supplier spacer with explicit 4/8 mm dimensions remains generic. |
| ASME B1.1-2003/2019/2024 | C establishes historical 2019 geometry and 2024 foreword coefficient revision. | Defer limited normative clauses and edition selection. The 2024 root illustration is a separate proposal. |
| ASME B18.3-2012 and B18.2.1-2010 | Historical product rows and already implemented coverage evidence remain in WP-05e.2/e.3. Official B18.3 2012 and 2026 publisher records confirm distinct editions. ANSI lists B18.2.1-2012 (R2021), and the distributor lists 2013 errata. | Defer the 2012 B18.2.1 replacement and the 2026 B18.3 replacement. For the registered profiles target the flat #3 fully threaded conflict, B18.3 Table 15 short engagement and the applicable B1.1 reference. |
| ASME B18.2.2-2015, B18.16.6-2017 and B18.21.1-2009 | ASME lists the 2015/2022 nut editions, confirms 2017 locknut styles/grades and confirms 2009 washers incorporate B18.22.1. A reproduced B18.16.6-2017 Table 5 indicates NU 1/4 width 0.489–0.506 in, corners min 0.556 in, thickness 0.360–0.390 in, and hex height min 0.290 in. Existing 3/8 NU row agrees with the reproduced source. | See the rendered Table 5 reconciliation below. Authorised-copy provenance and grade applicability remain separate. Verify B18.2.2 basic wrench size versus decimal maximum and washer type/width classifications from authorised tables before registrations change. |
| SAE J429_201405 and J995 JUL2017 | J429 public sample Table 1 note (5) confirms the 6 in Grade 2 boundary for 1/4–3/4 in bolts and screws. The 2017 J995 source specifies steel nuts 1/4–1½ in and excludes machine screw nuts. | Current Grade 2 boundary agrees. Confirm any additional J429 series and grade restrictions before expanding coverage. Keep J995 and ASME insert-nut grade identities separate. |

Supplementary sources checked in this pass:

- [ISO 4014:2011 preview](https://cdn.standards.iteh.ai/samples/56447/63b5e00f45d043e6a27a45ae955b88f9/ISO-4014-2011.pdf) · [ISO 4017:2014 preview](https://cdn.standards.iteh.ai/samples/63206/dd63a69c4be3432aac1914bccda73b2c/ISO-4017-2014.pdf)
- [ISO 898-5:2012 preview](https://cdn.standards.iteh.ai/samples/54038/34d7bbacf4154d689f1aa6532c649246/ISO-898-5-2012.pdf) · [ISO 3506-3:2009 preview](https://preview.sist.si/sist-preview/46231/2310b782cd124cde8e5259d94dc0926f/ISO-3506-3-2009.pdf) · [ISO 4028:2026 preview](https://cdn.standards.iteh.ai/samples/iso/iso-4028-2026/3dc77d2eb6bd471c8c90d418fc2f3195/iso-4028-2026.pdf)
- [ISO 7040:2012 preview](https://cdn.standards.iteh.ai/samples/61363/a60b58fa5c3b449e81910d0a4b47c7e4/ISO-7040-2012.pdf) · [ISO 7040:2025 preview](https://standards.theiteh.com/catalog/standards/iso/a3b63e8a-5c1a-4aff-8122-47124d4dc067/iso-7040-2025) · [ISO 7090:2000 preview](https://cdn.standards.iteh.ai/samples/13669/55fc98ca900d4f729ce2e7e0092c58e1/ISO-7090-2000.pdf) · [ISO 3506-7 scope](https://www.iso.org/standard/82018.html)
- [ASME locknut scope](https://www.asme.org/codes-standards/find-codes-standards/b18-16-6-prevailing-torque-locknuts/2017/pdf) · [ASME B18.2.2 editions](https://www.asme.org/codes-standards/find-codes-standards?query=B18.2.2) · [ASME washer scope](https://www.asme.org/codes-standards/find-codes-standards/b18-21-1-washers-helical-spring-lock-tooth-lock-plain-washers)
- [SAE J429 publisher record](https://saemobilus.sae.org/standards/j429_201405-mechanical-material-requirements-externally-threaded-fasteners) · [SAE J429 sample](https://www.normsplash.com/Samples/SAE/131526949/SAE-J-429-2014-en.pdf) · [SAE J995 excerpt](https://i7.antpedia.com/standard/files/pdfs_ora/20221211/sae/SAE%20J995-2017.pdf)

**Style NU 1/4-in, ASME B18.16.6-2017 (R2022), Table 5.** The supplementary
report inspected the rendered normative row on a third-party host. The
ASME catalogue independently confirms the edition and Style NU size
range. The row gives 0.489–0.506 in across flats, 0.556 in minimum across
corners, 0.360–0.390 in thickness (C), 0.290 in minimum hex height (D),
and 0.010 in maximum bearing-surface runout relative to thread pitch
diameter (FIM). The 2014 row corroborates the dimensions. Style NTE uses
a separate table (0.439 in maximum across flats at 1/4 in). Residual
limitations are the public mirror's provenance and separate grade-table
applicability. The row supports a narrowly scoped illustration proposal.
[ASME scope](https://www.asme.org/codes-standards/find-codes-standards/b18-16-6-prevailing-torque-locknuts/2017/pdf) ·
[Rendered Table 5 reproduction](https://previewnorm.com/asme/ASME%20B18.16.6%202017.pdf)

### M. Consolidated implementation proposal for owner review

| Order | Candidate and affected profiles | Evidence and decision | Anticipated regression coverage |
|---|---|---|---|
| 1 | ISO 4026/4027/4028/4029:2003. Resolve socket t from form, size and listed length. Apply cone angle and dog length in the same resolution. | Confirmed by rendered identical adoptions. Approve an explicit policy for unlisted lengths before introducing any hard validation. | Short/first longer for all four forms, M4/M5 examples with different classifications, dog length, cone contour, illustrations and printability. Compare set-screw gallery and affected plans. |
| 2 | ISO 4762:2004 and AS 1420-2008. Use the verified coverage ranges for illustration defaults, preserving allowable incomplete coverage and explicit stock data. | Confirmed in E. Keep commercial lengths and conformance checks separate. Keep DIN 912 identity and its evidence separate. | M4/M5 at 25/30 mm and all other boundaries, explicit full/partial coverage, unlisted lengths, and supplier 31S580 M5 × 80 with explicit 22 mm. Compare fastener/gallery plans. |
| 3 | ISO 4762/AS 1420 class applicability; ISO 7040:2012 small sizes; ISO 4014/AS 1110.1 thread reference. | Product-class and b evidence established at the stated scope. Decide how to represent by-agreement cases and grade B before restricting jobs. | M2/M2.5 cap steel conditions, M3/M4 versus M5 locknut classes, representative bolt band breakpoints, and existing explicit standard aliases. |
| 4 | ISO 7380-2:2022 class validation and printed designation. | Strongly corroborated. Gate on rendered Table 3. Preserve supplier text, generic job path, and underlying class independently of reduced-loadability presentation. Part 1 and ISO 10642 require individual decisions. | Generic versus ISO collar screw, 8.8/10.9 printing, explicit existing 12.9, rejected unsupported claims, old decoded jobs and label fitting. |
| 5 | Unified UNR and B18.3-2012. Add edition selection only when a downstream product or explicit source establishes B1.1-2024 applicability. | Historical basis verified, new coefficient foreword-confirmed. Normative scope and edition mapping pending. | Explicit UN/UNR, internal/external separation, same-labelled historical socket screws, 1/4-20 reference diameter and affected imperial plans. |
| 6 | ISO 7040/10511 and DIN 985 geometry, ISO 7090 chamfer and ASME NU 1/4 expansion. | Preserve current illustrative collar and chamfer where evidence is partial. NU 1/4 Table 5 row inspected through a third-party mirror. Treat geometry and coverage expansion independently. | M5 nut height and face/side fit, thin vs regular collar, chamfer washer silhouette, positive NU 1/4 profile and unchanged neighbouring styles. |
| 7 | ISO 10642:2004, ISO metric pitch/diameter sources, SAE J429/J995. | Refresh provenance. Current affected values and grade validation supported. | Documentation-only update. Existing regression baselines expected to match. |

**Stock review.** The four general metric workshop jobs contain 393
generic labels with no explicit product standard in their spec. The
separate supplier-identified job contains ten labels, including legacy
ISO 7380, DIN 912, DIN 985, DIN 934, the explicitly partial ISO 4762
M5 × 80, and a generic spacer. Review those exact configurations before
any supplier job change. Do not assign a modern equivalent or a material
class from resemblance.

**Implementation sequence.** Start with the confirmed, edition-specific
drawing changes in items 1 and 2. Review validation and designation changes
as separate decisions. Generic components use generic geometry. An explicit
product standard selects applicable dimensions and validation, with explicit
dimensions retaining precedence within those limits. The resolved plan
carries the resulting geometry and printability to PDF replay. After approval and
implementation, run the repository checks, inspect rendered affected PDFs
and review intentional plan changes before updating a baseline.

### N. Prioritised checklist for remaining owner evidence

WP-05i research is closed at the evidence levels recorded above. These
items become relevant when a proposed change depends on the cited clause,
table or supplier declaration.

1. **ISO 7380-2:2022 Table 3.** Confirm the two steel classes, reduced
   symbols, and any exception for 12.9. This can affect validation and
   printed designation.
2. **ASME B1.1-2024 and ASME B18.3-2012.** Confirm the 2024 UNR symbol and
   conditions in Figure 8, Section 10 and Table 5, with one 1/4-20 row in
   Tables 6/2A if available. Separately confirm the B1.1 edition reference
   governing registered headed socket screws. Keep acceptance limits out
   of the illustration calculation.
3. **Supplier declarations.** If a change is requested for the actual
   stock, confirm the cited standard edition and thread coverage for the
   legacy M4/M5 DIN 912 stock, and the supplier's classification or
   marking for any conflicting reduced-loadability screw. Keep the
   current owner-supplied names in the meantime.
4. **ISO 7380-1:2022 Table 2.** Access deferred. If access becomes
   available, confirm only the M4/M5 staircase and qualifications in G.
   For Part 2 coverage, check its own table only if implementation is
   planned.
5. **ASME product tables.** Verify B18.3-2012 flat #3 full-thread limit
   and short set screw Table 15 first. For NU 1/4, confirm authorised-copy
   provenance or the grade table only if the proposed change needs it.
   For other coverage, check B18.2.2-2015 representative #6
   machine nut and B18.21.1-2009 registered Type A/B dimensional rows.
   Compare B18.2.1 and B18.3 successor editions only before adopting them.
6. **Metric nuts and washers.** Confirm ISO 4032/4033/4035:2012
   product-class exceptions, ISO 10511:2012 m versus m_w at M5,
   ISO 7090 Figure 1 callout placement, and ISO 3506-7 grade/thickness
   mapping only if the corresponding validation or drawing is planned.
7. **Edition expansion.** Defer unregistered editions, the ISO 4762
   French correction, ISO 68-1 Clause 6 and ISO 965 manufacturing root
   limits until materially needed. Use the supplier edition or explicit
   product edition to select which comparison to make.

### O. WP-05j implementation review

WP-05j applies edition-specific data during dimensional resolution.
The selected standard identity stays on the component and the resolved
geometry supplies the drawing plan.

| Profile and evidence | Correction | Representative dimensions before → after |
|---|---|---|
| ISO 4026–4029:2003, Figure 1 and Table 1 notes (d)/(e), sections I–K. The rendered identical GOST adoptions establish the shaded cells and the populated longer cells for M2–M12. | Nominal length selects minimum key engagement t. Cone angle and dog length share that case. ISO 4027 specifies the angle below the thread root. The drawing continues it to the crest. ISO 4028 dog z uses an illustrative midpoint of the stated minimum and maximum. | M4 first longer case in each form selects t minimum 1.5 → 2.5 mm. M4 × 5 cone 90° → 120°. M4 dog z at 6 mm 2.0 → 1.125 mm and at 8 mm 2.0 → 2.125 mm. |
| ISO 4762:2004, Figure 1 and Table 1 notes (b)/(g), section E. AS 1420-2008 is an owner-verified identical adoption. | The short illustration reaches the head. The longer one uses reference b. In the short range, an explicit full-coverage declaration can retain an explicit span within the 3P allowance. The drawing simplifies the incomplete-thread region. | ISO M4 × 25 span 20 → 25 mm and M4 × 30 stays 20 mm. AS M5 × 25 span 22 → 25 mm and M5 × 30 stays 22 mm. Supplier 31S580 M5 × 80 retains its explicit 22 mm span. |
| ISO 4014:2011, Clause 3, Table 1 and notes (b)–(d), section L. The AS 1110.1:2015 identical adoption shares that profile. | Seed the partial-thread drawing with reference b = 2d + 6 for l ≤ 125 mm, 2d + 12 for 125 < l ≤ 200 mm, and 2d + 25 above 200 mm. | ISO M12 × 60 span 36 → 30 mm. AS M8 × 50 span 30 → 22 mm. The three M12 reference spans are 30, 36 and 49 mm. |
| ISO 7040:2012, Clause 3, Figure 1 and Table 1, section L. The preview supplies the distinct h, m and m_w rows. | Select maximum overall h for the envelope. Keep minimum m (hex body) and minimum m_w (wrenching) distinct. Use h minus minimum m to seed the illustrative collar, capped at half h by the existing illustration rule. | M5 h stays 6.80 mm maximum. Drawn body and collar change from 4.76 / 2.04 to 4.40 / 2.40 mm. Its h minimum is 6.22 mm and m_w minimum is 3.52 mm. |

A non-listed set-screw length uses a fitted illustration without gaining a
Table 1 length classification. Explicit engagement dimensions retain
precedence subject to the applicable lower bound. Explicit z is preserved
within the drawing envelope. The ISO 4762 short illustration extends through
gaps up to the first preferred partially threaded length. Those defaults
imply no preferred-length or component conformity claim. The ISO 4014 b
bands establish reference dimensions only. The preferred grip grid and
grade B envelope remain outside the implemented scope. Historical DIN 912,
DIN 934, DIN 985 and legacy ISO 7380 declarations keep their edition-specific
profiles.

ISO 10511 collar proportions, ISO 7090 chamfer geometry, the ASME B18.3
flat #3 limit and short set-screw engagement, ASME NU dimensions (later
addressed in WP-05k), newer
editions and the presentation and property-policy items remain deferred
under sections L–N. The August 2024 ISO 4762 French correction was outside
the accessed source coverage.

#### Regression acceptance proposal

Review the four layouts for each of `fasteners_iso4762.json`,
`fasteners_metric.json`, `fasteners_nuts.json`, and
`fasteners_set_screws.json`. These 16 plans changed relative to the pre-edit
working tree. Relative to the committed manifest, 36 plans differ across
nine mechanical jobs because of the pre-existing finish-capitalisation
change. The 16 geometry changes overlap those earlier differences. The 64
other plans match both references. An isolated check using the committed
finish spellings reproduced all 100 pre-edit baseline hashes and isolated
the same 16 WP-05j geometry differences. The comparison TSV includes the
WP-05j-only hashes and the combined working-tree hashes for review. The
additional electrical galleries and all four supplier-job layouts have
identical pre-edit and post-edit plan hashes.

The comparison sheets and galleries are under `out/review/wp05j/`.
Socket depth is checked on the resolved drive because the accepted end view
shows the socket across-flats outline without a depth indication. Drawing
tests measure cone angle, dog length, plain grip and locknut side geometry
from device-space primitives.

#### Bounded close-out

The M5 ISO 7040 drawing selects h max = 6.80 mm and m min = 4.40 mm
as its hex-body seed. Subtracting the body from the overall height
gives a 2.40 mm collar.
The separately recorded m_w min = 3.52 mm does not set the drawn body.

ISO 4762 full coverage defaults to a nominal drawing span up to the
head. The tip chamfer is composed separately inside that span. The
short-range 3P allowance applies to the head-side gap when a full
coverage declaration supplies an explicit span. The drawing span
does not quantify complete threads. ISO 4014 b is likewise an
illustration reference. Non-listed ISO 4762 lengths retain non-printable
illustrative provenance and the Table 1 source. Non-listed ISO set-screw
lengths have no shaded/longer classification and retain fitted illustrative
defaults, with source references for table-seeded values. The explicit
socket-depth path still checks the short-case lower bound for non-listed
lengths. That check does not establish a Table 1 classification.

Existing tests cover the hex-body and wrenching dimensions, draw the
thread/grip boundary, retain explicit set-screw and ISO 7040 dimensions,
and preserve the M5 × 80 supplier span of 22 mm. The saved comparison
records unchanged plans for the four supplier-job layouts. Historical
DIN 912, DIN 934, DIN 985 and ISO 7380 identities remain distinct.
WP-05j close-out used the existing 1,515-test result and the 16-row
plan comparison. The owner reviewed and accepted the dimensional
comparison at WP-05k intake, closing WP-05j.

**Deferred ISO button-head work.** ISO 7380-1 currently uses a
reference-b illustration without the Table 2 classification. The
existing two-pitch-plus-inch-tolerance validator belongs to ASME B18.3.
A future ISO rule requires its own evidence for the tip allowance,
head-side allowance and measured span. The existing ISO 7380-2:2022
acceptance of 12.9 is a likely validation mismatch with the corroborated
Table 3 transcription. Defer a compatibility-sensitive correction until
the normative row and designation wording are confirmed.

### P. WP-05k implementation review

**Style NU 1/4-inch.** The ASME B18.16.6-2017 (R2022) Table 5 row maps
A to across-flats limits, B to minimum across corners, C to overall
thickness limits and D to minimum hex height. The table's runout is
recorded in section L for evidence only. The drawing uses 0.506 in
across flats and 0.390 in overall thickness. The shared resolver now
uses D to draw a 0.290 in axial hex body and derives a 0.100 in collar as
a drawing reference. The earlier generic 30% collar yielded a 0.273 in
body, below D. A compatible explicit collar still takes precedence.
Rows without a known minimum retain the generic collar proportion.
The seven ISO 7040:2012 rows and DIN 985 M5 already meet their recorded
minimum body heights. Style NU 1/4 was the only registered exception.
The Table 5 source retains its third-party mirror caveat.

**Side-thread illustration.** The accepted setting selects detail at
0.9 pt of actual pitch after fitting. The side-thread silhouette and its internal marks use 0.20 pt
and 0.14 pt at layout scale 1, respectively. The drawing retains its
75% V-notch depth, simplified fallback, nominal 50% illustration scale
and existing fit reductions. The metric and Unified normative
profile calculations are unchanged.

The owner accepted WP-05k, including the corrected Style NU geometry
and the implemented thread settings. The before/after sheets and L7144
workshop print candidate are in out/review/wp05k/. The regression baseline was
approved and regenerated for v0.3.0. Physical print verification of the
mechanical workshop labels remains outstanding.

The saved plan comparison covers the same 100 curated plans and includes
the pre-correction hashes. The hex-height correction changes only the four
layouts of the ASME nuts example. Relative to the pre-WP-05k tree, those
four plans cover the NU dimensional change and 20 other plans across five
screw jobs cover the thread settings. The final tree differs from the
committed manifest on 36 plans, the same set already differing before
WP-05k. The committed manifest remains unchanged. The corrected workshop
sheet includes 25% and 30% thread fallback examples. Its three locknut
labels fit using the existing secondary-text reduction.
