"""Semantic snapshots for the established pre-refactor label text contract."""

import pytest

from src.core.resistor_value import (
    resistor_value_t,
    get_3digit_code,
    get_4digit_code,
    get_eia98_code,
)
from src.layout.label_text import format_package_for_text
from src.model.specs import capacitor_spec_t, diode_spec_t, transistor_spec_t


def _snapshot(title: str, package: str, lines: list[str]) -> tuple[str, ...]:
    return (title, format_package_for_text(package), "<horizontal divider>", *lines)


def test_diode_snapshot_preserves_title_package_divider_and_examples():
    spec = diode_spec_t("standard", vr="40 V", if_="1 A")
    assert _snapshot("1N5819", "DO-204-AL", spec.format()) == (
        "1N5819",
        "DO-204-AL",
        "<horizontal divider>",
        "V_R = 40 V",
        "I_F = 1 A",
    )


def test_transistor_snapshot_preserves_title_package_divider_and_order():
    spec = transistor_spec_t(v_ceo="60 V", i_c_cont="1 A")
    assert _snapshot("Q1", "TO-92", spec.format()) == (
        "Q1",
        "TO-92",
        "<horizontal divider>",
        "V_CEO = 60 V",
        "I_C = 1 A",
    )


@pytest.mark.parametrize(
    ("subtype", "spec", "expected"),
    [
        (
            "standard",
            diode_spec_t("standard", vr="40 V", if_="1 A", vf="0.7 V", trr="25 ns"),
            ["V_R = 40 V", "I_F = 1 A", "V_F = 0.7 V", "T_rr = 25 ns"],
        ),
        ("schottky", diode_spec_t("schottky", vr="40 V", trr="5 ns"), ["V_R = 40 V"]),
        (
            "zener",
            diode_spec_t("zener", vz="5.1 V", izt="5 mA", pd="500 mW", vbr="6 V"),
            ["V_Z = 5.1 V", "I_ZT = 5 mA", "P_D = 500 mW", "V_BR = 6 V"],
        ),
        (
            "tvs",
            diode_spec_t(
                "tvs", vwm="24 V", vc="38 V", ipk="10 A", ppk="380 W", trr="1 ns"
            ),
            ["V_WM = 24 V", "V_C = 38 V", "I_pk = 10 A", "P_pk = 380 W"],
        ),
        (
            "led",
            diode_spec_t(
                "led",
                iv="100 mcd",
                wavelength="630 nm",
                view_angle="20 °",
                lens="clear",
                trr="1 ns",
            ),
            ["I_V = 100 mcd", "λ = 630 nm", "θ = 20 °"],
        ),
        (
            "varactor",
            diode_spec_t("varactor", cmin="10", cmax="30", vtest="5 V", trr="1 ns"),
            ["10–30 pF @ 5 V"],
        ),
    ],
)
def test_diode_subtype_order_and_omissions(subtype, spec, expected):
    assert spec.format() == expected


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        (
            transistor_spec_t(
                v_ceo="60 V",
                i_c_cont="1 A",
                i_c_max="2 A",
                p_d="1 W",
                h_fe="100",
                f_t="100 MHz",
                v_be_on="0.7 V",
            ),
            [
                "V_CEO = 60 V",
                "I_C = 1 A",
                "I_CM = 2 A",
                "P_D = 1 W",
                "h_FE = 100",
                "f_T = 100 MHz",
                "V_BE(on) = 0.7 V",
            ],
        ),
        (
            transistor_spec_t(
                v_ds="30 V",
                i_d_cont="5 A",
                i_d_max="10 A",
                r_ds_on="35 mΩ",
                v_gs_th="2 V",
                q_g="10 nC",
            ),
            [
                "V_DS = 30 V",
                "I_D = 5 A",
                "I_DM = 10 A",
                "R_DS(on) = 35 mΩ",
                "V_GS(th) = 2 V",
                "Q_G = 10 nC",
            ],
        ),
        (
            transistor_spec_t(i_dss="10 mA", v_gs_off="-2 V", g_m="5 mS"),
            ["I_DSS = 10 mA", "V_GS(off) = -2 V", "g_m = 5 mS"],
        ),
        (
            transistor_spec_t(
                v_ces="600 V",
                v_ce_sat="2 V",
                v_ge_max="20 V",
                e_switch="1 mJ",
                q_g_igbt="50 nC",
            ),
            [
                "V_CES = 600 V",
                "V_CE(sat) = 2 V",
                "V_GE(max) = 20 V",
                "E_sw = 1 mJ",
                "Q_G = 50 nC",
            ],
        ),
    ],
)
def test_transistor_subtype_group_order(spec, expected):
    assert spec.format() == expected


def test_resistor_snapshot_preserves_compact_value_and_marking_codes():
    value = resistor_value_t(1000)
    assert value.format_value() == "1k"
    assert (get_3digit_code(value), get_4digit_code(value), get_eia98_code(value)) == (
        "102",
        "1001",
        "01B",
    )


def test_capacitor_snapshot_records_provisional_legacy_order():
    spec = capacitor_spec_t(
        "ceramic",
        c="1 nF",
        v_rated="50 V",
        tol="±5%",
        dielectric="C0G",
        t_rated="-55 °C to 125 °C",
        esr="1 Ω",
        i_ripple="1 A",
        i_leak="1 µA",
    )
    assert spec.format() == [
        "C = 1 nF",
        "V_R = 50 V",
        "T_op = -55 °C to 125 °C",
        "ESR = 1 Ω",
        "I_ripple = 1 A",
        "I_leak = 1 µA",
    ]


def test_capacitor_variable_range_and_test_frequency_are_combined():
    assert capacitor_spec_t(
        "variable", c_min="10 pF", c_max="30 pF", f_test="5 V"
    ).format() == ["C = 10 pF–30 pF @ 5 V"]


def test_legacy_formatters_do_not_enforce_the_six_line_limit():
    spec = diode_spec_t(
        "standard",
        vr="40 V",
        if_="1 A",
        vf="0.7 V",
        trr="25 ns",
        vz="5 V",
        izt="5 mA",
        pd="1 W",
    )
    assert len(spec.format()) == 7
