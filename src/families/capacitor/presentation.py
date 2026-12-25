"""Visible capacitor-label policy."""

from __future__ import annotations

from dataclasses import replace
from functools import partial

from src.core.units import format_decimal
from src.families.capacitor.models import capacitor_label_t
from src.families.capacitor.models import (
    capacitor_identity_t,
    capacitor_technology_t,
)
from src.families.capacitor.encodings import capacitance_code
from src.families.capacitor.semantics import resolve_identity
from src.families.contract import drop_order, subtype_label
from src.families.models import printed_text_marking_t, quantity_t
from src.families.rating_lines import rating_lines, rating_values_t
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
    format_quantity,
    format_value,
)
from src.presentation.models import (
    drawable_package_instance,
    label_content_t,
    printable_package_designation,
    supplied_package_alias,
    select_lines,
    spec_line_t,
)
from src.symbols.models import capacitor_function_t


def present_capacitor(label: capacitor_label_t) -> label_content_t:
    """Return the final visible content, including legacy knockout tags."""
    identity = resolve_identity(label)
    values = label.spec.values
    capacitance = values.get("capacitance")
    minimum = values.get("minimum_capacitance")
    tolerance = values.get("tolerance")
    lines = list(
        rating_lines(
            "capacitor",
            label.subtype,
            values,
            {
                "capacitance": partial(
                    _capacitance_line
                    if identity.function is capacitor_function_t.FIXED
                    else _nominal_line,
                    label,
                ),
                "minimum_capacitance": _capacitance_range_line,
                "temperature_range": _temperature_line,
            },
        )
    )
    package_line = _package_line(label)
    if package_line is not None:
        lines.append(spec_line_t(package_line))
    dropped = drop_order("capacitor", label.subtype)
    selected = select_lines(lines, dropped)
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
    specification_lines = tuple(line.text for line in selected.lines)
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
        line_fields=tuple(line.fields for line in selected.lines),
        drop_order=dropped,
        omitted_fields=selected.omitted_fields,
    )
    return replace(
        content,
        secondary_text=_secondary_text(content, label),
        package_alias=(
            supplied_package_alias(label) if _shows_designation(label) else None
        ),
    )


def _nominal_line(label: capacitor_label_t, values: rating_values_t) -> str | None:
    """The nominal value of an adjustable part, when nothing else shows it.

    The title carries it when unnamed, otherwise the calculated code, which a
    printed marking replaces and which only some values have.
    """
    capacitance = values["capacitance"]
    assert isinstance(capacitance, quantity_t)
    if label.part_number is None or (
        not isinstance(label.spec.marking, printed_text_marking_t)
        and capacitance_code(capacitance, None) is not None
    ):
        return None
    return f"C_nom = {format_value(capacitance)}"


def _capacitance_line(label: capacitor_label_t, values: rating_values_t) -> str | None:
    """The value line of a fixed part; the title carries it when unnamed."""
    part_number = label.part_number
    if part_number is None and "test_frequency" not in values:
        return None
    text = f"C = {format_value(values['capacitance'])}"
    if "tolerance" in values and part_number is not None:
        text += f" ±{format_value(values['tolerance'])}"
    return text + _test_frequency(values)


def _capacitance_range_line(values: rating_values_t) -> str:
    minimum = format_value(values["minimum_capacitance"])
    maximum = format_value(values["maximum_capacitance"])
    return f"C = {minimum}–{maximum}" + _test_frequency(values)


def _test_frequency(values: rating_values_t) -> str:
    if "test_frequency" not in values:
        return ""
    return f" @ {format_value(values['test_frequency'])}"


def _temperature_line(values: rating_values_t) -> str:
    temperatures = values["temperature_range"]
    assert isinstance(temperatures, tuple)
    low, high = temperatures
    lower = format(low.magnitude, "f").replace("-", "−")
    upper = format(high.magnitude, "+f" if high.magnitude > 0 else "f")
    upper = upper.replace("-", "−")
    if low.unit != high.unit:
        lower = f"{lower} {low.unit}"
    return f"T_op = {lower}…{upper} {high.unit}"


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
    if identity.technology is capacitor_technology_t.CERAMIC_MULTILAYER:
        instance = drawable_package_instance(label)
        composer_id = None if instance is None else instance.composer_id.value
        if composer_id == "two-terminal-smd":
            return "MLCC"
        if composer_id is not None:
            return "Monolithic Ceramic"
    # The polymer label keeps the aluminium base technology visible (SPEC 6.5).
    return subtype_label("capacitor", label.subtype)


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
    if instance is not None and _shows_designation(label):
        parts.append(instance.definition.printable_designation.value)
    return "  ".join(part for part in parts if part)


def _shows_designation(label: capacitor_label_t) -> bool:
    instance = drawable_package_instance(label)
    return (
        instance is not None
        and instance.definition.kind is not package_definition_kind_t.PARAMETRIC
    )


def _knockout_tolerance(lines: tuple[str, ...]) -> tuple[str, ...]:
    """Show the capacitance tolerance as a legacy knockout tag."""
    if not lines or not lines[0].startswith("C = "):
        return lines
    first = lines[0]
    index = first.find(" ±")
    if index < 0:
        return lines
    return (first[: index + 1] + knockout(first[index + 1 :]), *lines[1:])
