"""Check a decoded electrical label against the field contract.

The decoder has already rejected what no mode accepts. These checks report the
rest: wrong unit category, sign or order, an unsuitable package, terminal roles
that contradict the device or each other, a field that does not apply, and every
supplied value that the label will not show. The first five are errors in strict
mode and warnings in compatibility mode. A value that is only not shown, or a
terminal name that is only not recognised, is a warning in both.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Iterator, Mapping

from src.core.diagnostics import (
    E_FIELD_NOT_APPLICABLE,
    E_PACKAGE_INCOMPATIBLE,
    E_PINOUT_ROLE_UNKNOWN,
    E_VALUE_INVALID,
    SEVERITY_ERROR,
    SEVERITY_WARNING,
    STAGE_DECODE,
    W_FIELD_NOT_APPLICABLE,
    W_FIELD_NOT_PRINTED,
    W_PACKAGE_INCOMPATIBLE,
    W_PINOUT_ROLE_UNKNOWN,
    W_VALUE_CONSTRAINT,
    diagnostic_t,
)
from src.core.units import ELECTRICAL_UNITS, in_base_unit
from src.families.contract import (
    FIELD_DEFINITIONS,
    PACKAGE_FIELDS_NOT_SHOWN,
    SHARED_ROLES,
    package_profile,
    package_suitability,
    subtype_contract,
    suitability_t,
)
from src.families.contract_types import (
    base_roles,
    field_shows_t,
    field_type_t,
    field_use_t,
)
from src.families.models import label_base_t, quantity_t
from src.mechanical.resolution import screw_geometry_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.models import resolved_package_instance_t


class strictness_t(Enum):
    """How contract findings are treated. Strict is the engine default."""

    STRICT = "strict"
    COMPAT = "compat"


@dataclass(frozen=True, slots=True)
class _rule_t:
    """The code of a finding in each mode."""

    strict: str
    compat: str


_VALUE = _rule_t(E_VALUE_INVALID, W_VALUE_CONSTRAINT)
_NOT_APPLICABLE = _rule_t(E_FIELD_NOT_APPLICABLE, W_FIELD_NOT_APPLICABLE)
_PACKAGE = _rule_t(E_PACKAGE_INCOMPATIBLE, W_PACKAGE_INCOMPATIBLE)
_ROLE_CONTRADICTS = _rule_t(E_PINOUT_ROLE_UNKNOWN, W_PINOUT_ROLE_UNKNOWN)
_ROLE_UNRECOGNISED = _rule_t(W_PINOUT_ROLE_UNKNOWN, W_PINOUT_ROLE_UNKNOWN)
_NOT_PRINTED = _rule_t(W_FIELD_NOT_PRINTED, W_FIELD_NOT_PRINTED)
_finding_t = tuple[_rule_t, str, str]  # rule, path below the label, message


def check_contract(
    raw: Mapping[str, Any],
    label: label_base_t,
    index: int,
    strictness: strictness_t,
) -> tuple[diagnostic_t, ...]:
    """Return every contract finding for one label, in input order."""
    result = []
    for rule, path, message in _findings(raw, label):
        code = rule.strict if strictness is strictness_t.STRICT else rule.compat
        result.append(
            diagnostic_t(
                code,
                SEVERITY_ERROR if code.startswith("E_") else SEVERITY_WARNING,
                STAGE_DECODE,
                message,
                f"labels[{index}].{path}",
                index,
            )
        )
    return tuple(result)


def _findings(raw: Mapping[str, Any], label: label_base_t) -> Iterator[_finding_t]:
    yield from _package_findings(raw, label)
    yield from _pinout_findings(raw, label)
    contract = subtype_contract(label.kind, label.subtype)
    if contract is None:
        return
    spec = raw.get("spec", {})
    values = _decoded_values(label)
    for name in spec:
        path = f"spec.{name}"
        use = contract.fields.get(name)
        if use is None:
            yield (
                _NOT_APPLICABLE,
                path,
                f"does not apply to subtype {label.subtype}",
            )
            continue
        problem = _value_problem(name, use, values)
        if use.values and FIELD_DEFINITIONS[name].type in _ENUMERATED:
            if spec[name] not in use.values:
                allowed = " or ".join(map(str, use.values))
                problem = f"must be {allowed} for subtype {label.subtype}"
        if problem is not None:
            yield _VALUE, path, problem
        reason = _unprinted_reason(name, use, label, spec)
        if reason is not None:
            yield _NOT_PRINTED, path, f"not printed: {reason}"
        for key in use.unprinted_keys:
            if key in spec[name]:
                yield (
                    _NOT_PRINTED,
                    f"{path}.{key}",
                    "not printed: the drawing does not show it",
                )


def _decoded_values(label: label_base_t) -> Mapping[str, Any]:
    """Decoded values by field name, whichever spec record the family uses."""
    spec = getattr(label, "spec")
    values = getattr(spec, "values", None)
    if values is not None:
        return values
    return {name: getattr(spec, name) for name in spec.__dataclass_fields__}


# -------------------------------------------------------- package and terminals


def _package_findings(
    raw: Mapping[str, Any], label: label_base_t
) -> Iterator[_finding_t]:
    package = label.package_instance
    if package is None:
        return
    record = (
        package.definition
        if isinstance(package, resolved_package_instance_t)
        else package
    )
    package_id = record.package_id.value
    suitability = package_suitability(label.kind, label.subtype, package_id)
    if suitability is suitability_t.INCOMPATIBLE:
        profile = package_profile(label.kind, label.subtype)
        assert profile is not None
        yield (
            _PACKAGE,
            "package.id",
            f"{package_id} does not suit subtype {label.subtype}: {profile.reason}",
        )
    alias = SHIPPED_PACKAGE_CATALOGUE.alias(raw["package"]["id"])
    if alias is not None and alias.subtypes and label.subtype not in alias.subtypes:
        yield (
            _PACKAGE,
            "package.id",
            f"{alias.value} is a name for {' or '.join(alias.subtypes)} parts only; "
            f"use {package_id}",
        )
    if not isinstance(package, resolved_package_instance_t):
        return
    for name in PACKAGE_FIELDS_NOT_SHOWN.get(package.composer_id.value, ()):
        if name in raw["package"]:
            yield (
                _NOT_PRINTED,
                f"package.{name}",
                "not printed: the package drawing does not show it",
            )


def _pinout_findings(
    raw: Mapping[str, Any], label: label_base_t
) -> Iterator[_finding_t]:
    profile = package_profile(label.kind, label.subtype)
    pinout = raw.get("pinout", {})
    if profile is None or not pinout:
        return
    for terminal, function in pinout.items():
        path = f"pinout.{terminal}"
        if not profile.roles:
            yield (
                _NOT_PRINTED,
                path,
                f"not printed: subtype {label.subtype} has no terminal captions",
            )
        elif profile.contradicts_role(function):
            yield (
                _ROLE_CONTRADICTS,
                path,
                f"terminal role {function!r} does not belong to subtype "
                f"{label.subtype}; known roles: {', '.join(profile.roles)}",
            )
        elif not profile.knows_role(function):
            yield (
                _ROLE_UNRECOGNISED,
                path,
                f"unrecognised terminal role {function!r}, used without change; "
                f"known roles: {', '.join(profile.roles)}",
            )
    if profile.roles:
        problem = _pinout_problem(raw, tuple(pinout.values()))
        if problem is not None:
            yield _VALUE, "pinout", problem


def _pinout_problem(raw: Mapping[str, Any], functions: tuple[str, ...]) -> str | None:
    """Why the roles contradict each other, or the device, taken together."""
    names = [function.strip().upper() for function in functions]
    if len(names) > 1 and len(set(names)) == 1:
        if not set(base_roles(names[0])) <= set(SHARED_ROLES):
            return f"every terminal has the role {functions[0]!r}"
    if raw.get("spec", {}).get("directionality") != "bidirectional":
        return None
    electrodes = [
        roles for roles in map(base_roles, names) if not set(roles) <= set(SHARED_ROLES)
    ]
    # Three electrodes can still be a bidirectional pair with a common one.
    if sorted(electrodes) in ([("A",), ("K",)], [("A",), ("C",)]):
        return "a bidirectional TVS diode has no anode or cathode"
    return None


# ---------------------------------------------------------------------- values


_ENUMERATED = (field_type_t.ENUM, field_type_t.INTEGER)


def _value_problem(
    name: str, use: field_use_t, values: Mapping[str, Any]
) -> str | None:
    definition = FIELD_DEFINITIONS[name]
    value = values.get(name)
    if definition.type is field_type_t.NUMBER:
        number = _number(value)
        if number is None:
            return "must be a plain number without a unit"
        if number < 0:
            return "negative values are not allowed"
    elif isinstance(value, quantity_t):
        problem = _quantity_problem(value, name, use)
        if problem is not None:
            return problem
    elif isinstance(value, tuple):
        low, high = (_base_magnitude(item) for item in value)
        return "the minimum exceeds the maximum" if low > high else None
    if definition.at_most is None or definition.at_most not in values:
        return None
    limit = values[definition.at_most]
    if _exceeds(value, limit):
        return f"exceeds {definition.at_most}"
    return None


def _quantity_problem(value: quantity_t, name: str, use: field_use_t) -> str | None:
    definition = FIELD_DEFINITIONS[name]
    categories = use.categories or (definition.category,)
    if ELECTRICAL_UNITS[value.unit].category not in categories:
        return f"unit category must be {' or '.join(map(str, categories))}"
    if definition.units and value.unit not in definition.units:
        return f"unit must be {' or '.join(definition.units)}"
    if value.magnitude < 0 and not definition.signed:
        return "negative values are not allowed"
    return None


def _number(value: Any) -> Decimal | None:
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def _base_magnitude(value: quantity_t) -> Decimal:
    return in_base_unit(value.magnitude, value.unit)


def _exceeds(value: Any, limit: Any) -> bool:
    """Whether a minimum lies above its maximum; false if they do not compare."""
    if isinstance(value, quantity_t) and isinstance(limit, quantity_t):
        return ELECTRICAL_UNITS[value.unit].category == ELECTRICAL_UNITS[
            limit.unit
        ].category and _base_magnitude(value) > _base_magnitude(limit)
    low, high = _number(value), _number(limit)
    return low is not None and high is not None and low > high


# ------------------------------------------------------------------ visibility


def _unprinted_reason(
    name: str, use: field_use_t, label: label_base_t, spec: Mapping[str, Any]
) -> str | None:
    """Why the label cannot show a value, or ``None`` when it can.

    Lines left off a full label are reported by the planner, which alone knows
    the available room.
    """
    if use.shows is field_shows_t.NONE:
        return f"it is kept as data for subtype {label.subtype}"
    missing = [item for item in use.with_fields if item not in spec]
    if missing:
        return f"it needs {' and '.join(missing)}"
    if use.unless is not None and spec.get(use.unless[0]) == use.unless[1]:
        return f"it does not describe a {use.unless[1]} {use.unless[0]}"
    geometry = getattr(getattr(label, "spec"), "geometry", None)
    if (
        name == "thread_length"
        and isinstance(geometry, screw_geometry_t)
        and not geometry.partial_thread_stated
    ):
        return "it is the full length of the thread"
    package = label.package_instance
    if use.composers and not (
        isinstance(package, resolved_package_instance_t)
        and package.composer_id.value in use.composers
    ):
        return "it is shown only on a suitable package drawing"
    known = FIELD_DEFINITIONS[name].known_values
    if known and normalised_text(spec[name]) not in known:
        return f"unrecognised value; known values: {', '.join(known)}"
    return None


TEXT_IGNORES = ("case", "spaces", "hyphens")


def normalised_text(value: Any) -> str:
    """Text compared without what ``TEXT_IGNORES`` names."""
    return "".join(str(value).replace("-", " ").split()).casefold()
