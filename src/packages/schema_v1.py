"""Schema-v1 package catalogue, decoding, and resolution boundary."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType
from typing import Any, Mapping, NoReturn

from src.core.errors import config_error_t
from src.packages.outline_db import OUTLINES, PACKAGE_ALIASES, PACKAGE_VARIANTS
from src.packages.registry import FAMILY_DRAWERS


@dataclass(frozen=True)
class axial_package_parameters_t:
    body_diameter_mm: Decimal | None = None
    body_length_mm: Decimal | None = None
    lead_pitch_mm: Decimal | None = None
    lead_diameter_mm: Decimal | None = None
    material: str | None = None


@dataclass(frozen=True)
class disc_capacitor_parameters_t:
    lead_pitch_mm: Decimal | None = None
    body_diameter_mm: Decimal | None = None
    lead_diameter_mm: Decimal | None = None
    body_colour: str | None = None
    body_length_mm: Decimal | None = None
    body_width_mm: Decimal | None = None
    body_height_mm: Decimal | None = None


@dataclass(frozen=True)
class tabbed_package_parameters_t:
    pin_count: int | None = None
    body_width_mm: Decimal | None = None
    body_height_mm: Decimal | None = None
    lead_pitch_mm: Decimal | None = None


@dataclass(frozen=True)
class smd_package_parameters_t:
    pin_count: int | None = None
    body_length_mm: Decimal | None = None
    body_width_mm: Decimal | None = None


@dataclass(frozen=True)
class led_package_parameters_t:
    body_diameter_mm: Decimal | None = None
    lead_pitch_mm: Decimal | None = None
    body_colour: str | None = None


@dataclass(frozen=True)
class empty_package_parameters_t:
    pass


package_parameters_t = (
    axial_package_parameters_t
    | disc_capacitor_parameters_t
    | tabbed_package_parameters_t
    | smd_package_parameters_t
    | led_package_parameters_t
    | empty_package_parameters_t
)


@dataclass(frozen=True)
class package_definition_t:
    canonical_id: str
    aliases: tuple[str, ...]
    family_id: str | None
    defaults: package_parameters_t
    terminals: tuple[str, ...]
    support: str


@dataclass(frozen=True)
class resolved_package_v1_t:
    canonical_id: str
    printable_id: str
    family_id: str | None
    parameters: package_parameters_t
    terminals: tuple[str, ...]
    support: str


@dataclass(frozen=True)
class package_warning_t:
    path: str
    message: str


@dataclass(frozen=True)
class package_resolution_t:
    package: resolved_package_v1_t
    warnings: tuple[package_warning_t, ...] = ()


def build_catalogue() -> Mapping[str, package_definition_t]:
    """Build a deterministic immutable view of the existing package catalogue."""
    aliases_by_id: dict[str, list[str]] = {key: [] for key in OUTLINES}
    for alias, target in sorted(PACKAGE_ALIASES.items()):
        if target in aliases_by_id:
            aliases_by_id[target].append(alias)
    for record in PACKAGE_VARIANTS.values():
        base_id = record.get("base_id")
        variant_id = record.get("variant_id")
        if (
            isinstance(base_id, str)
            and isinstance(variant_id, str)
            and base_id in OUTLINES
        ):
            aliases_by_id[base_id].append(variant_id)
    result: dict[str, package_definition_t] = {}
    for canonical_id, entry in sorted(OUTLINES.items()):
        family = entry.get("family_id")
        family_id = family if isinstance(family, str) else None
        defaults = _decode_parameters(family_id, entry.get("params", {}), "package")
        terminals = _terminals(defaults, family_id)
        support = "renderable" if family_id in FAMILY_DRAWERS else "text_only"
        result[canonical_id] = package_definition_t(
            canonical_id,
            tuple(sorted(set(aliases_by_id[canonical_id]))),
            family_id,
            defaults,
            terminals,
            support,
        )
    return MappingProxyType(result)


def resolve_schema_package(
    raw: Mapping[str, Any], *, path: str = "package"
) -> package_resolution_t:
    """Decode one explicit schema-v1 package object."""
    if not isinstance(raw, Mapping):
        _fail(path, "package must be an object with an id")
    if "id" not in raw:
        _fail(f"{path}.id", "required")
    if not isinstance(raw["id"], str) or not raw["id"].strip():
        _fail(f"{path}.id", "must be a non-empty string")
    if "@" in raw["id"]:
        _fail(f"{path}.id", "qualifiers are not accepted in schema v1")
    package_id = raw["id"]
    definition = CATALOGUE.get(package_id)
    if definition is None:
        alias_target = _alias_target(package_id)
        if alias_target is None:
            _fail(f"{path}.id", f"unknown package id {package_id!r}")
        definition = CATALOGUE[alias_target]
        canonical_id = alias_target
    else:
        canonical_id = definition.canonical_id
    allowed = _allowed_fields(definition.defaults)
    for field in raw:
        if field != "id" and field not in allowed:
            _fail(f"{path}.{field}", "unknown package field")
    parameters = _decode_parameters(
        definition.family_id, raw, path, defaults=definition.defaults
    )
    warning: tuple[package_warning_t, ...] = ()
    if definition.support == "text_only":
        warning = (
            package_warning_t(
                path, f"package {canonical_id} is text-only; printing {canonical_id}"
            ),
        )
    return package_resolution_t(
        resolved_package_v1_t(
            canonical_id,
            canonical_id,
            definition.family_id,
            parameters,
            definition.terminals,
            definition.support,
        ),
        warning,
    )


def _alias_target(package_id: str) -> str | None:
    normalised = package_id.strip().upper().replace(" ", "").replace("_", "")
    target = PACKAGE_ALIASES.get(normalised)
    if target in CATALOGUE:
        return target
    variant = PACKAGE_VARIANTS.get(normalised)
    if isinstance(variant, dict):
        target = variant.get("base_id")
        if isinstance(target, str) and target in CATALOGUE:
            return target
    return None


def _allowed_fields(parameters: package_parameters_t) -> set[str]:
    return {field for field in parameters.__dataclass_fields__}


def _decode_parameters(
    family: str | None,
    raw: Mapping[str, Any],
    path: str,
    *,
    defaults: package_parameters_t | None = None,
) -> package_parameters_t:
    cls: type[package_parameters_t]
    if family in {"axial_round_body", "melf"}:
        cls = axial_package_parameters_t
    elif family in {
        "capacitor_disc",
        "capacitor_bead",
        "capacitor_box",
        "capacitor_drop",
        "capacitor_axial_can",
        "capacitor_radial_can",
    }:
        cls = disc_capacitor_parameters_t
    elif family and family.startswith("to"):
        cls = tabbed_package_parameters_t
    elif family and family.startswith("smd"):
        cls = smd_package_parameters_t
    elif family == "led_tht_round":
        cls = led_package_parameters_t
    else:
        cls = empty_package_parameters_t
    values: dict[str, Any] = {}
    for field in cls.__dataclass_fields__:
        if defaults is not None:
            values[field] = getattr(defaults, field)
        if field in raw:
            value = raw[field]
            if field == "pin_count":
                if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                    _fail(f"{path}.{field}", "must be a positive integer")
                values[field] = value
            elif field.endswith("_mm"):
                if not isinstance(value, (int, float, str)) or isinstance(value, bool):
                    _fail(f"{path}.{field}", "must be numeric")
                try:
                    values[field] = Decimal(str(value))
                except Exception:
                    _fail(f"{path}.{field}", "must be numeric")
            else:
                if not isinstance(value, str) or not value.strip():
                    _fail(f"{path}.{field}", "must be a non-empty string")
                values[field] = value
    return cls(**values)


def _terminals(parameters: package_parameters_t, family: str | None) -> tuple[str, ...]:
    if family == "to204_diamond":
        # Two numbered pins plus the can; what the case connects to is part
        # data (onsemi CASE 1-07 has several styles), not a package rule.
        return ("1", "2", "case")
    if family in {"to205_package", "to206_package"}:
        return ("1", "2", "3")
    count = getattr(parameters, "pin_count", None)
    if count is None:
        return ("1", "2")
    return tuple(str(index) for index in range(1, count + 1))


def _fail(path: str, message: str) -> NoReturn:
    raise config_error_t("Invalid schema-v1 package", detail=f"{path}: {message}")


CATALOGUE = build_catalogue()
