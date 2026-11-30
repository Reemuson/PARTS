"""Decode a schema-valid fastener spec into typed records (configuration boundary)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Mapping

from src.families.fastener.models import fastener_spec_t, fastener_subtype_t
from src.mechanical.lengths import parse_length
from src.mechanical.properties import (
    CLASSES,
    COMPATIBLE_MATERIALS,
    HARDNESS_MATERIALS,
    GRADE_SCOPES,
    INCH_GRADE_MATERIALS,
    INCH_GRADES,
    INFERRED_MATERIAL,
    finish_t,
    hardness_class_t,
    inch_grade_t,
    material_t,
    property_class_t,
)
from src.mechanical.forms import (
    component_form_t,
    nut_form_t,
    property_family_t,
    washer_form_t,
)
from src.mechanical.nuts import nut_geometry_t, nut_request_t, resolve_nut
from src.mechanical.threads import thread_designation_t
from src.mechanical.resolution import (
    dimension_overrides_t,
    screw_geometry_t,
    resolve_screw,
    screw_request_t,
    thread_coverage_t,
)
from src.mechanical.standard_types import product_standard_t
from src.mechanical.standards import resolve_standard_selection
from src.mechanical.threads import (
    nominal_size_t,
    parse_nominal_size,
    parse_thread,
    thread_family_t,
    thread_form_t,
    thread_role_t,
)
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


def decode_fastener_spec(
    subtype: str, spec: Mapping[str, Any], path: str
) -> fastener_spec_t:
    """Raise ValueError with a field path for every rejected value."""
    kind = fastener_subtype_t(subtype)
    thread, size = _identify(kind, spec, path)
    standard = None
    declared_standard = None
    raw_standard = spec.get("standard")
    if raw_standard is not None:
        try:
            standard, declared_standard = resolve_standard_selection(
                raw_standard["id"],
                raw_standard.get("edition"),
                kind.form,
                raw_standard.get("style"),
                thread,
            )
        except ValueError as error:
            raise ValueError(f"{path}.standard: {error}") from error
    length = (
        _millimetres(spec["length"], f"{path}.length")
        if isinstance(kind.form, component_form_t)
        else None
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
    if hardness is not None:
        _check_hardness(hardness, material, standard, path)
    grade = None if "grade" not in spec else inch_grade_t(spec["grade"])
    if grade is not None:
        if property_class is not None:
            raise ValueError(
                f"{path}.grade: give either an ISO property_class or an inch "
                "grade, not both; they are separate systems"
            )
        material, inferred = _check_grade(
            kind, grade, thread, standard, material, length, path
        )
    if property_class is not None:
        _check_property_family(kind, property_class, path)
        if thread is not None and thread.family is not thread_family_t.ISO_METRIC:
            raise ValueError(
                f"{path}.property_class: {property_class.value} is an ISO "
                f"property class for metric threads; {thread.text} is an inch "
                "thread, so state an inch grade (grade) instead"
            )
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
            assert length is not None
            geometry = resolve_screw(
                _screw_request(form, thread, length, standard, overrides, spec, path)
            )
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error
    return fastener_spec_t(
        subtype=kind,
        geometry=geometry,
        property_class=property_class,
        grade=grade,
        material=material,
        material_inferred=inferred,
        hardness=hardness,
        finish=None if "finish" not in spec else finish_t(spec["finish"]),
        manufacturer=spec.get("manufacturer"),
        supplier=spec.get("supplier"),
        supplier_part_number=spec.get("supplier_part_number"),
        declared_standard=declared_standard,
    )


def _identify(
    kind: fastener_subtype_t, spec: Mapping[str, Any], path: str
) -> tuple[thread_designation_t | None, nominal_size_t | None]:
    """Identity by form: a thread for screws and nuts, the nominal size of the
    compatible fastener for a washer. Fields of the other kinds are rejected."""
    if kind.is_washer:
        for name in ("thread", *_SCREW_ONLY, "property_class", "grade"):
            if name in spec:
                hint = (
                    "a washer is identified by nominal_size, not a thread"
                    if name == "thread"
                    else "a washer has no thread, property class or grade; "
                    "hardness_class states its hardness"
                    if name in ("property_class", "grade")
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
    role = thread_role_t.INTERNAL if kind.is_nut else thread_role_t.EXTERNAL
    if thread.thread_class is not None and thread.thread_class.role is not role:
        wanted = "1B, 2B or 3B" if kind.is_nut else "1A, 2A or 3A"
        raise ValueError(
            f"{path}.thread: class {thread.thread_class.value} is for "
            f"{thread.thread_class.role.value} threads; a {kind.designation} has "
            f"an {role.value} thread ({wanted})"
        )
    if kind.is_nut and thread.thread_form is thread_form_t.UNR:
        raise ValueError(
            f"{path}.thread: {thread.series_symbol} is the UNR external thread "
            f"form; a {kind.designation} has an internal thread (UNC or UNF)"
        )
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


def _screw_request(
    form: component_form_t,
    thread: thread_designation_t,
    length: Decimal,
    standard: product_standard_t | None,
    overrides: dimension_overrides_t,
    spec: Mapping[str, Any],
    path: str,
) -> screw_request_t:
    return screw_request_t(
        form=form,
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


def _check_hardness(
    hardness: hardness_class_t,
    material: material_t | None,
    standard: product_standard_t | None,
    path: str,
) -> None:
    """The generic washer rule, then the selected edition's own table."""
    if material is not None and material not in HARDNESS_MATERIALS[hardness]:
        raise ValueError(
            f"{path}.hardness_class: {hardness.value} is not documented for "
            f"material {material.value}; steel takes 200 HV or 300 HV and "
            "stainless A2 or A4 200 HV"
        )
    if standard is None or standard.profile.hardness_materials is None:
        return
    listed = standard.profile.hardness_materials.get(hardness.value, frozenset())
    if not standard.profile.hardness_materials or (
        material is not None and material not in listed
    ):
        identity = standard.identity
        table = " Table 3" if standard.profile.hardness_materials else ""
        raise ValueError(
            f"{path}.hardness_class: {identity.designation}:{identity.edition}"
            f"{table} does not list {hardness.value}"
            + (f" for {material.value}" if material is not None else "")
            + "; "
            "remove the standard for a non-standard washer"
        )


