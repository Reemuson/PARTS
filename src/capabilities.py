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

from src.config.schema_validation import SCHEMA_PATH
from src.config.contract_checks import TEXT_IGNORES, strictness_t
from src.core.units import ELECTRICAL_UNITS
from src.families.contract import (
    FIELD_DEFINITIONS,
    KIND_CONTRACTS,
    PACKAGE_CLASS_BY_ID,
    PACKAGE_FIELDS_NOT_SHOWN,
    PACKAGE_CLASSES,
    SHARED_ROLES,
    fields_for,
    polarised,
    required_fields,
)
from src.families.contract_types import (
    ROLE_JOINER,
    ROLE_SPELLINGS,
    field_type_t,
    field_use_t,
    kind_contract_t,
)
from src.families.fastener.models import fastener_subtype_t
from src.families.registry import FAMILY_HANDLERS
from src.families.vacuum_tube.artwork import base_terminal_map
from src.families.vacuum_tube.bases import STANDARD_BASES
from src.families.vacuum_tube.fields import (
    FIELDS,
    KIND_HINTS,
    SUBTYPES,
    cathode_rule_t,
    subtype_t,
)
from src.families.vacuum_tube.handler import MINIMUM_SYMBOL_CELL_WIDTH
from src.families.vacuum_tube.presets import vacuum_tube_presets
from src.families.vacuum_tube.topology import (
    ELECTRODES,
    HEATING,
    MAXIMUM_SECTIONS,
    NUMERALS,
    SECTION_KINDS,
    section_electrodes,
    subtype_electrodes,
)
from src.mechanical.standards import PRODUCT_STANDARDS
from src.packages.catalogue import (
    RETIRED_PACKAGE_NAMES,
    SHIPPED_PACKAGE_CATALOGUE,
)
from src.packages.models import package_definition_t
from src.packages.resolution import BODY_STYLES, package_geometry_fields
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import layout_scale

CAPABILITIES_VERSION = 1
FIELD_CONTRACT_VERSION = 1

_MM_PER_POINT = 25.4 / 72.0


