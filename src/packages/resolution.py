"""Strict typed package-reference decoding and immutable instance resolution."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Any, Mapping

from src.packages.catalogue import package_catalogue_t
from src.packages.models import (
    axial_cylindrical_geometry_t,
    geometry_matches_kind,
    package_body_colour_t,
    package_definition_t,
    package_finish_t,
    package_geometry_kind_t,
    package_geometry_t,
    package_material_t,
    package_reference_t,
    package_refinement_t,
    box_geometry_t,
    radial_bead_geometry_t,
    radial_can_geometry_t,
    radial_disc_geometry_t,
    resolved_package_instance_t,
)


def decode_package_reference(
    raw: Mapping[str, Any], catalogue: package_catalogue_t
) -> package_reference_t:
    """Decode one package object using its canonical definition's field policy."""
    selected_id = raw.get("id")
    if not isinstance(selected_id, str) or not selected_id.strip():
        raise ValueError("package.id must contain text")
    definition = catalogue.definition(selected_id)
    allowed = {"id"}
    policy = definition.refinement_policy
    if policy.allow_material:
        allowed.add("material")
    if policy.allow_finish:
        allowed.add("finish")
    allowed_geometry: set[str] = set()
    if policy.allow_geometry:
        allowed_geometry = package_geometry_fields(definition.geometry_kind)
        allowed.update(allowed_geometry)
    unknown = set(raw).difference(allowed)
    if unknown:
        raise ValueError(f"undeclared package refinement: {sorted(unknown)[0]}")

    geometry = _decode_geometry(definition, raw) if policy.allow_geometry else None
    material, body_colour, selector_finish = _decode_body_style(raw.get("material"))
    finish = _decode_finish(raw["finish"]) if "finish" in raw else selector_finish
    specified = (
        frozenset(allowed_geometry.intersection(raw))
        if policy.allow_geometry
        else frozenset()
    )
    return package_reference_t(
        selected_id,
        package_refinement_t(geometry, material, body_colour, finish, specified),
    )


def resolve_package_reference(
    reference: package_reference_t, catalogue: package_catalogue_t
) -> resolved_package_instance_t:
    """Apply validated refinements without mutating the canonical definition."""
    definition = catalogue.definition(reference.selected_id)
    policy = definition.refinement_policy
    refinement = reference.refinement
    if refinement.geometry is not None and not policy.allow_geometry:
        raise ValueError("geometry refinement is not declared")
    if refinement.material is not None and not policy.allow_material:
        raise ValueError("material refinement is not declared")
    if refinement.finish is not None and not policy.allow_finish:
        raise ValueError("finish refinement is not declared")
    geometry = refinement.geometry or definition.geometry
    if geometry is None:
        raise ValueError("required parametric geometry is missing")
    if not geometry_matches_kind(definition.geometry_kind, geometry):
        raise ValueError("geometry refinement changes the definition geometry family")
    return resolved_package_instance_t(
        definition,
        geometry,
        refinement.material or definition.physical_defaults.material,
        refinement.body_colour or definition.physical_defaults.body_colour,
        refinement.finish or definition.physical_defaults.finish,
        definition.topology,
        definition.composer_id,
        refinement.body_colour,
        refinement.specified_dimensions,
        catalogue.printed_alias(reference.selected_id),
    )


def _decode_geometry(
    definition: package_definition_t, raw: Mapping[str, Any]
) -> package_geometry_t | None:
    if definition.geometry_kind is package_geometry_kind_t.AXIAL_CYLINDRICAL:
        default = definition.geometry
        if default is not None and not isinstance(
            default, axial_cylindrical_geometry_t
        ):
            raise ValueError("definition geometry does not match its family")
        length = _dimension(
            raw, "body_length_mm", None if default is None else default.body_length_mm
        )
        diameter = _dimension(
            raw,
            "body_diameter_mm",
            None if default is None else default.body_diameter_mm,
        )
        if length is None or diameter is None:
            raise ValueError("required parametric geometry is missing")
        axial_candidate = axial_cylindrical_geometry_t(
            length, diameter, None if default is None else default.lead_diameter_mm
        )
        return None if axial_candidate == default else axial_candidate
    if definition.geometry_kind is package_geometry_kind_t.RADIAL_DISC:
        default = definition.geometry
        if default is not None and not isinstance(default, radial_disc_geometry_t):
            raise ValueError("definition geometry does not match its family")
        diameter = _dimension(
            raw,
            "body_diameter_mm",
            None if default is None else default.body_diameter_mm,
        )
        pitch = _dimension(
            raw, "lead_pitch_mm", None if default is None else default.lead_pitch_mm
        )
        lead = _dimension(
            raw,
            "lead_diameter_mm",
            None if default is None else default.lead_diameter_mm,
        )
        if diameter is None or pitch is None or lead is None:
            raise ValueError("required parametric geometry is missing")
        radial_candidate = radial_disc_geometry_t(diameter, pitch, lead)
        return None if radial_candidate == default else radial_candidate
    if definition.geometry_kind is package_geometry_kind_t.RADIAL_BEAD:
        default = definition.geometry
        if default is not None and not isinstance(default, radial_bead_geometry_t):
            raise ValueError("definition geometry does not match its family")
        length = _dimension(
            raw,
            "body_length_mm",
            None if default is None else default.body_length_mm,
        )
        width = _dimension(
            raw, "body_width_mm", None if default is None else default.body_width_mm
        )
        pitch = _dimension(
            raw, "lead_pitch_mm", None if default is None else default.lead_pitch_mm
        )
        lead = _dimension(
            raw,
            "lead_diameter_mm",
            None if default is None else default.lead_diameter_mm,
        )
        if length is None or width is None or pitch is None or lead is None:
            raise ValueError("required parametric geometry is missing")
        bead_candidate = radial_bead_geometry_t(length, width, pitch, lead)
        return None if bead_candidate == default else bead_candidate
    if definition.geometry_kind is package_geometry_kind_t.RADIAL_CAN:
        default = definition.geometry
        if default is not None and not isinstance(default, radial_can_geometry_t):
            raise ValueError("definition geometry does not match its family")
        fields = _dimensions(
            raw,
            default,
            ("body_diameter_mm", "body_height_mm", "lead_pitch_mm", "lead_diameter_mm"),
        )
        can_candidate = radial_can_geometry_t(*fields)
        return None if can_candidate == default else can_candidate
    if definition.geometry_kind is package_geometry_kind_t.BOX:
        default = definition.geometry
        if default is not None and not isinstance(default, box_geometry_t):
            raise ValueError("definition geometry does not match its family")
        fields = _dimensions(
            raw,
            default,
            (
                "body_length_mm",
                "body_height_mm",
                "body_width_mm",
                "lead_pitch_mm",
                "lead_diameter_mm",
            ),
        )
        box_candidate = box_geometry_t(*fields)
        return None if box_candidate == default else box_candidate
    return None


