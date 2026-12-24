"""Visible rating contracts exercised through the registered production handlers."""

import pytest

from src.config.contract_checks import strictness_t
from src.config.models import decode_schema_v1
from src.drawing.primitives import line_t, text_run_t
from src.families.registry import FAMILY_HANDLERS
from src.planning.preflight import preflight_job


def _decode_label(raw, strictness=strictness_t.STRICT):
    job = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "presentation contract",
            "layout": "AVERY_L7144",
            "labels": [raw],
        },
        strictness=strictness,
    )
    label = job.labels[0]
    assert label is not None
    return label


def _present(raw):
    # A recovery time does not apply to some diodes; strict validation rejects
    # it there, and compatibility mode must keep it off the label.
    stale = raw["kind"] == "diode" and "reverse_recovery_time" in raw["spec"]
    label = _decode_label(raw, strictness_t.COMPAT if stale else strictness_t.STRICT)
    return FAMILY_HANDLERS.resolve(label).present(label)


@pytest.mark.parametrize(
    ("label", "expected"),
    (
        (
            {
                "kind": "diode",
                "subtype": "rectifier",
                "part_number": "D1",
                "spec": {
                    "reverse_voltage": "40 V",
                    "forward_current": "1 A",
                    "forward_voltage": "0.7 V",
                    "reverse_recovery_time": "25 ns",
                },
            },
            ("V_R = 40 V", "I_F = 1 A", "V_F = 0.7 V", "T_rr = 25 ns"),
        ),
        (
            {
                "kind": "diode",
                "subtype": "zener",
                "part_number": "D2",
                "spec": {
                    "zener_voltage": "5.1 V",
                    "zener_test_current": "5 mA",
                    "power_dissipation": "500 mW",
                    "breakdown_voltage": "5.8 V..6.2 V",
                    "reverse_recovery_time": "1 ns",
                },
            },
            (
                "V_Z = 5.1 V",
                "I_ZT = 5 mA",
                "P_D = 500 mW",
                "V_BR = 5.8 V–6.2 V",
            ),
        ),
        (
            {
                "kind": "diode",
                "subtype": "tvs",
                "part_number": "D3",
                "spec": {
                    "directionality": "unidirectional",
                    "stand_off_voltage": "24 V",
                    "clamp_voltage": "38 V",
                    "peak_current": "10 A",
                    "peak_power": "380 W",
                    "reverse_recovery_time": "1 ns",
                },
            },
            (
                "V_WM = 24 V",
                "V_C = 38 V",
                "I_pk = 10 A",
                "P_pk = 380 W",
            ),
        ),
        (
            {
                "kind": "diode",
                "subtype": "led",
                "part_number": "D4",
                "spec": {
                    "forward_voltage": "2 V",
                    "luminous_intensity": "100 mcd",
                    "wavelength": "630 nm",
                    "viewing_angle": "20°",
                    "lens": "clear",
                    "reverse_recovery_time": "1 ns",
                },
            },
            ("V_F = 2 V", "I_V = 100 mcd", "λ = 630 nm", "θ = 20°"),
        ),
        (
            {
                "kind": "diode",
                "subtype": "varactor",
                "part_number": "D5",
                "spec": {
                    "reverse_voltage": "30 V",
                    "minimum_capacitance": "10 pF",
                    "maximum_capacitance": "30 pF",
                    "test_voltage": "5 V",
                    "reverse_recovery_time": "1 ns",
                },
            },
            ("V_R = 30 V", "C = 10 pF–30 pF @ 5 V"),
        ),
        (
            {
                "kind": "transistor",
                "subtype": "bjt",
                "part_number": "Q1",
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
            },
            (
                "V_CEO = 40 V",
                "I_C = 1 A",
                "I_CM = 2 A",
                "P_D = 1 W",
                "h_FE = 100–300",
                "f_T = 100 MHz",
            ),
        ),
        (
            {
                "kind": "transistor",
                "subtype": "mosfet",
                "part_number": "Q2",
                "spec": {
                    "channel": "n",
                    "mode": "enhancement",
                    "drain_source_voltage": "30 V",
                    "continuous_drain_current": "5 A",
                    "peak_drain_current": "10 A",
                    "drain_source_on_resistance": "35 mΩ",
                    "gate_threshold_voltage": "2 V",
                    "gate_charge": "10 nC",
                },
            },
            (
                "V_DS = 30 V",
                "I_D = 5 A",
                "I_DM = 10 A",
                "R_DS(on) = 35 mΩ",
                "V_GS(th) = 2 V",
                "Q_G = 10 nC",
            ),
        ),
        (
            {
                "kind": "transistor",
                "subtype": "jfet",
                "part_number": "Q3",
                "spec": {
                    "channel": "n",
                    "zero_gate_drain_current": "10 mA",
                    "gate_source_cutoff_voltage": "-2 V",
                    "transconductance": "5 mS",
                },
            },
            ("I_DSS = 10 mA", "V_GS(off) = -2 V", "g_m = 5 mS"),
        ),
        (
            {
                "kind": "transistor",
                "subtype": "igbt",
                "part_number": "Q4",
                "spec": {
                    "channel": "n",
                    "collector_emitter_voltage": "600 V",
                    "collector_emitter_saturation_voltage": "2 V",
                    "maximum_gate_emitter_voltage": "20 V",
                    "switching_energy": "1 mJ",
                    "gate_charge": "50 nC",
                },
            },
            (
                "V_CES = 600 V",
                "V_CE(sat) = 2 V",
                "V_GE(max) = 20 V",
                "E_sw = 1 mJ",
                "Q_G = 50 nC",
            ),
        ),
        (
            {
                "kind": "transistor",
                "subtype": "scr",
                "part_number": "Q5",
                "spec": {
                    "repetitive_peak_off_state_voltage": "400 V",
                    "rms_on_state_current": "4 A",
                    "gate_trigger_current": "200 µA",
                },
            },
            ("V_DRM = 400 V", "I_T(RMS) = 4 A", "I_GT = 200 µA"),
        ),
        (
            {
                "kind": "transistor",
                "subtype": "triac",
                "part_number": "Q6",
                "spec": {
                    "repetitive_peak_off_state_voltage": "600 V",
                    "rms_on_state_current": "4 A",
                    "gate_trigger_current": "10 mA",
                },
            },
            ("V_DRM = 600 V", "I_T(RMS) = 4 A", "I_GT = 10 mA"),
        ),
    ),
)
def test_registered_family_presenters_preserve_rating_order(label, expected):
    assert _present(label).specification_lines == expected


