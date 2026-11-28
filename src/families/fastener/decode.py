"""Decode a schema-valid fastener spec into typed records (configuration boundary)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from src.families.fastener.models import (
    CLASSES,
    COMPATIBLE_MATERIALS,
    HARDNESS_MATERIALS,
    INFERRED_MATERIAL,
    hardness_class_t,
    fastener_spec_t,
    fastener_subtype_t,
    property_class_t,
)
from src.mechanical.appearance import finish_t, material_t
from src.mechanical.forms import nut_form_t, property_family_t, washer_form_t
from src.mechanical.nuts import nut_geometry_t, nut_request_t, resolve_nut
from src.mechanical.threads import thread_designation_t
from src.mechanical.resolution import (
    dimension_overrides_t,
    screw_geometry_t,
    resolve_screw,
    screw_request_t,
    thread_coverage_t,
)
from src.mechanical.standards import resolve_standard
from src.mechanical.threads import parse_nominal_size, parse_thread
from src.mechanical.washers import washer_geometry_t, resolve_washer, washer_request_t

# Fields that only describe a screw: a nut has no nominal length or coverage.
_SCREW_ONLY = ("length", "thread_coverage", "thread_length")
_SYSTEMS = {
    property_family_t.TENSILE: "a headed-screw tensile class (ISO 898-1, ISO 3506-1)",
    property_family_t.HARDNESS: "a set screw hardness class (ISO 898-5, ISO 3506-3)",
    property_family_t.NUT: "a regular or high nut class (ISO 898-2, ISO 3506-2)",
    property_family_t.THIN_NUT: "a thin nut class (ISO 898-2, ISO 3506-2)",
}
_EXAMPLES = {
    property_family_t.TENSILE: "such as 8.8 or A2-70",
    property_family_t.HARDNESS: "such as 45H or A2-21H; it is not under tensile stress",
    property_family_t.NUT: "such as 8 or A2-70",
    property_family_t.THIN_NUT: "such as 04 or A2-035",
}
_LENGTH = re.compile(r"^\s*(?P<value>\d+(?:\.\d+)?)\s*mm\s*$")


def decode_fastener_spec(
    subtype: str, spec: Mapping[str, Any], path: str
) -> fastener_spec_t:
    """Raise ValueError with a field path for every rejected value."""
    kind = fastener_subtype_t(subtype)
    thread, size = _identify(kind, spec, path)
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
    hardness = (
        None
        if "hardness_class" not in spec
        else hardness_class_t(spec["hardness_class"])
    )
    property_class = (
        None
        if "property_class" not in spec
        else property_class_t(spec["property_class"])
    )
    material = None if "material" not in spec else material_t(spec["material"])
    inferred = False
    if hardness is not None and material is not None:
        if material not in HARDNESS_MATERIALS[hardness]:
            raise ValueError(
                f"{path}.hardness_class: {hardness.value} is not listed for "
                f"material {material.value}; steel takes 200 HV or 300 HV and "
                "A2 stainless 200 HV (ISO 7089 and related Table 3)"
            )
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
    form = kind.form
    geometry: screw_geometry_t | nut_geometry_t | washer_geometry_t
    try:
        if isinstance(form, washer_form_t):
            assert size is not None
            geometry = resolve_washer(washer_request_t(form, size, standard, overrides))
        elif isinstance(form, nut_form_t):
            assert thread is not None
            geometry = resolve_nut(nut_request_t(form, thread, standard, overrides))
        else:
            assert thread is not None
            geometry = resolve_screw(
                _screw_request(form, thread, standard, overrides, spec, path)
            )
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error
    return fastener_spec_t(
        subtype=kind,
        geometry=geometry,
        property_class=property_class,
        material=material,
        material_inferred=inferred,
        hardness=hardness,
        finish=None if "finish" not in spec else finish_t(spec["finish"]),
        manufacturer=spec.get("manufacturer"),
        supplier=spec.get("supplier"),
        supplier_part_number=spec.get("supplier_part_number"),
    )


def _identify(
    kind: fastener_subtype_t, spec: Mapping[str, Any], path: str
) -> tuple[thread_designation_t | None, Decimal | None]:
    """Identity by form: a thread for screws and nuts, the nominal size of the
    compatible fastener for a washer. Fields of the other kinds are rejected."""
    if kind.is_washer:
        for name in ("thread", *_SCREW_ONLY, "property_class"):
            if name in spec:
                hint = (
                    "a washer is identified by nominal_size, not a thread"
                    if name == "thread"
                    else "a washer has no thread or property class; "
                    "hardness_class states its hardness"
                    if name == "property_class"
                    else "a washer is identified by its nominal size"
                )
                raise ValueError(
                    f"{path}.{name}: does not apply to a {kind.designation}; {hint}"
                )
        if "nominal_size" not in spec:
            raise ValueError(f"{path}.nominal_size: required for a {kind.designation}")
        try:
            return None, parse_nominal_size(spec["nominal_size"])
        except ValueError as error:
            raise ValueError(f"{path}.nominal_size: {error}") from error
    for name in ("nominal_size", "hardness_class"):
        if name in spec:
            raise ValueError(
                f"{path}.{name}: does not apply to a {kind.designation}"
                + (
                    "; it is identified by its thread"
                    if name == "nominal_size"
                    else "; use property_class"
                )
            )
    if "thread" not in spec:
        raise ValueError(f"{path}.thread: required for a {kind.designation}")
    try:
        thread = parse_thread(spec["thread"])
    except ValueError as error:
        raise ValueError(f"{path}.thread: {error}") from error
    if kind.is_nut:
        for name in _SCREW_ONLY:
            if name in spec:
                raise ValueError(
                    f"{path}.{name}: does not apply to a {kind.designation}; "
                    "a nut is identified by its thread"
                )
    elif "length" not in spec:
        raise ValueError(f"{path}.length: required for a {kind.designation}")
    return thread, None


def _screw_request(form, thread, standard, overrides, spec, path) -> screw_request_t:
    return screw_request_t(
        form=form,
        thread=thread,
        length=_millimetres(spec["length"], f"{path}.length"),
        standard=standard,
        coverage=thread_coverage_t(spec.get("thread_coverage", "unspecified")),
        thread_length=(
            None
            if "thread_length" not in spec
            else _millimetres(spec["thread_length"], f"{path}.thread_length")
        ),
        overrides=overrides,
    )


def _check_property_family(
    kind: fastener_subtype_t, property_class: property_class_t, path: str
) -> None:
    """Each part type takes only its own property-class system."""
    form = kind.form
    assert not isinstance(form, washer_form_t)  # washers reject property_class
    family = form.property_family
    if property_class in CLASSES[family]:
        return
    owners = [name for name, members in CLASSES.items() if property_class in members]
    raise ValueError(
        f"{path}.property_class: {property_class.value} is "
        f"{_SYSTEMS[owners[0]]} and does not apply to a {kind.designation}, "
        f"which takes {_SYSTEMS[family]} {_EXAMPLES[family]}"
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
