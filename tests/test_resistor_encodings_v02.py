from decimal import Decimal

import pytest

from src.families.resistor.encodings import DIGIT_COLOURS, calculate_resistor_encodings
from src.families.resistor.illustration import build_resistor_illustration_content
from src.families.resistor.models import (
    five_band_encoding_t,
    four_band_encoding_t,
    resistor_colour_t,
    smd_code_t,
    unavailable_encoding_t,
)


def test_four_and_five_band_models_are_independent_and_share_colour_map():
    result = calculate_resistor_encodings(Decimal("1000"), Decimal("1"))
    assert isinstance(result.four_band, four_band_encoding_t)
    assert isinstance(result.five_band, five_band_encoding_t)
    assert result.four_band.significant_colours == (
        resistor_colour_t.BROWN,
        resistor_colour_t.BLACK,
    )
    assert result.five_band.significant_colours == (
        resistor_colour_t.BROWN,
        resistor_colour_t.BLACK,
        resistor_colour_t.BLACK,
    )
    assert DIGIT_COLOURS[1] is resistor_colour_t.BROWN


def test_smd_encodings_are_independent_and_exact():
    result = calculate_resistor_encodings(Decimal("1000"), Decimal("1"))
    assert result.smd_three_digit == smd_code_t("102")
    assert result.smd_four_digit == smd_code_t("1001")
    assert result.eia96 == smd_code_t("01B")


@pytest.mark.parametrize("value", (Decimal("0"), Decimal("-1"), Decimal("NaN")))
def test_invalid_resistance_makes_each_encoding_explicitly_unavailable(value):
    result = calculate_resistor_encodings(value, Decimal("1"))
    assert all(
        isinstance(item, unavailable_encoding_t)
        for item in (
            result.four_band,
            result.five_band,
            result.smd_three_digit,
            result.smd_four_digit,
            result.eia96,
        )
    )


def test_unrepresentable_value_is_not_rounded_into_misleading_code():
    result = calculate_resistor_encodings(Decimal("1234"), Decimal("1"))
    assert isinstance(result.four_band, unavailable_encoding_t)
    assert isinstance(result.smd_three_digit, unavailable_encoding_t)
    assert isinstance(result.smd_four_digit, unavailable_encoding_t)


def test_tolerance_and_multiplier_limits_do_not_corrupt_other_encodings():
    result = calculate_resistor_encodings(Decimal("0.1"), Decimal("3"))
    assert isinstance(result.four_band, unavailable_encoding_t)
    assert isinstance(result.five_band, unavailable_encoding_t)
    assert isinstance(result.smd_three_digit, unavailable_encoding_t)


@pytest.mark.parametrize(
    ("resistance", "code"),
    (("100", "01A"), ("10", "01R"), ("100000", "01D"), ("976", "96A")),
)
def test_eia96_multiplier_letters_and_boundaries(resistance, code):
    assert calculate_resistor_encodings(
        Decimal(resistance), Decimal("1")
    ).eia96 == smd_code_t(code)


def test_eia96_rejects_non_e96_and_loose_tolerance():
    assert isinstance(
        calculate_resistor_encodings(Decimal("123"), Decimal("1")).eia96,
        unavailable_encoding_t,
    )
    assert isinstance(
        calculate_resistor_encodings(Decimal("100"), Decimal("5")).eia96,
        unavailable_encoding_t,
    )


def test_combined_illustration_contains_both_valid_bodies_and_each_valid_code():
    content = build_resistor_illustration_content(
        calculate_resistor_encodings(Decimal("1000"), Decimal("1"))
    )
    assert len(content.bodies) == 2
    assert tuple(code.text for code in content.smd_codes) == ("102", "1001", "01B")
