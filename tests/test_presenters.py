from dataclasses import FrozenInstanceError
import json
from pathlib import Path

import pytest

from src.config.contract_checks import strictness_t
from src.config.models import decode_schema_v1
from src.core.errors import config_error_t
from src.families.capacitor.models import (
    capacitor_safety_class_t,
    capacitor_technology_t,
)
from src.families.capacitor.semantics import resolve_identity
from src.families.registry import FAMILY_HANDLERS
from src.presentation.models import label_content_t, select_lines, spec_line_t


def present(label):
    return FAMILY_HANDLERS.resolve(label).present(label)


def decode(label, strictness=strictness_t.STRICT):
    job = {
        "schema_version": 1,
        "title": "present",
        "layout": "AVERY_L7144",
        "labels": [label],
    }
    return decode_schema_v1(job, strictness=strictness).labels[0]


def test_resistor_presentation_is_compact_and_deterministic():
    label = decode(
        {
            "kind": "resistor",
            "subtype": "fixed",
            "spec": {
                "resistance": "10000 ohm",
                "power_rating": "0.25 W",
                "tolerance": "1 %",
            },
        }
    )
    first = present(label)
    assert first == present(label)
    with pytest.raises(FrozenInstanceError):
        setattr(first, "title", "changed")
    assert first.title == "10 k\u03a9 [[\u00b11 %]]"
    assert first.component_classification == "Fixed Resistor"
    assert first.specification_lines == ("P = 1/4 W",)


def test_part_numbered_resistor_keeps_tolerance_with_resistance_line():
    content = present(
        decode(
            {
                "kind": "resistor",
                "subtype": "fixed",
                "part_number": "R17",
                "spec": {
                    "resistance": "1 k\u03a9",
                    "tolerance": "1 %",
                    "power_rating": "0.5 W",
                },
            }
        )
    )
    assert content.title == "R17"
    assert content.specification_lines == ("1 k\u03a9 [[\u00b11 %]]", "P = 1/2 W")


@pytest.mark.parametrize(
    ("rating", "visible"),
    (
        ("0.063 W", "P = 1/16 W"),
        ("0.125 W", "P = 1/8 W"),
        ("0.25 W", "P = 1/4 W"),
        ("0.5 W", "P = 1/2 W"),
        ("0.1 W", "P = 0.1 W"),
    ),
)
def test_resistor_power_ratings_use_common_fractional_notation(rating, visible):
    content = present(
        decode(
            {
                "kind": "resistor",
                "subtype": "fixed",
                "part_number": "R18",
                "spec": {"resistance": "1 k\u03a9", "power_rating": rating},
            }
        )
    )
    assert content.specification_lines == ("1 k\u03a9", visible)


@pytest.mark.parametrize(
    ("source", "visible"),
    (
        ("4700 Ω", "4.7 kΩ"),
        ("4.7 kΩ", "4.7 kΩ"),
        ("4700000 Ω", "4.7 MΩ"),
        ("0.47 Ω", "470 mΩ"),
    ),
)
def test_resistor_values_use_engineering_notation(source, visible):
    content = present(
        decode({"kind": "resistor", "subtype": "fixed", "spec": {"resistance": source}})
    )
    assert content.title == visible
    assert content.specification_lines == ()


def test_diode_compact_order_omits_semantic_lens_selector():
    content = present(
        decode(
            {
                "kind": "diode",
                "subtype": "led",
                "part_number": "D1",
                "spec": {
                    "wavelength": "630 nm",
                    "forward_voltage": "2 V",
                    "lens": "clear",
                },
            }
        )
    )
    assert content.title == "D1"
    assert content.component_classification == "LED"
    assert content.specification_lines == ("V_F = 2 V", "\u03bb = 630 nm")


