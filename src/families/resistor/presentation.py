"""Visible resistor-label policy for the primitive-plan route."""

from decimal import Decimal

from src.config.models import quantity_t, resistor_label_t
from src.presentation.models import (
    printable_package_designation,
    label_content_t,
    presented_package_annotation_t,
)


def present_resistor(label: resistor_label_t) -> label_content_t:
    resistance = _format_resistance(label.spec.resistance)
    lines = [resistance]
    if label.spec.tolerance is not None:
        lines[0] += f" ±{_format_quantity(label.spec.tolerance)}"
    if label.spec.power_rating is not None:
        lines.append(f"P = {_format_quantity(label.spec.power_rating)}")
    if label.spec.temperature_coefficient is not None:
        lines.append(f"TCR = {_format_quantity(label.spec.temperature_coefficient)}")
    if label.spec.temperature_range is not None:
        minimum, maximum = label.spec.temperature_range
        lines.append(
            f"T_op = {_format_quantity(minimum)}–{_format_quantity(maximum)}"
        )
    annotation = None
    if label.package is not None:
        annotation = presented_package_annotation_t(
            tuple((item.terminal, item.function) for item in label.pinout), None
        )
    return label_content_t(
        label.part_number or resistance,
        _classification(label.subtype),
        (),
        printable_package_designation(label),
        tuple(lines),
        label.symbol,
        label.package,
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


def _format_quantity(value: quantity_t) -> str:
    return f"{format(value.magnitude, 'f')} {value.unit}"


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