def _check_grade(
    kind: fastener_subtype_t,
    grade: inch_grade_t,
    thread: thread_designation_t | None,
    standard: product_standard_t | None,
    material: material_t | None,
    length: Decimal | None,
    path: str,
) -> tuple[material_t | None, bool]:
    """An inch grade needs an inch thread and its own part-type system."""
    form = kind.form
    assert not isinstance(form, washer_form_t)  # washers reject grade
    assert thread is not None
    if thread.family is not thread_family_t.UNIFIED:
        raise ValueError(
            f"{path}.grade: {grade.value} is an inch grade; {thread.text} is an "
            "ISO metric thread, so state an ISO property class instead"
        )
    profile_grades = None if standard is None else standard.profile.grades
    permitted = (
        INCH_GRADES.get(kind.value, frozenset())
        if profile_grades is None
        else profile_grades
    )
    if grade not in permitted:
        listed = ", ".join(sorted(item.value for item in permitted)) or "none yet"
        raise ValueError(
            f"{path}.grade: {grade.value} does not apply to a {kind.designation} "
            f"(registered: {listed})"
        )
    if grade in GRADE_SCOPES:
        _check_grade_applicability(kind, grade, thread, length, path)
    if material is None:
        return material_t.STEEL, True
    allowed_materials = (
        INCH_GRADE_MATERIALS if grade in GRADE_SCOPES else frozenset({material_t.STEEL})
    )
    if material not in allowed_materials:
        raise ValueError(
            f"{path}.grade: {grade.value} does not apply to material {material.value}"
        )
    return material, False


def _check_grade_applicability(
    kind: fastener_subtype_t,
    grade: inch_grade_t,
    thread: thread_designation_t,
    length: Decimal | None,
    path: str,
) -> None:
    """A grade covers a nominal diameter range; outside it the grade is not
    defined. Generic hardware of any size may omit the grade."""
    scope = GRADE_SCOPES[grade]
    major = thread.size.major_diameter_mm
    if major < scope.minimum_mm or major > scope.maximum_mm:
        raise ValueError(
            f"{path}.grade: {grade.value} covers {scope.text}; "
            f"{thread.size.text} is outside that range (omit grade for "
            "hardware without a stated grade)"
        )
    if (
        scope.short_length_mm is not None
        and length is not None
        and major <= scope.short_diameter_mm
        and length > scope.short_length_mm
    ):
        raise ValueError(
            f"{path}.grade: {grade.value} applies to {kind.designation}s of "
            f"{thread.size.text} up to {scope.short_length_text} long; "
            "longer parts fall under a lower grade"
        )


def _millimetres(text: str, path: str) -> Decimal:
    """Exact millimetres from a mm or inch length (``lengths.parse_length``)."""
    try:
        return parse_length(text).millimetres
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error
