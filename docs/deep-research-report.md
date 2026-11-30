# PARTS Engineering Standards Evidence Report

## Executive summary

This investigation followed the evidence and access constraints in the PARTS research brief: normative requirements were prioritised over catalogue descriptions; national adoptions were distinguished from merely similar standards; inaccessible tables were not reconstructed as though directly observed; and the purpose is technical identification and illustration rather than manufacturing conformity assessment. fileciteturn0file0

| Priority | Research item | Result | Highest evidence reached | Confidence | Main conclusion |
|---|---|---:|---:|---:|---|
| ISO 7380-2:2022 | Steel property classes and reduced-loadability designation | **Partially verified** | A for scope/foreword/geometry notes; B for identity of EN/SIST adoption; D for rendered/reproduced Table 3 content | **97%** | Evidence overwhelmingly supports **steel property classes 8.8 and 10.9 only**, represented by reduced-loadability symbols **08.8 and 010.9**. No evidence supports 12.9 in Part 2. The leading zero identifies reduced head loadability; it does not redefine the underlying ISO 898-1 material property class. Direct legitimate public rendering of 2022 Table 3 was not obtained. citeturn393503view0turn393503view1turn683282search3 |
| ASME B1.1-2024 | UNR root geometry and revised \(h_s\) | **Partially verified** | C for official-edition revision statement; D for current formula/radius corroboration; E for geometric consistency | **94%** | The change to **\(h_s=0.61343466P\)** and **\(2h_s=1.22686932P\)** is real and affects the **UNR maximum external minor-diameter calculation**, including Table 2A column 13 and section 10 formulas. Related ASME B1.30 describes the former constants as **incorrect values being corrected**, rather than a newly invented root form. Public evidence did not expose the 2024 normative Figure 8 notes and all relevant §8/§10 text sufficiently to class the unchanged 0.10825318P minimum radius as A. citeturn817239search5turn817239search6turn817239search7 |
| ISO 68-1:2023 | Clause 6 external design root, \(R\), \(R_1\), \(d_1\)/\(d_3\) | **Partially verified** | A for symbols/basic-profile clauses; C for ISO correction; D/MOD national-standard corroboration; E for geometry | **95%** | \(d_1\) is the external minor diameter of the **basic profile**; \(d_3\) is the external minor diameter of the **design profile**. Clause 6 introduces a fully rounded external root with \(h_3=17H/24\), \(R=H/6\), and a partially rounded alternative using \(R_1\); authoritative corroboration gives default \(R_{1,\min}=0.125P\) unless a product standard specifies otherwise. These are profile definitions, not by themselves manufacturing acceptance tolerances. citeturn944208search0turn944208search2turn944208search3turn944208search4 |
| ISO 7380-1:2022 | Full/partial-thread staircase and incomplete-thread rules | **Partially verified** | A for Figure 1 and Table 1; C for edition changes; D for Table 2 rendering/extraction | **96%** | The M4/M5 hypothesis is supported: both are fully threaded through **25 mm** and enter the partially threaded region at **30 mm**. However, the brief's “3P incomplete-thread allowance” needs correction: Figure 1 gives **\(u\le2P\)** for the incomplete thread on the partially threaded form; the **3P** rule is the separate statement that a fully threaded screw is threaded to the head **within 3P**. A fully threaded alternative may be agreed for lengths otherwise partially threaded. citeturn843569view0turn413977search2 |
| ASME B18.16.6-2017 (R2022) | Style NU, 1/4-in nylon-insert locknut | **Verified** | A, with public-mirror provenance caveat; official ASME scope independently confirms designation/current status | **99%** | Correct standard: **ASME B18.16.6-2017 (R2022)**, Style **NU**, Table 5. For 1/4 in.: width across flats **0.506 max / 0.489 min in.**; minimum across corners **0.556 in.**; thickness \(C\) **0.390 max / 0.360 min in.**; minimum hex height \(D\) **0.290 in.**; bearing-surface/thread-PD runout **0.010 in. FIM**. citeturn973972search0turn279161view0 |

The main implementation consequence is that **three distinct concepts must not be collapsed into one field**: underlying fastener property class, reduced-loadability marking/designation, and actual proof/tensile acceptance requirement. Likewise, thread illustration geometry should retain an explicit **standard + edition + profile type** key rather than applying the latest root coefficient retrospectively to historical ASME B1.1 profiles. citeturn393503view0turn956767view0

