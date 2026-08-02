# Phase 8/9 renderer integration audit

The current plan contains the page layout, cell coordinates, typed presented
content, fitted text sizes, package result, symbol result, drawer reference,
and package annotation. The legacy detailed renderer entry points still consume
legacy component objects and make these decisions themselves:

| Renderer | Remaining draw-time inputs/decisions |
|---|---|
| Diode | title/package text, legacy spec formatting, title/meta/spec sizes and cursor positions, symbol subtype routing, package-string resolution and package box |
| Transistor | the same, plus subtype fallback routing and selector interpretation |
| Capacitor | legacy spec formatting, subtype/dielectric metadata, tolerance tag measurement, symbol subtype routing, package-string resolution |
| Integrated circuit | legacy active-label text and centering decisions |

The existing low-level package API resolves a raw string and passes a mutable
generic parameter dictionary to drawers. Existing symbol routing resolves a
subtype string and uses fallback drawers. A compatibility adapter satisfying
the requested no-resolution/no-generic-dictionary contract cannot call those
interfaces without either changing their interfaces or duplicating their
draw data. Both are explicitly Phase 10 work.

Therefore the detailed renderer migration is intentionally not applied in this
turn. PRE-001 through PRE-007 and the Phase 8 gate remain open until the plan
contains renderer-ready typed drawing instructions and the four per-kind raster
baselines are reviewed.
