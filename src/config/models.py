"""Immutable schema-v1 models and the raw-configuration decoding boundary."""

# The catalogue's technical field maps are intentionally kept on single lines.
# ruff: noqa: E501

from __future__ import annotations

import re
from dataclasses import dataclass, field as dataclass_field
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Any, Mapping

from src.families.capacitor.models import (
    capacitor_label_t,
    capacitor_marking_t,
    capacitor_spec_t,
)
from src.families.capacitor.semantics import POLARISED_SUBTYPES
from src.families.diode.models import diode_label_t, diode_spec_t
from src.families.fastener.decode import decode_fastener_spec
from src.families.fastener.models import fastener_label_t
from src.families.models import printed_text_marking_t, quantity_t, unmarked_marking_t
from src.families.resistor.encodings import decode_smd_code
from src.families.resistor.models import (
    printed_marking_t,
    resistor_label_t,
    resistor_marking_t,
    resistor_spec_t,
    smd_code_scheme_t,
    smd_code_t,
)
from src.families.transistor.models import transistor_label_t, transistor_spec_t

from src.config.schema_validation import validate_schema_v1
from src.core.errors import config_error_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.models import (
    resolved_package_instance_t,
    terminal_assignment_t,
    text_only_package_t,
)
from src.packages.resolution import decode_package_reference, resolve_package_reference
from src.config.semantics import decode_pinout, resolve_symbol


label_t = (
    resistor_label_t
    | diode_label_t
    | transistor_label_t
    | capacitor_label_t
    | fastener_label_t
)


@dataclass(frozen=True)
class job_t:
    schema_version: int
    title: str
    layout: str
    labels: tuple[label_t | None, ...]
    options: Mapping[str, bool] = dataclass_field(
        default_factory=lambda: MappingProxyType({})
    )
    metadata: Mapping[str, Any] = dataclass_field(
        default_factory=lambda: MappingProxyType({})
    )
    schema: str | None = None


_QUANTITY_RE = re.compile(
    r"^\s*(?P<sign>[+-]?)(?P<number>(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(?P<unit>[^\s]+)\s*$"
)
_UNITS = {
    "Ω": ("resistance", "Ω"),
    "ohm": ("resistance", "Ω"),
    "kΩ": ("resistance", "kΩ"),
    "mΩ": ("resistance", "mΩ"),
    "MΩ": ("resistance", "MΩ"),
    "A": ("current", "A"),
    "mA": ("current", "mA"),
    "µA": ("current", "µA"),
    "uA": ("current", "µA"),
    "V": ("voltage", "V"),
    "VAC": ("voltage", "VAC"),
    "VDC": ("voltage", "VDC"),
    "mV": ("voltage", "mV"),
    "kV": ("voltage", "kV"),
    "F": ("capacitance", "F"),
    "pF": ("capacitance", "pF"),
    "nF": ("capacitance", "nF"),
    "µF": ("capacitance", "µF"),
    "uF": ("capacitance", "µF"),
    "mF": ("capacitance", "mF"),
    "W": ("power", "W"),
    "mW": ("power", "mW"),
    "s": ("time", "s"),
    "ms": ("time", "ms"),
    "µs": ("time", "µs"),
    "us": ("time", "µs"),
    "ns": ("time", "ns"),
    "mcd": ("luminous_intensity", "mcd"),
    "Hz": ("frequency", "Hz"),
    "kHz": ("frequency", "kHz"),
    "MHz": ("frequency", "MHz"),
    "GHz": ("frequency", "GHz"),
    "S": ("conductance", "S"),
    "mS": ("conductance", "mS"),
    "µS": ("conductance", "µS"),
    "J": ("energy", "J"),
    "mJ": ("energy", "mJ"),
    "µJ": ("energy", "µJ"),
    "mC": ("charge", "mC"),
    "µC": ("charge", "µC"),
    "nC": ("charge", "nC"),
    "mm": ("length", "mm"),
    "nm": ("length", "nm"),
    "°": ("angle", "°"),
    "%": ("percent", "%"),
    "°C": ("temperature", "°C"),
    "C": ("temperature", "°C"),
    "ppm/°C": ("temperature_coefficient", "ppm/°C"),
    "ppm/K": ("temperature_coefficient", "ppm/K"),
}
# Read-only views for the capability interface.
ACCEPTED_UNITS: Mapping[str, tuple[str, str]] = MappingProxyType(_UNITS)
_FIELD_CATEGORY = {
    "resistance": "resistance",
    "drain_source_on_resistance": "resistance",
    "power_rating": "power",
    "temperature_coefficient": "temperature_coefficient",
    "reverse_recovery_time": "time",
    "wavelength": "length",
    "viewing_angle": "angle",
    "tolerance": "tolerance",
    "transconductance": "conductance",
    "switching_energy": "energy",
    "gate_charge": "charge",
    "gate_source_cutoff_voltage": "voltage",
}
QUANTITY_FIELD_CATEGORIES = MappingProxyType(_FIELD_CATEGORY)
_ELECTRICAL = {
    "resistance",
    "current",
    "voltage",
    "capacitance",
    "power",
    "time",
    "frequency",
    "conductance",
    "energy",
    "charge",
    "length",
    "angle",
    "tolerance",
}


