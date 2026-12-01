"""Versioned, JSON-serialisable description of what this engine accepts.

Every value is read from the schema or from the registry the engine itself
uses, so the description cannot drift from the validation it describes.
Information the engine does not hold is reported as ``unknown`` rather than
guessed. Each section carries an ``authority``:

``schema``      enforced by the job JSON schema
``engine``      enforced by decoding, preflight or a registry in code
``advisory``    informative only; the engine does not reject its absence
``unknown``     not published by the engine
"""

from __future__ import annotations

import json
from typing import Any, Mapping

from src.config import models
from src.config.schema_validation import SCHEMA_PATH
from src.families.capacitor.semantics import FIXED_SUBTYPES, POLARISED_SUBTYPES
from src.families.fastener.models import fastener_subtype_t
from src.families.registry import FAMILY_HANDLERS
from src.mechanical.standards import PRODUCT_STANDARDS
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.models import package_definition_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import layout_scale

CAPABILITIES_VERSION = 1

_MM_PER_POINT = 25.4 / 72.0


def capabilities() -> dict[str, Any]:
    """Return the capability description as plain JSON-serialisable data."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    kinds = _schema_kinds(schema)
    supported = sorted(FAMILY_HANDLERS.kinds)
    return {
        "capabilities_version": CAPABILITIES_VERSION,
        "schema": {
            "id": schema["$id"],
            "version": schema["properties"]["schema_version"]["const"],
            "job_fields": sorted(schema["properties"]),
            "options": {
                name: _describe(prop)
                for name, prop in schema["$defs"]["options"]["properties"].items()
            },
        },
        "kinds": {
            "schema": sorted(kinds),
            "renderable": supported,
            "schema_only_unsupported": sorted(set(kinds) - set(supported)),
            "details": _kind_details(schema, kinds, supported),
        },
        "families": [{"id": item.family_id} for item in FAMILY_HANDLERS.registrations],
        "packages": _packages(),
        "layouts": _layouts(),
        "units": _units(),
        "rules": _rules(),
        "fasteners": _fasteners(schema),
    }


def _describe(prop: Mapping[str, Any]) -> dict[str, Any]:
    if "$ref" in prop:
        return {"format": prop["$ref"].rsplit("/", 1)[-1]}
    if "enum" in prop:
        return {"enum": list(prop["enum"])}
    if "const" in prop:
        return {"const": prop["const"]}
    result: dict[str, Any] = {"type": prop.get("type")}
    if "pattern" in prop:
        result["pattern"] = prop["pattern"]
    return result


def _label_branches(schema: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return schema["$defs"]["label"]["oneOf"]


def _branch_kind_and_properties(
    branch: Mapping[str, Any],
) -> tuple[str, dict[str, Any], list[str]]:
    """Merge a label branch (direct or ``allOf``) into kind, properties, required."""
    parts = branch.get("allOf", [branch])
    properties: dict[str, Any] = {}
    required: list[str] = []
    for part in parts:
        if "$ref" in part:
            continue
        properties.update(part.get("properties", {}))
        required.extend(part.get("required", []))
    return properties["kind"]["const"], properties, required


def _schema_kinds(schema: Mapping[str, Any]) -> list[str]:
    return [_branch_kind_and_properties(b)[0] for b in _label_branches(schema)]


_SPEC_DEFINITIONS = {
    "resistor": "resistor_spec",
    "diode": "diode_spec",
    "transistor": "transistor_spec",
    "capacitor": "capacitor_spec",
    "fastener": "fastener_spec",
    "integrated_circuit": "integrated_circuit_spec",
}


def _kind_details(
    schema: Mapping[str, Any], kinds: list[str], supported: list[str]
) -> dict[str, Any]:
    details: dict[str, Any] = {}
    common = schema["$defs"]["label_common"]
    for branch in _label_branches(schema):
        kind, properties, required = _branch_kind_and_properties(branch)
        spec = schema["$defs"][_SPEC_DEFINITIONS[kind]]
        subtype = properties.get("subtype")
        if subtype is not None and "enum" in subtype:
            subtypes = {"authority": "schema", "values": list(subtype["enum"])}
        else:
            subtypes = _engine_subtypes(kind)
        details[kind] = {
            "renderable": kind in supported,
            "label_fields": sorted(set(common["properties"]) | set(properties)),
            "required_label_fields": sorted(
                set(common.get("required", [])) | set(required) | {"subtype"}
            ),
            "subtypes": subtypes,
            "spec_fields": {
                name: _describe(prop) for name, prop in spec["properties"].items()
            },
            "required_spec_fields": sorted(spec.get("required", [])),
        }
    return details


def _engine_subtypes(kind: str) -> dict[str, Any]:
    """Subtypes the engine itself names; the schema leaves them free text."""
    if kind == "capacitor":
        return {
            "authority": "engine",
            "values": sorted(FIXED_SUBTYPES | models.CAPACITOR_RANGE_SUBTYPES),
        }
    return {"authority": "unknown", "values": None}


def _packages() -> dict[str, Any]:
    catalogue = SHIPPED_PACKAGE_CATALOGUE
    aliases: dict[str, list[str]] = {}
    for alias in catalogue.aliases:
        aliases.setdefault(alias.canonical_id.value, []).append(alias.value)
    records: list[dict[str, Any]] = []
    for definition in catalogue.definitions:
        records.append(_package_record(definition, aliases))
    for text_only in catalogue.text_only_records:
        records.append(
            {
                "id": text_only.package_id.value,
                "designation": text_only.printable_designation.value,
                "renderable": False,
                "aliases": [],
            }
        )
    return {
        "authority": "engine",
        "applicability": "unknown",
        "applicability_note": (
            "The engine does not state which component kinds accept which "
            "packages; an unsuitable pairing is reported only when a job is "
            "validated."
        ),
        "reference_fields": {
            "authority": "schema",
            "fields": sorted(_package_schema_fields()),
        },
        "records": records,
    }


def _package_schema_fields() -> list[str]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return list(schema["$defs"]["package"]["properties"])


def _package_record(
    definition: package_definition_t, aliases: Mapping[str, list[str]]
) -> dict[str, Any]:
    policy = definition.refinement_policy
    return {
        "id": definition.package_id.value,
        "designation": definition.printable_designation.value,
        "renderable": True,
        "aliases": sorted(aliases.get(definition.package_id.value, [])),
        "geometry_kind": definition.geometry_kind.value,
        "composer": definition.composer_id.value,
        "terminals": [
            terminal.terminal_id.value for terminal in definition.topology.terminals
        ],
        "refinement": {
            "geometry": policy.allow_geometry,
            "material": policy.allow_material,
            "finish": policy.allow_finish,
            "geometry_required": policy.require_geometry,
        },
    }


def _layouts() -> dict[str, Any]:
    result = []
    for name, layout in get_paper_layouts().items():
        capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
        result.append(
            {
                "id": name,
                "page_points": [float(layout.pagesize[0]), float(layout.pagesize[1])],
                "label_points": [
                    float(layout.sticker_width),
                    float(layout.sticker_height),
                ],
                "label_mm": [
                    round(float(layout.sticker_width) * _MM_PER_POINT, 3),
                    round(float(layout.sticker_height) * _MM_PER_POINT, 3),
                ],
                "corner_radius_points": float(layout.sticker_corner_radius),
                "columns": layout.num_stickers_horizontal,
                "rows": layout.num_stickers_vertical,
                "labels_per_sheet": capacity,
                "scale": layout_scale(layout),
            }
        )
    return {"authority": "engine", "records": result}


def _units() -> dict[str, Any]:
    by_category: dict[str, dict[str, str]] = {}
    for text, (category, canonical) in models.ACCEPTED_UNITS.items():
        by_category.setdefault(category, {})[text] = canonical
    return {
        "authority": "engine",
        "quantity_format": (
            "<decimal magnitude><unit>, optionally separated by whitespace; "
            "a leading '±' is accepted for tolerances only"
        ),
        "range_format": "<minimum>..<maximum>",
        "range_fields": ["temperature_range", "breakdown_voltage"],
        "categories": by_category,
        "field_categories": dict(models.QUANTITY_FIELD_CATEGORIES),
    }


def _rules() -> dict[str, Any]:
    """Conditional rules, each read from the constants the decoder uses."""
    return {
        "authority": "engine",
        "capacitor_required_spec_fields": {
            "range_subtypes": sorted(models.CAPACITOR_RANGE_SUBTYPES),
            "range_fields": list(models.CAPACITOR_RANGE_REQUIRED_FIELDS),
            "other_subtypes_fields": list(models.CAPACITOR_DEFAULT_REQUIRED_FIELDS),
        },
        "resistor_band_count": {
            "subtype": models.BAND_COUNT_SUBTYPE,
            "package_composer": models.BAND_COUNT_COMPOSER_ID,
            "requires_spec_fields": list(models.BAND_COUNT_REQUIRED_SPEC_FIELDS),
        },
        "polarised_capacitor_subtypes": sorted(POLARISED_SUBTYPES),
    }


def _fasteners(schema: Mapping[str, Any]) -> dict[str, Any]:
    standards = []
    for designation, items in PRODUCT_STANDARDS.items():
        for item in items:
            profile = item.profile
            standards.append(
                {
                    "designation": designation,
                    "edition": item.identity.edition,
                    "profile": profile.profile_id,
                    "subtype": profile.subtype,
                    "identified_by": _identified_by(profile.subtype),
                    "thread_family": profile.thread_family.value,
                    "registered_sizes": [size.name for size in profile.rows],
                    "adopts": (
                        item.equivalence.adopts.designation
                        if item.equivalence
                        else None
                    ),
                }
            )
    spec = schema["$defs"]["fastener_spec"]["properties"]
    return {
        "authority": "engine",
        "standards": standards,
        "schema_standard_ids": list(spec["standard"]["properties"]["id"]["enum"]),
        "length": {
            "authority": "schema",
            "pattern": schema["$defs"]["fastener_length"]["pattern"],
            "description": schema["$defs"]["fastener_length"]["description"],
            "supported_lengths": "unknown",
        },
    }


def _identified_by(subtype: str) -> list[str]:
    """Spec fields that identify a fastener, as the decoder requires them."""
    kind = fastener_subtype_t(subtype)
    if kind.is_washer:
        return ["nominal_size"]
    return ["thread"] if kind.is_nut else ["thread", "length"]


def capabilities_json() -> str:
    """The same description as deterministic JSON text."""
    return json.dumps(capabilities(), indent=2, sort_keys=True, ensure_ascii=False)
