# Typed-rendering raster baselines

These PNGs capture the pre-refactor renderer before the typed rendering path
was changed. Each source job was rendered with the bundled Arimo Bold font and
then rasterised with `pdftoppm` at 72 DPI, first page only, using PNG output.

| Baseline | Source | Dimensions |
|---|---|---:|
| `capacitor.png` | `config/capacitors_config.json` | 596 x 842 |
| `diode.png` | `config/diodes_config.json` | 596 x 842 |
| `transistor.png` | `config/transistors_config.json` | 596 x 842 |
| `integrated_circuit.png` | temporary `.docs/ic-baseline.json` | 596 x 842 |
| `resistor.png` | `config/resistors_e12_config.json` | 596 x 842 |

Comparisons use exact PNG dimensions and pixel bytes after rendering with the
same rasteriser and DPI. The IC source is intentionally internal because no
shipped job currently contains an integrated-circuit label.
