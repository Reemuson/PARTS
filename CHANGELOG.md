# Changelog

## Unreleased

- Fasteners: selected ASME B18.2.2-2015 hex, jam, heavy hex and machine screw
  nuts, B18.16.6-2017 nylon insert locknuts and B18.21.1-2009 plain washers
  are available with registered styles, dimensional limits and inch labels.
- Fasteners: ASME B18.3-2012 resolves the required thread form and class
  separately from the supplied designation. Drawing-only thread coverage
  cutoffs no longer override explicit coverage.

- Fasteners: ASME B18.3-2012 socket head cap, button head, flat countersunk
  and flat, cone, half dog and cup point set screws and ASME B18.2.1-2010
  hex bolts and hex cap screws (1/4-1/2 in) are added, with standard-defined
  thread coverage, the 82 degree flat head angle, and UNRC/UNRF thread forms.
  Unified UNC/UNF screws now use the UN basic minor diameter instead of the
  UNR design profile (the four imperial example plans change). SAE J429 and
  J995 grades are validated against their 1/4-1 1/2 in size range, so the
  numbered-size imperial gallery examples no longer carry a grade. Editions
  B18.3-2026 and B18.2.1-2012 (R2021) are not registered.
- Fasteners: illustration scale reductions use 5-point steps with the actual
  scale printed; redundant coverage lines are omitted; hexagon socket set
  screws (ISO 4026, 4027, 4028, 4029 and generic variants) are added.
- Fasteners: metric hexagon nuts are added (ISO 4032 / AS 1112.1, ISO 4033,
  ISO 4035, ISO 7040 and ISO 10511 nylon insert nuts, and generic variants)
  with nut property classes and a face-view-primary illustration.
- Fasteners: metric plain washers are added (ISO 7089, ISO 7090, ISO 7092,
  ISO 7093-1 and generic variants) identified by nominal size, with hardness
  classes and a face-view-primary annulus illustration.

## 0.2.0 — 2026-11-28

Consolidated, screen-verified electrical baseline. Physical print commissioning
(`WP-04b`) is outstanding, so this release makes no physical print acceptance
claim. See the [roadmap](docs/TODO.md).

- Typed schema-v1 jobs with whole-job validation, preflight, immutable render
  plans, and PDF replay.
- Family-owned presentation, symbols, and package illustrations for resistors,
  capacitors, diodes and LEDs, transistors, and thyristors, dispatched through
  `FAMILY_HANDLERS`.
- Typed package catalogue with parametric geometry. Capacitor dimensions are
  printed only when the job specifies them; catalogue defaults remain nominal
  drawing sizes.
- Minimum-only BJT gain is shown as `h_FE ≥ min`.
- Calibration sheets for the four supported layouts, review galleries, and
  deterministic render verification.
- Workshop and example jobs reviewed against supplier data. Open item:
  `RC5490` dielectric and temperature rating are unconfirmed.

The historical renderer remains available at tag `legacy-renderer-baseline`.

## 0.1.1 — 2025-12-27

- Updated the example output PDF.

## 0.1.0 — 2025-12-27

- Initial documented release of the original renderer.
