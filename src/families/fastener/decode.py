"""Decode a schema-valid fastener spec into typed records (configuration boundary)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from src.families.fastener.models import (
    COMPATIBLE_MATERIALS,
    HARDNESS_CLASSES,
    INFERRED_MATERIAL,
    fastener_spec_t,
    fastener_subtype_t,
    property_class_t,
)
from src.mechanical.appearance import finish_t, material_t
from src.mechanical.forms import property_family_t
from src.mechanical.resolution import (
    dimension_overrides_t,
    resolve_screw,
    screw_request_t,
    thread_coverage_t,
)
from src.mechanical.standards import resolve_standard
from src.mechanical.threads import parse_thread

_LENGTH = re.compile(r"^\s*(?P<value>\d+(?:\.\d+)?)\s*mm\s*$")


def decode_fastener_spec(
    subtype: str, spec: Mapping[str, Any], path: str
) -> fastener_spec_t:
    """Raise ValueError with a field path for every rejected value."""
    kind = fastener_subtype_t(subtype)
    try:
        thread = parse_thread(spec["thread"])
    except ValueError as error:
        raise ValueError(f"{path}.thread: {error}") from error
    length = _millimetres(spec["length"], f"{path}.length")
    standard = None
    raw_standard = spec.get("standard")
    if raw_standard is not None:
        try:
            standard = resolve_standard(raw_standard["id"], raw_standard.get("edition"))
        except ValueError as error:
            raise ValueError(f"{path}.standard: {error}") from error
        if standard.profile.form is not kind.form:
            raise ValueError(
                f"{path}.standard: {raw_standard['id']} does not cover {subtype}"
            )
    property_class = (
        None
        if "property_class" not in spec
        else property_class_t(spec["property_class"])
    )
    material = None if "material" not in spec else material_t(spec["material"])
    inferred = False
    if property_class is not None:
        _check_property_family(kind, property_class, path)
        if material is None:
            material = INFERRED_MATERIAL.get(property_class)
            inferred = material is not None
        elif material not in COMPATIBLE_MATERIALS[property_class]:
            if not COMPATIBLE_MATERIALS[property_class]:
                raise ValueError(
                    f"{path}.property_class: {property_class.value} names a "
                    "stainless group that is not in the material catalogue; "
                    "omit material"
                )
            raise ValueError(
                f"{path}.property_class: {property_class.value} does not apply to "
                f"material {material.value}"
            )
    if standard is not None and property_class is not None:
        permitted = standard.profile.property_classes
        if permitted is not None and property_class.value not in permitted:
            listed = ", ".join(sorted(permitted))
            raise ValueError(
                f"{path}.property_class: {standard.identity.designation} lists "
                f"{listed}; {property_class.value} is not listed"
            )
    dimensions = spec.get("dimensions", {})
    overrides = dimension_overrides_t(
        **{
            name: _millimetres(value, f"{path}.dimensions.{name}")
            for name, value in dimensions.items()
        }
    )
    request = screw_request_t(
        form=kind.form,
        thread=thread,
        length=length,
        standard=standard,
        coverage=thread_coverage_t(spec.get("thread_coverage", "unspecified")),
        thread_length=(
            None
            if "thread_length" not in spec
            else _millimetres(spec["thread_length"], f"{path}.thread_length")
        ),
        overrides=overrides,
    )
    try:
        geometry = resolve_screw(request)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error
    return fastener_spec_t(
        subtype=kind,
        geometry=geometry,
        property_class=property_class,
        material=material,
        material_inferred=inferred,
        finish=None if "finish" not in spec else finish_t(spec["finish"]),
        manufacturer=spec.get("manufacturer"),
        supplier=spec.get("supplier"),
        supplier_part_number=spec.get("supplier_part_number"),
    )


def _check_property_family(
    kind: fastener_subtype_t, property_class: property_class_t, path: str
) -> None:
    """Tensile classes belong to headed screws, hardness classes to set screws."""
    hardness = property_class in HARDNESS_CLASSES
    expected = kind.form.property_family is property_family_t.HARDNESS
    if hardness == expected:
        return
    if expected:
        raise ValueError(
            f"{path}.property_class: {property_class.value} is a tensile class; "
            f"a {kind.designation} is not under tensile stress and takes a "
            "hardness class (ISO 898-5: 45H; ISO 3506-3: A2-21H, A4-21H, ...)"
        )
    raise ValueError(
        f"{path}.property_class: {property_class.value} is a set screw hardness "
        f"class and does not apply to a {kind.designation}"
    )


def _millimetres(text: str, path: str) -> Decimal:
    match = _LENGTH.match(text)
    if match is None:
        raise ValueError(f"{path}: expected a length in mm, e.g. '12 mm'")
    try:
        value = Decimal(match["value"])
    except InvalidOperation as error:  # pragma: no cover - regex guards this
        raise ValueError(f"{path}: invalid number") from error
    if value <= 0:
        raise ValueError(f"{path}: must be positive")
    return value