def parse_quantity(
    value: str,
    field: str,
    *,
    reference_category: str | None = None,
    allow_negative_temperature: bool = False,
) -> quantity_t:
    if value.lstrip().startswith(chr(0xB1)):
        if not field.endswith(".tolerance") and field != "tolerance":
            raise _quantity_error(field, "the ± marker is valid only for tolerances")
        value = value.lstrip()[1:].lstrip()
    match = _QUANTITY_RE.fullmatch(value)
    if not match:
        raise _quantity_error(
            field, "expected a decimal magnitude followed by a recognised unit"
        )
    try:
        magnitude = Decimal(f"{match['sign']}{match['number']}")
    except InvalidOperation:
        raise _quantity_error(field, "invalid decimal magnitude")
    unit = match["unit"]
    category_unit = _UNITS.get(unit)
    if category_unit is None:
        raise _quantity_error(field, f"unsupported unit {unit!r}")
    category, canonical = category_unit
    field_name = field.rsplit(".", 1)[-1]
    if not magnitude.is_finite():
        raise _quantity_error(field, "magnitude must be finite")
    if (
        magnitude < 0
        and category in _ELECTRICAL
        and field_name != "gate_source_cutoff_voltage"
    ):
        raise _quantity_error(field, "negative electrical magnitudes are not allowed")
    if magnitude < 0 and category == "temperature" and not allow_negative_temperature:
        raise _quantity_error(
            field, "negative values are allowed only in temperature ranges"
        )
    expected = reference_category or _FIELD_CATEGORY.get(field_name)
    if field_name == "tolerance":
        if category not in {"percent", reference_category}:
            raise _quantity_error(
                field, "tolerance unit is incompatible with its measured quantity"
            )
    elif expected and category != expected:
        raise _quantity_error(field, f"unit category must be {expected}")
    return quantity_t(magnitude, canonical)


def _quantity_error(field: str, message: str) -> config_error_t:
    return config_error_t(
        "Invalid schema-v1 configuration", detail=f"{field}: {message}"
    )


def decode_schema_v1(data: Any) -> job_t:
    validate_schema_v1(data)
    _validate_capacitor_fields(data)
    labels: list[label_t | None] = []
    for index, raw in enumerate(data["labels"]):
        if raw is None:
            labels.append(None)
        else:
            labels.append(_decode_label(raw, index))
    return job_t(
        data["schema_version"],
        data["title"],
        data["layout"],
        tuple(labels),
        MappingProxyType(dict(data.get("options", {}))),
        MappingProxyType(dict(data.get("metadata", {}))),
        data.get("$schema"),
    )


# Capacitor spec fields required by subtype: variable and trimmer capacitors
# state a capacitance range; every other subtype states one capacitance. The
# decoder and the capability interface both read this table.
CAPACITOR_RANGE_SUBTYPES = frozenset({"variable", "trimmer"})
CAPACITOR_RANGE_REQUIRED_FIELDS = ("minimum_capacitance", "maximum_capacitance")
CAPACITOR_DEFAULT_REQUIRED_FIELDS = ("capacitance",)


