"""The capability interface must agree with the registries it describes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import src.api as api
from src.capabilities import CAPABILITIES_VERSION, capabilities, capabilities_json
from src.config import models
from src.core.errors import config_error_t
from src.families.contract import required_fields
from src.families.registry import FAMILY_HANDLERS
from src.packages.catalogue import SHIPPED_ALIASES, SHIPPED_PACKAGE_CATALOGUE
from src.planning.paper_layouts import get_paper_layouts

SCHEMA = json.loads(
    (
        Path(__file__).resolve().parents[1] / "schema" / "parts-job-v1.schema.json"
    ).read_text(encoding="utf-8")
)
CAPS = capabilities()


def _label(kind: str, subtype: str, spec: dict, **extra) -> dict:
    return {"kind": kind, "subtype": subtype, "spec": spec, **extra}


def test_capabilities_are_versioned_deterministic_and_json() -> None:
    assert CAPS["capabilities_version"] == CAPABILITIES_VERSION == 1
    assert json.loads(capabilities_json()) == json.loads(json.dumps(CAPS))
    assert capabilities_json() == capabilities_json()
    assert api.capabilities()["capabilities_version"] == CAPABILITIES_VERSION


def test_kinds_match_schema_and_registry() -> None:
    kinds = CAPS["kinds"]
    declared = {
        branch.get("properties", {}).get("kind", {}).get("const")
        or branch["allOf"][1]["properties"]["kind"]["const"]
        for branch in SCHEMA["$defs"]["label"]["oneOf"]
    }
    assert set(kinds["schema"]) == declared
    assert set(kinds["renderable"]) == FAMILY_HANDLERS.kinds
    assert set(kinds["details"]) == declared


def test_integrated_circuits_are_schema_defined_but_unsupported() -> None:
    kinds = CAPS["kinds"]
    assert kinds["schema_only_unsupported"] == ["integrated_circuit"]
    assert kinds["details"]["integrated_circuit"]["renderable"] is False
    report = api.validate_label(
        {"kind": "integrated_circuit", "subtype": "logic", "part_number": "74HC00"}
    )
    assert not report.ok
    assert report.errors[0].code == "E_FAMILY_UNSUPPORTED"


@pytest.mark.parametrize("kind", ["resistor", "fastener"])
def test_schema_enumerated_subtypes_are_exact(kind: str) -> None:
    subtypes = CAPS["kinds"]["details"][kind]["subtypes"]
    assert subtypes["authority"] == "schema"
    branches = SCHEMA["$defs"]["label"]["oneOf"]
    for branch in branches:
        parts = branch.get("allOf", [branch])
        for part in parts:
            props = part.get("properties", {})
            if props.get("kind", {}).get("const") == kind:
                assert subtypes["values"] == props["subtype"]["enum"]


def test_the_listed_subtypes_are_the_ones_the_engine_knows() -> None:
    for kind, details in CAPS["kinds"]["details"].items():
        subtypes = details["subtypes"]
        if kind == "integrated_circuit":
            assert subtypes == {"authority": "unknown", "values": None}
            continue
        if kind == "vacuum_tube":  # its nested ratings have their own section
            assert sorted(subtypes["values"]) == sorted(
                CAPS["vacuum_tubes"]["subtypes"]
            )
            continue
        for subtype in (*subtypes["values"], "bogus"):
            label = _label(kind, subtype, {}, part_number="P")
            errors = api.validate_label(label).errors
            rejected = any(
                item.path == "labels[0].subtype" or repr(subtype) in item.message
                for item in errors
            )
            assert rejected == (subtype == "bogus"), (kind, subtype, errors)


def test_spec_fields_come_from_the_schema() -> None:
    names = {
        "resistor": "resistor_spec",
        "capacitor": "capacitor_spec",
        "diode": "diode_spec",
    }
    for kind, definition in names.items():
        fields = CAPS["kinds"]["details"][kind]["spec_fields"]
        assert set(fields) == set(SCHEMA["$defs"][definition]["properties"])
    assert CAPS["kinds"]["details"]["resistor"]["required_spec_fields"] == [
        "resistance"
    ]


def test_packages_match_the_catalogue() -> None:
    records = {item["id"]: item for item in CAPS["packages"]["records"]}
    expected = {
        item.package_id.value for item in SHIPPED_PACKAGE_CATALOGUE.definitions
    } | {item.package_id.value for item in SHIPPED_PACKAGE_CATALOGUE.text_only_records}
    assert set(records) == expected
    listed = {alias for item in records.values() for alias in item["aliases"]}
    assert listed == {alias.value for alias in SHIPPED_ALIASES}
    for alias in SHIPPED_ALIASES:
        assert alias.value in records[alias.canonical_id.value]["aliases"]
        assert SHIPPED_PACKAGE_CATALOGUE.definition(alias.value).package_id == (
            alias.canonical_id
        )
    text_only = [i["id"] for i in records.values() if not i["renderable"]]
    assert text_only == ["DO-200", "DO-200-AD"]
    retired = CAPS["packages"]["retired_names"]
    assert set(retired) == {"TANT-A", "TANT-B", "TANT-C", "TANT-D"}
    assert set(retired.values()) <= set(records) and not set(retired) & listed
    contextual = CAPS["packages"]["alias_subtypes"]
    assert contextual == {f"Case {letter}": ["tantalum"] for letter in "ABCD"}
    assert CAPS["packages"]["applicability"] == "engine"


def test_package_reference_fields_match_the_schema() -> None:
    fields = CAPS["packages"]["reference_fields"]["fields"]
    assert fields == sorted(SCHEMA["$defs"]["package"]["properties"])


def test_layouts_match_the_registry_and_schema() -> None:
    layouts = {item["id"]: item for item in CAPS["layouts"]["records"]}
    assert set(layouts) == set(get_paper_layouts())
    assert set(layouts) == set(SCHEMA["properties"]["layout"]["enum"])
    for name, layout in get_paper_layouts().items():
        item = layouts[name]
        assert item["labels_per_sheet"] == (
            layout.num_stickers_horizontal * layout.num_stickers_vertical
        )
        assert item["label_points"] == [
            float(layout.sticker_width),
            float(layout.sticker_height),
        ]


def _parses(text: str, field: str, category: str | None = None) -> bool:
    try:
        models.parse_quantity(text, field, reference_category=category)
    except config_error_t:
        return False
    return True


def test_units_agree_with_the_quantity_parser() -> None:
    categories = CAPS["units"]["categories"]
    for category, units in categories.items():
        for text, canonical in units.items():
            quantity = models.parse_quantity(f"1 {text}", "x")
            assert quantity.unit == canonical
            accepted = {name for name in categories if _parses(f"1 {text}", "x", name)}
            assert accepted == {category}
    assert not _parses("1 furlong", "x")


def test_field_categories_are_the_ones_both_modes_enforce() -> None:
    enforced = {
        "resistance": "resistance",
        "drain_source_on_resistance": "resistance",
        "power_rating": "power",
        "temperature_coefficient": "temperature_coefficient",
        "reverse_recovery_time": "time",
        "wavelength": "length",
        "viewing_angle": "angle",
        "tolerance": "tolerance",
        "transconductance": "conductance",
        "switching_energy": "energy",
        "gate_charge": "charge",
        "gate_source_cutoff_voltage": "voltage",
    }
    assert CAPS["units"]["field_categories"] == enforced
    units = {
        category: next(iter(spellings))
        for category, spellings in CAPS["units"]["categories"].items()
    }
    for field, category in enforced.items():
        if field == "tolerance":  # relative, or in the unit of the value
            continue
        for name, unit in units.items():
            assert _parses(f"1 {unit}", field) == (name == category), (field, unit)


def test_role_and_text_matching_is_published() -> None:
    matching = CAPS["packages"]["role_matching"]
    assert matching["joined_by"] == "/" and matching["spellings"]["N/C"] == "NC"
    lens = CAPS["field_definitions"]["lens"]
    assert lens["known_values_ignore"] == ["case", "spaces", "hyphens"]
    for spelling in ("Water-Clear", "WATER CLEAR", "waterclear"):
        label = _label(
            "diode", "led", {"lens": spelling}, package={"id": "5MM ROUND T/H"}
        )
        label["part_number"] = "D1"
        assert not api.validate_label(label).diagnostics


@pytest.mark.parametrize("subtype", ["ceramic", "variable", "trimmer", "tantalum"])
def test_capacitor_rule_matches_validation(subtype: str) -> None:
    rule = CAPS["rules"]["capacitor_required_spec_fields"]
    required = (
        rule["range_fields"]
        if subtype in rule["range_subtypes"]
        else rule["other_subtypes_fields"]
    )
    assert required == list(required_fields("capacitor", subtype))
    complete = {name: "1 nF" for name in required}
    package = {"package": {"id": "0805"}} if subtype == "tantalum" else {}
    assert not any(
        item.message.startswith("required for subtype")
        for item in api.validate_label(
            _label("capacitor", subtype, complete, **package)
        ).errors
    )
    for name in required:
        partial = {key: "1 nF" for key in required if key != name}
        report = api.validate_label(_label("capacitor", subtype, partial))
        assert report.errors[0].message == f"required for subtype {subtype}"
        assert report.errors[0].path == f"labels[0].spec.{name}"


def test_capacitor_subtypes_are_the_engine_subtypes() -> None:
    subtypes = CAPS["kinds"]["details"]["capacitor"]["subtypes"]
    assert subtypes["authority"] == "engine"
    for subtype in subtypes["values"]:
        spec = {name: "1 nF" for name in required_fields("capacitor", subtype)}
        report = api.validate_label(_label("capacitor", subtype, spec))
        assert not [item for item in report.errors if "subtype" in item.message], (
            subtype
        )


def test_resistor_band_count_rule_matches_validation() -> None:
    rule = CAPS["rules"]["resistor_band_count"]
    packages = {item["id"]: item for item in CAPS["packages"]["records"]}
    assert packages["DO-201-AA"]["composer"] == rule["package_composer"]
    assert packages["0805"]["composer"] != rule["package_composer"]
    spec = {"resistance": "4.7 kΩ", "tolerance": "5 %", "band_count": 4}
    axial = {"package": {"id": "DO-201-AA"}}
    assert api.validate_label(_label("resistor", rule["subtype"], spec, **axial)).ok
    assert not api.validate_label(_label("resistor", "adjustable", spec, **axial)).ok
    for field in rule["requires_spec_fields"]:
        reduced = {k: v for k, v in spec.items() if k != field}
        assert not api.validate_label(
            _label("resistor", rule["subtype"], reduced, **axial)
        ).ok
    chip = {"package": {"id": "0805"}}
    assert not api.validate_label(_label("resistor", rule["subtype"], spec, **chip)).ok


def test_fastener_standards_match_registry_and_schema() -> None:
    standards = CAPS["fasteners"]["standards"]
    designations = {item["designation"] for item in standards}
    assert set(CAPS["fasteners"]["schema_standard_ids"]) <= designations
    subtypes = set(CAPS["kinds"]["details"]["fastener"]["subtypes"]["values"])
    assert {item["subtype"] for item in standards} <= subtypes
    assert CAPS["fasteners"]["length"]["supported_lengths"] == "unknown"


def test_every_registered_metric_size_validates() -> None:
    checked = 0
    for item in CAPS["fasteners"]["standards"]:
        if item["thread_family"] != "iso_metric":
            continue
        for size in item["registered_sizes"]:
            spec: dict = {"standard": {"id": item["designation"]}}
            if item["identified_by"] == ["nominal_size"]:
                spec["nominal_size"] = size
            else:
                spec["thread"] = size
            if "length" in item["identified_by"]:
                spec["length"] = "30 mm"
            report = api.validate_label(_label("fastener", item["subtype"], spec))
            assert report.ok, (item["designation"], size, report.errors)
            checked += 1
    assert checked > 100


def test_unregistered_size_is_not_listed_as_registered() -> None:
    item = next(
        i for i in CAPS["fasteners"]["standards"] if i["designation"] == "ISO 4762"
    )
    assert "M7" not in item["registered_sizes"]
