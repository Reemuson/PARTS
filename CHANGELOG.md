# Changelog

## Unreleased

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
