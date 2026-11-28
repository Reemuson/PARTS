"""Combined semantic resistor illustration content, independent of layout."""

from src.families.resistor.models import (
    five_band_encoding_t,
    four_band_encoding_t,
    resistor_encoding_set_t,
    resistor_illustration_content_t,
    smd_code_t,
    unavailable_encoding_t,
    zero_ohm_encoding_t,
)


def build_resistor_illustration_content(
    encodings: resistor_encoding_set_t,
    band_count: int | None = None,
) -> resistor_illustration_content_t:
    bodies = tuple(
        item
        for item in (encodings.four_band, encodings.five_band)
        if isinstance(
            item, (four_band_encoding_t, five_band_encoding_t, zero_ohm_encoding_t)
        )
    )
    if band_count is not None:
        if band_count not in (4, 5):
            raise ValueError("resistor band count must be 4 or 5")
        selected = encodings.four_band if band_count == 4 else encodings.five_band
        if isinstance(selected, unavailable_encoding_t):
            raise ValueError(f"{band_count}-band resistor: {selected.reason}")
        if isinstance(selected, zero_ohm_encoding_t):
            raise ValueError("a zero-ohm link has one black band")
        if selected.tolerance_colour is None:
            raise ValueError("an explicit band count requires a tolerance")
        bodies = (selected,)
    codes = tuple(
        item
        for item in (
            encodings.smd_three_digit,
            encodings.smd_four_digit,
            encodings.eia96,
        )
        if isinstance(item, smd_code_t)
    )
    return resistor_illustration_content_t(bodies, codes)
