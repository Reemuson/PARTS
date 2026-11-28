"""Pure explicit presenters for typed schema-v1 labels."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

from src.families.diode.presentation import present_diode as _present_diode
from src.families.resistor.presentation import present_resistor as _present_resistor

from src.config.models import (
    capacitor_label_t,
    diode_label_t,
    label_t,
    quantity_t,
    resistor_label_t,
    transistor_label_t,
)
from src.presentation.models import (
    capacitor_application_t,
    capacitor_construction_t,
    capacitor_function_t,
    capacitor_identity_t,
    capacitor_polarisation_t,
    capacitor_safety_class_t,
    capacitor_technology_t,
    drawable_package_instance,
    format_quantity,
    label_content_t,
    presented_package_annotation_t,
    printable_package_designation,
)
from src.packages.models import (
    box_geometry_t,
    radial_bead_geometry_t,
    radial_can_geometry_t,
    radial_disc_geometry_t,
)


def present_label(label: label_t) -> label_content_t:
    if isinstance(label, resistor_label_t):
        return present_resistor(label)
    if isinstance(label, diode_label_t):
        return present_diode(label)
    if isinstance(label, transistor_label_t):
        return present_transistor(label)
    if isinstance(label, capacitor_label_t):
        return present_capacitor(label)
    raise TypeError(f"unsupported label type: {type(label).__name__}")


def present_resistor(label: resistor_label_t) -> label_content_t:
    return _present_resistor(label)


def present_diode(label: diode_label_t) -> label_content_t:
    return _present_diode(label)


def present_transistor(label: transistor_label_t) -> label_content_t:
    values = label.spec.values
    lines: list[str] = []
    subtype = label.subtype
    if subtype in {"bjt", "darlington"}:
        _add(lines, "V_CEO", values.get("collector_emitter_voltage"))
        _add(lines, "I_C", values.get("continuous_collector_current"))
        _add(lines, "I_CM", values.get("peak_collector_current"))
        _add(lines, "P_D", values.get("power_dissipation"))
        gain_min = values.get("dc_current_gain_min")
        gain_max = values.get("dc_current_gain_max")
        if gain_min is not None:
            gain = str(gain_min) if gain_max is None else f"{gain_min}\u2013{gain_max}"
            lines.append(f"h_FE = {gain}")
        _add(lines, "f_T", values.get("transition_frequency"))
        _add(lines, "V_BE(on)", values.get("base_emitter_on_voltage"))
    elif subtype == "mosfet":
        _add(lines, "V_DS", values.get("drain_source_voltage"))
        _add(lines, "I_D", values.get("continuous_drain_current"))
        _add(lines, "I_DM", values.get("peak_drain_current"))
        _add(lines, "R_DS(on)", values.get("drain_source_on_resistance"))
        _add(lines, "V_GS(th)", values.get("gate_threshold_voltage"))
        _add(lines, "Q_G", values.get("gate_charge"))
    elif subtype == "jfet":
        _add(lines, "I_DSS", values.get("zero_gate_drain_current"))
        _add(lines, "V_GS(off)", values.get("gate_source_cutoff_voltage"))
        _add(lines, "g_m", values.get("transconductance"))
    elif subtype == "igbt":
        _add(lines, "V_CES", values.get("collector_emitter_voltage"))
        _add(lines, "V_CE(sat)", values.get("collector_emitter_saturation_voltage"))
        _add(lines, "V_GE(max)", values.get("maximum_gate_emitter_voltage"))
        _add(lines, "E_sw", values.get("switching_energy"))
        _add(lines, "Q_G", values.get("gate_charge"))
    elif subtype in {"scr", "triac"}:
        _add(lines, "V_DRM", values.get("repetitive_peak_off_state_voltage"))
        _add(lines, "I_T(RMS)", values.get("rms_on_state_current"))
        _add(lines, "I_GT", values.get("gate_trigger_current"))
        _add(lines, "V_GT", values.get("gate_trigger_voltage"))
        _add(lines, "I_H", values.get("holding_current"))
    else:
        raise ValueError(f"unsupported transistor presentation subtype: {subtype}")
    return _content(
        label.part_number or subtype,
        _transistor_classification(subtype),
        (),
        label,
        _six(lines),
    )


def present_capacitor(label: capacitor_label_t) -> label_content_t:
    identity = _capacitor_identity(label)
    values = label.spec.values
    capacitance = values.get("capacitance")
    minimum = values.get("minimum_capacitance")
    maximum = values.get("maximum_capacitance")
    tolerance = values.get("tolerance")
    test_frequency = values.get("test_frequency")
    lines: list[str] = []
    if identity.function in {
        capacitor_function_t.VARIABLE,
        capacitor_function_t.TRIMMER,
    }:
        if minimum is None or maximum is None:
            raise ValueError("variable capacitor requires a complete capacitance range")
        capacitance_line = f"C = {_format_value(minimum)}\u2013{_format_value(maximum)}"
    else:
        if capacitance is None:
            raise ValueError("fixed capacitor requires capacitance")
        capacitance_line = f"C = {_format_value(capacitance)}"
        if tolerance is not None and label.part_number is not None:
            capacitance_line += f" \u00b1{_format_value(tolerance)}"
    if test_frequency is not None:
        capacitance_line += f" @ {_format_value(test_frequency)}"
    if (
        label.part_number is not None
        or identity.function is not capacitor_function_t.FIXED
        or test_frequency is not None
    ):
        lines.append(capacitance_line)
    _add(lines, "V_R", values.get("rated_voltage"))
    temperatures = values.get("temperature_range")
    if isinstance(temperatures, tuple):
        minimum, maximum = temperatures
        lower = format(minimum.magnitude, "f").replace("-", "−")
        upper = format(maximum.magnitude, "+f" if maximum.magnitude > 0 else "f")
        upper = upper.replace("-", "−")
        if minimum.unit != maximum.unit:
            lower = f"{lower} {minimum.unit}"
        lines.append(f"T_op = {lower}…{upper} {maximum.unit}")
    if identity.technology is capacitor_technology_t.ALUMINIUM_ELECTROLYTIC:
        _add(lines, "ESR", values.get("esr"))
        _add(lines, "I_ripple", values.get("ripple_current"))
        _add(lines, "I_leak", values.get("leakage_current"))
    elif identity.technology is capacitor_technology_t.TANTALUM:
        _add(lines, "ESR", values.get("esr"))
        _add(lines, "I_leak", values.get("leakage_current"))
        _add(lines, "I_ripple", values.get("ripple_current"))
    else:
        _add(lines, "ESR", values.get("esr"))
        _add(lines, "I_ripple", values.get("ripple_current"))
        _add(lines, "I_leak", values.get("leakage_current"))
    package_line = _capacitor_package_line(label)
    if package_line is not None:
        lines.append(package_line)
    classification = _capacitor_classification(identity, label)
    badges = tuple(
        item
        for item in (
            identity.dielectric,
            None if identity.safety_class is None else identity.safety_class.value,
        )
        if item
    )
    title_value = capacitance if capacitance is not None else minimum
    content = _content(
        label.part_number or _format_value(title_value),
        classification,
        badges,
        label,
        _six(lines),
    )
    return replace(content, capacitor_identity=identity)


def _capacitor_package_line(label: capacitor_label_t) -> str | None:
    instance = drawable_package_instance(label)
    if instance is None:
        return None
    geometry = instance.geometry
    if isinstance(geometry, radial_can_geometry_t):
        pitch = _format_mm(geometry.lead_pitch_mm)
        diameter = _format_mm(geometry.body_diameter_mm)
        height = _format_mm(geometry.body_height_mm)
        return f"P = {pitch} mm; \u00d8{diameter} \u00d7 {height} mm"
    if isinstance(
        geometry,
        (radial_disc_geometry_t, radial_bead_geometry_t, box_geometry_t),
    ):
        return f"Pitch = {_format_mm(geometry.lead_pitch_mm)} mm"
    return None


def _format_mm(value: Decimal) -> str:
    rendered = format(value, "f")
    return rendered.rstrip("0").rstrip(".") if "." in rendered else rendered


def _capacitor_identity(label: capacitor_label_t) -> capacitor_identity_t:
    subtype = label.subtype
    function = (
        capacitor_function_t.TRIMMER
        if subtype == "trimmer"
        else capacitor_function_t.VARIABLE
        if subtype == "variable"
        else capacitor_function_t.FIXED
    )
    technology = {
        "standard": capacitor_technology_t.CERAMIC,
        "ceramic": capacitor_technology_t.CERAMIC,
        "monolithic": capacitor_technology_t.CERAMIC_MULTILAYER,
        "film": capacitor_technology_t.FILM,
        "crossover": capacitor_technology_t.FILM,
        "mica": capacitor_technology_t.MICA,
        "paper": capacitor_technology_t.PAPER,
        "electrolytic": capacitor_technology_t.ALUMINIUM_ELECTROLYTIC,
        "tantalum": capacitor_technology_t.TANTALUM,
        "polymer": capacitor_technology_t.ALUMINIUM_ELECTROLYTIC,
        "supercapacitor": capacitor_technology_t.SUPERCAPACITOR,
        "variable": capacitor_technology_t.CERAMIC,
        "trimmer": capacitor_technology_t.CERAMIC,
    }.get(subtype)
    if technology is None:
        raise ValueError(f"unsupported capacitor presentation subtype: {subtype}")
    dielectric_value = label.spec.values.get("dielectric")
    dielectric = dielectric_value if isinstance(dielectric_value, str) else None
    safety = (
        capacitor_safety_class_t(dielectric)
        if dielectric in {"X1", "X2", "Y1", "Y2"}
        else None
    )
    return capacitor_identity_t(
        function,
        technology,
        capacitor_construction_t.POLYMER if subtype == "polymer" else None,
        None if safety is not None else dielectric,
        capacitor_polarisation_t.POLARISED
        if subtype in {"electrolytic", "tantalum", "polymer", "supercapacitor"}
        else capacitor_polarisation_t.NON_POLARISED,
        safety,
        capacitor_application_t.CROSSOVER if subtype == "crossover" else None,
    )


def _capacitor_classification(
    identity: capacitor_identity_t, label: capacitor_label_t
) -> str:
    if identity.function is capacitor_function_t.TRIMMER:
        return "Trimmer"
    if identity.function is capacitor_function_t.VARIABLE:
        return "Variable"
    if identity.technology is capacitor_technology_t.CERAMIC_MULTILAYER:
        instance = drawable_package_instance(label)
        composer_id = None if instance is None else instance.composer_id.value
        if composer_id == "two-terminal-smd":
            return "MLCC"
        if composer_id is not None:
            return "Monolithic Ceramic"
        return "Multilayer Ceramic"
    if identity.construction is capacitor_construction_t.POLYMER:
        # Keeps the aluminium base technology visible (SPEC 6.5).
        return "Aluminium Polymer"
    return {
        capacitor_technology_t.CERAMIC: "Ceramic",
        capacitor_technology_t.ALUMINIUM_ELECTROLYTIC: "Aluminium Electrolytic",
        capacitor_technology_t.TANTALUM: "Tantalum",
        capacitor_technology_t.FILM: "Film",
        capacitor_technology_t.MICA: "Mica",
        capacitor_technology_t.PAPER: "Paper",
        capacitor_technology_t.SUPERCAPACITOR: "Supercapacitor",
    }[identity.technology]


def _content(
    title: str,
    classification: str | None,
    badges: tuple[str, ...],
    label: label_t,
    lines: tuple[str, ...],
) -> label_content_t:
    instance = drawable_package_instance(label)
    annotation = None
    if instance is not None:
        annotation = presented_package_annotation_t(
            tuple((item.terminal, item.function) for item in label.pinout),
            None,
        )
    designation = printable_package_designation(label)
    return label_content_t(
        title,
        classification,
        badges,
        designation,
        lines,
        label.symbol,
        instance,
        annotation,
    )


def _add(lines: list[str], caption: str, value: object | None) -> None:
    if value is not None:
        lines.append(f"{caption} = {_format_value(value)}")


def _six(lines: list[str]) -> tuple[str, ...]:
    if len(lines) > 6:
        raise ValueError("visible specification policy exceeds six lines")
    return tuple(lines)


def _format_value(value: object) -> str:
    if isinstance(value, quantity_t):
        return format_quantity(value)
    if (
        isinstance(value, tuple)
        and len(value) == 2
        and all(isinstance(item, quantity_t) for item in value)
    ):
        return f"{format_quantity(value[0])}\u2013{format_quantity(value[1])}"
    return str(value)


def _transistor_classification(subtype: str) -> str:
    return {
        "bjt": "BJT",
        "darlington": "Darlington Transistor",
        "mosfet": "MOSFET",
        "jfet": "JFET",
        "igbt": "IGBT",
        "scr": "SCR",
        "triac": "TRIAC",
    }[subtype]
