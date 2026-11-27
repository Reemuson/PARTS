"""Visible transistor-label policy."""

from src.config.models import transistor_label_t, quantity_t
from src.presentation.models import (
    label_content_t,
    presented_package_annotation_t,
    format_quantity,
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
    lines = []
    fields = groups.get(label.subtype, ())
    # The compact established label gives the peak rating precedence when
    # both continuous and peak collector current are supplied.
    if (
        label.subtype in {"bjt", "darlington"}
        and values.get("peak_collector_current") is not None
    ):
        fields = tuple(item for item in fields if item[0] != "I_C")
    for caption, field in fields:
        value = (
            values.get(field)
            if isinstance(field, str)
            else tuple(values.get(item) for item in field)
        )
        if value is None or (
            isinstance(value, tuple) and any(item is None for item in value)
        ):
            continue
        lines.append(f"{caption} = {_format(value)}")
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
        tuple(lines),
        label.symbol,
        instance,
        annotation,
    )


def _format(value: object) -> str:
    if isinstance(value, quantity_t):
        return format_quantity(value)
    if isinstance(value, tuple):
        return f"{_format(value[0])}–{_format(value[1])}"
    return str(value)