## Detailed findings

### ISO 7380-2:2022 — button head screws with collar

**Exact document.** ISO 7380-2:2022, second edition, December 2022, *Fasteners — Button head screws with reduced loadability — Part 2: Hexagon socket button head screws with collar*. The ISO-origin text inspected in the public standards preview states that the product is steel, M3 through M16, metric coarse pitch, product grade A. The scope expressly says the reduced loadability is caused by the head dimensions/socket penetration and is communicated by a property-class marking **preceded by a zero**; head loadability is taken as 80% of thread loadability. **Evidence A; inspected.** citeturn393503view0  
Direct source: [ISO-origin public preview PDF](https://cdn.standards.iteh.ai/samples/78700/6911ac6c6b9a46d7b3dfbc7da3b63459/ISO-7380-2-2022.pdf)

The same preview's foreword states that the 2022 revision recalculated minimum ultimate tensile loads for **8.8** at M5, M12 and M16 and for **10.9** at M3, M6 and M10, referring to Table 4; it does **not** identify any 12.9 recalculation. This is strong primary revision evidence but is a foreword rather than the normative property-class table, so it is **Evidence C; inspected**. citeturn393503view0

A publicly indexed reproduction of 2022 Table 3 gives material “Steel”, property classes **8.8, 10.9**, ISO 898-1 as the governing mechanical-property standard, and reduced-loadability symbols **08.8, 010.9**. An independent DIN EN ISO 7380-2:2023 engineering-data reproduction gives the same pair. Because those reproductions are not an official ISO/national-body rendering of Table 3, I classify the content **D rather than A/B**. citeturn683282search0turn683282search3

Accordingly, **12.9 is excluded from the listed steel property classes of Part 2:2022**, to very high confidence. That conclusion is reinforced by the contrast with Part 1:2022, whose own foreword expressly mentions recalculated values for 12.9/12.9 and stainless classes, whereas Part 2 is scoped to steel and its revision note names only 8.8 and 10.9. citeturn843569view0turn393503view0

The notation should be modelled as follows in PARTS:

- underlying mechanical property class: **8.8** or **10.9**, determined by ISO 898-1;
- reduced-loadability property-class **symbol/designation**: **08.8** or **010.9**;
- structural reason: the head/socket geometry does not support the normal full-size tensile load associated with the threaded portion, and the ISO 7380-2 scope states an assumed head loadability of 80% of that in the thread. citeturn393503view0turn683282search3

The leading zero therefore should **not** be parsed by PARTS as a different ISO 898-1 material-strength class. It is a reduced-loadability identifier attached to this product family. This distinction is materially important for labels: a PARTS label can display `08.8` as the standard-required reduced-loadability symbol while retaining `8.8` internally as the underlying mechanical class. citeturn393503view0

**Earlier edition comparison.** ISO 7380-2:2022 cancels ISO 7380-2:2011. The 2022 foreword identifies changed thread-length treatment for M16, dimensional refinements, recalculated tensile values and a new marking/labelling clause; it does not announce addition of class 12.9. Historical 2011 material available through standards catalogues likewise describes reduced loadability and the same product range. **Evidence C.** citeturn393503view0turn216603search4

**Inspection limitation.** The legitimate iTeh/ISO preview exposed the normative scope, Figure 1 and Table 1 but terminated before normative Tables 2–4. I therefore did **not** elevate the reconstructed/indexed Table 3 to class A even though its contents are highly consistent across sources. Confidence in the conclusion is **97%**; confidence in the evidence class being below A/B is **100%**.

### ASME B1.1-2024 — UNR external root geometry

**Exact document and applicability.** ASME B1.1-2024, issued 28 June 2024, *Unified Inch Screw Threads (UN, UNR, and UNJ Thread Forms)*, revised ASME B1.1-2019. The ASME-hosted front matter states that the 2024 edition becomes effective **one year after issuance**, i.e. 28 June 2025. Its contents locate the basic UN/UNR profile in Figure 2, UNR Class 1A/2A disposition in Figure 7, UNR Class 3A in Figure 8, standard external limits in Table 2A, calculation constants in Table 5, and formulas in section 10. **Evidence A for publication/effective-date and document structure; inspected.** citeturn956767view0  
Direct source: [ASME public PDF](https://www.asme.org/wwwasmeorg/media/codes-standards/find-codes/c-t_b1_1_2024.pdf)

The 2024 revision record expressly says that the **UNR maximum minor diameter in Table 2A, column 13** was changed because the \(2h_s\) constant changed from:

\[
1.19078493P \rightarrow 1.22686932P
\]

and that section 10 changed:

\[
h_s:\quad 0.59539247P \rightarrow 0.61343466P
\]

\[
2h_s:\quad 1.19078493P \rightarrow 1.22686932P.
\]

The same revision record says three notes pertaining to UNR in Figure 8 were revised for explanation/clarification. **Evidence C; directly inspected/indexed from the 2024 standard's revision material.** citeturn817239search5turn817239search6

ASME B1.30-2024 is especially probative because its own revision record says its UNR \(h_s\) and \(2h_s\) constants were changed **for consistency with ASME B1.1-2024** and describes the new values as **corrected values**. That supports interpreting the B1.1 change as correction of calculation geometry/constants rather than an intentional new UNR thread series. **Evidence C.** citeturn817239search7

The practical 2024 reference equations reported by an engineering calculator explicitly keyed to ASME B1.1-2024 are:

\[
d_{3,\max}^{UNR}=D-1.22686932P-e_s
\]

and, for UN,

\[
d_{1,\max}^{UN}=D-1.08253175P-e_s.
\]

The same source reports a UNR minimum root radius of approximately \(0.10825318P\), whereas UN external roots may be flat or rounded and UNJ uses the larger controlled-radius regime. These are **Evidence D**, because I could not inspect the normative 2024 §8.3.1/Figure 8 pages from an ASME-hosted public copy. citeturn817239search2

The **scope of the coefficient correction is therefore narrower than “replace all Unified thread root geometry”**. The 2024 revision statement specifically links \(2h_s\) to the **UNR external maximum minor-diameter calculation** in Table 2A and changes section 10's UNR constants. There is no evidence in the revision record that the ordinary UN basic truncated profile was redefined. The ASME table of contents continues to distinguish a common UN/UNR basic profile (Figure 2) from the separate UNR tolerance/root-disposition figures. citeturn817239search6turn956767view0

A geometric cross-check gives:

\[
H=\frac{\sqrt3}{2}P,
\qquad
\frac{17H}{24}=0.61343466P,
\]

so the corrected \(h_s\) numerically equals \(17H/24\); diametrically this becomes \(17H/12=1.22686932P\). This is **Evidence E only**. It establishes mathematical consistency, not the normative reason for the ASME change.

The old 2019 coefficient must therefore remain attached to a **2019-edition profile** wherever PARTS deliberately represents that edition. A 2024 implementation can use 1.22686932P for the 2024 UNR maximum-reference-root calculation, but automatically rewriting historical 2019 drawings would erase the edition difference that ASME itself documents. citeturn817239search5turn817239search7

The available evidence is insufficient to class the following as A: whether every Figure 8 radius note is word-for-word unchanged in substance; the exact current maximum-radius treatment for every UNR class; and every table-cell effect beyond the explicitly identified Table 2A column 13 changes. These remain targeted residual-access items below.

ASME also demonstrates why edition-specific references matter in real engineering ecosystems: US federal regulations updated in 2024 still identify **ASME B1.1-2003 (reaffirmed 2008)** for specified incorporated-by-reference applications. That is not a fastener-product-standard rule, but it is primary evidence that an older B1.1 edition can remain legally or contractually operative despite a newer edition existing. citeturn425885search3turn425885search10

**Confidence: 94%.** The coefficient change and its Table 2A effect are firmly established. Confidence is lower on the unchanged radius limits because the critical 2024 normative Figure 8/§8 pages were not publicly inspectable during this research.

### ISO 68-1:2023 — basic and design metric profiles

**Exact document.** ISO 68-1:2023, second edition, October 2023, *ISO general purpose screw threads — Basic and design profiles — Part 1: Metric screw threads*. ISO states that this edition specifies both basic and design profiles for ISO general-purpose metric fastening screw threads. **Evidence A.** citeturn944208search0  
Direct source: [ISO catalogue/preview](https://www.iso.org/standard/85107.html)

In the inspected ISO-origin preview, the symbol definitions are explicit:

- \(d_1\): minor diameter of external thread **on the basic profile**;
- \(d_3\): minor diameter of external thread **on the design profile**;
- \(h_3\): thread height of external thread on the design profile;
- \(R\): full root radius of external thread on the design profile;
- \(R_1\): radius on the root corners of the external thread on the design profile. **Evidence A; inspected.** citeturn944208search2

Clause 5 gives the fundamental/basic-profile constants:

\[
H=\frac{\sqrt3}{2}P=0.866025404P,
\]

\[
H_1=\frac{5H}{8}=0.541265877P,
\]

\[
\frac{3H}{8}=0.324759526P,\qquad
\frac{H}{4}=0.216506351P,\qquad
\frac{H}{8}=0.108253175P.
\]

The basic profile is common to internal and external threads. **Evidence A.** citeturn944208search2

For Clause 6, an ISO-68-1-specific technical explanation by Bolt Science and a 2026 scholarly publication both report the new external design-profile relationships as:

\[
h_3=\frac{17H}{24}=0.613434661P,
\]

\[
R=\frac{H}{6}\approx0.14434P.
\]

They describe two external-root types: a **fully rounded** root using \(R\), and a **partially rounded** root using corner radii \(R_1\), with the default minimum \(R_1\) of **0.125P** unless another relevant product specification defines otherwise. These are **Evidence D**. citeturn944208search3turn944208search7

A publicly accessible Chinese national standard text based on ISO 68-1:2023 gives the same formulas and Clause 6 structure: fully rounded \(R=H/6\); partially rounded root with two \(R_1\) arcs tangent to flank and root flat; \(R_1\) specified by the relevant product document and otherwise not less than 0.125P. Importantly, that Chinese standard declares itself a **modified adoption**, so it is corroborative but **cannot be evidence B for literal ISO identity**. citeturn944208search4

The distinction between basic and design-root diameters is therefore substantive:

\[
d_1=d-2H_1
      =d-1.08253175P
\]

for the external **basic-profile** minor diameter, whereas

\[
d_3=d-2h_3
      =d-1.22686932P
\]

for the external **design-profile** root diameter. The latter is a geometric design-profile quantity, not interchangeable with \(d_1\). The numerical derivation here is **Evidence E**; the symbol distinction itself is **A**. citeturn944208search2

Likewise, \(R=H/6\) should not be represented by PARTS as “the one compulsory manufactured root radius for every metric screw”. Clause 6's design system includes a partially rounded \(R_1\) form; the tolerance/acceptance system belongs elsewhere. BSI's current ISO 965-1 description expressly identifies ISO 965-1 as the tolerance system for metric threads whose basic/design profiles are in accordance with ISO 68-1. citeturn944208search3turn954789search1

The ISO French corrected version is also relevant: ISO records a 2024 correction associated with this edition, and the published correction information identifies an erroneous “internal threads” reference in Clause 6 being changed to “external threads”. This cautions against relying on an uncorrected French rendering for the root-profile sentence. **Evidence C.** citeturn944208search0

**Confidence: 95%.** The symbols and basic-profile geometry are directly verified. The Clause 6 numerical design-root relationships are exceptionally well corroborated, but the legitimate public ISO/identical-national preview available in this search did not render the complete Clause 6 figure/text, so \(R_1\)'s exact ISO wording remains below class A/B.

### ISO 7380-1:2022 — thread-length staircase

The ISO-origin preview directly shows Figure 1 and its notes. For partially threaded screws it defines:

\[
l_{g,\max}=l_{\mathrm{nom}}-b,
\]

\[
l_{s,\min}=l_{g,\max}-5P,
\]

and gives **incomplete thread \(u\le2P\)**. **Evidence A; inspected.** citeturn843569view0  
Direct source: [ISO-origin public preview PDF](https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf)

The same 2022 preview's foreword says the reference thread length \(b\) for partially threaded M16 was increased to **3d**, and that the smallest and greatest standard lengths in Table 2 were amended. **Evidence C.** citeturn843569view0

The Table 2 reproduction gives reference thread lengths:

| Thread | M3 | M4 | M5 | M6 | M8 | M10 | M12 | M16 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| \(b\), ref. mm | 18 | 20 | 22 | 24 | 28 | 32 | 36 | 48 |

and the rendered staircase/extracted numerical rows support these full-to-partial transitions:

| Thread | Last standard nominal length in fully threaded region | First standard nominal length in partially threaded region | Evidence |
|---|---:|---:|---|
| M3 | 20 mm | 25 mm | D |
| M4 | 25 mm | 30 mm | D |
| M5 | 25 mm | 30 mm | D |
| M6 | 30 mm | 35 mm | D |
| M8 | 35 mm | 40 mm | D |
| M10 | 40 mm | 45 mm | D |
| M12 | 50 mm | 55 mm | D |
| M16 | 65 mm | 70 mm | D |

The row values are internally consistent with the Figure 1 equations above; for example, at M4 × 30, \(b=20\), \(P=0.7\), giving \(l_{g,\max}=10\) mm and \(l_{s,\min}=6.5\) mm, matching the reproduced Table 2 values. That calculation is **Evidence E** and is a useful check against text-extraction column drift. citeturn413977search2

The user's M4/M5 transition hypothesis is therefore supported. The **3P hypothesis needs refinement**: Table 2's note says that **fully threaded screws are threaded to the head within 3P**. Figure 1 separately specifies the partially threaded screw's incomplete thread as **\(u\le2P\)**. These are not the same requirement and should not share one PARTS parameter. citeturn843569view0turn413977search2

Table 2 also states that, as an option, **fully threaded screws may be agreed between purchaser and supplier** for lengths represented as partially threaded by the standard programme. This means PARTS should not turn the staircase into an absolute assertion that a longer screw “cannot be fully threaded”; it is the standard form unless the permitted agreement option is exercised. citeturn413977search2

A rendered screenshot of the legitimate ISO-origin preview was successfully inspected for Table 1, but repeated attempts to render the next PDF page containing Table 2 failed at the web-PDF layer. The staircase therefore remains **D rather than A** in this report even though the numerical mapping is high confidence. citeturn101417view0

**Confidence: 96%.** The M4/M5 boundary and the distinction between \(u\le2P\) and “within 3P” are particularly strong.

### ASME B18.16.6 — Style NU 1/4-in nylon-insert locknut

The correct current ASME product is **ASME B18.16.6-2017 (R2022), Prevailing Torque Locknuts (Inch Series)**. ASME's own product page explicitly lists nylon-insert style **NU** for nominal sizes **1/4 in. through 3 in.**, and says the 2017 standard has been reaffirmed in 2022 and placed on stabilised maintenance. **Evidence A for identifier/scope/status.** citeturn973972search0  
Direct source: [ASME B18.16.6 product page](https://www.asme.org/codes-standards/find-codes-standards/b18-16-6-prevailing-torque-locknuts/2017/pdf)

A publicly accessible rendered reproduction of the ASME document was inspected at **Table 5, “Style NU Nylon Insert Locknut Dimensions”**. The 1/4-in. row is:

| Quantity | ASME symbol/description | 1/4-in. Style NU limit |
|---|---|---:|
| Nominal diameter | — | 0.2500 in. |
| Width across flats | \(A_{\max}\) | **0.506 in.** |
| Width across flats | \(A_{\min}\) | **0.489 in.** |
| Minimum width across corners | \(B_{\min}\) | **0.556 in.** |
| Thickness / overall axial nut dimension | \(C_{\max}\) | **0.390 in.** |
| Thickness / overall axial nut dimension | \(C_{\min}\) | **0.360 in.** |
| Minimum hex height | \(D_{\min}\) | **0.290 in.** |
| Max bearing-surface runout with thread P.D. | FIM | **0.010 in.** |

**Evidence A with provenance caveat: the normative ASME page itself was inspected, but the public host is a third-party standards preview rather than ASME's server.** citeturn279161view0  
Direct source: [public rendered document](https://previewnorm.com/asme/ASME%20B18.16.6%202017.pdf)

ASME calls \(D\) **minimum hex height**; “wrenching height” is a reasonable engineering interpretation but should not replace the standard's field name in PARTS. Likewise, Table 5's \(C\) is labelled **Thickness**, so a PARTS schema should use `nut_thickness` or `overall_nut_height` only if its terminology layer makes the mapping explicit. citeturn279161view0

A useful source of apparent discrepancies is style confusion. The same B18.16.6 document contains multiple nylon-insert forms—NE, NTE, NU, NTU, NM, NTM and flange forms—and their 1/4-in. dimensions are materially different. For example, Table 4 NTE gives a 1/4-in. width-across-flats maximum of 0.439 in., not the NU value of 0.506 in. A generic “nylon insert locknut” web table can therefore be perfectly accurate for another style yet wrong for an NU lookup. citeturn279161view0

The 2014 edition's publicly indexed Table 5 shows the same 1/4-in. NU limits, including 0.506/0.489 across flats and 0.390/0.360 thickness, which provides useful historical corroboration rather than a conflicting edition result. citeturn973972search1

**Confidence: 99%.**

## National adoption register

The adoption search deliberately distinguished explicit identity statements from title similarity. The most useful findings are below.

| International standard | National/regional publication | Relationship found | Public evidence | Assessment |
|---|---|---|---|---|
| ISO 7380-2:2022 | **EN ISO 7380-2:2023 / SIST EN ISO 7380-2:2023** | CEN endorsement notice says the text of ISO 7380-2:2022 was approved **without modification**; SIST states its national standard is identical to EN ISO 7380-2:2023. | citeturn393503view1 | **IDT chain established.** Suitable for B evidence if the relevant normative page is inspected. |
| ISO 7380-2:2022 | **BS EN ISO 7380-2:2023** | BSI identifies the UK implementation as identical to ISO 7380-2:2022/EN adoption. | citeturn107036search0 | **IDT.** |
| ISO 7380-2:2022 | **DIN EN ISO 7380-2:2023-04** | German designation explicitly references ISO 7380-2:2022 via EN ISO 7380-2:2023. | citeturn107036search17 | European endorsement strongly supports identical ISO text; no modified technical content found. |
| ISO 7380-2:2022 | **NF EN ISO 7380-2:2023** | AFNOR catalogue links international parent ISO 7380-2:2022 and EN ISO 7380-2:2023. | citeturn107036search5 | EN adoption; no modification evidence found. |
| ISO 7380-2:2022 | **UNE-EN ISO 7380-2:2023** | Spanish national publication explicitly references ISO 7380-2:2022. | citeturn107036search36 | EN adoption; no modification evidence found. |
| ISO 7380-2:2022 | **UNI EN ISO 7380-2:2023** | Italian national adoption in force. | citeturn107036search4 | EN adoption; no modification evidence found. |
| ISO 7380-1:2022 | **EN ISO 7380-1:2023 / SIST EN ISO 7380-1:2023** | Public national material identifies the ISO 2022 text through the EN implementation. | citeturn413977search1 | EN/ISO adoption; full Table 2 was not exposed by the national preview used here. |
| ISO 68-1:2023 | **BS ISO 68-1:2023** | BSI explicitly states **Identical to ISO 68-1**. | citeturn954789search0 | **IDT.** Potential B source if authorised access exposes Clause 6. |
| ISO 68-1:2023 | **DIN ISO 68-1:2024-09** | German publication identifies ISO 68-1:2023 and provides a national-language implementation. | citeturn814490search2 | No technical modification found in public metadata, but I did not obtain an explicit “IDT” declaration equivalent to BSI's. |
| ISO 68-1:2023 | **GB/T 192** current revision based on ISO 68-1:2023 | Chinese text explicitly says **modified adoption** and identifies technical differences. | citeturn944208search4 | **MOD — not acceptable as B evidence for disputed ISO wording.** Useful only as corroboration. |

No Australian **AS ISO / AS/NZS ISO** adoption of these three exact ISO standards was located in the public Standards Australia catalogue searches. Standards Australia does distribute ISO publications through its store, but distribution of an ISO document is not the same thing as an Australian national adoption. citeturn954789search2turn954789search3

Searches also covered JIS, KS, GOST/GOST R, Indian IS, Estonian EVS and Scandinavian catalogue variants. Public catalogue hits existed for several EN implementations, but none supplied a more useful open normative rendering of the disputed tables than the sources above. Lack of a hit is **not evidence that no adoption exists**; it means no sufficiently authoritative, publicly inspectable adoption was established during this investigation.

## Conflicting evidence and edition effects

The most important apparent contradiction is **ISO 7380 Part 1 versus Part 2**. Part 1:2022 includes steel 12.9/12.9 and stainless categories, while Part 2:2022 is scoped to steel and its reproduced requirements table lists only 8.8 and 10.9. Using Part 1's richer material table to populate Part 2 would therefore be an unsafe cross-standard substitution. citeturn843569view0turn683282search3

For ISO 7380-1, the phrase “3P incomplete thread” is a likely source of implementation error. The standard separates **\(u\le2P\)**, the incomplete-thread length shown on the partially threaded Figure 1, from the Table 2 statement that a **fully threaded** screw reaches the head to within 3P. A parser or drawing generator that converts both into one `incomplete_thread_allowance = 3P` field would be technically wrong. citeturn843569view0turn413977search2

For ASME B1.1, the 2019-to-2024 change is not evidence that every earlier UNR drawing was “wrong” for its referenced edition. The 2024 foreword changes the calculation constants and Table 2A values; ASME B1.30-2024 characterises them as corrections, but an engineering record explicitly built to B1.1-2019 should still retain its edition-specific dimensional basis unless the governing specification is revised. citeturn817239search5turn817239search7

There is also a conceptual difference between the **UN basic profile**, the **UNR rounded-root external form**, and **UNJ**. The current B1.1 document keeps separate figures and tables for these forms, and authoritative engineering calculations report that UNR is external-only with a rounded root, whereas UN can use the ordinary truncated/basic root treatment and UNJ has a distinctly controlled larger root-radius scheme. PARTS should therefore never infer `UNR` merely because a rendered UN illustration happens to show a cosmetic rounded root. citeturn956767view0turn817239search2

For ISO 68-1, several web pages casually call \(d_3\) a “basic minor diameter”. The 2023 ISO symbol list does not: it explicitly reserves \(d_1\) for the external basic profile and \(d_3\) for the external **design** profile. That distinction should take precedence over secondary terminology. citeturn944208search2

Finally, ASME B18.16.6 dimension discrepancies largely disappear once the locknut **style** is fixed. NU, NTE and other forms are separate tables. A 1/4-in. value around 0.44–0.50 in. cannot be reconciled simply by taking a majority of web tables; the table/style identifier must be resolved first. citeturn279161view0

## Implementation implications for PARTS

The following changes have enough support for implementation in a technically representative identification system:

- **ISO 7380-2:2022:** constrain the standard's listed steel property classes to **8.8 and 10.9** and represent reduced-loadability symbols as **08.8 and 010.9**. Do not expose 12.9 as a normal Part 2:2022 choice. Keep a separate underlying class field so `08.8` is not treated as a numerical property class in strength calculations. Confidence **97%**. citeturn393503view0turn683282search3
- **ISO 7380-1:2022:** implement distinct fields for `partial_thread_incomplete_u_max = 2P` and `fully_threaded_head_gap_max = 3P`; implement the M4/M5 25→30 mm transition and, if the complete staircase is used, retain source/edition metadata because the staircase was not directly rendered from a legitimate primary preview in this investigation. Confidence **96%**. citeturn843569view0turn413977search2
- **ASME B18.16.6:** use the Table 5 Style NU 1/4-in. row exactly as listed above. The `D=0.290 in.` field should be labelled **minimum hex height**, not silently renamed as a bilateral wrenching-height dimension. Confidence **99%**. citeturn279161view0
- **ASME B1.1:** store B1.1 root-profile coefficients against an **edition key**. For a 2024 UNR calculation, \(h_s=0.61343466P\) and \(2h_s=1.22686932P\) are sufficiently supported; preserve the 2019 constants for an explicitly 2019 profile rather than performing a database-wide overwrite. Confidence **94%**. citeturn817239search5turn817239search7
- **ISO 68-1:** distinguish `d1_basic_external_minor` from `d3_design_external_minor`; a fully rounded illustrative design root may use \(h_3=17H/24\) and \(R=H/6\), while the partially rounded \(R_1\) form must remain representable. Do not use ISO 68-1 geometry alone to assert conformity of an actual manufactured root. Confidence **95%**. citeturn944208search2turn944208search3

For PARTS illustrations, a useful data model is therefore `standard_id + edition + product_part + profile_variant + evidence_class`. That prevents three recurring failure modes exposed by this research: borrowing Part 1 properties for Part 2; applying current B1.1 coefficients to a historical drawing; and converting an ISO 68-1 design profile into an unintended production acceptance limit.

Because PARTS is an identification/illustration system rather than a conformity system, numerical tolerance limits should only be used where the relevant product/thread tolerance standard has actually been incorporated. ISO 68-1 defines profile geometry; ISO 965 provides the metric tolerance system. Similarly, an ASME B1.1 reference root/minor diameter does not necessarily make the minor diameter an independently inspectable product limit in every thread class. citeturn954789search1turn817239search2

## Residual access requirements and research limitations

The remaining uncertainty is narrow enough that an engineer with authorised standards access can resolve it without rereading whole standards:

| Needed inspection | Exact target | Question it resolves | Current evidence |
|---|---|---|---|
| **ISO 7380-2:2022** | Clause 5, **Table 3**, page 6; then Clause 7, page 7 | Directly confirm property classes 8.8/10.9, symbols 08.8/010.9, all footnotes/exceptions, and designation wording; establish class A rather than D. | U for direct Table 3 inspection; conclusion itself 97% |
| **BS EN ISO 7380-2:2023 or SIST EN ISO 7380-2:2023** | Identical adopted ISO text, page corresponding to ISO p.6, **Table 3** | Alternative route to class B evidence for the same property-class question. Identity of the adoption is already established. | B identity established; table not exposed citeturn393503view1 |
| **ASME B1.1-2024** | §2 UNR profile clauses; **Figure 8 p.9 and all three UNR notes**; **Table 2A column 13 pp.18–46**; §8.3.1 around p.119; §10 paras **(f)** and **(r)** around p.124; Table 5 p.106 | Confirm exact 2024 min/max UNR radius language, class applicability, root-contour restrictions, status of reference minor diameters, and every equation affected by corrected \(h_s\). | Coefficient change C; radius details D/U |
| **ASME B1.1-2019** | Same Figure 8, Table 2A, §8 and §10 locations | Create an authoritative before/after diff instead of inferring all consequences from the 2024 foreword. | Historical coefficients established; detailed diff incomplete |
| **ISO 68-1:2023** | **Clause 6, page 3**, including complete external design-profile figure(s), Table 2 and notes | Confirm exact ISO wording for full versus partial rounded root and \(R_{1,\min}\), including any conditional product-standard wording. | A for symbols/basic profile; D/MOD for Clause 6 details |
| **BS ISO 68-1:2023** | Clause 6, identical national adoption | Provides a class B route if the ISO copy is unavailable. BSI already declares the adoption identical. | Identity A/B basis established citeturn954789search0 |
| **ISO 7380-1:2022** | **Table 2, page 5**, rendered page including stepped bold boundaries and notes a–c | Confirm every staircase boundary visually and eliminate risk from column loss in extracted text. | Numerical boundaries D/E; Figure 1 A |
| **ASME B18.16.6-2017 (R2022)** | Table 5, Style NU, page 5 from an ASME-authorised copy | Removes the only provenance caveat associated with the public third-party rendered copy. | Content already 99% verified |

Unsuccessful or non-decisive searches included public Standards Australia queries for direct AS/AS-NZS adoptions of the target ISO documents; national catalogue searches that exposed only metadata rather than the required pages; multiple attempts to render ISO 7380-1 Table 2 through the web PDF renderer, which failed after Table 1 despite the PDF being otherwise readable; and searches for a publicly accessible ASME B1.1-2024 normative Figure 8/§10 copy that did not require authentication or purchase. None of those failures was filled by inventing a table value or silently substituting another edition. citeturn954789search2turn101417view0turn956767view0

Overall confidence in the report is **96%**. The high-confidence portions are the ASME B18.16.6 NU dimensions, the 7380-1 distinction between 2P and 3P, the B1.1-2024 coefficient correction, and the ISO 68-1 \(d_1/d_3\) distinction. The principal remaining gap is not contradictory engineering evidence but **direct authorised viewing of a handful of normative pages**, especially ISO 7380-2 Table 3, ISO 7380-1 Table 2, ISO 68-1 Clause 6 and ASME B1.1-2024 Figure 8/§8/§10.