"""Exact length conversion, PDF point scale and electrical unit spellings."""

import re
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType
from typing import Mapping

MM_PER_INCH = Decimal("25.4")
POINTS_PER_INCH = 72.0
POINTS_PER_MM = POINTS_PER_INCH / float(MM_PER_INCH)
# Largest accepted power of ten of a value, either way. It is far beyond any
# rating, and it bounds the digits that arithmetic and formatting can produce.
MAX_DECIMAL_EXPONENT = 99


@dataclass(frozen=True, slots=True)
class electrical_unit_t:
    category: str
    canonical: str
    exponent: int  # power of ten that converts a magnitude to the base unit


# Every accepted electrical unit spelling. ``exponent`` is relative to the
# unprefixed unit of the category, so magnitudes in one category compare.
ELECTRICAL_UNITS: Mapping[str, electrical_unit_t] = MappingProxyType(
    {
        spelling: electrical_unit_t(category, canonical, exponent)
        for category, rows in {
            "resistance": (
                ("Ω", "Ω", 0),
                ("ohm", "Ω", 0),
                ("kΩ", "kΩ", 3),
                ("mΩ", "mΩ", -3),
                ("MΩ", "MΩ", 6),
            ),
            "current": (
                ("A", "A", 0),
                ("mA", "mA", -3),
                ("µA", "µA", -6),
                ("uA", "µA", -6),
            ),
            "voltage": (
                ("V", "V", 0),
                ("VAC", "VAC", 0),
                ("VDC", "VDC", 0),
                ("mV", "mV", -3),
                ("kV", "kV", 3),
            ),
            "capacitance": (
                ("F", "F", 0),
                ("pF", "pF", -12),
                ("nF", "nF", -9),
                ("µF", "µF", -6),
                ("uF", "µF", -6),
                ("mF", "mF", -3),
            ),
            "power": (("W", "W", 0), ("mW", "mW", -3)),
            "time": (
                ("s", "s", 0),
                ("ms", "ms", -3),
                ("µs", "µs", -6),
                ("us", "µs", -6),
                ("ns", "ns", -9),
            ),
            "luminous_intensity": (("mcd", "mcd", -3),),
            "frequency": (
                ("Hz", "Hz", 0),
                ("kHz", "kHz", 3),
                ("MHz", "MHz", 6),
                ("GHz", "GHz", 9),
            ),
            "conductance": (
                ("S", "S", 0),
                ("mS", "mS", -3),
                ("µS", "µS", -6),
                ("mA/V", "mA/V", -3),
            ),
            "energy": (("J", "J", 0), ("mJ", "mJ", -3), ("µJ", "µJ", -6)),
            "charge": (("mC", "mC", -3), ("µC", "µC", -6), ("nC", "nC", -9)),
            "length": (("mm", "mm", -3), ("nm", "nm", -9)),
            "angle": (("°", "°", 0),),
            "percent": (("%", "%", 0),),
            "temperature": (("°C", "°C", 0), ("C", "°C", 0)),
            "temperature_coefficient": (
                ("ppm/°C", "ppm/°C", 0),
                ("ppm/K", "ppm/K", 0),
            ),
        }.items()
        for spelling, canonical, exponent in rows
    }
)


def in_base_unit(magnitude: Decimal, unit: str) -> Decimal:
    """Convert to the unprefixed unit of the category, such as kΩ to Ω."""
    return magnitude * Decimal(10) ** ELECTRICAL_UNITS[unit].exponent


def has_usable_exponent(magnitude: Decimal) -> bool:
    return abs(magnitude.adjusted()) <= MAX_DECIMAL_EXPONENT


_EXPONENT_FORM = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)[eE][+-]?\d+")


def is_exponent_form(text: str) -> bool:
    """Whether text is a number with an exponent, however large.

    ``Decimal`` raises ``InvalidOperation`` for an exponent past its own limit,
    and that limit is far lower on a 32-bit build such as Pyodide. Text of this
    form that it refuses is therefore out of range, not malformed.
    """
    return _EXPONENT_FORM.fullmatch(text.strip().replace("_", "")) is not None


def format_decimal(value: Decimal) -> str:
    """Format a decimal in plain digits, without trailing fractional zeros."""
    rendered = format(value, "f")
    return rendered.rstrip("0").rstrip(".") if "." in rendered else rendered
