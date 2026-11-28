"""Visible resistor-label policy for the primitive-plan route."""

from decimal import Decimal

from src.config.models import quantity_t, resistor_label_t
from src.planning.text_markup import knockout
from src.presentation.models import (
    format_quantity,
    printable_package_designation,
    label_content_t,
    presented_package_annotation_t,
    drawable_package_instance,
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
    lines = [spec_value] if spec_value else []
    if label.spec.power_rating is not None:
        lines.append(f"P = {_format_power_rating(label.spec.power_rating)}")
    if label.spec.temperature_coefficient is not None:
        lines.append(f"TCR = {format_quantity(label.spec.temperature_coefficient)}")
    if label.spec.temperature_range is not None:
        minimum, maximum = label.spec.temperature_range
        lines.append(f"T_op = {format_quantity(minimum)}–{format_quantity(maximum)}")
    instance = drawable_package_instance(label)
    designation = printable_package_designation(label)
    annotation = None
    if instance is not None:
        if instance.composer_id.value == "axial-cylindrical":
            designation = "Axial"
        annotation = presented_package_annotation_t(
            tuple((item.terminal, item.function) for item in label.pinout), None
        )
    return label_content_t(
        label.part_number or resistance,
        _classification(label.subtype),
        (),
        designation,
        tuple(lines),
        label.symbol,
        instance,
        annotation,
    )


def _classification(subtype: str) -> str:
    """Return the visible resistor function without changing symbol semantics."""
    return {
        "fixed": "Fixed Resistor",
        "adjustable": "Variable Resistor",
        "variable": "Variable Resistor",
        "rheostat": "Rheostat",
        "preset": "Preset Resistor",
        "trimmer_resistor": "Trimmer Resistor",
        "potentiometer": "Potentiometer",
        "trimmer_potentiometer": "Trimmer Potentiometer",
        "trimmer": "Trimmer Potentiometer",
    }[subtype]


def _format_resistance(value: quantity_t) -> str:
    factors = {"Ω": Decimal(1), "kΩ": Decimal(1000), "MΩ": Decimal(1_000_000)}
    ohms = value.magnitude * factors[value.unit]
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
