from decimal import Decimal

import pytest

from src.config.models import decode_schema_v1
from src.core.errors import config_error_t
from src.symbols.models import (
    approved_no_symbol_t,
    bjt_symbol_parameters_t,
    channel_t,
    directionality_t,
    fet_mode_t,
    mosfet_symbol_parameters_t,
    polarity_t,
    supported_symbol_request_t,
)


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
                "kind": "transistor",
                "subtype": "bjt",
                "part_number": "Q1",
                "package": {"id": "TO-220-AB"},
                "pinout": {"1": "B", "3": "E"},
                "spec": {"polarity": "npn"},
            }
        )
    )
    assert [(item.terminal, item.function) for item in value.labels[0].pinout] == [
        ("1", "B"),
        ("3", "E"),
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
            "capacitor.fixed",
        ),
    ],
)
def test_supported_semantic_combinations_have_explicit_results(label, symbol_id):
    symbol = decode_schema_v1(job(label)).labels[0].symbol
    assert isinstance(symbol, supported_symbol_request_t)
    assert symbol.symbol_id.value == symbol_id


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
            "kind": "diode",
            "subtype": "tvs",
            "part_number": "D1",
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
    assert isinstance(symbol, supported_symbol_request_t)
    assert symbol.parameters.directionality is directionality_t.BIDIRECTIONAL


def test_unverified_tvs_identity_has_no_guessed_symbol_or_pinout():
    label = {
        "kind": "diode",
        "subtype": "tvs",
        "part_number": "P4KE15AC",
        "package": {"id": "DO-204-AL"},
        "metadata": {"data_status": "unverified_stock_identity"},
    }
    decoded = decode_schema_v1(job(label)).labels[0]
    assert isinstance(decoded.symbol, approved_no_symbol_t)
    assert decoded.symbol.reason.startswith("TVS directionality is unverified")
    assert decoded.pinout == ()


def test_tvs_breakdown_range_decodes_as_typed_voltage_bounds():
    label = {
        "kind": "diode",
        "subtype": "tvs",
        "part_number": "D1",
        "spec": {
            "directionality": "unidirectional",
            "breakdown_voltage": "6.1 V..7.4 V",
        },
    }
    decoded = decode_schema_v1(job(label)).labels[0]
    bounds = decoded.spec.values["breakdown_voltage"]
    assert isinstance(bounds, tuple)
    assert bounds[0].unit == "V"
    assert bounds[1].magnitude == Decimal("7.4")


def test_bjt_terminal_multiplicity_decodes_to_typed_symbol_parameters():
    label = {
        "kind": "transistor",
        "subtype": "bjt",
        "part_number": "Q1",
        "spec": {
            "polarity": "npn",
            "base_count": 2,
            "collector_count": 3,
            "emitter_count": 2,
        },
    }
    symbol = decode_schema_v1(job(label)).labels[0].symbol
    assert isinstance(symbol, supported_symbol_request_t)
    assert symbol.parameters == bjt_symbol_parameters_t(
        polarity_t.NPN,
        base_count=2,
        collector_count=3,
        emitter_count=2,
    )


@pytest.mark.parametrize(
    "specification",
    (
        {"polarity": "npn", "base_count": 0},
        {"polarity": "npn", "emitter_count": 4},
        {"channel": "n", "mode": "enhancement", "base_count": 2},
    ),
)
def test_invalid_or_non_bjt_terminal_multiplicity_is_rejected(specification):
    subtype = "mosfet" if "channel" in specification else "bjt"
    with pytest.raises(config_error_t):
        decode_schema_v1(
            job(
                {
                    "kind": "transistor",
                    "subtype": subtype,
                    "part_number": "Q1",
                    "spec": specification,
                }
            )
        )


def test_mosfet_gate_multiplicity_decodes_to_typed_symbol_parameters():
    label = {
        "kind": "transistor",
        "subtype": "mosfet",
        "part_number": "Q1",
        "spec": {"channel": "p", "mode": "depletion", "gate_count": 3},
    }
    symbol = decode_schema_v1(job(label)).labels[0].symbol
    assert isinstance(symbol, supported_symbol_request_t)
    assert symbol.parameters == mosfet_symbol_parameters_t(
        channel_t.P, fet_mode_t.DEPLETION, 3
    )


def _chip_resistor(marking, resistance="10 Ω", package="0603"):
    spec = {"resistance": resistance, "marking": marking}
    label = {"kind": "resistor", "subtype": "fixed", "spec": spec}
    if package is not None:
        label["package"] = {"id": package}
    return job(label)


def test_resistor_marking_distinguishes_printed_unmarked_and_unspecified():
    from src.families.resistor.models import (
        printed_marking_t,
        smd_code_scheme_t,
        smd_code_t,
        unmarked_marking_t,
    )

    printed = decode_schema_v1(_chip_resistor({"kind": "code", "text": "01x"}))
    assert printed.labels[0].spec.marking == printed_marking_t(
        smd_code_t("01X", smd_code_scheme_t.EIA96)
    )
    unmarked = decode_schema_v1(_chip_resistor({"kind": "unmarked"}))
    assert unmarked.labels[0].spec.marking == unmarked_marking_t()
    unspecified = decode_schema_v1(
        job(
            {
                "kind": "resistor",
                "subtype": "fixed",
                "package": {"id": "0603"},
                "spec": {"resistance": "10 Ω"},
            }
        )
    )
    assert unspecified.labels[0].spec.marking is None


@pytest.mark.parametrize(
    ("marking", "package", "message"),
    (
        ({"kind": "code", "text": "01R"}, "0603", "decodes to"),
        ({"kind": "code", "text": "4R7"}, "0603", "decodes to"),
        ({"kind": "code", "text": "100"}, None, "requires an SMD chip package"),
    ),
)
def test_contradictory_or_misplaced_resistor_marking_fails(marking, package, message):
    with pytest.raises(config_error_t) as error:
        decode_schema_v1(_chip_resistor(marking, package=package))
    assert error.value.detail is not None
    assert error.value.detail.startswith("labels[0].spec.marking: ")
    assert message in error.value.detail


@pytest.mark.parametrize(
    ("text", "resistance", "expected"),
    (
        ("473", "4.7 kΩ", "'473' decodes to 47000 Ω, not 4700 Ω"),
        ("4R7", "0.47 Ω", "'4R7' decodes to 4.7 Ω, not 0.47 Ω"),
        ("0", "10 mΩ", "'0' decodes to 0 Ω, not 0.01 Ω"),
        ("01Z", "100 Ω", "'01Z' decodes to 0.1 Ω, not 100 Ω"),
    ),
)
def test_a_marking_mismatch_is_told_in_plain_digits(text, resistance, expected):
    label = _chip_resistor({"kind": "code", "text": text})
    label["labels"][0]["spec"]["resistance"] = resistance
    with pytest.raises(config_error_t) as error:
        decode_schema_v1(label)
    assert error.value.detail == f"labels[0].spec.marking: {expected}"


@pytest.mark.parametrize("text", ("ZZZ", "A7", "N12"))
def test_unrecognised_resistor_marking_is_kept_without_decoding(text):
    from src.families.resistor.models import (
        printed_marking_t,
        smd_code_scheme_t,
        smd_code_t,
    )

    decoded = decode_schema_v1(_chip_resistor({"kind": "code", "text": text}))
    assert decoded.labels[0].spec.marking == printed_marking_t(
        smd_code_t(text, smd_code_scheme_t.UNRECOGNISED)
    )
