"""Immutable schema-v1 models and the raw-configuration decoding boundary."""

# The catalogue's technical field maps are intentionally kept on single lines.
# ruff: noqa: E501

from __future__ import annotations

import re
from dataclasses import dataclass, field as dataclass_field, replace
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Any, Callable, Mapping

from src.families.capacitor.models import (
    capacitor_label_t,
    capacitor_marking_t,
    capacitor_spec_t,
)
from src.families.contract import (
    CHIP_COMPOSER,
    FIELD_DEFINITIONS,
    fields_for,
    polarised,
    required_fields,
)
from src.families.contract_types import field_type_t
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
from src.families.vacuum_tube.decode import (
    decode_tube_settings,
    decode_vacuum_tube_label,
)
from src.families.vacuum_tube.models import tube_job_settings_t, vacuum_tube_label_t

from src.config.contract_checks import check_contract, strictness_t
from src.config.schema_validation import validate_schema_v1
from src.core.diagnostics import validation_error_t, validation_report_t
from src.core.errors import config_error_t
from src.core.units import (
    ELECTRICAL_UNITS,
    format_decimal,
    has_usable_exponent,
    in_base_unit,
    is_exponent_form,
)
from src.packages.catalogue import (
    RETIRED_PACKAGE_NAMES,
    SHIPPED_PACKAGE_CATALOGUE,
)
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
    | vacuum_tube_label_t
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
    # The unit first: how large an exponent Decimal takes depends on the platform.
    unit = match["unit"]
    unit_record = ELECTRICAL_UNITS.get(unit)
    if unit_record is None:
        raise _quantity_error(field, f"unsupported unit {unit!r}")
    try:
        magnitude = Decimal(f"{match['sign']}{match['number']}")
    except InvalidOperation:
        # The pattern admits only numbers, so the exponent is past Decimal's limit.
        raise _quantity_error(field, "magnitude is out of range")
    category, canonical = unit_record.category, unit_record.canonical
    field_name = field.rsplit(".", 1)[-1]
    definition = FIELD_DEFINITIONS.get(field_name)
    if not magnitude.is_finite():
        raise _quantity_error(field, "magnitude must be finite")
    if not has_usable_exponent(magnitude):
        raise _quantity_error(field, "magnitude is out of range")
    if (
        magnitude < 0
        and category in _ELECTRICAL
        and not (definition is not None and definition.signed)
    ):
        hint = (
            "; enter the magnitude, also for a P-channel or PNP device"
            if category in ("voltage", "current")
            else ""
        )
        raise _quantity_error(
            field, f"negative electrical magnitudes are not allowed{hint}"
        )
    if magnitude < 0 and category == "temperature" and not allow_negative_temperature:
        raise _quantity_error(
            field, "negative values are allowed only in temperature ranges"
        )
    expected = reference_category
    if expected is None and definition is not None and definition.always_enforced:
        expected = definition.category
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


def decode_schema_v1(
    data: Any, *, strictness: strictness_t = strictness_t.STRICT
) -> job_t:
    """Validate and decode a job, raising its first error.

    ``strictness`` decides whether contract findings are errors; see
    ``config/contract_checks.py``.
    """
    validate_schema_v1(data)
    settings = decode_job_settings(data)
    labels: list[label_t | None] = []
    for index, raw in enumerate(data["labels"]):
        if raw is None:
            labels.append(None)
        else:
            labels.append(decode_label_checked(raw, index, strictness, settings))
    return job_t(
        data["schema_version"],
        data["title"],
        data["layout"],
        tuple(labels),
        MappingProxyType(dict(data.get("options", {}))),
        MappingProxyType(dict(data.get("metadata", {}))),
        data.get("$schema"),
    )


def decode_job_settings(data: Mapping[str, Any]) -> tube_job_settings_t:
    """Decode the job-level defaults and definitions that labels refer to."""
    return decode_tube_settings(data.get("vacuum_tube"))


def decode_label_checked(
    raw: Mapping[str, Any],
    index: int,
    strictness: strictness_t = strictness_t.STRICT,
    settings: tube_job_settings_t = tube_job_settings_t(),
) -> label_t:
    """Decode one label that already passed schema validation.

    ``decode_schema_v1`` decodes every label through this function. Labels
    decode independently of each other; ``settings`` holds the job-level
    definitions that a vacuum-tube label may refer to. Contract
    errors raise ``validation_error_t`` with every finding of the label;
    findings that do not prevent printing stay on ``label.findings``.
    """
    decoder = _LABEL_DECODERS.get(raw["kind"])
    if decoder is None:
        raise config_error_t(
            "Unsupported component family",
            detail=f"labels[{index}].kind: {raw['kind']}",
        )
    label = decoder(raw, index, settings)
    findings = check_contract(raw, label, index, strictness)
    if any(item.is_error for item in findings):
        raise validation_error_t(validation_report_t(findings))
    return replace(label, findings=findings) if findings else label


