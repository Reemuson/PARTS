# Schema-v1 quantity contract

The configuration boundary parses quantities as `Decimal` values. Stored electrical quantities do not use binary floating point or implicit unit conversion.

The parser uses the centralised unit definitions in `src/config/models.py`.

| Family | Recognised units |
|---|---|
| Resistance | Ω, kΩ, MΩ |
| Current | A, mA, µA (`uA` alias) |
| Voltage | V, mV, kV |
| Capacitance | F, mF, µF (`uF` alias), nF, pF |
| Power | W, mW |
| Time | s, ms, µs (`us` alias) |
| Frequency | Hz, kHz, MHz |
| Length | mm, nm |
| Angle | ° |
| Temperature | °C (`C` alias) |
| Tolerance | % or a unit from the measured quantity family |

The parser rejects negative electrical quantities, invalid values, and non-finite values.

Temperature range endpoints can be negative. Temperature ranges use the documented `min..max` form.

Scalar fields do not accept ranges. Absolute tolerances must use a unit from the nominal quantity family.