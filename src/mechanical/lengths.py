"""Exact fastener lengths in millimetres or inches (mechanical-fasteners §17.2).

Millimetres are canonical. An inch input (``1/2 in``, ``1 1/4 in``,
``0.75 in``, ``1/2″``) converts exactly with 1 in = 25.4 mm. Because
25.4 = 127/5, an inch fraction has a terminating millimetre value whenever
its denominator has no prime factor other than 2 and 5 (every binary
fraction does); any other value (``1/3 in``) has no exact millimetre value
and is rejected rather than rounded.

Display (``inch_text``) recovers the exact inch value of a millimetre
quantity and writes a binary fraction (``1/2″``, ``1 1/4″``) only when it is
exactly that fraction; otherwise it writes a decimal inch value rounded to
four places for display (30 mm prints 1.1811″). Nothing is approximated to a
convenient fraction.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, localcontext
from enum import Enum
from fractions import Fraction

from src.core.units import MM_PER_INCH


class length_unit_t(Enum):
    MILLIMETRE = "mm"
    INCH = "in"


@dataclass(frozen=True, slots=True)
class length_input_t:
    """A parsed length: exact millimetres and the unit it was written in."""

    millimetres: Decimal
    unit: length_unit_t


_LENGTH = re.compile(
    r"^\s*(?:(?P<mm>\d+(?:\.\d+)?)\s*mm"
    r"|(?P<inch>\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?|\.\d+)\s*(?:in|″|\"))\s*$"
)
# Binary fractions written as fractions; finer values print as decimals.
_MAX_FRACTION_DENOMINATOR = 64
_INCH_DECIMALS = 4


def parse_length(text: str) -> length_input_t:
    """Parse a positive length; raise ``ValueError`` with an example."""
    match = _LENGTH.match(text)
    if match is None:
        raise ValueError(
            "expected a length in mm or inches, e.g. '12 mm', '1/2 in', "
            "'1 1/4 in' or '0.75 in'"
        )
    if match["mm"] is not None:
        value = Decimal(match["mm"])
        unit = length_unit_t.MILLIMETRE
    else:
        inches = _inches(match["inch"])
        value = _exact_millimetres(inches, match["inch"])
        unit = length_unit_t.INCH
    if value <= 0:
        raise ValueError("must be positive")
    return length_input_t(value, unit)


def inch_text(value_mm: float) -> str:
    """``1/2″``, ``1 1/4″``, ``1″`` when exact; otherwise ``0.7874″``.

    A decimal value is shown to at most four places, trailing zeros dropped.
    """
    inches = Fraction(Decimal(repr(value_mm))) / Fraction(MM_PER_INCH)
    whole, rest = divmod(inches, 1)
    if rest == 0:
        return f"{whole}″"
    denominator = rest.denominator
    binary = denominator & (denominator - 1) == 0
    if denominator <= _MAX_FRACTION_DENOMINATOR and binary:
        fraction = f"{rest.numerator}/{denominator}"
        return f"{whole} {fraction}″" if whole else f"{fraction}″"
    quantum = Decimal(1).scaleb(-_INCH_DECIMALS)
    decimal = (Decimal(inches.numerator) / Decimal(inches.denominator)).quantize(
        quantum
    )
    text = format(decimal.normalize(), "f")
    return f"{text}″"


def _inches(raw: str) -> Fraction:
    raw = " ".join(raw.split())
    if "/" not in raw:
        return Fraction(Decimal(raw))
    whole, _, fraction = raw.rpartition(" ")
    numerator, denominator = (int(item) for item in fraction.split("/"))
    if denominator == 0:
        raise ValueError(f"{raw!r} has a zero denominator")
    if whole and (int(whole) == 0 or not 0 < numerator < denominator):
        raise ValueError(
            f"{raw!r} is not a proper mixed fraction; write "
            f"{Fraction(numerator, denominator) + int(whole)} in"
        )
    return Fraction(numerator, denominator) + int(whole or 0)


def _exact_millimetres(inches: Fraction, raw: str) -> Decimal:
    millimetres = inches * Fraction(MM_PER_INCH)
    denominator = millimetres.denominator
    for factor in (2, 5):
        while denominator % factor == 0:
            denominator //= factor
    if denominator != 1:
        raise ValueError(
            f"{raw} in has no exact millimetre value (1 in = 25.4 mm); "
            "give a binary fraction or a decimal value"
        )
    # Terminating, so exact given enough digits; never the 28-digit default.
    digits = len(str(millimetres.numerator)) + len(str(millimetres.denominator))
    with localcontext() as context:
        context.prec = digits + 4
        return Decimal(millimetres.numerator) / Decimal(millimetres.denominator)
