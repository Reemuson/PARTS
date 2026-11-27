"""Combined semantic resistor illustration content, independent of layout."""

from src.families.resistor.models import (
    five_band_encoding_t,
    four_band_encoding_t,
    resistor_encoding_set_t,
    resistor_illustration_content_t,
    smd_code_t,
    zero_ohm_encoding_t,
)


def build_resistor_illustration_content(
    encodings: resistor_encoding_set_t,
) -> resistor_illustration_content_t:
    bodies = tuple(
        item
        for item in (encodings.four_band, encodings.five_band)
        if isinstance(
            item, (four_band_encoding_t, five_band_encoding_t, zero_ohm_encoding_t)
        )
    )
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