def test_transistor_compact_policy_excludes_selectors():
    content = present(
        decode(
            {
                "kind": "transistor",
                "subtype": "mosfet",
                "part_number": "Q1",
                "spec": {
                    "mode": "enhancement",
                    "drain_source_voltage": "30 V",
                    "continuous_drain_current": "5 A",
                    "channel": "n",
                },
            }
        )
    )
    assert content.specification_lines == ("V_DS = 30 V", "I_D = 5 A")
    assert content.component_classification == "MOSFET"


def test_bjt_gain_range_combination_fits_six_lines():
    content = present(
        decode(
            {
                "kind": "transistor",
                "subtype": "bjt",
                "part_number": "Q2",
                "spec": {
                    "polarity": "npn",
                    "collector_emitter_voltage": "40 V",
                    "continuous_collector_current": "1 A",
                    "peak_collector_current": "2 A",
                    "power_dissipation": "1 W",
                    "dc_current_gain_min": "100",
                    "dc_current_gain_max": "300",
                    "transition_frequency": "100 MHz",
                },
            }
        )
    )
    assert content.specification_lines == (
        "V_CEO = 40 V",
        "I_C = 1 A",
        "I_CM = 2 A",
        "P_D = 1 W",
        "h_FE = 100\u2013300",
        "f_T = 100 MHz",
    )


@pytest.mark.parametrize(
    ("gain", "expected"),
    (
        (
            {"dc_current_gain_min": "100", "dc_current_gain_max": "300"},
            "h_FE = 100–300",
        ),
        ({"dc_current_gain_min": "100"}, "h_FE ≥ 100"),
        ({"dc_current_gain_max": "300"}, None),
    ),
)
def test_bjt_gain_presentation_by_available_bounds(gain, expected):
    content = present(
        decode(
            {
                "kind": "transistor",
                "subtype": "bjt",
                "part_number": "Q3",
                "spec": {"polarity": "npn", "power_dissipation": "1 W", **gain},
            }
        )
    )
    lines = content.specification_lines
    if expected is None:
        assert lines == ("P_D = 1 W",)
    else:
        assert lines == ("P_D = 1 W", expected)


def test_an_over_full_label_leaves_off_its_least_important_rating():
    label = decode(
        {
            "kind": "transistor",
            "subtype": "bjt",
            "part_number": "Q3",
            "spec": {
                "polarity": "npn",
                "collector_emitter_voltage": "40 V",
                "continuous_collector_current": "1 A",
                "peak_collector_current": "2 A",
                "power_dissipation": "1 W",
                "dc_current_gain_min": "100",
                "transition_frequency": "100 MHz",
                "base_emitter_on_voltage": "0.7 V",
            },
        }
    )
    content = present(label)
    assert content.specification_lines == (
        "V_CEO = 40 V",
        "I_C = 1 A",
        "I_CM = 2 A",
        "P_D = 1 W",
        "h_FE \u2265 100",
        "f_T = 100 MHz",
    )
    assert content.omitted_fields == ("base_emitter_on_voltage",)


def test_too_many_required_lines_fail_deterministically():
    line = spec_line_t("required", ("title",))
    selected = select_lines([line] * 7, drop_order=("other",))
    assert selected.omitted_fields == ()
    with pytest.raises(ValueError, match="exceeds six lines"):
        label_content_t(
            "Q3", None, (), None, tuple(x.text for x in selected.lines), None, None
        )


def test_capacitor_fixed_format_classification_badge_and_package_separation():
    content = present(
        decode(
            {
                "kind": "capacitor",
                "subtype": "ceramic",
                "package": {"id": "CAP-DISC"},
                "spec": {
                    "capacitance": "1 nF",
                    "tolerance": "5 %",
                    "rated_voltage": "50 V",
                    "temperature_range": "-40 C..85 C",
                    "dielectric": "C0G",
                },
            }
        )
    )
    assert content.title == "1 nF [[±5 %]]"
    assert content.component_classification == "Ceramic"
    assert content.badges == ("C0G",)
    assert content.printable_package_designation == "CAP-DISC"
    assert content.specification_lines == (
        "V_R = 50 V",
        "T_op = −40…+85 °C",
    )
    assert "DISC" not in content.component_classification


