"""Visible transistor-label policy."""

from src.config.models import transistor_label_t
from src.presentation.formatting import add_line, checked_lines, format_value
from src.presentation.models import (
    label_content_t,
    printable_package_designation,
    drawable_package_instance,
)


_THYRISTOR_FIELDS = (
    ("V_DRM", "repetitive_peak_off_state_voltage"),
    ("I_T(RMS)", "rms_on_state_current"),
    ("I_GT", "gate_trigger_current"),
    ("V_GT", "gate_trigger_voltage"),
    ("I_H", "holding_current"),
)


def present_transistor(label: transistor_label_t) -> label_content_t:
    values = label.spec.values
    groups = {
        "bjt": (
            ("V_CEO", "collector_emitter_voltage"),
            ("I_C", "continuous_collector_current"),
            ("I_CM", "peak_collector_current"),
            ("P_D", "power_dissipation"),
            ("h_FE", ("dc_current_gain_min", "dc_current_gain_max")),
            ("f_T", "transition_frequency"),
            ("V_BE(on)", "base_emitter_on_voltage"),
        ),
        "darlington": (
            ("V_CEO", "collector_emitter_voltage"),
            ("I_C", "continuous_collector_current"),
            ("I_CM", "peak_collector_current"),
            ("P_D", "power_dissipation"),
            ("h_FE", ("dc_current_gain_min", "dc_current_gain_max")),
            ("f_T", "transition_frequency"),
            ("V_BE(on)", "base_emitter_on_voltage"),
        ),
        "mosfet": (
            ("V_DS", "drain_source_voltage"),
            ("I_D", "continuous_drain_current"),
            ("I_DM", "peak_drain_current"),
            ("R_DS(on)", "drain_source_on_resistance"),
            ("V_GS(th)", "gate_threshold_voltage"),
            ("Q_G", "gate_charge"),
        ),
        "jfet": (
            ("I_DSS", "zero_gate_drain_current"),
            ("V_GS(off)", "gate_source_cutoff_voltage"),
            ("g_m", "transconductance"),
        ),
        # SCR and TRIAC (thyristor family): off-state, on-state and gate
        # trigger ratings.
        "scr": _THYRISTOR_FIELDS,
        "triac": _THYRISTOR_FIELDS,
        "igbt": (
            ("V_CES", "collector_emitter_voltage"),
            ("V_CE(sat)", "collector_emitter_saturation_voltage"),
            ("V_GE(max)", "maximum_gate_emitter_voltage"),
            ("E_sw", "switching_energy"),
            ("Q_G", "gate_charge"),
        ),
    }
    lines: list[str] = []
    for caption, field in groups.get(label.subtype, ()):
        if isinstance(field, str):
            add_line(lines, caption, values.get(field))
            continue
        minimum, maximum = (values.get(item) for item in field)
        if minimum is None:
            continue
        # A lone minimum is a lower bound; a lone maximum is not shown.
        if maximum is None:
            lines.append(f"{caption} ≥ {format_value(minimum)}")
        else:
            lines.append(f"{caption} = {format_value(minimum)}–{format_value(maximum)}")
    instance = drawable_package_instance(label)
    classification = {
        "bjt": "BJT",
        "darlington": "Darlington Transistor",
        "mosfet": "MOSFET",
        "jfet": "JFET",
        "igbt": "IGBT",
        "scr": "SCR",
        "triac": "TRIAC",
    }.get(label.subtype, label.subtype)
    return label_content_t(
        label.part_number or label.subtype,
        classification,
        (),
        printable_package_designation(label),
        checked_lines(lines),
        label.symbol,
        instance,
    )
