"""Independent immutable resistor encoding results."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from src.families.models import quantity_t


@dataclass(frozen=True, slots=True)
class resistor_spec_t:
    resistance: quantity_t
    tolerance: quantity_t | None = None
    power_rating: quantity_t | None = None
    temperature_coefficient: quantity_t | None = None
    temperature_range: tuple[quantity_t, quantity_t] | None = None


class resistor_colour_t(Enum):
    BLACK = "black"
    BROWN = "brown"
    RED = "red"
    ORANGE = "orange"
    YELLOW = "yellow"
    GREEN = "green"
    BLUE = "blue"
    VIOLET = "violet"
    GREY = "grey"
    WHITE = "white"
    GOLD = "gold"
    SILVER = "silver"


@dataclass(frozen=True, slots=True)
class unavailable_encoding_t:
    reason: str


@dataclass(frozen=True, slots=True)
class four_band_encoding_t:
    significant_colours: tuple[resistor_colour_t, resistor_colour_t]
    multiplier_colour: resistor_colour_t
    tolerance_colour: resistor_colour_t


@dataclass(frozen=True, slots=True)
class five_band_encoding_t:
    significant_colours: tuple[resistor_colour_t, resistor_colour_t, resistor_colour_t]
    multiplier_colour: resistor_colour_t
    tolerance_colour: resistor_colour_t


class smd_code_scheme_t(Enum):
    THREE_DIGIT = "three_digit"
    FOUR_DIGIT = "four_digit"
    EIA96 = "eia96"


@dataclass(frozen=True, slots=True)
class smd_code_t:
    text: str
    scheme: smd_code_scheme_t = smd_code_scheme_t.THREE_DIGIT


@dataclass(frozen=True, slots=True)
class resistor_encoding_set_t:
    resistance_ohms: Decimal
    four_band: four_band_encoding_t | unavailable_encoding_t
    five_band: five_band_encoding_t | unavailable_encoding_t
    smd_three_digit: smd_code_t | unavailable_encoding_t
    smd_four_digit: smd_code_t | unavailable_encoding_t
    eia96: smd_code_t | unavailable_encoding_t


@dataclass(frozen=True, slots=True)
class resistor_illustration_content_t:
    bodies: tuple[four_band_encoding_t | five_band_encoding_t, ...]
    smd_codes: tuple[smd_code_t, ...]
