import pytest

from src.core.capacitor_value import capacitor_value_t, tolerance_to_letter
from src.core.resistor_value import (
    get_3digit_code,
    get_4digit_code,
    get_eia98_code,
    resistor_value_t,
)


@pytest.mark.parametrize(
    ("ohms", "formatted"),
    [(0, "0"), (1, "1"), (1000, "1k"), (4700, "4.7k"), (0.1, "0.1")],
)
def test_resistor_value_formatting(ohms, formatted):
    assert resistor_value_t(ohms).format_value() == formatted


@pytest.mark.parametrize(
    ("ohms", "three", "four", "eia98"),
    [
        (100, "101", "1000", "01A"),
        (1000, "102", "1001", "01B"),
        (0.1, "R10", "R100", "01Z"),
    ],
)
def test_resistor_marking_codes(ohms, three, four, eia98):
    value = resistor_value_t(ohms)
    assert get_3digit_code(value) == three
    assert get_4digit_code(value) == four
    assert get_eia98_code(value) == eia98


@pytest.mark.parametrize(
    ("text", "pf", "code"),
    [
        ("4.7pF", 4.7, "4.7"),
        ("10pF", 10, "100"),
        ("100nF", 100000, "104"),
        ("4.7uF", 4700000, "475"),
    ],
)
def test_capacitor_parsing_and_eia_markings(text, pf, code):
    value = capacitor_value_t(text)
    assert value.is_valid
    assert value.pf_value == pytest.approx(pf)
    assert value.get_eia_code() == code


@pytest.mark.parametrize(
    ("text", "expected"),
    [("+-1%", "F"), ("+-5%", "J"), ("+-10%", "K"), ("+-0.5pF", "D"), ("unknown", "")],
)
def test_capacitor_tolerance_codes(text, expected):
    assert tolerance_to_letter(text) == expected


def test_invalid_capacitor_value_is_empty():
    value = capacitor_value_t("not-a-capacitance")
    assert not value.is_valid
    assert value.get_eia_code() == ""