def _dimensions(
    raw: Mapping[str, Any], default: object, names: tuple[str, ...]
) -> tuple[Decimal, ...]:
    """Read declared dimensions, falling back to the definition defaults."""
    values = tuple(
        _dimension(raw, name, None if default is None else getattr(default, name))
        for name in names
    )
    if any(value is None for value in values):
        raise ValueError("required parametric geometry is missing")
    return tuple(value for value in values if value is not None)


def _dimension(
    raw: Mapping[str, Any], field: str, default: Decimal | None
) -> Decimal | None:
    if field not in raw:
        return default
    value = raw[field]
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f"package.{field} must be numeric")
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError(f"package.{field} must be numeric") from error
    if not result.is_finite() or result <= 0:
        raise ValueError(f"package.{field} must be finite and positive")
    return result


# Values of the job's ``package.material`` selector: each names a construction
# material, body colour and finish together.
BODY_STYLES: Mapping[
    str, tuple[package_material_t, package_body_colour_t, package_finish_t]
] = MappingProxyType(
    {
        "epoxy": (
            package_material_t.EPOXY,
            package_body_colour_t.BLACK,
            package_finish_t.MATTE,
        ),
        "glass": (
            package_material_t.GLASS,
            package_body_colour_t.NATURAL,
            package_finish_t.GLOSS,
        ),
        "blue": (
            package_material_t.UNSPECIFIED,
            package_body_colour_t.BLUE,
            package_finish_t.GLOSS,
        ),
        "metallic": (
            package_material_t.METAL,
            package_body_colour_t.METALLIC,
            package_finish_t.METALLIC,
        ),
        "ceramic": (
            package_material_t.CERAMIC,
            package_body_colour_t.TAN,
            package_finish_t.MATTE,
        ),
    }
)


def _decode_body_style(
    value: Any,
) -> tuple[
    package_material_t | None,
    package_body_colour_t | None,
    package_finish_t | None,
]:
    if value is None:
        return None, None, None
    if not isinstance(value, str):
        raise ValueError("package.material must be text")
    try:
        return BODY_STYLES[value]
    except KeyError as error:
        raise ValueError(f"unsupported package body style: {value}") from error


def _decode_finish(value: Any) -> package_finish_t:
    if not isinstance(value, str):
        raise ValueError("package.finish must be text")
    try:
        return package_finish_t(value)
    except ValueError as error:
        raise ValueError(f"unsupported package finish: {value}") from error


def package_geometry_fields(kind: package_geometry_kind_t) -> set[str]:
    if kind is package_geometry_kind_t.AXIAL_CYLINDRICAL:
        return {"body_length_mm", "body_diameter_mm"}
    if kind is package_geometry_kind_t.RADIAL_DISC:
        return {"body_diameter_mm", "lead_pitch_mm", "lead_diameter_mm"}
    if kind is package_geometry_kind_t.RADIAL_BEAD:
        return {
            "body_length_mm",
            "body_width_mm",
            "lead_pitch_mm",
            "lead_diameter_mm",
        }
    if kind is package_geometry_kind_t.RADIAL_CAN:
        return {
            "body_diameter_mm",
            "body_height_mm",
            "lead_pitch_mm",
            "lead_diameter_mm",
        }
    if kind is package_geometry_kind_t.BOX:
        return {
            "body_length_mm",
            "body_height_mm",
            "body_width_mm",
            "lead_pitch_mm",
            "lead_diameter_mm",
        }
    return set()
