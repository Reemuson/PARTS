from decimal import Decimal

import pytest

from src.config.models import decode_schema_v1, parse_quantity
from src.families.capacitor.models import capacitor_label_t
from src.families.diode.models import diode_label_t
from src.families.resistor.models import resistor_label_t
from src.families.transistor.models import transistor_label_t
from src.core.errors import config_error_t


def job(*labels):
    return {
        "schema_version": 1,
        "title": "typed",
        "layout": "AVERY_L7144",
        "labels": list(labels),
    }


def test_decode_is_immutable_and_preserves_null_positions():
    result = decode_schema_v1(
        job(
            None,
            {"kind": "resistor", "subtype": "fixed", "spec": {"resistance": "10 kΩ"}},
        )
    )
    assert result.labels[0] is None
    assert isinstance(result.labels[1], resistor_label_t)
    assert result.labels[1].spec.resistance.magnitude == Decimal("10")
    assert result.labels[1].spec.resistance.unit == "kΩ"
    with pytest.raises(AttributeError):
        setattr(result, "title", "changed")


@pytest.mark.parametrize(
    "label, expected",
    [
        ({"kind": "diode", "subtype": "standard", "part_number": "D1"}, diode_label_t),
        (
            {
                "kind": "transistor",
                "subtype": "bjt",
                "part_number": "Q1",
                "spec": {"polarity": "npn"},
            },
            transistor_label_t,
        ),
        (
            {
                "kind": "capacitor",
                "subtype": "ceramic",
                "spec": {"capacitance": "1 nF"},
            },
            capacitor_label_t,
        ),
    ],
)
def test_all_kinds_decode(label, expected):
    assert isinstance(decode_schema_v1(job(label)).labels[0], expected)


def test_unsupported_integrated_circuit_family_is_rejected_during_decode():
    with pytest.raises(config_error_t, match="Unsupported component family"):
        decode_schema_v1(
            job({"kind": "integrated_circuit", "subtype": "logic", "part_number": "U1"})
        )


@pytest.mark.parametrize(
    "value, field, unit",
    [
        ("1 kΩ", "resistance", "kΩ"),
        ("2.5 mA", "forward_current", "mA"),
        ("4.7 µF", "capacitance", "µF"),
        ("50 V", "rated_voltage", "V"),
        ("10 ms", "reverse_recovery_time", "ms"),
        ("1 %", "tolerance", "%"),
    ],
)
def test_decimal_quantities_use_recognised_units(value, field, unit):
    quantity = parse_quantity(
        value, field, reference_category="resistance" if field == "tolerance" else None
    )
    assert quantity.magnitude == Decimal(value.split()[0])
    assert quantity.unit == unit


@pytest.mark.parametrize("value", ["-1 V", "-1 Ω", "NaN V", "Infinity A", "1 banana"])
def test_invalid_electrical_quantities_are_deterministic(value):
    with pytest.raises(config_error_t, match="Invalid schema-v1"):
        parse_quantity(value, "rated_voltage")


def test_temperature_ranges_are_the_only_negative_range():
    result = decode_schema_v1(
        job(
            {
                "kind": "capacitor",
                "subtype": "ceramic",
                "spec": {"capacitance": "1 nF", "temperature_range": "-40 C..85 C"},
            }
        )
    )
    temperature_range = result.labels[0].spec.values["temperature_range"]
    assert isinstance(temperature_range, tuple)
    assert temperature_range[0].magnitude == Decimal("-40")
    with pytest.raises(config_error_t):
        decode_schema_v1(
            job(
                {
                    "kind": "capacitor",
                    "subtype": "ceramic",
                    "spec": {"capacitance": "1 nF", "temperature_range": "-40 C"},
                }
            )
        )


def test_tolerance_must_be_percent_or_matching_quantity():
    assert parse_quantity("1 V", "tolerance", reference_category="voltage").unit == "V"
    assert (
        parse_quantity("1 %", "tolerance", reference_category="capacitance").unit == "%"
    )
    with pytest.raises(config_error_t):
        parse_quantity("1 Ω", "tolerance", reference_category="capacitance")
