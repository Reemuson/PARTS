"""Visible diode-label policy."""

from src.families.contract import drop_order, subtype_label
from src.families.diode.models import diode_label_t
from src.families.rating_lines import rating_values_t, selected_rating_lines
from src.presentation.formatting import format_value
from src.presentation.models import (
    label_content_t,
    printable_package_designation,
    supplied_package_alias,
    drawable_package_instance,
)


def present_diode(label: diode_label_t) -> label_content_t:
    selected = selected_rating_lines(
        "diode",
        label.subtype,
        label.spec.values,
        {"minimum_capacitance": _junction_capacitance},
    )
    return label_content_t(
        label.part_number or label.subtype,
        subtype_label("diode", label.subtype),
        (),
        printable_package_designation(label),
        tuple(line.text for line in selected.lines),
        label.symbol,
        drawable_package_instance(label),
        line_fields=tuple(line.fields for line in selected.lines),
        drop_order=drop_order("diode", label.subtype),
        omitted_fields=selected.omitted_fields,
        package_alias=supplied_package_alias(label),
    )


def _junction_capacitance(values: rating_values_t) -> str:
    minimum = format_value(values["minimum_capacitance"])
    text = f"C = {minimum}–{format_value(values['maximum_capacitance'])}"
    if "test_voltage" in values:
        text += f" @ {format_value(values['test_voltage'])}"
    return text
