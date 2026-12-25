"""Strict validation is the default; compatibility mode warns instead."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from main import main
from src import api
from src.config.contract_checks import strictness_t
from src.config.models import decode_schema_v1
from src.core.diagnostics import validation_error_t
from src.core.errors import config_error_t
from src.drawing.primitives import text_run_t

NPN = {"polarity": "npn"}
NMOS = {"channel": "n", "mode": "enhancement"}
CERAMIC = {"capacitance": "100 nF"}


def _label(kind: str, subtype: str, spec: dict[str, Any], **extra: Any) -> Any:
    return {
        "kind": kind,
        "subtype": subtype,
        "part_number": "PN1",
        "spec": spec,
    } | extra


def _job(*labels: Any) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "title": "strictness",
        "layout": "AVERY_L7157",
        "labels": list(labels),
    }


def _text(plan: Any) -> str:
    return "".join(
        item.text for item in plan.primitives if isinstance(item, text_run_t)
    )


# Strict code, compatibility code, path below the label, label.
VIOLATIONS = {
    "unit category": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.collector_emitter_voltage",
        _label("transistor", "bjt", NPN | {"collector_emitter_voltage": "3 kΩ"}),
    ),
    "unit category of the value": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.capacitance",
        _label("capacitor", "ceramic", {"capacitance": "5 Ω"}),
    ),
    "wavelength unit": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.wavelength",
        _label("diode", "led", {"wavelength": "0.6 mm"}),
    ),
    "sign of a tolerance": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.tolerance",
        _label("capacitor", "ceramic", CERAMIC | {"tolerance": "-5 %"}),
    ),
    "sign of a gain": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.dc_current_gain_min",
        _label("transistor", "bjt", NPN | {"dc_current_gain_min": "-5"}),
    ),
    "gain with a unit": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.dc_current_gain_min",
        _label("transistor", "bjt", NPN | {"dc_current_gain_min": "100 V"}),
    ),
    "gain order": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.dc_current_gain_min",
        _label(
            "transistor",
            "bjt",
            NPN | {"dc_current_gain_min": "300", "dc_current_gain_max": "100"},
        ),
    ),
    "capacitance order across prefixes": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.minimum_capacitance",
        _label(
            "capacitor",
            "trimmer",
            {"minimum_capacitance": "1 nF", "maximum_capacitance": "50 pF"},
        ),
    ),
    "temperature order": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.temperature_range",
        _label("capacitor", "film", CERAMIC | {"temperature_range": "85 °C..-40 °C"}),
    ),
    "breakdown order": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "spec.breakdown_voltage",
        _label(
            "diode",
            "tvs",
            {"directionality": "unidirectional", "breakdown_voltage": "9 V..8 V"},
        ),
    ),
    "field of another subtype": (
        "E_FIELD_NOT_APPLICABLE",
        "W_FIELD_NOT_APPLICABLE",
        "spec.drain_source_voltage",
        _label("transistor", "bjt", NPN | {"drain_source_voltage": "60 V"}),
    ),
    "unsuitable package": (
        "E_PACKAGE_INCOMPATIBLE",
        "W_PACKAGE_INCOMPATIBLE",
        "package.id",
        _label("transistor", "bjt", NPN, package={"id": "CAP-DISC"}),
    ),
    "terminal role of another device": (
        "E_PINOUT_ROLE_UNKNOWN",
        "W_PINOUT_ROLE_UNKNOWN",
        "pinout.1",
        _label(
            "transistor",
            "bjt",
            NPN,
            package={"id": "TO-92"},
            pinout={"1": "G", "2": "B", "3": "C"},
        ),
    ),
    "one role on every terminal": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "pinout",
        _label(
            "transistor",
            "bjt",
            NPN,
            package={"id": "TO-92"},
            pinout={"1": "B", "2": "b", "3": "B"},
        ),
    ),
    "cathode of a bidirectional part": (
        "E_VALUE_INVALID",
        "W_VALUE_CONSTRAINT",
        "pinout",
        _label(
            "diode",
            "tvs",
            {"directionality": "bidirectional"},
            package={"id": "DO-214-AA"},
            pinout={"1": "A", "2": "K"},
        ),
    ),
}


@pytest.mark.parametrize("case", VIOLATIONS)
def test_each_rule_is_an_error_by_default_and_a_warning_in_compat(case: str) -> None:
    strict_code, compat_code, path, label = VIOLATIONS[case]
    strict = api.analyze_label(label)
    assert strict.plan is None
    assert [(item.code, item.path) for item in strict.report.errors] == [
        (strict_code, f"labels[0].{path}")
    ]
    compat = api.analyze_label(label, strictness="compat")
    assert compat.plan is not None and compat.report.ok
    assert (compat_code, f"labels[0].{path}") in {
        (item.code, item.path) for item in compat.report.warnings
    }
    assert compat.report.warnings[0].message == strict.report.errors[0].message


# Values the label keeps but does not show: reported alike in both modes.
UNPRINTED = {
    "retained rating": (
        "spec.switching_energy",
        _label("transistor", "mosfet", NMOS | {"switching_energy": "2 mJ"}),
    ),
    "maximum gain without a minimum": (
        "spec.dc_current_gain_max",
        _label("transistor", "bjt", NPN | {"dc_current_gain_max": "300"}),
    ),
    "marking without a package": (
        "spec.marking",
        _label(
            "capacitor", "film", CERAMIC | {"marking": {"kind": "code", "text": "104"}}
        ),
    ),
    "lens without a lens body": (
        "spec.lens",
        _label("diode", "led", {"lens": "diffused"}),
    ),
    "unrecognised lens": (
        "spec.lens",
        _label("diode", "led", {"lens": "frosted"}, package={"id": "5MM ROUND T/H"}),
    ),
    "box depth": (
        "package.body_width_mm",
        _label(
            "capacitor", "film", CERAMIC, package={"id": "CAP-BOX", "body_width_mm": 5}
        ),
    ),
    "resistor pinout": (
        "pinout.1",
        _label(
            "resistor",
            "fixed",
            {"resistance": "1 kΩ"},
            package={"id": "0805"},
            pinout={"1": "A"},
        ),
    ),
}


@pytest.mark.parametrize("mode", api.STRICTNESS_MODES)
@pytest.mark.parametrize("case", UNPRINTED)
def test_an_unprinted_value_is_always_reported(case: str, mode: str) -> None:
    path, label = UNPRINTED[case]
    analysis = api.analyze_label(label, strictness=mode)
    assert analysis.plan is not None
    found = {(item.code, item.path) for item in analysis.report.warnings}
    assert ("W_FIELD_NOT_PRINTED", f"labels[0].{path}") in found


def test_every_finding_of_a_label_is_reported_together() -> None:
    label = _label(
        "transistor",
        "bjt",
        NPN | {"drain_source_voltage": "60 V", "transition_frequency": "3 V"},
        package={"id": "CAP-DISC"},
    )
    codes = [item.code for item in api.validate_job(_job(label, label)).errors]
    expected = ["E_PACKAGE_INCOMPATIBLE", "E_FIELD_NOT_APPLICABLE", "E_VALUE_INVALID"]
    assert codes == expected * 2


_TVS = {"directionality": "bidirectional"}


@pytest.mark.parametrize(
    ("subtype", "spec", "package", "roles"),
    [
        ("dual_series", {}, "SOT-23", ("A1", "K2", "K1/A2")),
        ("dual_series", {}, "SOT-23", ("a", "nc", "K")),
        ("schottky", {}, "TO-220-AC", ("C", "A")),
        ("schottky", {}, "SOT-23", ("A", "N/C", "C/TAB")),
        ("tvs", _TVS, "SOT-23", ("IO1", "I/O2", "GND")),
        ("tvs", _TVS, "SOT-23", ("K1", "K2", "A")),
        ("tvs", _TVS, "SOT-23", ("VCC", "IO", "GND")),
        ("bjt", NPN, "TO-220-AB", ("B", "C/TAB", "E")),
        ("bjt", NPN, "TO-206-AA", ("E", "B", "C/CASE")),
        ("mosfet", NMOS, "TO-220-AB", ("G1", "D/TAB", "S2")),
        ("mosfet", NMOS, "TO-92", ("S", "S", "G")),
        ("mosfet", NMOS, "TO-92", ("NC", "NC", "NC")),
        ("igbt", {"channel": "n"}, "TO-247", ("G", "C", "TAB")),
        ("triac", {}, "TO-220-AB", ("MT1", "MT2/TAB", "G")),
        ("scr", {}, "TO-220-AB", ("K1", "A", "G")),
    ],
)
def test_ordinary_terminal_names_are_accepted(
    subtype: str, spec: dict[str, Any], package: str, roles: tuple[str, ...]
) -> None:
    kind = "transistor" if subtype in ("bjt", "mosfet", "igbt", "triac", "scr") else ""
    pinout = {str(number): role for number, role in enumerate(roles, 1)}
    label = _label(
        kind or "diode", subtype, spec, package={"id": package}, pinout=pinout
    )
    report = api.validate_label(label)
    assert report.ok
    names = ("ROLE", "VALUE")
    assert not [item for item in report.warnings if any(n in item.code for n in names)]


@pytest.mark.parametrize("cathode", ("k", "C"))
def test_every_spelling_of_the_cathode_draws_the_polarity_band(cathode: str) -> None:
    def shapes(role: str) -> list[Any]:
        label = _label(
            "diode",
            "schottky",
            {},
            package={"id": "DO-204-AL"},
            pinout={"1": role, "2": "A"},
        )
        plan = api.plan_label(label)
        return [item for item in plan.primitives if not isinstance(item, text_run_t)]

    assert shapes(cathode) == shapes("K")


def test_a_retained_selector_must_agree_with_the_device() -> None:
    igbt = {"channel": "n"}
    for label, field in (
        (_label("transistor", "igbt", igbt | {"mode": "enhancement"}), "mode"),
        (_label("transistor", "scr", {"gate_count": 1}), "gate_count"),
        (_label("transistor", "triac", {"gate_count": 1}), "gate_count"),
    ):
        report = api.validate_label(label)
        assert [(item.code, item.path) for item in report.diagnostics] == [
            ("W_FIELD_NOT_PRINTED", f"labels[0].spec.{field}")
        ]
    depletion = _label("transistor", "igbt", igbt | {"mode": "depletion"})
    assert [item.code for item in api.validate_label(depletion).errors] == [
        "E_VALUE_INVALID"
    ]


# ------------------------------------------------------------------------- values


def test_a_negative_rating_is_told_to_give_the_magnitude() -> None:
    for field, value in (
        ("drain_source_voltage", "-60 V"),
        ("continuous_drain_current", "-5 A"),
    ):
        spec = NMOS | {"channel": "p", field: value}
        (error,) = api.validate_label(_label("transistor", "mosfet", spec)).errors
        assert error.path == f"labels[0].spec.{field}"
        assert "enter the magnitude" in error.message


@pytest.mark.parametrize("mode", api.STRICTNESS_MODES)
@pytest.mark.parametrize(
    "exponent",
    (
        "1000",
        "-1000",
        "999999999",
        "-999999999",
        # Decimal itself refuses these: the first two in a 32-bit build such as
        # the browser runtime, the last two everywhere.
        "425000001",
        "-850000000",
        "1000000000000000000",
        "-99999999999999999999",
    ),
)
def test_an_extreme_exponent_is_an_invalid_value(exponent: str, mode: str) -> None:
    number = f"1e{exponent}"
    fields = [
        ("diode", "zener", {}, "zener_voltage", f"{number} V"),
        ("resistor", "fixed", {}, "resistance", f"{number} Ω"),
        ("resistor", "fixed", {}, "resistance", f"0e{exponent} mΩ"),
        ("capacitor", "film", {}, "capacitance", f"{number} F"),
        ("capacitor", "film", CERAMIC, "temperature_range", f"-{number} °C..1 °C"),
        ("diode", "standard", {}, "breakdown_voltage", f"1 V..{number} V"),
        ("transistor", "bjt", NPN, "dc_current_gain_min", number),
    ]
    for kind, subtype, base, name, value in fields:
        report = api.validate_label(
            _label(kind, subtype, base | {name: value}), strictness=mode
        )
        assert [(item.code, item.path) for item in report.errors] == [
            ("E_VALUE_INVALID", f"labels[0].spec.{name}")
        ]
        assert "magnitude is out of range" in report.errors[0].message


@pytest.mark.parametrize("exponent", ("1", "425000001", "1000000000000000000"))
def test_an_unknown_unit_is_reported_before_an_extreme_exponent(exponent: str) -> None:
    report = api.validate_label(
        _label("resistor", "fixed", {"resistance": f"1e{exponent} xyz"})
    )
    assert ["unsupported unit 'xyz'" in item.message for item in report.errors] == [
        True
    ]


@pytest.mark.parametrize("unit", ("Ω", "ohm", "mΩ", "kΩ", "MΩ"))
def test_every_resistance_unit_renders(unit: str) -> None:
    assert unit in api.capabilities()["units"]["categories"]["resistance"]
    shown = f"100 {'Ω' if unit == 'ohm' else unit}"
    spec = {"resistance": f"100 {unit}", "tolerance": "5 %"}
    for package in (None, "RES-AXIAL", "0805", "MELF-0204"):
        label = {"kind": "resistor", "subtype": "fixed", "spec": spec}
        if package is not None:
            label["package"] = {"id": package}
        assert shown in _text(api.plan_label(label))
        assert api.render_label_pdf(label).startswith(b"%PDF")
    marking = {"kind": "code", "text": "R100"}
    label = _label(
        "resistor",
        "fixed",
        {"resistance": f"100 {unit}", "marking": marking},
        package={"id": "2512"},
    )
    assert api.validate_label(label).ok == (unit == "mΩ")


# A part that states a nominal value beside its range.
_RANGE = {"minimum_capacitance": "5 pF", "maximum_capacitance": "500 pF"}
_PRINTED_CODE = {"marking": {"kind": "code", "text": "X9"}}


@pytest.mark.parametrize("subtype", ("trimmer", "variable"))
@pytest.mark.parametrize(
    ("value", "extra", "named", "shown"),
    [
        ("100 pF", {}, True, "101"),
        ("12.5 pF", {}, True, "Cnom = 12.5 pF"),
        ("365 pF", {}, True, "Cnom = 365 pF"),
        ("100 pF", _PRINTED_CODE, True, "Cnom = 100 pF"),
        ("365 pF", {}, False, "365 pF"),
        ("100 pF", _PRINTED_CODE, False, "100 pF"),
    ],
)
def test_a_trimmer_shows_its_nominal_value_once(
    subtype: str, value: str, extra: dict[str, Any], named: bool, shown: str
) -> None:
    label = _label("capacitor", subtype, _RANGE | extra | {"capacitance": value})
    if not named:
        del label["part_number"]
    analysis = api.analyze_label(label)
    text = _text(analysis.plan)
    assert ("Cnom" in text) == shown.startswith("Cnom")
    # The calculated code stands in the illustration.
    assert shown in text or f"text='{shown}'" in repr(analysis.plan)
    assert "labels[0].spec.capacitance" not in _omitted(analysis)


def test_a_trimmer_value_without_room_is_reported() -> None:
    spec = _RANGE | {"capacitance": "1." + "2" * 60 + " pF", "rated_voltage": "50 V"}
    analysis = api.analyze_label(_label("capacitor", "trimmer", spec))
    assert "VR = 50 V" in _text(analysis.plan)
    assert _omitted(analysis) == ["labels[0].spec.capacitance"]


@pytest.mark.parametrize(
    ("subtype", "kept", "dropped"),
    [
        ("led", ("wavelength", "luminous_intensity"), "reverse_voltage"),
        ("zener", ("power_dissipation",), "forward_current"),
    ],
)
def test_a_diode_keeps_its_characteristic_ratings(
    subtype: str, kept: tuple[str, ...], dropped: str
) -> None:
    order = api.capabilities()["kinds"]["details"]["diode"]["by_subtype"][subtype]
    drop_order = order["drop_order"]
    assert all(drop_order.index(dropped) < drop_order.index(name) for name in kept)


def test_a_p_channel_threshold_may_be_negative() -> None:
    spec = NMOS | {"channel": "p", "gate_threshold_voltage": "-3 V"}
    assert "= -3 V" in _text(api.plan_label(_label("transistor", "mosfet", spec)))


# ------------------------------------------------------------------ public routes


def test_every_entry_point_takes_the_mode() -> None:
    label = VIOLATIONS["unsuitable package"][3]
    job = _job(label)
    assert api.DEFAULT_STRICTNESS == "strict"
    assert not api.validate_label(label).ok and not api.validate_job(job).ok
    for call, argument in (
        (api.plan_label, label),
        (api.plan_job, job),
        (api.render_label_pdf, label),
        (api.render_job_pdf, job),
    ):
        with pytest.raises(validation_error_t) as error:
            call(argument)
        assert error.value.message == "Unsuitable package"
        assert call(argument, strictness="compat")
    assert api.validate_label(label, strictness="compat").ok
    assert api.validate_job(job, strictness="compat").ok
    plan = api.plan_job(job, strictness="compat")
    report = api.validate_job(job, strictness="compat")
    assert plan.warnings == tuple(item.legacy_text for item in report.warnings)


@pytest.mark.parametrize("mode", ("", "lenient", None))
def test_an_unknown_mode_is_rejected(mode: Any) -> None:
    label = _label("transistor", "bjt", NPN)
    with pytest.raises(ValueError):
        api.validate_label(label, strictness=mode)
    with pytest.raises(ValueError):
        api.validate_job(_job(label), strictness=mode)


def test_decoder_is_strict_by_default() -> None:
    job = _job(VIOLATIONS["field of another subtype"][3])
    with pytest.raises(config_error_t, match="Field does not apply"):
        decode_schema_v1(job)
    label = decode_schema_v1(job, strictness=strictness_t.COMPAT).labels[0]
    assert label is not None
    assert [item.code for item in label.findings] == ["W_FIELD_NOT_APPLICABLE"]


def test_cli_is_strict_unless_compat_is_given(tmp_path: Path, capsys: Any) -> None:
    source, target = tmp_path / "job.json", tmp_path / "out.pdf"
    source.write_text(json.dumps(_job(VIOLATIONS["unsuitable package"][3])), "utf-8")
    arguments = ["main.py", str(source), "--output", str(target), "--json"]
    assert main(arguments) != 0
    assert "labels[0].package.id" in capsys.readouterr().err
    assert not target.exists()
    assert main([*arguments, "--compat"]) == 0
    warnings = json.loads(capsys.readouterr().out)["result"]["warnings"]
    assert any(text.startswith("W_PACKAGE_INCOMPATIBLE") for text in warnings)
    assert target.exists()


@pytest.mark.parametrize(
    "path",
    [
        *sorted(Path("config/examples").glob("*.json")),
        *sorted(Path("config/fixtures").glob("*.json")),
    ],
    ids=lambda path: path.stem,
)
def test_shipped_jobs_are_valid_in_strict_mode(path: Path) -> None:
    job = json.loads(path.read_text(encoding="utf-8"))
    report = api.validate_job(job)
    assert report.ok
    # A label that asks for text only always says so.
    allowed: set[tuple[str, int | None, str | None]] = {
        ("W_ILLUSTRATION_TEXT_ONLY", index, None)
        for index, label in enumerate(job["labels"])
        if label and label.get("illustration") == "text_only"
    }
    # One example states a socket depth, which a side view does not show.
    if path.stem == "fasteners_iso4762":
        depth = "labels[12].spec.dimensions.socket_depth"
        allowed.add(("W_FIELD_NOT_PRINTED", 12, depth))
    found = {
        (
            item.code,
            item.label_index,
            item.path if item.code == "W_FIELD_NOT_PRINTED" else None,
        )
        for item in report.warnings
        if item.code != "W_TEXT_REDUCED"
    }
    assert found == allowed


# ----------------------------------------------------------------- unknown kinds


def test_an_unknown_kind_is_named() -> None:
    for kind in ("valve", 5):
        (error,) = api.validate_label({"kind": kind, "subtype": "x"}).errors
        assert (error.code, error.path) == ("E_FAMILY_UNSUPPORTED", "labels[0].kind")
        assert repr(kind) in error.message and "resistor" in error.message
    (error,) = api.validate_label({"subtype": "x"}).errors
    assert error.path == "labels[0].kind" and "required" in error.message


def test_a_schema_error_concerns_the_kind_of_the_label() -> None:
    label = {"kind": "capacitor", "subtype": "film"}
    (error,) = api.validate_label(label).errors
    assert "'spec' is a required property" in error.message


# ---------------------------------------------------------------- print if room


def _omitted(analysis: api.label_analysis_t) -> list[str | None]:
    return [
        item.path
        for item in analysis.report.warnings
        if item.code == "W_FIELD_NOT_PRINTED"
    ]


def test_headline_ratings_print_before_lesser_ones() -> None:
    spec = {
        "channel": "n",
        "collector_emitter_voltage": "600 V",
        "continuous_collector_current": "40 A",
        "power_dissipation": "300 W",
        "collector_emitter_saturation_voltage": "1.7 V",
        "maximum_gate_emitter_voltage": "20 V",
        "switching_energy": "2 mJ",
        "gate_charge": "95 nC",
    }
    analysis = api.analyze_label(_label("transistor", "igbt", spec))
    assert "PD = 300 W" in _text(analysis.plan)
    assert _omitted(analysis) == ["labels[0].spec.switching_energy"]


def test_an_omitted_gain_line_reports_both_of_its_fields() -> None:
    spec = NPN | {
        "collector_emitter_voltage": "40 V",
        "continuous_collector_current": "1 A",
        "dc_current_gain_min": "100",
        "dc_current_gain_max": "9" * 60,
    }
    analysis = api.analyze_label(_label("transistor", "bjt", spec))
    assert "hFE" not in _text(analysis.plan) and "IC = 1 A" in _text(analysis.plan)
    assert _omitted(analysis) == [
        "labels[0].spec.dc_current_gain_min",
        "labels[0].spec.dc_current_gain_max",
    ]


@pytest.mark.parametrize("mode", api.STRICTNESS_MODES)
def test_identification_that_cannot_fit_is_an_error(mode: str) -> None:
    ratings = {"collector_emitter_voltage": "40 V"}
    long_name = _label("transistor", "bjt", NPN | ratings, part_number="W" * 60)
    value = _label("capacitor", "film", {"capacitance": "1." + "2" * 60 + " nF"})
    for label in (long_name, value):
        report = api.validate_label(label, strictness=mode)
        assert [item.code for item in report.errors] == ["E_LABEL_CONTENT_INVALID"]
        assert "does not fit" in report.errors[0].message


def test_an_axial_electrolytic_needs_only_its_marked_terminal_named() -> None:
    label = _label(
        "capacitor",
        "electrolytic",
        CERAMIC,
        package={"id": "CAP-AXIAL"},
        pinout={"1": "-", "2": "CASE"},
    )
    report = api.validate_label(label)
    assert report.ok
    assert [item.code for item in report.warnings] == ["W_PINOUT_ROLE_UNKNOWN"]