# A resistor ``band_count`` is accepted only for this subtype on this package
# composer, and then requires a tolerance (see ``_decode_label``).
BAND_COUNT_SUBTYPE = "fixed"
BAND_COUNT_COMPOSER_ID = "axial-cylindrical"
BAND_COUNT_REQUIRED_SPEC_FIELDS = ("tolerance",)


def capacitor_required_fields(subtype: str) -> tuple[str, ...]:
    if subtype in CAPACITOR_RANGE_SUBTYPES:
        return CAPACITOR_RANGE_REQUIRED_FIELDS
    return CAPACITOR_DEFAULT_REQUIRED_FIELDS


def _validate_capacitor_fields(data: Mapping[str, Any]) -> None:
    for index, label in enumerate(data["labels"]):
        _check_capacitor_label(label, index)


def _check_capacitor_label(label: Mapping[str, Any] | None, index: int) -> None:
    if label is None or label["kind"] != "capacitor":
        return
    spec = label.get("spec", {})
    path = f"labels[{index}].spec"
    missing = sorted(set(capacitor_required_fields(label["subtype"])) - spec.keys())
    if missing:
        raise config_error_t(
            "Invalid schema-v1 configuration",
            detail=f"{path}.{missing[0]}: required for subtype {label['subtype']}",
        )


def decode_label_checked(raw: Mapping[str, Any], index: int) -> label_t:
    """Decode one label that already passed schema validation.

    Applies the same per-label checks, in the same order, as
    ``decode_schema_v1`` and raises the same ``config_error_t``. Labels decode
    independently of each other and of the job-level fields.
    """
    _check_capacitor_label(raw, index)
    return _decode_label(raw, index)


def _decode_label(raw: Mapping[str, Any], index: int) -> label_t:
    kind = raw["kind"]
    if kind == "fastener":
        return _decode_fastener_label(raw, index)
    if kind not in {"resistor", "diode", "transistor", "capacitor"}:
        raise config_error_t(
            "Unsupported component family", detail=f"labels[{index}].kind: {kind}"
        )
    package_instance = _decode_package_instance(raw.get("package"), index, kind)
    renderable_package = (
        package_instance
        if isinstance(package_instance, resolved_package_instance_t)
        else None
    )
    pinout = decode_pinout(
        raw.get("pinout"), renderable_package, path=f"labels[{index}].pinout"
    )
    if (
        not pinout
        and renderable_package is not None
        and _uses_default_axial_diode_pinout(raw, renderable_package)
    ):
        pinout = (
            terminal_assignment_t(
                renderable_package.topology.terminals[0].terminal_id.value, "A"
            ),
            terminal_assignment_t(
                renderable_package.topology.terminals[1].terminal_id.value, "K"
            ),
        )
    if (
        not pinout
        and renderable_package is not None
        and kind == "capacitor"
        and raw.get("subtype") in POLARISED_SUBTYPES
        and len(renderable_package.topology.terminals) == 2
    ):
        # Polarised two-terminal capacitors: terminal 1 is positive.
        pinout = (
            terminal_assignment_t(
                renderable_package.topology.terminals[0].terminal_id.value, "+"
            ),
            terminal_assignment_t(
                renderable_package.topology.terminals[1].terminal_id.value, "-"
            ),
        )
    common = dict(
        kind=kind,
        subtype=raw["subtype"],
        part_number=raw.get("part_number"),
        package_instance=package_instance,
        pinout=pinout,
        metadata=MappingProxyType(dict(raw.get("metadata", {}))),
        symbol=resolve_symbol(raw, path=f"labels[{index}]"),
    )
    spec = raw.get("spec", {})
    if kind == "resistor":
        resistance = parse_quantity(
            spec["resistance"],
            f"labels[{index}].spec.resistance",
            reference_category="resistance",
        )
        band_count = spec.get("band_count")
        if band_count is not None:
            if (
                raw["subtype"] != BAND_COUNT_SUBTYPE
                or renderable_package is None
                or renderable_package.composer_id.value != BAND_COUNT_COMPOSER_ID
            ):
                raise _quantity_error(
                    f"labels[{index}].spec.band_count",
                    "a band count requires a fixed axial resistor package",
                )
            for required in BAND_COUNT_REQUIRED_SPEC_FIELDS:
                if required not in spec:
                    raise _quantity_error(
                        f"labels[{index}].spec.band_count",
                        f"an explicit band count requires a {required}",
                    )
        return resistor_label_t(
            **common,
            spec=resistor_spec_t(
                resistance,
                _optional_quantity(spec, "tolerance", index, "resistance"),
                _optional_quantity(spec, "power_rating", index),
                _optional_quantity(spec, "temperature_coefficient", index),
                (
                    _parse_temperature_range(
                        spec["temperature_range"],
                        f"labels[{index}].spec.temperature_range",
                    )
                    if "temperature_range" in spec
                    else None
                ),
                _decode_resistor_marking(
                    spec.get("marking"),
                    resistance,
                    common["package_instance"],
                    f"labels[{index}].spec.marking",
                ),
                band_count,
            ),
        )
    values = _decode_spec(
        {key: value for key, value in spec.items() if key != "marking"}, index, kind
    )
    resolved_values = MappingProxyType(values)
    if kind == "diode":
        return diode_label_t(**common, spec=diode_spec_t(resolved_values))
    if kind == "transistor":
        return transistor_label_t(**common, spec=transistor_spec_t(resolved_values))
    if kind == "capacitor":
        return capacitor_label_t(
            **common,
            spec=capacitor_spec_t(
                resolved_values, _decode_capacitor_marking(spec.get("marking"))
            ),
        )
    raise TypeError(f"unsupported decoded component kind: {kind}")


