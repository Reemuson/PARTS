"""Pure presenters for typed schema-v1 labels."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType
from typing import Mapping

from src.config.models import (
    capacitor_label_t,
    diode_label_t,
    integrated_circuit_label_t,
    label_t,
    quantity_t,
    resistor_label_t,
    transistor_label_t,
)
from src.config.semantics import resolved_symbol_t
from src.packages.schema_v1 import resolved_package_v1_t


@dataclass(frozen=True)
class package_annotation_t:
    terminal_labels: tuple[tuple[str, str], ...]
    body_colour: str | None = None


@dataclass(frozen=True)
class label_content_t:
    title: str
    secondary_text: str | None
    specification_lines: tuple[tuple[str, str], ...]
    symbol: resolved_symbol_t | None
    package: resolved_package_v1_t | None
    package_annotation: package_annotation_t | None


def present_label(label: label_t) -> label_content_t:
    if isinstance(label, resistor_label_t):
        return present_resistor(label)
    if isinstance(label, diode_label_t):
        return present_diode(label)
    if isinstance(label, transistor_label_t):
        return present_transistor(label)
    if isinstance(label, capacitor_label_t):
        return present_capacitor(label)
    if isinstance(label, integrated_circuit_label_t):
        return present_integrated_circuit(label)
    raise TypeError(f"unsupported label type: {type(label).__name__}")


def present_resistor(label: resistor_label_t) -> label_content_t:
    specs = [("Resistance", _format_quantity(label.spec.resistance))]
    _append_quantity(specs, "Tolerance", label.spec.tolerance)
    _append_quantity(specs, "Power rating", label.spec.power_rating)
    _append_quantity(specs, "Temperature coefficient", label.spec.temperature_coefficient)
    title = label.part_number or _format_quantity(label.spec.resistance)
    return _content(title, label, tuple(specs))


def present_diode(label: diode_label_t) -> label_content_t:
    values = label.spec.values
    order = (
        ("reverse_voltage", "Reverse voltage"), ("forward_current", "Forward current"),
        ("forward_voltage", "Forward voltage"), ("reverse_recovery_time", "Reverse recovery time"),
        ("zener_voltage", "Zener voltage"), ("zener_test_current", "Zener test current"),
        ("power_dissipation", "Power dissipation"), ("stand_off_voltage", "Stand-off voltage"),
        ("breakdown_voltage", "Breakdown voltage"), ("clamp_voltage", "Clamp voltage"),
        ("peak_current", "Peak current"), ("peak_power", "Peak power"),
        ("directionality", "Directionality"), ("luminous_intensity", "Luminous intensity"),
        ("wavelength", "Wavelength"), ("viewing_angle", "Viewing angle"), ("lens", "Lens"),
        ("minimum_capacitance", "Minimum capacitance"), ("maximum_capacitance", "Maximum capacitance"),
        ("test_voltage", "Test voltage"),
    )
    return _content(label.part_number or label.subtype, label, _ordered_values(values, order))


def present_transistor(label: transistor_label_t) -> label_content_t:
    values = label.spec.values
    order = (
        ("polarity", "Polarity"), ("channel", "Channel"), ("mode", "Mode"),
        ("power_dissipation", "Power dissipation"), ("collector_emitter_voltage", "Collector-emitter voltage"),
        ("continuous_collector_current", "Continuous collector current"), ("peak_collector_current", "Peak collector current"),
        ("dc_current_gain_min", "Minimum DC current gain"), ("dc_current_gain_max", "Maximum DC current gain"),
        ("transition_frequency", "Transition frequency"), ("base_emitter_on_voltage", "Base-emitter on voltage"),
        ("drain_source_voltage", "Drain-source voltage"), ("continuous_drain_current", "Continuous drain current"),
        ("peak_drain_current", "Peak drain current"), ("drain_source_on_resistance", "Drain-source on resistance"),
        ("gate_threshold_voltage", "Gate threshold voltage"), ("gate_charge", "Gate charge"),
        ("zero_gate_drain_current", "Zero-gate drain current"), ("gate_source_cutoff_voltage", "Gate-source cutoff voltage"),
        ("transconductance", "Transconductance"), ("collector_emitter_saturation_voltage", "Collector-emitter saturation voltage"),
        ("maximum_gate_emitter_voltage", "Maximum gate-emitter voltage"), ("switching_energy", "Switching energy"),
    )
    return _content(label.part_number or label.subtype, label, _ordered_values(values, order))


def present_capacitor(label: capacitor_label_t) -> label_content_t:
    values = label.spec.values
    order = (
        ("capacitance", "Capacitance"), ("rated_voltage", "Rated voltage"), ("tolerance", "Tolerance"),
        ("dielectric", "Dielectric"), ("temperature_range", "Temperature range"), ("esr", "ESR"),
        ("ripple_current", "Ripple current"), ("leakage_current", "Leakage current"),
        ("minimum_capacitance", "Minimum capacitance"), ("maximum_capacitance", "Maximum capacitance"),
        ("test_frequency", "Test frequency"),
    )
    title_value = values.get("capacitance") or values.get("minimum_capacitance")
    title = label.part_number or _format_value(title_value)
    return _content(title, label, _ordered_values(values, order))


def present_integrated_circuit(label: integrated_circuit_label_t) -> label_content_t:
    values = label.spec.values
    order = (("function", "Function"), ("family", "Family"), ("supply_voltage", "Supply voltage"), ("channel_count", "Channel count"))
    return _content(label.part_number or label.subtype, label, _ordered_values(values, order))


def _content(title: str, label: label_t, specs: tuple[tuple[str, str], ...]) -> label_content_t:
    annotation = None
    if label.package is not None:
        annotation = package_annotation_t(
            tuple((item.terminal, item.function) for item in label.pinout),
            getattr(label.package.parameters, "body_colour", None),
        )
    return label_content_t(title, label.subtype, specs, label.symbol, label.package, annotation)


def _append_quantity(lines: list[tuple[str, str]], caption: str, value: quantity_t | None) -> None:
    if value is not None:
        lines.append((caption, _format_quantity(value)))


def _ordered_values(values: Mapping[str, object], order: tuple[tuple[str, str], ...]) -> tuple[tuple[str, str], ...]:
    return tuple((caption, _format_value(values[field])) for field, caption in order if field in values)


def _format_value(value: object) -> str:
    if isinstance(value, quantity_t):
        return _format_quantity(value)
    if isinstance(value, tuple) and len(value) == 2 and all(isinstance(item, quantity_t) for item in value):
        return f"{_format_quantity(value[0])} to {_format_quantity(value[1])}"
    return str(value)


def _format_quantity(value: quantity_t) -> str:
    magnitude = format(value.magnitude, "f")
    return f"{magnitude} {value.unit}"
