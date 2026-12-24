"""Fastener field contract, derived from the mechanical registries.

Applicability follows from the component form, the property-class systems, the
grade tables and the registered product standards. Nothing is listed twice: a
new form, class or standard changes this table by itself.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Iterable, Mapping

from src.families.contract_types import (
    field_definition_t,
    field_need_t,
    field_shows_t,
    field_type_t,
    field_use_t,
    kind_contract_t,
    subtype_contract_t,
)
from src.mechanical.forms import (
    FORMS,
    component_form_t,
    coverage_rule_t,
    nut_form_t,
    washer_form_t,
)
from src.mechanical.properties import (
    CLASSES,
    INCH_GRADES,
    finish_t,
    hardness_class_t,
    inch_grade_t,
    material_t,
    property_class_t,
)
from src.mechanical.resolution import thread_coverage_t
from src.mechanical.standards import PRODUCT_STANDARDS
from src.mechanical.threads import thread_family_t

_TEXT = field_definition_t(field_type_t.TEXT)
_LENGTH = field_definition_t(field_type_t.LENGTH)


def _enum(values: Iterable[str]) -> field_definition_t:
    return field_definition_t(field_type_t.ENUM, values=tuple(values))


_DEFINITIONS: Mapping[str, field_definition_t] = MappingProxyType(
    {
        "thread": field_definition_t(field_type_t.THREAD),
        "nominal_size": field_definition_t(field_type_t.SIZE),
        "length": _LENGTH,
        "standard": field_definition_t(field_type_t.STANDARD),
        "property_class": _enum(item.value for item in property_class_t),
        "grade": _enum(item.value for item in inch_grade_t),
        "hardness_class": _enum(item.value for item in hardness_class_t),
        "material": _enum(item.value for item in material_t),
        "finish": _enum(item.value for item in finish_t),
        "thread_coverage": _enum(item.value for item in thread_coverage_t),
        "thread_length": _LENGTH,
        "dimensions": field_definition_t(field_type_t.DIMENSIONS),
        "manufacturer": _TEXT,
        "supplier": _TEXT,
        "supplier_part_number": _TEXT,
    }
)
_REQUIRED = field_use_t(field_need_t.REQUIRED, field_shows_t.TEXT)
_PRINTED = field_use_t(shows=field_shows_t.TEXT)
_form_t = component_form_t | nut_form_t | washer_form_t
# A side view does not show the depth of an internal socket.
_UNPRINTED_DIMENSIONS = frozenset({"socket_depth"})


def _group(form: _form_t) -> str:
    if isinstance(form, washer_form_t):
        return "washer"
    return "nut" if isinstance(form, nut_form_t) else "screw"


def _standards(form: _form_t) -> tuple[str, ...]:
    return tuple(
        designation
        for designation, items in PRODUCT_STANDARDS.items()
        if any(item.profile.form is form for item in items)
    )


def _grade_use(form: _form_t) -> field_use_t | None:
    """A form without generic grades takes one only with a standard."""
    grades = _grades(form)
    if not grades:
        return None
    return field_use_t(
        shows=field_shows_t.TEXT,
        values=grades,
        thread_family=thread_family_t.UNIFIED.value,
        with_fields=() if INCH_GRADES.get(form.subtype) else ("standard",),
        unmet_is_error=True,
    )


def _grades(form: _form_t) -> tuple[str, ...]:
    """Generic grades of the form, and grades a registered profile adds."""
    found = set(INCH_GRADES.get(form.subtype, frozenset()))
    for items in PRODUCT_STANDARDS.values():
        for item in items:
            if item.profile.form is form and item.profile.grades is not None:
                found |= item.profile.grades
    return tuple(item.value for item in inch_grade_t if item in found)


def _fixes_coverage(form: component_form_t) -> bool:
    """Whether the form alone decides the coverage; a standard's rule may too."""
    return form.coverage is not coverage_rule_t.ANY and not any(
        item.profile.form is form and item.profile.thread_rule is not None
        for items in PRODUCT_STANDARDS.values()
        for item in items
    )


def _coverage(form: component_form_t) -> tuple[str, ...]:
    """The coverages the form allows, with or without a standard."""
    if not _fixes_coverage(form):
        return tuple(item.value for item in thread_coverage_t)
    fixed = {
        coverage_rule_t.FULL: thread_coverage_t.FULL,
        coverage_rule_t.PARTIAL: thread_coverage_t.PARTIAL,
    }.get(form.coverage)
    return tuple(
        item.value
        for item in thread_coverage_t
        if fixed is None or item in (fixed, thread_coverage_t.UNSPECIFIED)
    )


def _fields(form: _form_t) -> Mapping[str, field_use_t]:
    fields: dict[str, field_use_t] = {}
    if isinstance(form, washer_form_t):
        fields["nominal_size"] = _REQUIRED
    else:
        fields["thread"] = _REQUIRED
    if isinstance(form, component_form_t):
        fields["length"] = _REQUIRED
    fields["standard"] = field_use_t(shows=field_shows_t.TEXT, values=_standards(form))
    if isinstance(form, washer_form_t):
        fields["hardness_class"] = _PRINTED
    else:
        permitted = CLASSES[form.property_family]
        fields["property_class"] = field_use_t(
            shows=field_shows_t.TEXT,
            values=tuple(item.value for item in property_class_t if item in permitted),
            thread_family=thread_family_t.ISO_METRIC.value,
        )
        grade = _grade_use(form)
        if grade is not None:
            fields["grade"] = grade
    fields["material"] = _PRINTED
    fields["finish"] = _PRINTED
    if isinstance(form, component_form_t):
        fields["thread_coverage"] = field_use_t(
            shows=field_shows_t.ARTWORK, values=_coverage(form)
        )
        # On a form that is always fully threaded it can only repeat the length.
        full = form.coverage is coverage_rule_t.FULL
        fields["thread_length"] = field_use_t(
            shows=(
                field_shows_t.NONE
                if full and _fixes_coverage(form)
                else field_shows_t.TEXT
            ),
            offered=not full,
        )
    fields["dimensions"] = field_use_t(
        shows=field_shows_t.ARTWORK,
        keys=tuple(sorted(form.overrides)),
        unprinted_keys=tuple(sorted(form.overrides & _UNPRINTED_DIMENSIONS)),
    )
    for name in ("manufacturer", "supplier", "supplier_part_number"):
        fields[name] = _PRINTED
    return MappingProxyType(fields)


FASTENER = kind_contract_t(
    kind="fastener",
    label="Fastener",
    definitions=_DEFINITIONS,
    subtypes=MappingProxyType(
        {
            subtype: subtype_contract_t(
                label=form.designation, fields=_fields(form), group=_group(form)
            )
            for subtype, form in FORMS.items()
        }
    ),
)
