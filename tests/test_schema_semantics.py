import pytest

from src.config.models import decode_schema_v1
from src.core.errors import config_error_t


def job(label):
    return {
        "schema_version": 1,
        "title": "semantic",
        "layout": "AVERY_L7144",
        "labels": [label],
    }


def test_pinout_is_immutable_and_matches_package_terminals():
    value = decode_schema_v1(
        job(
            {
                "kind": "resistor",
                "subtype": "fixed",
                "package": {"id": "TO-220-AB"},
                "pinout": {"1": "in", "3": "out"},
                "spec": {"resistance": "1 kΩ"},
            }
        )
    )
    assert [(item.terminal, item.function) for item in value.labels[0].pinout] == [
        ("1", "in"),
        ("3", "out"),
    ]
    assert isinstance(value.labels[0].pinout, tuple)


@pytest.mark.parametrize(
    "label",
    [
        {
            "kind": "resistor",
            "subtype": "fixed",
            "pinout": {"1": "in"},
            "spec": {"resistance": "1 kΩ"},
        },
        {
            "kind": "resistor",
            "subtype": "fixed",
            "package": {"id": "TO-220-AB"},
            "pinout": {"4": "bad"},
            "spec": {"resistance": "1 kΩ"},
        },
        {
            "kind": "resistor",
            "subtype": "fixed",
            "package": {"id": "TO-220-AB"},
            "pinout": {"1": ""},
            "spec": {"resistance": "1 kΩ"},
        },
    ],
)
def test_invalid_pinouts_fail_at_stable_paths(label):
    with pytest.raises(config_error_t) as error:
        decode_schema_v1(job(label))
    assert error.value.detail.startswith("labels[0].")


@pytest.mark.parametrize(
    ("label", "symbol_id"),
    [
        (
            {"kind": "resistor", "subtype": "fixed", "spec": {"resistance": "1 kΩ"}},
            "resistor.fixed",
        ),
        ({"kind": "diode", "subtype": "zener", "part_number": "D1"}, "diode.zener"),
        (
            {
                "kind": "transistor",
                "subtype": "mosfet",
                "part_number": "Q1",
                "spec": {"channel": "n", "mode": "enhancement"},
            },
            "transistor.mosfet",
        ),
        (
            {
                "kind": "capacitor",
                "subtype": "ceramic",
                "spec": {"capacitance": "1 nF"},
            },
            "capacitor.ceramic",
        ),
        (
            {"kind": "integrated_circuit", "subtype": "logic", "part_number": "U1"},
            "no_symbol",
        ),
    ],
)
def test_supported_semantic_combinations_have_explicit_results(label, symbol_id):
    symbol = decode_schema_v1(job(label)).labels[0].symbol
    assert symbol.symbol_id == symbol_id
    assert symbol.parameters is not None


@pytest.mark.parametrize(
    "label",
    [
        {
            "kind": "resistor",
            "subtype": "fixed",
            "symbol": "resistor.fixed",
            "spec": {"resistance": "1 kΩ"},
        },
        {
            "kind": "diode",
            "subtype": "tvs",
            "part_number": "D1",
            "spec": {"directionality": "unknown"},
        },
        {
            "kind": "transistor",
            "subtype": "mosfet",
            "part_number": "Q1",
            "spec": {"channel": "n"},
        },
        {
            "kind": "transistor",
            "subtype": "bjt",
            "part_number": "Q1",
            "spec": {"polarity": "unknown"},
        },
        {"kind": "diode", "subtype": "unknown", "part_number": "D1"},
    ],
)
def test_unknown_or_ambiguous_symbol_rules_fail(label):
    with pytest.raises(config_error_t):
        decode_schema_v1(job(label))


def test_tvs_directionality_is_immutable_symbol_data():
    label = {
        "kind": "diode",
        "subtype": "tvs",
        "part_number": "D1",
        "spec": {"directionality": "bidirectional"},
    }
    symbol = decode_schema_v1(job(label)).labels[0].symbol
    assert symbol.parameters["directionality"] == "bidirectional"
    with pytest.raises(TypeError):
        symbol.parameters["directionality"] = "unidirectional"