def _uses_default_axial_diode_pinout(
    raw: Mapping[str, Any], package: resolved_package_instance_t
) -> bool:
    """Return whether a two-terminal diode takes the conventional A/K pinout.

    Axial, MELF and two-terminal SMD diodes mark the cathode end, which is
    terminal 2 in every shipped two-terminal topology. Bidirectional TVS
    diodes have no cathode, and LEDs keep their lens-specific marking, so
    neither receives a default pinout.
    """
    spec = raw.get("spec", {})
    return (
        raw.get("kind") == "diode"
        and raw.get("subtype") != "led"
        and (
            raw.get("subtype") != "tvs"
            or spec.get("directionality") == "unidirectional"
        )
        and len(package.topology.terminals) == 2
        and package.composer_id.value
        in {"axial-cylindrical", "melf", "two-terminal-smd"}
    )


_OHM_FACTORS = {"Ω": Decimal(1), "kΩ": Decimal(1000), "MΩ": Decimal(1000000)}


def _decode_fastener_label(raw: Mapping[str, Any], index: int) -> fastener_label_t:
    """Mechanical branch: the schema already rejects package, pinout and
    electrical spec fields, so no electrical decoding runs here."""
    try:
        spec = decode_fastener_spec(
            raw["subtype"], raw["spec"], f"labels[{index}].spec"
        )
    except ValueError as error:
        raise config_error_t(
            "Invalid fastener specification", detail=str(error)
        ) from error
    return fastener_label_t(
        kind="fastener",
        subtype=raw["subtype"],
        part_number=raw.get("part_number"),
        metadata=MappingProxyType(dict(raw.get("metadata", {}))),
        spec=spec,
    )


def _decode_resistor_marking(
    raw: Mapping[str, Any] | None,
    resistance: quantity_t,
    package_instance: resolved_package_instance_t | None,
    path: str,
) -> resistor_marking_t | None:
    """Decode an explicit physical marking; ``None`` means unspecified.

    A printed code that a standard scheme recognises must decode to the stated
    resistance; a recognised but contradictory code fails. A code no standard
    scheme recognises is kept as an unrecognised manufacturer marking.
    """
    if raw is None:
        return None
    if package_instance is None or package_instance.composer_id.value != (
        "two-terminal-smd"
    ):
        raise _quantity_error(path, "a marking requires an SMD chip package")
    if raw["kind"] == "unmarked":
        return unmarked_marking_t()
    decoded = decode_smd_code(raw["text"])
    if decoded is None:
        # Unknown or manufacturer-specific: keep it exactly as printed and
        # make no claim about the value it represents.
        return printed_marking_t(
            smd_code_t(raw["text"].strip(), smd_code_scheme_t.UNRECOGNISED)
        )
    value, scheme = decoded
    ohms = resistance.magnitude * _OHM_FACTORS[resistance.unit]
    if value != ohms:
        raise _quantity_error(
            path, f"{raw['text']!r} decodes to {value} Ω, not {ohms} Ω"
        )
    return printed_marking_t(smd_code_t(raw["text"].strip().upper(), scheme))


