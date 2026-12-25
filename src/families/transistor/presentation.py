"""Visible transistor-label policy."""

from src.families.contract import drop_order, subtype_label
from src.families.rating_lines import rating_values_t, selected_rating_lines
from src.families.transistor.models import transistor_label_t
from src.presentation.formatting import format_value
from src.presentation.models import (
    label_content_t,
    printable_package_designation,
    supplied_package_alias,
    drawable_package_instance,
)


def present_transistor(label: transistor_label_t) -> label_content_t:
    selected = selected_rating_lines(
        "transistor",
        label.subtype,
        label.spec.values,
        {"dc_current_gain_min": _current_gain},
    )
    return label_content_t(
        label.part_number or label.subtype,
        subtype_label("transistor", label.subtype),
        (),
        printable_package_designation(label),
        tuple(line.text for line in selected.lines),
        label.symbol,
        drawable_package_instance(label),
        line_fields=tuple(line.fields for line in selected.lines),
        drop_order=drop_order("transistor", label.subtype),
        omitted_fields=selected.omitted_fields,
        package_alias=supplied_package_alias(label),
    )


def _current_gain(values: rating_values_t) -> str:
    """A range, or a lower bound when only the minimum is stated."""
    minimum = format_value(values["dc_current_gain_min"])
    maximum = values.get("dc_current_gain_max")
    if maximum is None:
        return f"h_FE ≥ {minimum}"
    return f"h_FE = {minimum}–{format_value(maximum)}"
