# Changelog

## 0.3.0 � 2026-11-30

Mechanical fastener library and workshop label set. The mechanical workshop
labels have not yet been physically printed, so this release makes no physical
print acceptance claim. See the [roadmap](docs/TODO.md).

- Generic metric and Unified inch hardware plus selected ISO, Australian and
  ASME product profiles for screws, bolts, set screws, nuts and plain washers.
- Bounded fastener geometry fitting, structural catalogue checks and a
  committed 100-plan regression baseline.
- Form-specific catalogue rows, consolidated classification rules and
  explicit evidence-backed standard edition defaults.
- Accepted dimension corrections (WP-05j), including corrected ASME Style NU
  1/4-inch nuts, and thread rendering (WP-05k). 36 curated plans changed
  intentionally across nine mechanical jobs and the baseline was regenerated.
- Typed family label ownership and shared validation and formatting boundaries.
- 403-label workshop fastener library in `config/workshop/` (A4 Avery L7144),
  including supplier-identified items and zinc-plated stock. The Core
  Electronics washer is labelled with unspecified zinc plating.
- Current documentation consolidated by subject. See the
  [mechanical contract](docs/mechanical-fasteners.md) and
  [remediation record](docs/wp05g-closeout.md).

Standards evidence gaps and unsupported component families remain documented
backlog items in the [roadmap](docs/TODO.md).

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
