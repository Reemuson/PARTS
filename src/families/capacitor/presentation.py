"""Visible capacitor-label policy."""

from __future__ import annotations

from dataclasses import replace

from src.families.capacitor.models import capacitor_label_t
from src.families.capacitor.models import (
    capacitor_construction_t,
    capacitor_identity_t,
    capacitor_technology_t,
)
from src.families.capacitor.semantics import resolve_identity
from src.families.models import quantity_t
from src.packages.models import (
    box_geometry_t,
    package_definition_kind_t,
    radial_bead_geometry_t,
    radial_can_geometry_t,
    radial_disc_geometry_t,
    text_only_package_t,
)
from src.presentation.text_markup import knockout
from src.presentation.formatting import (
    add_line,
    format_decimal,
    format_quantity,
    format_value,
)
from src.presentation.models import (
    drawable_package_instance,
    label_content_t,
    printable_package_designation,
)
from src.symbols.models import capacitor_function_t


def present_capacitor(label: capacitor_label_t) -> label_content_t:
    """Return the final visible content, including legacy knockout tags."""
    identity = resolve_identity(label)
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
        capacitance_line = f"C = {format_value(minimum)}–{format_value(maximum)}"
    else:
        if capacitance is None:
            raise ValueError("fixed capacitor requires capacitance")
        capacitance_line = f"C = {format_value(capacitance)}"
        if tolerance is not None and label.part_number is not None:
            capacitance_line += f" ±{format_value(tolerance)}"
    if test_frequency is not None:
        capacitance_line += f" @ {format_value(test_frequency)}"
    if (
        label.part_number is not None
        or identity.function is not capacitor_function_t.FIXED
        or test_frequency is not None
    ):
        lines.append(capacitance_line)
    add_line(lines, "V_R", values.get("rated_voltage"))
    temperatures = values.get("temperature_range")
    if isinstance(temperatures, tuple):
        low, high = temperatures
        lower = format(low.magnitude, "f").replace("-", "−")
        upper = format(high.magnitude, "+f" if high.magnitude > 0 else "f")
        upper = upper.replace("-", "−")
        if low.unit != high.unit:
            lower = f"{lower} {low.unit}"
        lines.append(f"T_op = {lower}…{upper} {high.unit}")
    if identity.technology is capacitor_technology_t.ALUMINIUM_ELECTROLYTIC:
        add_line(lines, "ESR", values.get("esr"))
        add_line(lines, "I_ripple", values.get("ripple_current"))
        add_line(lines, "I_leak", values.get("leakage_current"))
    elif identity.technology is capacitor_technology_t.TANTALUM:
        add_line(lines, "ESR", values.get("esr"))
        add_line(lines, "I_leak", values.get("leakage_current"))
        add_line(lines, "I_ripple", values.get("ripple_current"))
    else:
        add_line(lines, "ESR", values.get("esr"))
        add_line(lines, "I_ripple", values.get("ripple_current"))
        add_line(lines, "I_leak", values.get("leakage_current"))
    package_line = _package_line(label)
    if package_line is not None:
        lines.append(package_line)
    badges = tuple(
        item
        for item in (
            identity.dielectric,
            None if identity.safety_class is None else identity.safety_class.value,
        )
        if item
    )
    title = label.part_number or format_value(
        capacitance if capacitance is not None else minimum
    )
    specification_lines = tuple(lines)
    if label.part_number is None and identity.function is capacitor_function_t.FIXED:
        # Unnamed fixed parts carry the tolerance in the title.
        if isinstance(tolerance, quantity_t):
            tag = knockout("±" + format_quantity(tolerance))
            title = f"{title} {tag}"
    else:
        specification_lines = _knockout_tolerance(specification_lines)
    content = label_content_t(
        title,
        _classification(identity, label),
        badges,
        printable_package_designation(label),
        specification_lines,
        label.symbol,
        drawable_package_instance(label),
    )
    return replace(content, secondary_text=_secondary_text(content, label))


def _package_line(label: capacitor_label_t) -> str | None:
    instance = drawable_package_instance(label)
    if instance is None:
        return None
    geometry = instance.geometry
    # Catalogue defaults are typical sizes, so only job-specified fields print.
    specified = instance.specified_dimensions
    if isinstance(geometry, radial_can_geometry_t):
        parts: list[str] = []
        if "lead_pitch_mm" in specified:
            parts.append(f"P = {format_decimal(geometry.lead_pitch_mm)} mm")
        diameter = "body_diameter_mm" in specified
        height = "body_height_mm" in specified
        if diameter and height:
            parts.append(
                f"Ø{format_decimal(geometry.body_diameter_mm)} × "
                f"{format_decimal(geometry.body_height_mm)} mm"
            )
        elif diameter:
            parts.append(f"Ø{format_decimal(geometry.body_diameter_mm)} mm")
        elif height:
            parts.append(f"H = {format_decimal(geometry.body_height_mm)} mm")
        return "; ".join(parts) or None
    if isinstance(
        geometry,
        (radial_disc_geometry_t, radial_bead_geometry_t, box_geometry_t),
    ):
        if "lead_pitch_mm" in specified:
            return f"Pitch = {format_decimal(geometry.lead_pitch_mm)} mm"
    return None


def _classification(identity: capacitor_identity_t, label: capacitor_label_t) -> str:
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


def _secondary_text(content: label_content_t, label: capacitor_label_t) -> str:
    """Classification and badges, plus a fixed-size package designation.

    Parametric bodies (disc, bead, radial can, box, axial) are drawn to their
    dimensions, so their generic designation adds nothing.
    """
    # Legacy reversed (white-on-black) dielectric/class tags.
    parts = [
        content.component_classification or "",
        *(knockout(badge) for badge in content.badges),
    ]
    record = label.package_instance
    if isinstance(record, text_only_package_t):
        parts.append(record.printable_designation.value)
    instance = drawable_package_instance(label)
    if (
        instance is not None
        and instance.definition.kind is not package_definition_kind_t.PARAMETRIC
    ):
        parts.append(instance.definition.printable_designation.value)
    return "  ".join(part for part in parts if part)


def _knockout_tolerance(lines: tuple[str, ...]) -> tuple[str, ...]:
    """Show the capacitance tolerance as a legacy knockout tag."""
    if not lines or not lines[0].startswith("C = "):
        return lines
    first = lines[0]
    index = first.find(" ±")
    if index < 0:
        return lines
    return (first[: index + 1] + knockout(first[index + 1 :]), *lines[1:])