def test_preflight_keeps_title_package_divider_and_diode_ratings_in_order():
    job = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "label structure",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "diode",
                    "subtype": "schottky",
                    "part_number": "1N5819",
                    "package": {"id": "DO-204-AL"},
                    "spec": {"reverse_voltage": "40 V", "forward_current": "1 A"},
                }
            ],
        }
    )
    plan = preflight_job(job)
    primitives = plan.pages[0].labels[0].primitives
    sequence = []
    text_segments = []
    row_bottom = None
    for primitive in primitives:
        if isinstance(primitive, text_run_t):
            if row_bottom is not None and primitive.bounds.bottom != row_bottom:
                sequence.append("".join(text_segments))
                text_segments.clear()
            row_bottom = primitive.bounds.bottom
            text_segments.append(primitive.text)
        elif isinstance(primitive, line_t):
            if text_segments:
                sequence.append("".join(text_segments))
                text_segments.clear()
                row_bottom = None
            sequence.append("<divider>")
    sequence.append("".join(text_segments))

    assert sequence == [
        "1N5819",
        "DO-204-AL",
        "<divider>",
        "VR = 40 V",
        "IF = 1 A",
    ]


def test_six_line_bjt_keeps_both_current_ratings_at_the_readability_floor():
    job = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "dense BJT label",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "transistor",
                    "subtype": "bjt",
                    "part_number": "Q1",
                    "package": {"id": "TO-92"},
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
            ],
        }
    )
    label = job.labels[0]
    assert label is not None
    presentation = FAMILY_HANDLERS.resolve(label).present(label)
    label_plan = preflight_job(job).pages[0].labels[0]
    title = next(
        item
        for item in label_plan.primitives
        if isinstance(item, text_run_t) and item.text == "Q1"
    )

    assert title.style.font_size >= 6.0
    assert "I_C = 1 A" in presentation.specification_lines
    assert "I_CM = 2 A" in presentation.specification_lines