def _decode_capacitor_marking(
    raw: Mapping[str, Any] | None,
) -> capacitor_marking_t | None:
    """Decode an explicit capacitor marking; ``None`` means unspecified.

    Capacitor codes vary by technology and maker, so the text is kept exactly
    as printed and never decoded.
    """
    if raw is None:
        return None
    if raw["kind"] == "unmarked":
        return unmarked_marking_t()
    return printed_text_marking_t(raw["text"].strip())


def _optional_quantity(
    spec: Mapping[str, Any], field: str, index: int, reference: str | None = None
) -> quantity_t | None:
    return (
        parse_quantity(
            spec[field], f"labels[{index}].spec.{field}", reference_category=reference
        )
        if field in spec
        else None
    )


def _decode_spec(spec: Mapping[str, Any], index: int, kind: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for field, value in spec.items():
        path = f"labels[{index}].spec.{field}"
        if isinstance(value, str) and field not in {
            "polarity",
            "channel",
            "mode",
            "directionality",
            "junction",
            "lens",
            "dielectric",
            "temperature_range",
            "function",
            "family",
            "dc_current_gain_min",
            "dc_current_gain_max",
            "breakdown_voltage",
        }:
            reference = None
            if field == "tolerance":
                reference = "capacitance" if kind == "capacitor" else "resistance"
            result[field] = parse_quantity(value, path, reference_category=reference)
        elif field == "temperature_range":
            result[field] = _parse_temperature_range(value, path)
        elif field == "breakdown_voltage":
            result[field] = _parse_quantity_range(value, path, "voltage")
        else:
            result[field] = value
    return result


def _parse_temperature_range(value: str, path: str) -> tuple[quantity_t, quantity_t]:
    parts = value.split("..")
    if len(parts) != 2:
        raise _quantity_error(path, "temperature ranges must use '<min>..<max>'")
    return (
        parse_quantity(
            parts[0],
            path,
            reference_category="temperature",
            allow_negative_temperature=True,
        ),
        parse_quantity(
            parts[1],
            path,
            reference_category="temperature",
            allow_negative_temperature=True,
        ),
    )


def _parse_quantity_range(
    value: str, path: str, reference_category: str
) -> tuple[quantity_t, quantity_t]:
    parts = value.split("..")
    if len(parts) != 2:
        raise _quantity_error(path, "ranges must use '<min>..<max>'")
    return (
        parse_quantity(parts[0], path, reference_category=reference_category),
        parse_quantity(parts[1], path, reference_category=reference_category),
    )


def _decode_package_instance(
    value: Mapping[str, Any] | None, index: int, kind: str
) -> resolved_package_instance_t | text_only_package_t | None:
    if value is None:
        return None
    if value is None or kind not in {"resistor", "diode", "transistor", "capacitor"}:
        return None
    path = f"labels[{index}].package"
    selected_id = value.get("id")
    if not isinstance(selected_id, str) or not selected_id.strip():
        raise config_error_t(
            "Invalid schema-v1 semantic data", detail=f"{path}.id: must contain text"
        )
    try:
        record = SHIPPED_PACKAGE_CATALOGUE.resolve(selected_id)
        if isinstance(record, text_only_package_t):
            if set(value) != {"id"}:
                raise ValueError("text-only package records accept only an id")
            return record
        reference = decode_package_reference(value, SHIPPED_PACKAGE_CATALOGUE)
        return resolve_package_reference(reference, SHIPPED_PACKAGE_CATALOGUE)
    except (KeyError, TypeError, ValueError) as error:
        raise config_error_t(
            "Invalid schema-v1 semantic data", detail=f"{path}: {error}"
        ) from error
