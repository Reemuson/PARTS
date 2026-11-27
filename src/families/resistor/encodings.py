"""Exact, independent resistor band and SMD code calculations."""

from __future__ import annotations

from decimal import Decimal

from src.families.resistor.models import (
    five_band_encoding_t,
    four_band_encoding_t,
    resistor_colour_t,
    resistor_encoding_set_t,
    smd_code_t,
    smd_code_scheme_t,
    unavailable_encoding_t,
)

DIGIT_COLOURS = (
    resistor_colour_t.BLACK,
    resistor_colour_t.BROWN,
    resistor_colour_t.RED,
    resistor_colour_t.ORANGE,
    resistor_colour_t.YELLOW,
    resistor_colour_t.GREEN,
    resistor_colour_t.BLUE,
    resistor_colour_t.VIOLET,
    resistor_colour_t.GREY,
    resistor_colour_t.WHITE,
)
MULTIPLIER_COLOURS = (
    (-2, resistor_colour_t.SILVER),
    (-1, resistor_colour_t.GOLD),
    *tuple((index, colour) for index, colour in enumerate(DIGIT_COLOURS)),
)
TOLERANCE_COLOURS = (
    (Decimal("10"), resistor_colour_t.SILVER),
    (Decimal("5"), resistor_colour_t.GOLD),
    (Decimal("2"), resistor_colour_t.RED),
    (Decimal("1"), resistor_colour_t.BROWN),
    (Decimal("0.5"), resistor_colour_t.GREEN),
    (Decimal("0.25"), resistor_colour_t.BLUE),
    (Decimal("0.1"), resistor_colour_t.VIOLET),
    (Decimal("0.05"), resistor_colour_t.GREY),
)
E96_VALUES = (
    100,
    102,
    105,
    107,
    110,
    113,
    115,
    118,
    121,
    124,
    127,
    130,
    133,
    137,
    140,
    143,
    147,
    150,
    154,
    158,
    162,
    165,
    169,
    174,
    178,
    182,
    187,
    191,
    196,
    200,
    205,
    210,
    215,
    221,
    226,
    232,
    237,
    243,
    249,
    255,
    261,
    267,
    274,
    280,
    287,
    294,
    301,
    309,
    316,
    324,
    332,
    340,
    348,
    357,
    365,
    374,
    383,
    392,
    402,
    412,
    422,
    432,
    442,
    453,
    464,
    475,
    487,
    499,
    511,
    523,
    536,
    549,
    562,
    576,
    590,
    604,
    619,
    634,
    649,
    665,
    681,
    698,
    715,
    732,
    750,
    768,
    787,
    806,
    825,
    845,
    866,
    887,
    909,
    931,
    953,
    976,
)
E96_MULTIPLIERS = (
    (Decimal("0.001"), "Z"),
    (Decimal("0.01"), "Y"),
    (Decimal("0.1"), "R"),
    (Decimal("1"), "A"),
    (Decimal("10"), "B"),
    (Decimal("100"), "C"),
    (Decimal("1000"), "D"),
    (Decimal("10000"), "E"),
    (Decimal("100000"), "F"),
)


def calculate_resistor_encodings(
    resistance_ohms: Decimal, tolerance_percent: Decimal | None
) -> resistor_encoding_set_t:
    if not resistance_ohms.is_finite() or resistance_ohms <= 0:
        unavailable = unavailable_encoding_t("resistance must be finite and positive")
        return resistor_encoding_set_t(
            resistance_ohms,
            unavailable,
            unavailable,
            unavailable,
            unavailable,
            unavailable,
        )
    tolerance = Decimal("5") if tolerance_percent is None else tolerance_percent
    return resistor_encoding_set_t(
        resistance_ohms,
        _bands(resistance_ohms, tolerance, 2),
        _bands(resistance_ohms, tolerance, 3),
        _smd_numeric(
            resistance_ohms,
            2,
            smd_code_scheme_t.THREE_DIGIT,
        ),
        _smd_numeric(
            resistance_ohms,
            3,
            smd_code_scheme_t.FOUR_DIGIT,
        ),
        _eia96(resistance_ohms, tolerance),
    )


def _bands(resistance: Decimal, tolerance: Decimal, digits: int):
    tolerance_colour = _lookup_tolerance(tolerance)
    if tolerance_colour is None:
        return unavailable_encoding_t("tolerance has no standard colour band")
    representation = _exact_significand(resistance, digits, -2, 9)
    if representation is None:
        return unavailable_encoding_t(
            f"resistance has no exact {digits}-digit band encoding"
        )
    significant, multiplier = representation
    colours = tuple(DIGIT_COLOURS[int(character)] for character in str(significant))
    multiplier_colour = dict(MULTIPLIER_COLOURS)[multiplier]
    if digits == 2:
        return four_band_encoding_t(
            (colours[0], colours[1]), multiplier_colour, tolerance_colour
        )
    return five_band_encoding_t(
        (colours[0], colours[1], colours[2]), multiplier_colour, tolerance_colour
    )


def _smd_numeric(
    resistance: Decimal,
    digits: int,
    scheme: smd_code_scheme_t,
):
    representation = _exact_significand(resistance, digits, 0, 9)
    if representation is None:
        return unavailable_encoding_t(
            f"resistance has no exact {digits + 1}-digit SMD code"
        )
    significant, multiplier = representation
    return smd_code_t(f"{significant:0{digits}d}{multiplier}", scheme)


def _eia96(resistance: Decimal, tolerance: Decimal):
    if tolerance > Decimal("1"):
        return unavailable_encoding_t("EIA-96 requires one-percent-or-better tolerance")
    for multiplier, letter in E96_MULTIPLIERS:
        base = resistance / multiplier
        if base == base.to_integral_value() and int(base) in E96_VALUES:
            return smd_code_t(
                f"{E96_VALUES.index(int(base)) + 1:02d}{letter}",
                smd_code_scheme_t.EIA96,
            )
    return unavailable_encoding_t("resistance is not an exact EIA-96 value")


def _exact_significand(
    value: Decimal, digits: int, minimum_power: int, maximum_power: int
):
    lower = 10 ** (digits - 1)
    upper = 10**digits - 1
    for power in range(minimum_power, maximum_power + 1):
        scaled = value / (Decimal(10) ** power)
        if scaled == scaled.to_integral_value() and lower <= scaled <= upper:
            return int(scaled), power
    return None


def _lookup_tolerance(tolerance: Decimal):
    for value, colour in TOLERANCE_COLOURS:
        if tolerance == value:
            return colour
    return None
