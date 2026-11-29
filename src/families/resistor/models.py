"""Independent immutable resistor encoding results."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from src.families.models import label_base_t, quantity_t, unmarked_marking_t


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
    tolerance_colour: resistor_colour_t | None


@dataclass(frozen=True, slots=True)
class five_band_encoding_t:
    significant_colours: tuple[resistor_colour_t, resistor_colour_t, resistor_colour_t]
    multiplier_colour: resistor_colour_t
    tolerance_colour: resistor_colour_t | None


class smd_code_scheme_t(Enum):
    THREE_DIGIT = "three_digit"
    FOUR_DIGIT = "four_digit"
    EIA96 = "eia96"
    # A printed marking that no standard scheme recognises, such as a
    # manufacturer-specific code. It is shown as printed and never decoded.
    UNRECOGNISED = "unrecognised"


@dataclass(frozen=True, slots=True)
class zero_ohm_encoding_t:
    """A zero-ohm link: one centred black band and no tolerance band."""


@dataclass(frozen=True, slots=True)
class smd_code_t:
    text: str
    scheme: smd_code_scheme_t


@dataclass(frozen=True, slots=True)
class printed_marking_t:
    """The code actually printed on one physical part."""

    code: smd_code_t


resistor_marking_t = printed_marking_t | unmarked_marking_t
band_encoding_t = four_band_encoding_t | five_band_encoding_t | zero_ohm_encoding_t


@dataclass(frozen=True, slots=True)
class resistor_spec_t:
    """Electrical data plus the optional physical marking.

    ``marking`` is ``None`` when the physical marking is unspecified.
    """

    resistance: quantity_t
    tolerance: quantity_t | None = None
    power_rating: quantity_t | None = None
    temperature_coefficient: quantity_t | None = None
    temperature_range: tuple[quantity_t, quantity_t] | None = None
    marking: resistor_marking_t | None = None
    band_count: int | None = None


@dataclass(frozen=True, slots=True)
class resistor_encoding_set_t:
    resistance_ohms: Decimal
    four_band: four_band_encoding_t | zero_ohm_encoding_t | unavailable_encoding_t
    five_band: five_band_encoding_t | unavailable_encoding_t
    smd_three_digit: smd_code_t | unavailable_encoding_t
    smd_four_digit: smd_code_t | unavailable_encoding_t
    eia96: smd_code_t | unavailable_encoding_t


@dataclass(frozen=True, slots=True)
class resistor_illustration_content_t:
    bodies: tuple[band_encoding_t, ...]
    smd_codes: tuple[smd_code_t, ...]


@dataclass(frozen=True, kw_only=True)
class resistor_label_t(label_base_t):
    spec: resistor_spec_t
