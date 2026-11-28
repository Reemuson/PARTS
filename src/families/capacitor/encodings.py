"""Reference capacitance codes (IEC 60062:2016 and EIA-198).

These are calculated *references*, never a claim about what is printed on a
part; an actual printed marking comes only from ``spec.marking``.

- 10 pF and above: three-digit pF code, two significant digits plus a power of
  ten from 0 to 6 (``100`` = 10 pF, ``104`` = 100 nF, ``226`` = 22 µF).
- Below 10 pF: IEC 60062 RKM code with ``p`` as the decimal point (``1p0``,
  ``4p7``, ``p47``).
- Tolerance letter appended when the stated tolerance maps exactly: below
  10 pF, absolute B ±0.1 pF, C ±0.25 pF, D ±0.5 pF, F ±1 pF; from 10 pF,
  relative F ±1 %, G ±2 %, J ±5 %, K ±10 %, M ±20 %.
"""

from __future__ import annotations

from decimal import Decimal

from src.families.models import quantity_t

_PICOFARADS = {
    "pF": Decimal("1"),
    "nF": Decimal("1000"),
    "µF": Decimal("1000000"),
    "uF": Decimal("1000000"),
    "mF": Decimal("1000000000"),
    "F": Decimal("1000000000000"),
}
_ABSOLUTE_LETTERS = {
    Decimal("0.1"): "B",
    Decimal("0.25"): "C",
    Decimal("0.5"): "D",
    Decimal("1"): "F",
}
_RELATIVE_LETTERS = {
    Decimal("1"): "F",
    Decimal("2"): "G",
    Decimal("5"): "J",
    Decimal("10"): "K",
    Decimal("20"): "M",
}


def picofarads(value: quantity_t) -> Decimal | None:
    factor = _PICOFARADS.get(value.unit)
    return None if factor is None else value.magnitude * factor


def capacitance_code(
    capacitance: quantity_t, tolerance: quantity_t | None, *, compact_pf: bool = False
) -> str | None:
    """Return an exact code, optionally using literal pF below 10 pF."""
    pf = picofarads(capacitance)
    if pf is None or not pf.is_finite() or pf <= 0:
        return None
    value = _value_code(pf)
    if value is None:
        return None
    if compact_pf and pf < 10:
        value = format(pf.normalize(), "f")
    return value + _tolerance_letter(pf, tolerance)


def _value_code(pf: Decimal) -> str | None:
    if pf >= 10:
        for power in range(0, 7):
            scaled = pf / (Decimal(10) ** power)
            if scaled == scaled.to_integral_value() and 10 <= scaled <= 99:
                return f"{int(scaled)}{power}"
        return None
    whole = int(pf)
    fraction = pf - whole
    digits = format(fraction.normalize(), "f").split(".")[-1] if fraction else "0"
    if len(digits) > 2:
        return None
    return f"{whole if whole else ''}p{digits}"


def _tolerance_letter(capacitance_pf: Decimal, tolerance: quantity_t | None) -> str:
    if tolerance is None:
        return ""
    if capacitance_pf >= 10:
        return (
            _RELATIVE_LETTERS.get(tolerance.magnitude, "")
            if tolerance.unit == "%"
            else ""
        )
    pf = picofarads(tolerance)
    return "" if pf is None else _ABSOLUTE_LETTERS.get(pf, "")