def capabilities() -> dict[str, Any]:
    """Return the capability description as plain JSON-serialisable data."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    kinds = _schema_kinds(schema)
    supported = sorted(FAMILY_HANDLERS.kinds)
    return {
        "capabilities_version": CAPABILITIES_VERSION,
        "field_contract_version": FIELD_CONTRACT_VERSION,
        "field_definitions": _field_definitions(),
        "strictness": {
            "modes": [item.value for item in strictness_t],
            "default": strictness_t.STRICT.value,
        },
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
        "vacuum_tubes": _vacuum_tubes(schema),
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


def _kind_details(
    schema: Mapping[str, Any], kinds: list[str], supported: list[str]
) -> dict[str, Any]:
    details: dict[str, Any] = {}
    common = schema["$defs"]["label_common"]
    for branch in _label_branches(schema):
        kind, properties, required = _branch_kind_and_properties(branch)
        spec = schema["$defs"][properties["spec"]["$ref"].rsplit("/", 1)[-1]]
        subtype = properties.get("subtype")
        if subtype is not None and "enum" in subtype:
            subtypes = {"authority": "schema", "values": list(subtype["enum"])}
        else:
            subtypes = _engine_subtypes(kind)
        details[kind] = {
            "renderable": kind in supported,
            "label_fields": sorted(
                set(properties)
                if kind == "vacuum_tube"  # its schema branch is self-contained
                else set(common["properties"]) | set(properties)
            ),
            "required_label_fields": sorted(
                set(common.get("required", [])) | set(required) | {"subtype"}
            ),
            "subtypes": subtypes,
            "spec_fields": {
                name: _describe(prop) for name, prop in spec["properties"].items()
            },
            "required_spec_fields": sorted(spec.get("required", [])),
        }
        if kind in KIND_CONTRACTS:
            details[kind]["label"] = KIND_CONTRACTS[kind].label
            details[kind]["by_subtype"] = _subtype_contracts(KIND_CONTRACTS[kind])
    return details


def _engine_subtypes(kind: str) -> dict[str, Any]:
    """Subtypes the engine itself names; the schema leaves them free text."""
    contract = KIND_CONTRACTS.get(kind)
    if contract is None:
        return {"authority": "unknown", "values": None}
    return {"authority": "engine", "values": sorted(contract.subtypes)}


def _field_definitions() -> dict[str, Any]:
    return {
        name: _present(
            {
                "type": definition.type.value,
                "category": definition.category,
                "units": list(definition.units),
                "signed": definition.signed,
                "values": list(definition.values),
                "known_values": list(definition.known_values),
                "known_values_ignore": (
                    list(TEXT_IGNORES) if definition.known_values else []
                ),
                "minimum": definition.minimum,
                "maximum": definition.maximum,
                "at_most": definition.at_most,
            }
        )
        for name, definition in FIELD_DEFINITIONS.items()
    }


def _subtype_contracts(contract: kind_contract_t) -> dict[str, Any]:
    result = {}
    for name, subtype in contract.subtypes.items():
        result[name] = _present(
            {
                "label": subtype.label,
                "synonym_of": subtype.synonym_of,
                "group": subtype.group,
                "package_profile": subtype.package_profile,
                "field_order": list(subtype.fields),
                "drop_order": list(subtype.drop_order),
                "fields": {
                    field: _field_use(use) for field, use in subtype.fields.items()
                },
            }
        )
    return result


def _field_use(use: field_use_t) -> dict[str, Any]:
    conditional = bool(use.with_fields or use.composers or use.unless)
    waiver = use.waived_by_metadata
    return _present(
        {
            "state": use.state,
            "shows": use.shows.value,
            "caption": use.caption,
            "joins": use.joins,
            "with_fields": list(use.with_fields),
            "composers": list(use.composers),
            "unless": None if use.unless is None else dict([use.unless]),
            "unmet": (
                ("error" if use.unmet_is_error else "not_printed")
                if conditional
                else None
            ),
            "waived_by_metadata": None if waiver is None else dict([waiver]),
            "categories": list(use.categories),
            "values": list(use.values),
            "keys": list(use.keys),
            "unprinted_keys": list(use.unprinted_keys),
            "thread_family": use.thread_family,
        }
    ) | {"offered": use.offered}


def _present(item: dict[str, Any]) -> dict[str, Any]:
    """Drop members that state nothing, so an absent key means "no"."""
    return {
        key: value
        for key, value in item.items()
        if value is not None and value is not False and value != []
    }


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
                "class": PACKAGE_CLASS_BY_ID[text_only.package_id.value],
                "fields": {},
            }
        )
    return {
        "authority": "engine",
        "applicability": "engine",
        "applicability_note": (
            "Each subtype names a package profile. A package in neither list of "
            "the profile is incompatible. An unusual package is accepted but should "
            "not be offered. A text-only package that a profile does not name is "
            "unusual, unless the profile names no package at all."
        ),
        "retired_names": dict(RETIRED_PACKAGE_NAMES),
        "alias_subtypes": {
            alias.value: list(alias.subtypes)
            for alias in catalogue.aliases
            if alias.subtypes
        },
        "classes": {name: list(ids) for name, ids in PACKAGE_CLASSES.items()},
        "profiles": _profiles(),
        "role_matching": {
            "ignores": ["case", "final_number"],
            "joined_by": ROLE_JOINER,
            "spellings": dict(ROLE_SPELLINGS),
            "shared_roles": list(SHARED_ROLES),
            "contradicting": "error",
            "unrecognised": "warning",
        },
        "material_styles": {
            name: {
                "material": material.value,
                "body_colour": colour.value,
                "finish": finish.value,
            }
            for name, (material, colour, finish) in BODY_STYLES.items()
        },
        "reference_fields": {
            "authority": "schema",
            "fields": sorted(_package_schema_fields()),
        },
        "records": records,
    }


def _profiles() -> dict[str, Any]:
    return {
        name: {
            "compatible": sorted(profile.compatible),
            "unusual": sorted(profile.unusual),
            "terminal_count": profile.terminal_count,
            "pinout_roles": list(profile.roles),
            "contradicting_roles": list(profile.contradicting_roles),
            "reason": profile.reason,
        }
        for contract in KIND_CONTRACTS.values()
        for name, profile in contract.profiles.items()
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
        "class": PACKAGE_CLASS_BY_ID[definition.package_id.value],
        "fields": _package_fields(definition),
    }


def _package_fields(definition: package_definition_t) -> dict[str, Any]:
    """The refinements a job can actually state: schema and decoder agree."""
    policy = definition.refinement_policy
    hidden = PACKAGE_FIELDS_NOT_SHOWN.get(definition.composer_id.value, ())
    result: dict[str, Any] = {}
    if policy.allow_geometry:
        accepted = package_geometry_fields(definition.geometry_kind)
        for name in sorted(accepted.intersection(_package_schema_fields())):
            result[name] = {"type": "millimetres", "printed": name not in hidden}
    if policy.allow_material:
        result["material"] = {
            "type": "enum",
            "printed": True,
            "values": list(BODY_STYLES),
        }
    return result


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
                "margin_points": [
                    float(layout.left_margin),
                    float(layout.top_margin),
                ],
                "stride_points": [
                    float(layout.horizontal_stride),
                    float(layout.vertical_stride),
                ],
                "columns": layout.num_stickers_horizontal,
                "rows": layout.num_stickers_vertical,
                "labels_per_sheet": capacity,
                "scale": layout_scale(layout),
            }
        )
    return {"authority": "engine", "records": result}


def _units() -> dict[str, Any]:
    by_category: dict[str, dict[str, str]] = {}
    for text, unit in ELECTRICAL_UNITS.items():
        by_category.setdefault(unit.category, {})[text] = unit.canonical
    return {
        "authority": "engine",
        "quantity_format": (
            "<decimal magnitude><unit>, optionally separated by whitespace; "
            "a leading '±' is accepted for tolerances only"
        ),
        "range_format": "<minimum>..<maximum>",
        "range_fields": [
            name
            for name, definition in FIELD_DEFINITIONS.items()
            if definition.type is field_type_t.RANGE
        ],
        "categories": by_category,
        "field_categories": {
            name: definition.category
            for name, definition in FIELD_DEFINITIONS.items()
            if definition.type is field_type_t.QUANTITY and definition.always_enforced
        },
    }


def _rules() -> dict[str, Any]:
    """Conditional rules, each read from the contract the decoder uses."""
    capacitors = KIND_CONTRACTS["capacitor"].subtypes
    range_fields = required_fields("capacitor", "variable")
    band_count = fields_for("resistor", "fixed")["band_count"]
    return {
        "authority": "engine",
        "capacitor_required_spec_fields": {
            "range_subtypes": sorted(
                name
                for name in capacitors
                if required_fields("capacitor", name) == range_fields
            ),
            "range_fields": list(range_fields),
            "other_subtypes_fields": list(required_fields("capacitor", "ceramic")),
        },
        "resistor_band_count": {
            "subtype": "fixed",
            "package_composer": band_count.composers[0],
            "requires_spec_fields": list(band_count.with_fields),
        },
        "polarised_capacitor_subtypes": sorted(
            name for name in capacitors if polarised("capacitor", name)
        ),
    }


def _vacuum_tubes(schema: Mapping[str, Any]) -> dict[str, Any]:
    """Vocabulary, bases, ratings and presets, read from the tables in use."""
    settings = schema["$defs"]["vacuum_tube_settings"]["properties"]
    return {
        "authority": "engine",
        "search_words": list(KIND_HINTS),
        "job_settings": sorted(settings),
        "illustrations": list(schema["$defs"]["vacuum_tube_illustration"]["enum"]),
        "on_unfit": list(schema["$defs"]["vacuum_tube_on_unfit"]["enum"]),
        "heater_pins": list(schema["$defs"]["vacuum_tube_heater_pins"]["enum"]),
        "minimum_symbol_label_width_mm": round(
            MINIMUM_SYMBOL_CELL_WIDTH * _MM_PER_POINT, 3
        ),
        "electrodes": {
            token: {
                "caption": item.caption,
                "meaning": item.meaning,
                "name": item.name,
                "symbol": item.symbol,
                "scope": "tube" if item.whole_tube else "section",
                "stands_alone": item.stands_alone,
            }
            for token, item in ELECTRODES.items()
        },
        "numerals": list(NUMERALS),
        "section_kinds": {
            kind: {"grids": grids, "electrodes": list(section_electrodes(grids))}
            for grids, kind in enumerate(SECTION_KINDS)
        },
        "maximum_sections": MAXIMUM_SECTIONS,
        "heating": {
            kind.value: {
                "end": item.end,
                "tap": item.tap,
                "minimum_pins": item.minimum_pins,
                "maximum_pins": item.maximum_pins,
                "acts_as_cathode": item.is_cathode,
            }
            for kind, item in HEATING.items()
        },
        "bases": [
            {
                "id": name,
                "designation": base.designation,
                "positions": base.positions.value,
                "numbering": base.numbering.value,
                "pin_circle_mm": base.pin_circle_mm,
                "terminals": [pin.terminal for pin in base.pins],
                "terminal_map": base_terminal_map(base).to_dict(),
            }
            for name, base in STANDARD_BASES.items()
        ],
        "subtypes": {
            name: {
                "title": rule.title,
                "cathode": rule.cathode.value,
                "primary_ratings": list(rule.primary),
                "secondary_ratings": list(rule.secondary),
                "electrodes": list(subtype_electrodes(name)),
                "section_combinations": _section_combinations(rule),
                "minimum_sections": rule.least_sections,
                "section_letters": [
                    {"letter": letter, "kind": kind}
                    for letter, kind in rule.section_letters
                ],
                "beam_plates_grid": rule.beam_grid,
                "numeral_cathodes": rule.numeral_cathodes,
            }
            for name, rule in SUBTYPES.items()
        },
        "ratings": {
            name: {
                "caption": item.caption,
                "category": item.category or "number",
                "is_minimum": item.is_minimum,
                "is_maximum": item.is_maximum,
                "is_limit": item.is_limit,
            }
            for name, item in FIELDS.items()
        },
        "presets": [item.summary() for item in vacuum_tube_presets()],
    }


def _section_combinations(rule: subtype_t) -> list[list[str]] | None:
    """Accepted section kinds: None for any mix, empty for a tube without any."""
    if rule.cathode is cathode_rule_t.COLD:
        return []
    if rule.sections is None:
        return None
    return [list(item) for item in rule.sections]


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
