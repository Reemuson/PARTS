"""Visible diode-label policy."""

from src.config.models import diode_label_t, quantity_t
from src.presentation.models import (
    label_content_t,
    presented_package_annotation_t,
    format_quantity,
    printable_package_designation,
    drawable_package_instance,
)


def present_diode(label: diode_label_t) -> label_content_t:
    values = label.spec.values
    lines: list[str] = []
    _add(lines, "V_R", values.get("reverse_voltage"))
    _add(lines, "I_F", values.get("forward_current"))
    _add(lines, "V_F", values.get("forward_voltage"))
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
        _add(lines, "T_rr", values.get("reverse_recovery_time"))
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
        _add(lines, caption, values.get(field))
    minimum, maximum = (
        values.get("minimum_capacitance"),
        values.get("maximum_capacitance"),
    )
    if minimum is not None and maximum is not None:
        text = f"C = {_format_value(minimum)}–{_format_value(maximum)}"
        if values.get("test_voltage") is not None:
            text += f" @ {_format_value(values['test_voltage'])}"
        lines.append(text)
    if len(lines) > 6:
        raise ValueError("visible specification policy exceeds six lines")
    instance = drawable_package_instance(label)
    annotation = (
        None
        if instance is None
        else presented_package_annotation_t(
            tuple((item.terminal, item.function) for item in label.pinout), None
        )
    )
    return label_content_t(
        label.part_number or label.subtype,
        _classification(label.subtype),
        (),
        printable_package_designation(label),
        tuple(lines),
        label.symbol,
        instance,
        annotation,
    )


def _add(lines: list[str], caption: str, value: object | None) -> None:
    if value is not None:
        lines.append(f"{caption} = {_format_value(value)}")


def _format_value(value: object) -> str:
    if isinstance(value, quantity_t):
        return format_quantity(value)
    if isinstance(value, tuple) and len(value) == 2:
        return f"{_format_value(value[0])}–{_format_value(value[1])}"
    return str(value)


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
