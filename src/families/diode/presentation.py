"""Visible diode-label policy."""

from src.config.models import diode_label_t
from src.presentation.formatting import add_line, checked_lines, format_value
from src.presentation.models import (
    label_content_t,
    printable_package_designation,
    drawable_package_instance,
)


def present_diode(label: diode_label_t) -> label_content_t:
    values = label.spec.values
    lines: list[str] = []
    add_line(lines, "V_R", values.get("reverse_voltage"))
    add_line(lines, "I_F", values.get("forward_current"))
    add_line(lines, "V_F", values.get("forward_voltage"))
    if (
        label.subtype
        not in {
            "schottky",
            "zener",
            "tvs",
            "led",
            "varactor",
        }
        and values.get("junction") != "schottky"
    ):
        add_line(lines, "T_rr", values.get("reverse_recovery_time"))
    for caption, field in (
        ("V_Z", "zener_voltage"),
        ("I_ZT", "zener_test_current"),
        ("P_D", "power_dissipation"),
        ("V_BR", "breakdown_voltage"),
        ("V_WM", "stand_off_voltage"),
        ("V_C", "clamp_voltage"),
        ("I_pk", "peak_current"),
        ("P_pk", "peak_power"),
        ("I_V", "luminous_intensity"),
        ("λ", "wavelength"),
        ("θ", "viewing_angle"),
    ):
        add_line(lines, caption, values.get(field))
    minimum, maximum = (
        values.get("minimum_capacitance"),
        values.get("maximum_capacitance"),
    )
    if minimum is not None and maximum is not None:
        text = f"C = {format_value(minimum)}–{format_value(maximum)}"
        if values.get("test_voltage") is not None:
            text += f" @ {format_value(values['test_voltage'])}"
        lines.append(text)
    instance = drawable_package_instance(label)
    return label_content_t(
        label.part_number or label.subtype,
        _classification(label.subtype),
        (),
        printable_package_designation(label),
        checked_lines(lines),
        label.symbol,
        instance,
    )


def _classification(subtype: str) -> str:
    return {
        "fast_recovery": "Fast-Recovery Diode",
        "rectifier": "Rectifier Diode",
        "schottky": "Schottky Diode",
        "signal": "Signal Diode",
        "zener": "Zener Diode",
        "standard": "Diode",
        "dual_series": "Dual Series Diode",
        "dual_common_cathode": "Dual Common-Cathode Diode",
        "dual_common_anode": "Dual Common-Anode Diode",
        "photodiode": "Photodiode",
        "tvs": "TVS Diode",
        "varactor": "Varactor Diode",
        "led": "LED",
    }.get(subtype, subtype)
