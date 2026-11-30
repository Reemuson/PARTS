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
| B18.16.6 nylon insert locknuts | [ASME B18.16.6-2017 (R2022)](https://www.asme.org/codes-standards/find-codes-standards/b18-16-6-prevailing-torque-locknuts/2017/pdf), §5.1, §9 and Tables 3–8 and 12–13, [Lindstrom Technical Manual](https://www.lindstromfasteners.com/wp-content/uploads/2018/01/Updated-Lindstrom-Technical-Manual-2017.pdf) pp. 84–86 (2014 basis), [Fastenal NM](https://www.fastenal.com/content/product_specifications/NYLK.NM.N2.Z.04.pdf) and [2017 NTU](https://www.globalfastener.com/standards/detail_4856.html), [NTE](https://www.globalfastener.com/standards/detail_4858.html) and [NTM](https://www.globalfastener.com/standards/detail_4854.html) catalogue rows | Only corroborated size families in §19. NU 1/4 differs in maximum across flats between editions or catalogue sources and is deferred. Total height and across flats are limits. Wrenching height minima do not specify the collar height. Grades N2, N5 and N8 are carbon steel classifications with different loads by style. Other prevailing-torque products and property values are unregistered. |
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
| B18.16.6-2017 (R2022) | nylon_insert_lock_nut | NE, NU, NM | NE 1/4 and 3/8, NU 3/8, NM #6 and #8 |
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