def _check_required_fields(raw: Mapping[str, Any], index: int) -> None:
    """Report the first required field the subtype lacks, by name."""
    kind, subtype = raw["kind"], raw["subtype"]
    required = required_fields(kind, subtype, raw.get("metadata"))
    missing = sorted(set(required) - raw.get("spec", {}).keys())
    if not missing:
        return
    selector = FIELD_DEFINITIONS[missing[0]].type is field_type_t.ENUM
    raise config_error_t(
        "Invalid schema-v1 semantic data"
        if selector
        else "Invalid schema-v1 configuration",
        detail=f"labels[{index}].spec.{missing[0]}: required for subtype {subtype}",
    )


def _decode_tube_label(
    raw: Mapping[str, Any], index: int, settings: tube_job_settings_t
) -> label_t:
    return decode_vacuum_tube_label(raw, f"labels[{index}]", settings, parse_quantity)


def _decode_electrical_label(
    raw: Mapping[str, Any], index: int, _settings: tube_job_settings_t
) -> label_t:
    kind = raw["kind"]
    _check_required_fields(raw, index)
    package_instance = _decode_package_instance(raw.get("package"), index)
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
        and polarised(kind, raw["subtype"])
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
            band_use = fields_for(kind, raw["subtype"]).get("band_count")
            if (
                band_use is None
                or renderable_package is None
                or renderable_package.composer_id.value not in band_use.composers
            ):
                raise _quantity_error(
                    f"labels[{index}].spec.band_count",
                    "a band count requires a fixed axial resistor package",
                )
            for required in band_use.with_fields:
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
                    renderable_package,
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


def _decode_fastener_label(
    raw: Mapping[str, Any], index: int, _settings: tube_job_settings_t
) -> fastener_label_t:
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
    if package_instance is None or package_instance.composer_id.value != CHIP_COMPOSER:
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
    ohms = in_base_unit(resistance.magnitude, resistance.unit)
    if value != ohms:
        raise _quantity_error(
            path,
            f"{raw['text']!r} decodes to {format_decimal(value)} Ω, "
            f"not {format_decimal(ohms)} Ω",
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
    """Parse each value as its field definition says; other types pass through."""
    result: dict[str, Any] = {}
    for field, value in spec.items():
        path = f"labels[{index}].spec.{field}"
        definition = FIELD_DEFINITIONS[field]
        if definition.type is field_type_t.QUANTITY:
            reference = None
            if field == "tolerance":
                reference = "capacitance" if kind == "capacitor" else "resistance"
            result[field] = parse_quantity(value, path, reference_category=reference)
        elif field == "temperature_range":
            result[field] = _parse_temperature_range(value, path)
        elif definition.type is field_type_t.RANGE:
            assert definition.category is not None
            result[field] = _parse_quantity_range(value, path, definition.category)
        elif definition.type is field_type_t.NUMBER:
            result[field] = _bounded_number(value, path)
        else:
            result[field] = value
    return result


_label_decoder_t = Callable[[Mapping[str, Any], int, tube_job_settings_t], label_t]
_LABEL_DECODERS: Mapping[str, _label_decoder_t] = MappingProxyType(
    {
        "resistor": _decode_electrical_label,
        "diode": _decode_electrical_label,
        "transistor": _decode_electrical_label,
        "capacitor": _decode_electrical_label,
        "fastener": _decode_fastener_label,
        "vacuum_tube": _decode_tube_label,
    }
)
"""One decoder per kind the engine can render, after schema validation."""


def _bounded_number(value: str, path: str) -> str:
    """Reject an extreme exponent; the contract checks judge other text."""
    try:
        number = Decimal(value.strip())
    except InvalidOperation:
        if is_exponent_form(value):
            raise _quantity_error(path, "magnitude is out of range")
        return value
    if number.is_finite() and not has_usable_exponent(number):
        raise _quantity_error(path, "magnitude is out of range")
    return value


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
    value: Mapping[str, Any] | None, index: int
) -> resolved_package_instance_t | text_only_package_t | None:
    if value is None:
        return None
    path = f"labels[{index}].package"
    selected_id = value.get("id")
    if not isinstance(selected_id, str) or not selected_id.strip():
        raise config_error_t(
            "Invalid schema-v1 semantic data", detail=f"{path}.id: must contain text"
        )
    try:
        record = SHIPPED_PACKAGE_CATALOGUE.resolve(selected_id)
    except KeyError as error:
        retired = RETIRED_PACKAGE_NAMES.get(selected_id)
        if retired is not None:
            raise config_error_t(
                "Invalid schema-v1 semantic data",
                detail=f"{path}: package name {selected_id!r} was removed in PARTS "
                f"0.6.1; use {retired}, the same package",
            ) from error
        similar = " or ".join(SHIPPED_PACKAGE_CATALOGUE.similar_names(selected_id))
        raise config_error_t(
            "Invalid schema-v1 semantic data",
            detail=f"{path}: unknown package {selected_id!r}"
            + (f"; did you mean {similar}?" if similar else ""),
        ) from error
    try:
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