def test_generic_capacitor_title_carries_knockout_tolerance():
    label = decode(
        {
            "kind": "capacitor",
            "subtype": "monolithic",
            "package": {"id": "0603"},
            "spec": {"capacitance": "1 µF", "tolerance": "10 %"},
        }
    )
    content = present(label)
    assert content.title == "1 µF [[±10 %]]"
    assert content.specification_lines == ()


def test_part_numbered_capacitor_keeps_tolerance_on_capacitance_line():
    label = decode(
        {
            "kind": "capacitor",
            "part_number": "RC5480",
            "subtype": "monolithic",
            "package": {"id": "CAP-BEAD", "lead_pitch_mm": 5.0},
            "spec": {
                "capacitance": "10 nF",
                "tolerance": "10 %",
                "dielectric": "X7R",
            },
        }
    )
    content = present(label)
    assert content.title == "RC5480"
    assert content.specification_lines == ("C = 10 nF [[±10 %]]", "Pitch = 5 mm")


def test_radial_can_spec_line_shows_pitch_diameter_and_height():
    content = present(
        decode(
            {
                "kind": "capacitor",
                "subtype": "electrolytic",
                "package": {
                    "id": "CAP-RADIAL",
                    "body_diameter_mm": 6.3,
                    "body_height_mm": 11,
                    "lead_pitch_mm": 2.5,
                },
                "spec": {"capacitance": "100 µF"},
            }
        )
    )
    assert content.specification_lines == ("P = 2.5 mm; Ø6.3 × 11 mm",)


def _capacitor(package_id, **package):
    return decode(
        {
            "kind": "capacitor",
            "subtype": "electrolytic" if package_id == "CAP-RADIAL" else "ceramic",
            "package": {"id": package_id, **package},
            "spec": {"capacitance": "100 nF"},
        }
    )


@pytest.mark.parametrize(
    ("package_id", "package", "expected"),
    (
        # Explicit values equal to the catalogue default are still specified.
        ("CAP-DISC", {"lead_pitch_mm": 5}, ("Pitch = 5 mm",)),
        ("CAP-BEAD", {"lead_pitch_mm": 5}, ("Pitch = 5 mm",)),
        ("CAP-BOX", {"lead_pitch_mm": 5}, ("Pitch = 5 mm",)),
        (
            "CAP-RADIAL",
            {"body_diameter_mm": 5, "body_height_mm": 11, "lead_pitch_mm": 2},
            ("P = 2 mm; Ø5 × 11 mm",),
        ),
        # Catalogue defaults alone are never printed.
        ("CAP-DISC", {}, ()),
        ("CAP-BEAD", {"body_length_mm": 4.5}, ()),
        ("CAP-RADIAL", {}, ()),
        # Partial radial-can knowledge prints exactly the known parts.
        ("CAP-RADIAL", {"lead_pitch_mm": 3.5}, ("P = 3.5 mm",)),
        ("CAP-RADIAL", {"body_diameter_mm": 8}, ("Ø8 mm",)),
        ("CAP-RADIAL", {"body_height_mm": 12}, ("H = 12 mm",)),
        (
            "CAP-RADIAL",
            {"body_diameter_mm": 8, "body_height_mm": 12},
            ("Ø8 × 12 mm",),
        ),
        (
            "CAP-RADIAL",
            {"body_diameter_mm": 8, "lead_pitch_mm": 3.5},
            ("P = 3.5 mm; Ø8 mm",),
        ),
    ),
)
def test_capacitor_dimensions_print_only_job_specified_fields(
    package_id, package, expected
):
    assert present(_capacitor(package_id, **package)).specification_lines == expected


