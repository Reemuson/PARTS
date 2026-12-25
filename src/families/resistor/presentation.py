"""Visible resistor-label policy for the primitive-plan route."""

from decimal import Decimal

from src.families.contract import drop_order, subtype_label
from src.core.units import in_base_unit
from src.families.models import quantity_t
from src.families.rating_lines import rating_lines, rating_values_t
from src.families.resistor.models import resistor_label_t, resistor_spec_t
from src.presentation.text_markup import knockout
from src.presentation.formatting import format_quantity
from src.presentation.models import (
    printable_package_designation,
    supplied_package_alias,
    label_content_t,
    drawable_package_instance,
    spec_line_t,
)


def present_resistor(label: resistor_label_t) -> label_content_t:
    resistance = _format_resistance(label.spec.resistance)
    spec_value = (
        resistance if label.part_number and label.part_number != resistance else ""
    )
    if label.spec.tolerance is not None:
        tolerance = f"±{format_quantity(label.spec.tolerance)}"
        if label.part_number:
            spec_value = (
                f"{spec_value} {knockout(tolerance)}"
                if spec_value
                else knockout(tolerance)
            )
        else:
            resistance = f"{resistance} {knockout(tolerance)}"
    value_fields: tuple[str, ...] = ("resistance",)
    if label.spec.tolerance is not None:
        value_fields = ("resistance", "tolerance")
    lines = [spec_line_t(spec_value, value_fields)] if spec_value else []
    lines.extend(
        rating_lines(
            "resistor",
            label.subtype,
            _rating_values(label.spec),
            {"power_rating": _power_rating},
        )
    )
    instance = drawable_package_instance(label)
    designation = printable_package_designation(label)
    alias = supplied_package_alias(label)
    if instance is not None and instance.composer_id.value == "axial-cylindrical":
        designation = "Axial"
        alias = None
    return label_content_t(
        label.part_number or resistance,
        subtype_label("resistor", label.subtype),
        (),
        designation,
        tuple(line.text for line in lines),
        label.symbol,
        instance,
        line_fields=tuple(line.fields for line in lines),
        drop_order=drop_order("resistor", label.subtype),
        package_alias=alias,
    )


def _rating_values(spec: resistor_spec_t) -> rating_values_t:
    ratings = {
        "power_rating": spec.power_rating,
        "temperature_coefficient": spec.temperature_coefficient,
        "temperature_range": spec.temperature_range,
    }
    return {name: value for name, value in ratings.items() if value is not None}


def _power_rating(values: rating_values_t) -> str:
    rating = values["power_rating"]
    assert isinstance(rating, quantity_t)
    return f"P = {_format_power_rating(rating)}"


def _format_resistance(value: quantity_t) -> str:
    ohms = in_base_unit(value.magnitude, value.unit)
    if ohms == 0:
        return "0 Ω"
    exponent = max(-9, min(12, (ohms.adjusted() // 3) * 3))
    prefix = {
        -9: "n",
        -6: "µ",
        -3: "m",
        0: "",
        3: "k",
        6: "M",
        9: "G",
        12: "T",
    }[exponent]
    magnitude = ohms.scaleb(-exponent)
    rendered = format(magnitude, "f")
    if "." in rendered:
        rendered = rendered.rstrip("0").rstrip(".")
    return f"{rendered} {prefix}Ω"


def _format_power_rating(value: quantity_t) -> str:
    watts = value.magnitude
    if value.unit == "mW":
        watts /= Decimal(1000)
    fractions = {
        Decimal("0.0625"): "1/16 W",
        Decimal("0.063"): "1/16 W",
        Decimal("0.125"): "1/8 W",
        Decimal("0.25"): "1/4 W",
        Decimal("0.5"): "1/2 W",
    }
    return fractions.get(watts, format_quantity(value))
