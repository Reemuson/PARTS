# Shipped data validation record (DATA-001)

Revised: 27 November 2026 (WP-02d)

This file records each shipped part checked against a manufacturer
datasheet: what was corrected, what was confirmed, and what could not be
verified. It covers `config/workshop/` and `config/examples/`. The frozen
copies under `tests/fixtures/jobs/` are test inputs and are not corrected
here.

## Corrected

| Part | Job | Correction | Source |
|---|---|---|---|
| SM4004 | workshop/diodes, examples | DO-214-AC → MELF DO-213-AB; subtype standard rectifier | Diotec SM4001–SM4007 (MELF, standard recovery) |
| SM5819 | workshop/diodes | DO-214-AC → MELF DO-213-AB | Diotec SM5817–SM5819 |
| BY229, MBR735 | workshop/diodes, examples | TO-220-AB → TO-220-AC (two leads; 1 K, 2 A, tab K) | onsemi MBR735 (Case 221B Style 1) |
| 2N3055A, MJ2955, MJ15003, MJ10012, 2N3773 | workshop/transistors, examples | TO-3 pinout re-keyed to pins `1` B, `2` E, `case` C | onsemi CASE 1-07 Style 1 |
| C106D | examples | TO-220-AB → TO-225-AA; pinout 1 K, 2 A, 3 G | Littelfuse/onsemi C106 (TO-225AA Style 2) |
| BT136-600E, C106D | examples | MOSFET fields replaced by V_DRM, I_T(RMS), I_GT | NXP/WeEn BT136; Littelfuse C106 |
| SMBJ58CA | examples | unidirectional → bidirectional (`CA` suffix); 58 V is stand-off V_WM | Littelfuse SMBJ naming |
| SMBJ24A | examples | 24 V is stand-off V_WM, not V_R | Littelfuse SMBJ |
| BPW34 | examples | TO-18 package removed; the real package (plastic 2-pin DIL) has no definition | Vishay BPW34 |
| P4KE6.8 | workshop/diodes | V_BR 6.1–7.4 V → 6.12–7.48 V (same in Vishay and Littelfuse tables) | Vishay, Littelfuse P4KE |
| Y5V parts | workshop/capacitors | dielectric `Y5 V` → `Y5V` (EIA class 2 code; −30…+85 °C) | EIA-198 |

## Confirmed

- TO-92/TO-126/TO-220/TO-247/TO-264 transistor pinouts in
  `workshop/transistors` (C-B-E, E-C-B, B-C-E as shipped).
- MBR20100CT TO-220AB A1-K-A2 with tab K; SM5822 SMC (DO-214-AB).
- BCX56 SOT-89 1 E, 2 C, 3 B (Nexperia); 2N7002 SOT-23 1 G, 2 S, 3 D;
  BAT54 SOT-23 1 A, 2 n.c., 3 K (coverage example).

## Not verifiable without owner input

These depend on the manufacturer or exact grade of the physical stock and
are left as shipped:

| Part | Issue |
|---|---|
| P4KE6.8, P4KE15, P4KE16 | Ratings differ by maker (e.g. P4KE6.8 V_WM 5.5 V Vishay vs 5.8 V Littelfuse; I_PP 37–39 A). Data follows Vishay-style values. |
| P4KE15AC, P4KE16AC, P4KE400AC | `…AC` is not a standard suffix (Littelfuse/Vishay use `C` for 10 % and `CA` for 5 % bidirectional). The values match the 10 % `C` grade. P4KE400AC lists V_WM 12.9 V, which cannot be right for a 400 V part. |
| 1.5KE15, 1.5KE16, 1.5KE16CA | Values match the 5 % `A` grade (for example 1.5KE16: V_BR 15.2–16.8 V), but the part numbers are the 10 % grade. Either the label or the values are wrong. |
| SM4934 | Package not confirmed from a datasheet; left DO-214-AC. |
| 1N4148 (DO-213-AB) | A MELF 1N4148 is usually sold as LL4148 in MiniMELF (DO-213AC); the part number or package needs confirming. |
| BB112 | Package (DO-204-AH glass) not confirmed. |
| BAV99 | A dual series diode in SOT-23; the label shows a single-diode symbol. A dual-diode symbol is not implemented. |
| Capacitor parametric dimensions | Default radial-can, box and axial sizes are typical values, not measured stock. |