def test_specified_dimensions_record_values_equal_to_defaults():
    explicit = _capacitor("CAP-RADIAL", body_diameter_mm=5, lead_pitch_mm=3)
    assert explicit.package_instance.specified_dimensions == {
        "body_diameter_mm",
        "lead_pitch_mm",
    }
    absent = _capacitor("CAP-RADIAL").package_instance
    assert absent.specified_dimensions == frozenset()
    # Provenance does not change the resolved geometry.
    assert absent.geometry == absent.definition.geometry
    default_value = _capacitor("CAP-RADIAL", body_diameter_mm=5).package_instance
    assert default_value.geometry == absent.geometry
    assert default_value.specified_dimensions == {"body_diameter_mm"}


@pytest.mark.parametrize(
    ("package_id", "classification"),
    (("DO-214-AA", "MLCC"), ("CAP-BEAD", "Monolithic Ceramic")),
)
def test_multilayer_ceramic_display_uses_package_evidence(package_id, classification):
    label = decode(
        {
            "kind": "capacitor",
            "subtype": "monolithic",
            "package": {"id": package_id},
            "spec": {"capacitance": "100 nF", "dielectric": "X7R"},
        },
        strictness_t.COMPAT,
    )
    assert present(label).component_classification == classification
    assert resolve_identity(label).technology is (
        capacitor_technology_t.CERAMIC_MULTILAYER
    )


def test_safety_class_is_overlay_and_ac_voltage_is_preserved():
    label = decode(
        {
            "kind": "capacitor",
            "subtype": "film",
            "spec": {
                "capacitance": "100 nF",
                "dielectric": "X2",
                "rated_voltage": "275 VAC",
            },
        }
    )
    content = present(label)
    assert content.component_classification == "Film"
    assert content.badges == ("X2",)
    assert resolve_identity(label).safety_class is capacitor_safety_class_t.X2
    assert content.specification_lines[0] == "V_R = 275 VAC"


def test_crossover_is_an_application_not_a_subtype():
    label = {"kind": "capacitor", "subtype": "crossover"}
    with pytest.raises(config_error_t, match="Invalid schema-v1 semantic data"):
        decode(label | {"spec": {"capacitance": "1 uF"}})


def test_variable_range_keeps_test_frequency_attached():
    content = present(
        decode(
            {
                "kind": "capacitor",
                "subtype": "trimmer",
                "spec": {
                    "minimum_capacitance": "2 pF",
                    "maximum_capacitance": "20 pF",
                    "test_frequency": "1 MHz",
                },
            }
        )
    )
    assert content.specification_lines == ("C = 2 pF\u201320 pF @ 1 MHz",)


