# Schema-v1 quantity contract

The configuration boundary parses quantities as `Decimal` values. Stored electrical quantities do not use binary floating point or implicit unit conversion.

The parser uses the centralised unit definitions in `src/core/units.py`.

| Family | Recognised units |
|---|---|
| Resistance | Ω (`ohm` alias), mΩ, kΩ, MΩ |
| Current | A, mA, µA (`uA` alias) |
| Voltage | V, VAC, VDC, mV, kV |
| Capacitance | F, mF, µF (`uF` alias), nF, pF |
| Power | W, mW |
| Time | s, ms, µs (`us` alias), ns |
| Frequency | Hz, kHz, MHz, GHz |
| Conductance | S, mS, µS |
| Energy | J, mJ, µJ |
| Charge | mC, µC, nC |
| Luminous intensity | mcd |
| Temperature coefficient | ppm/°C, ppm/K |
| Length | mm, nm |
| Angle | ° |
| Temperature | °C (`C` alias) |
| Tolerance | % or a unit from the measured quantity family |

The parser rejects negative electrical quantities, invalid values, and non-finite
values. The gate-source cut-off voltage, the gate threshold voltage and the
temperature coefficient can be negative.

The [field contract](api.md#field-contract) gives the unit category of each field.
A value in another category, a wavelength not in nm, a negative tolerance or gain,
a gain that is not a plain number, and a minimum above its maximum are errors in
strict mode and warnings in compatibility mode.

Temperature range endpoints can be negative. Temperature ranges use the documented `min..max` form.

Scalar fields do not accept ranges. Absolute tolerances must use a unit from the nominal quantity family.

## Inch fastener quantities

Fastener lengths and dimensions accept millimetres or inches (`1/2 in`,
`1 1/4 in`, `0.75 in`, `1/2″`). Millimetres are canonical and an inch value
converts exactly (1 in = 25.4 mm). A quantity is accepted only when its
millimetre equivalent is a terminating decimal: `1/3 in` is rejected, never
rounded. This restriction is current and documented; a general rational
quantity type is not planned for the fastener family. See the
[mechanical contract](mechanical-fasteners.md).