def test_every_shipped_label_presents_with_at_most_six_nonblank_lines():
    # Every label is checked; the first label per (kind, subtype) in file-name
    # order is the snapshot representative. Path.glob order is OS-dependent.
    seen: dict[tuple[str, str], tuple[object, ...]] = {}
    for path in sorted(Path("tests/fixtures/jobs").glob("*.json")):
        job = decode_schema_v1(json.loads(path.read_text(encoding="utf-8")))
        for label in job.labels:
            if label is None:
                continue
            content = present(label)
            seen.setdefault(
                (label.kind, label.subtype),
                (
                    content.title,
                    content.component_classification,
                    content.badges,
                    content.printable_package_designation,
                    content.specification_lines,
                ),
            )
            assert len(content.specification_lines) <= 6
            assert all(line.strip() for line in content.specification_lines)
    assert seen == {
        ("capacitor", "ceramic"): (
            "RC5300",
            "Ceramic",
            ("C0G",),
            "CAP-DISC",
            (
                "C = 1 pF [[\u00b10.25 pF]]",
                "V_R = 50 V",
                "T_op = −55…+125 °C",
                "Pitch = 5 mm",
            ),
        ),
        ("capacitor", "monolithic"): (
            "RC5480",
            "Monolithic Ceramic",
            ("X7R",),
            "CAP-BEAD",
            (
                "C = 10 nF [[\u00b110 %]]",
                "V_R = 50 V",
                "T_op = −55…+125 °C",
                "Pitch = 5 mm",
            ),
        ),
        ("diode", "fast_recovery"): (
            "UF4003",
            "Fast-Recovery Diode",
            (),
            "DO-204-AL",
            ("V_R = 200 V", "I_F = 1 A", "T_rr = 50 ns"),
        ),
        ("diode", "led"): (
            "ZD0152",
            "LED",
            (),
            "5 mm T-1\u00be",
            (
                "I_F = 20 mA",
                "V_F = 1.7 V",
                "I_V = 1200 mcd",
                "\u03bb = 660 nm",
                "\u03b8 = 15\u00b0",
            ),
        ),
        ("diode", "photodiode"): (
            "BPW34",
            "Photodiode",
            (),
            "TO-206-AA",
            ("V_R = 60 V",),
        ),
        ("diode", "rectifier"): (
            "1N4004",
            "Rectifier Diode",
            (),
            "DO-204-AL",
            ("V_R = 400 V", "I_F = 1 A"),
        ),
        ("diode", "schottky"): (
            "1N5711",
            "Schottky Diode",
            (),
            "DO-204-AH",
            ("V_R = 70 V", "I_F = 15 mA"),
        ),
        ("diode", "signal"): (
            "1N4148",
            "Signal Diode",
            (),
            "DO-213-AB",
            ("V_R = 100 V", "I_F = 150 mA", "T_rr = 4 ns"),
        ),
        ("diode", "standard"): (
            "BAV99",
            "Diode",
            (),
            "SOT-23",
            ("V_R = 70 V", "I_F = 200 mA"),
        ),
        ("diode", "tvs"): (
            "P4KE6.8",
            "TVS Diode",
            (),
            "DO-204-AL",
            (
                "V_BR = 6.1 V–7.4 V",
                "V_WM = 5.5 V",
                "V_C = 10.8 V",
                "I_pk = 38 A",
                "P_pk = 400 W",
            ),
        ),
        ("diode", "varactor"): (
            "BB112",
            "Varactor Diode",
            (),
            "DO-204-AH",
            ("V_R = 30 V",),
        ),
        ("diode", "zener"): (
            "1N4728",
            "Zener Diode",
            (),
            "DO-204-AL",
            ("V_Z = 3.3 V", "P_D = 1 W"),
        ),
        ("resistor", "fixed"): (
            "10 \u03a9",
            "Fixed Resistor",
            (),
            None,
            (),
        ),
        ("transistor", "bjt"): (
            "BC547",
            "BJT",
            (),
            "TO-226-AA",
            (
                "V_CEO = 45 V",
                "I_CM = 100 mA",
                "P_D = 500 mW",
                "h_FE = 110\u2013800",
                "f_T = 300 MHz",
            ),
        ),
        ("transistor", "darlington"): (
            "BD681",
            "Darlington Transistor",
            (),
            "TO-225-AA",
            ("V_CEO = 100 V", "I_C = 4 A", "I_CM = 5 A", "P_D = 40 W", "h_FE ≥ 750"),
        ),
        ("transistor", "igbt"): (
            "IRG4PC50U",
            "IGBT",
            (),
            "TO-247",
            ("V_CES = 600 V", "I_C = 30 A"),
        ),
        ("transistor", "jfet"): ("J113", "JFET", (), "TO-226-AA", ("V_DS = 35 V",)),
        ("transistor", "mosfet"): (
            "IRLZ44N",
            "MOSFET",
            (),
            "TO-220-AB",
            ("V_DS = 55 V", "I_D = 47 A"),
        ),
        ("transistor", "scr"): (
            "C106D",
            "SCR",
            (),
            "TO-225-AA",
            ("V_DRM = 400 V", "I_T(RMS) = 4 A", "I_GT = 200 µA"),
        ),
        ("transistor", "triac"): (
            "BT136-600E",
            "TRIAC",
            (),
            "TO-220-AB",
            ("V_DRM = 600 V", "I_T(RMS) = 4 A", "I_GT = 10 mA"),
        ),
    }
