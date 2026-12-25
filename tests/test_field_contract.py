"""The field contract states what the engine does: advertised equals probed.

Every schema field is tried on every subtype, and every package on every
subtype, and the plan is compared with the state the contract advertises.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest

from src.api import analyze_label, capabilities
from src.config.schema_validation import SCHEMA_PATH
from src.families.contract import (
    FIELD_DEFINITIONS,
    KIND_CONTRACTS,
    PACKAGE_CLASS_BY_ID,
    PACKAGE_CLASSES,
)
from src.families.fastener.models import fastener_subtype_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE

LAYOUT = "AVERY_L7157"
PACKAGE_SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))["$defs"]["package"]
CAPS = capabilities()
DETAILS = CAPS["kinds"]["details"]
PACKAGES = {item["id"]: item for item in CAPS["packages"]["records"]}
CASES = [
    pytest.param(kind, subtype, id=f"{kind}-{subtype}")
    for kind, contract in KIND_CONTRACTS.items()
    for subtype in contract.subtypes
]
ELECTRICAL = [case for case in CASES if case.values[0] != "fastener"]
FASTENERS = [case for case in CASES if case.values[0] == "fastener"]

# One valid value per field, chosen to differ from the base label's value.
SAMPLES: dict[str, Any] = {
    "resistance": "10 kΩ",
    "tolerance": "5 %",
    "power_rating": "0.25 W",
    "temperature_coefficient": "100 ppm/°C",
    "temperature_range": "-40 °C..85 °C",
    "marking": {"kind": "code", "text": "X9"},
    "band_count": 4,
    "capacitance": "220 nF",
    "minimum_capacitance": "5 pF",
    "maximum_capacitance": "20 pF",
    "rated_voltage": "50 V",
    "esr": "0.5 Ω",
    "ripple_current": "100 mA",
    "leakage_current": "3 µA",
    "test_frequency": "1 kHz",
    "dielectric": "X7R",
    "breakdown_voltage": "13 V..15 V",
    "wavelength": "625 nm",
    "viewing_angle": "30 °",
    "luminous_intensity": "200 mcd",
    "lens": "waterclear",
    "directionality": "unidirectional",
    "junction": "schottky",
    "polarity": "npn",
    "channel": "n",
    "mode": "enhancement",
    "dc_current_gain_min": "100",
    "dc_current_gain_max": "300",
}
BY_CATEGORY = {
    "voltage": "7 V",
    "current": "3 A",
    "power": "2 W",
    "frequency": "9 MHz",
    "resistance": "8 Ω",
    "time": "6 ns",
    "charge": "4 nC",
    "energy": "2 mJ",
    "conductance": "3 mS",
    "capacitance": "11 pF",
}
# Selectors the symbol needs on every label, and values unlike the samples.
BASE: dict[tuple[str, str], dict[str, Any]] = {
    ("transistor", "bjt"): {"polarity": "pnp"},
    ("transistor", "darlington"): {"polarity": "pnp"},
    ("transistor", "mosfet"): {"channel": "p", "mode": "depletion"},
    ("transistor", "jfet"): {"channel": "p"},
    ("transistor", "igbt"): {"channel": "p"},
    ("diode", "tvs"): {"directionality": "bidirectional"},
}
PACKAGE_FOR_COMPOSER = {
    "two-terminal-smd": "0805",
    "axial-cylindrical": "RES-AXIAL",
    "led-round": "5MM ROUND T/H",
}
CONTRACT_CODES = {"W_FIELD_NOT_PRINTED", "W_FIELD_NOT_APPLICABLE"}


def _sample(name: str) -> Any:
    if name in SAMPLES:
        return SAMPLES[name]
    definition = FIELD_DEFINITIONS[name]
    if definition.type.value == "integer":
        return 2
    return BY_CATEGORY[str(definition.category)]


def _base_spec(kind: str, subtype: str) -> dict[str, Any]:
    if (kind, subtype) in BASE:
        return dict(BASE[kind, subtype])
    if kind == "resistor":
        return {"resistance": "4.7 kΩ"}
    if kind == "capacitor":
        if "minimum_capacitance" in _required(kind, subtype):
            return {"minimum_capacitance": "6 pF", "maximum_capacitance": "30 pF"}
        return {"capacitance": "100 nF"}
    return {}


def _required(kind: str, subtype: str) -> set[str]:
    fields = DETAILS[kind]["by_subtype"][subtype]["fields"]
    return {
        name
        for name, use in fields.items()
        if use["state"] in ("required", "conditional")
    }


def _label(
    kind: str, subtype: str, spec: dict[str, Any], package: Any = None, **extra: Any
) -> dict[str, Any]:
    label = {"kind": kind, "subtype": subtype, "part_number": "PN1", "spec": spec}
    if package is not None:
        label["package"] = {"id": package} if isinstance(package, str) else package
    return label | extra


def _probe(
    label: dict[str, Any], strictness: str = "compat"
) -> tuple[str | None, set[tuple[str, str | None]]]:
    """The plan as text (``None`` if rejected), and the diagnostics found."""
    analysis = analyze_label(label, layout=LAYOUT, strictness=strictness)
    codes = {(item.code, item.path) for item in analysis.report.diagnostics}
    return (None if analysis.plan is None else repr(analysis.plan)), codes


def _codes_at(found: set[tuple[str, str | None]], path: str) -> set[str]:
    return {code for code, at in found if at == path and code in CONTRACT_CODES}


# ------------------------------------------------------------- fields x subtype


@pytest.mark.parametrize(("kind", "subtype"), ELECTRICAL)
def test_every_field_behaves_as_advertised(kind: str, subtype: str) -> None:
    advertised = DETAILS[kind]["by_subtype"][subtype]["fields"]
    for name in DETAILS[kind]["spec_fields"]:
        use = advertised.get(name)
        spec = _base_spec(kind, subtype)
        package = None
        if use is not None:
            spec |= {other: _sample(other) for other in use.get("with_fields", ())}
            composers = use.get("composers")
            if composers:
                package = PACKAGE_FOR_COMPOSER.get(composers[-1])
        without = {key: value for key, value in spec.items() if key != name}
        path = f"labels[0].spec.{name}"
        before, _ = _probe(_label(kind, subtype, without, package))
        value = _sample(name)
        allowed = (use or {}).get("values", [value])
        value = value if value in allowed else allowed[0]
        after, found = _probe(_label(kind, subtype, {**without, name: value}, package))
        codes = _codes_at(found, path)
        if use is None:
            assert after is None or after == before, name
            assert after is None or codes == {"W_FIELD_NOT_APPLICABLE"}, name
            assert (
                _probe(
                    _label(kind, subtype, {**without, name: _sample(name)}), "strict"
                )[0]
                is None
            ), name
        elif use["state"] in ("required", "conditional"):
            assert before is None and after is not None, name
        elif use["state"] == "printed":
            assert after is not None and after != before and not codes, name
        else:
            assert use["state"] == "retained"
            assert after == before and codes == {"W_FIELD_NOT_PRINTED"}, name


@pytest.mark.parametrize(("kind", "subtype"), ELECTRICAL)
def test_unmet_conditions_are_reported(kind: str, subtype: str) -> None:
    for name, use in DETAILS[kind]["by_subtype"][subtype]["fields"].items():
        if "unmet" not in use:
            continue
        spec = _base_spec(kind, subtype)
        spec |= {other: _sample(other) for other in use.get("with_fields", ())}
        composers = use.get("composers")
        package = PACKAGE_FOR_COMPOSER.get(composers[-1]) if composers else None
        unmet = [
            ({key: spec[key] for key in spec if key != other}, package)
            for other in use.get("with_fields", ())
        ]
        if composers:
            unmet.append((spec, None))
        unmet += [(spec | {key: value}, package) for key, value in _unless(use)]
        for partial, body in unmet:
            partial = {key: value for key, value in partial.items() if key != name}
            before, _ = _probe(_label(kind, subtype, partial, body))
            after, found = _probe(
                _label(kind, subtype, {**partial, name: _sample(name)}, body)
            )
            if use["unmet"] == "error":
                assert after is None, name
                continue
            assert _codes_at(found, f"labels[0].spec.{name}") == {
                "W_FIELD_NOT_PRINTED"
            }, name
            # A printed code still replaces the calculated one, so compare the
            # value rather than the plan.
            assert after == before or "'X9'" not in str(after), name


def _unless(use: dict[str, Any]) -> list[tuple[str, str]]:
    return list(use.get("unless", {}).items())


@pytest.mark.parametrize(("kind", "subtype"), ELECTRICAL)
def test_enum_values_are_the_accepted_values(kind: str, subtype: str) -> None:
    for name, use in DETAILS[kind]["by_subtype"][subtype]["fields"].items():
        definition = CAPS["field_definitions"][name]
        if definition["type"] != "enum":
            continue
        allowed = use.get("values", definition["values"])
        for value in definition["values"]:
            spec = _base_spec(kind, subtype) | {name: value}
            plan, _ = _probe(_label(kind, subtype, spec), "strict")
            assert (plan is not None) == (value in allowed), (name, value)
        if use["state"] != "retained":
            spec = _base_spec(kind, subtype) | {name: "bogus"}
            assert _probe(_label(kind, subtype, spec))[0] is None


def test_a_waived_field_may_be_absent() -> None:
    metadata = {"data_status": "unverified_stock_identity"}
    use = DETAILS["diode"]["by_subtype"]["tvs"]["fields"]["directionality"]
    assert use["waived_by_metadata"] == metadata
    assert _probe(_label("diode", "tvs", {}))[0] is None
    assert _probe(_label("diode", "tvs", {}, metadata=metadata))[0] is not None


# ------------------------------------------------------------ packages x subtype


@pytest.mark.parametrize(("kind", "subtype"), ELECTRICAL)
def test_every_package_behaves_as_advertised(kind: str, subtype: str) -> None:
    record = DETAILS[kind]["by_subtype"][subtype]
    profile = CAPS["packages"]["profiles"][record["package_profile"]]
    listed = {*profile["compatible"], *profile["unusual"]}
    for package_id, package in PACKAGES.items():
        label = _label(kind, subtype, _base_spec(kind, subtype), package_id)
        plan, found = _probe(label)
        strict_plan, strict_found = _probe(label, "strict")
        flagged = "W_PACKAGE_INCOMPATIBLE" in {code for code, _ in found}
        if package_id in listed or (listed and not package["renderable"]):
            assert plan is not None and not flagged, package_id
            assert strict_plan == plan, package_id
        else:
            assert flagged, package_id
            assert strict_plan is None, package_id
            assert "E_PACKAGE_INCOMPATIBLE" in {code for code, _ in strict_found}


def test_every_package_has_one_class() -> None:
    catalogue = {
        item.package_id.value for item in SHIPPED_PACKAGE_CATALOGUE.definitions
    } | {"DO-200", "DO-200-AD"}
    assert set(PACKAGE_CLASS_BY_ID) == catalogue
    assert sum(map(len, PACKAGE_CLASSES.values())) == len(catalogue)


@pytest.mark.parametrize("package_id", sorted(PACKAGES))
def test_package_refinements_behave_as_advertised(package_id: str) -> None:
    kind, subtype = _suited_subtype(package_id)
    fields = PACKAGES[package_id]["fields"]
    spec = _base_spec(kind, subtype)
    plain, _ = _probe(_label(kind, subtype, spec, package_id))
    assert plain is not None
    for name in PACKAGE_SCHEMA["properties"]:
        if name == "id":
            continue
        # The first size a body can take differs, so several are tried.
        values = CAPS["packages"]["material_styles"] if name == "material" else SIZES
        results = [
            _probe(_label(kind, subtype, spec, {"id": package_id, name: value}))
            for value in values
        ]
        accepted = [item for item in results if item[0] is not None]
        assert bool(accepted) == (name in fields), name
        if name not in fields:
            continue
        if name == "material":
            assert len(accepted) == len(fields[name]["values"]) == len(results)
        changed = any(plan != plain for plan, _ in accepted)
        assert changed == fields[name]["printed"], name
        for _, found in accepted:
            reported = ("W_FIELD_NOT_PRINTED", f"labels[0].package.{name}") in found
            assert reported != fields[name]["printed"], name


def _suited_subtype(package_id: str) -> tuple[str, str]:
    """A subtype to draw the package with; any will do for a text-only one."""
    for kind, contract in KIND_CONTRACTS.items():
        for name, subtype in contract.subtypes.items():
            profile = contract.profiles.get(subtype.package_profile or "")
            if profile is not None and package_id in profile.compatible:
                return kind, name
    return "diode", "standard"


SIZES = (0.5, 1.5, 3, 5, 7.5, 12, 25)


@pytest.mark.parametrize(("kind", "subtype"), ELECTRICAL)
def test_terminal_roles_behave_as_advertised(kind: str, subtype: str) -> None:
    record = DETAILS[kind]["by_subtype"][subtype]
    profile = CAPS["packages"]["profiles"][record["package_profile"]]
    if not profile["compatible"]:
        return
    # A text-only package has no terminals to name.
    package = next(i for i in profile["compatible"] if PACKAGES[i]["renderable"])
    spec = _base_spec(kind, subtype)
    path = "labels[0].pinout.1"

    def codes(role: str, strictness: str) -> tuple[bool, set[str]]:
        # A polarised capacitor needs both of its roles together.
        pinout = {"1": "+", "2": "-"} if role in "+-" else {"1": role}
        label = _label(kind, subtype, spec, package, pinout=pinout)
        plan, found = _probe(label, strictness)
        return plan is not None, {code for code, at in found if at == path}

    for role in profile["pinout_roles"]:
        assert codes(role, "strict") == (True, set()), role
    for role in profile.get("contradicting_roles", ()):
        for name in (role, f"{role}2", f"{role.lower()}/TAB"):
            assert codes(name, "strict") == (False, {"E_PINOUT_ROLE_UNKNOWN"}), name
            assert codes(name, "compat") == (True, {"W_PINOUT_ROLE_UNKNOWN"}), name
    label = _label(kind, subtype, spec, package, pinout={"1": "banana"})
    for mode in ("strict", "compat"):
        plan, found = _probe(label, mode)
        if profile["pinout_roles"]:
            assert ("W_PINOUT_ROLE_UNKNOWN", path) in found
            assert plan is None or "BANANA" in plan.upper()
            # Only a polarised capacitor cannot be drawn without its own roles.
            assert (plan is None) == (kind == "capacitor")
        else:
            assert ("W_FIELD_NOT_PRINTED", path) in found
            assert plan is not None and "banana" not in plan


# ------------------------------------------------------------------- fasteners

FASTENER_SAMPLES: dict[str, Any] = {
    "manufacturer": "Maker",
    "supplier": "Shop",
    "supplier_part_number": "SPN-9",
    "thread_length": "8 mm",
    "length": "30 mm",
}
METRIC, INCH = "iso_metric", "unified"


def _fastener_base(subtype: str, family: str) -> dict[str, Any]:
    fields = DETAILS["fastener"]["by_subtype"][subtype]["fields"]
    size, length = ("M6", "30 mm") if family == METRIC else ("1/4-20 UNC", "1 in")
    if "nominal_size" in fields:
        return {"nominal_size": "M6" if family == METRIC else "1/4 in"}
    return {"thread": size} | ({"length": length} if "length" in fields else {})


def _fastener(subtype: str, spec: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": "fastener",
        "subtype": subtype,
        "part_number": "PN1",
        "spec": spec,
    }


@pytest.mark.parametrize("family", (METRIC, INCH))
@pytest.mark.parametrize(("kind", "subtype"), FASTENERS)
def test_fastener_values_are_the_accepted_values(
    kind: str, subtype: str, family: str
) -> None:
    fields = DETAILS[kind]["by_subtype"][subtype]["fields"]
    base = _fastener_base(subtype, family)
    plain, _ = _probe(_fastener(subtype, base))
    assert plain is not None
    for name in ("property_class", "grade", "hardness_class", "thread_coverage"):
        for value in CAPS["field_definitions"][name]["values"]:
            use = fields.get(name, {})
            advertised = name in fields and value in use.get("values", [value])
            if use.get("thread_family", family) != family:
                advertised = False
            # A grade that needs a standard is tried with each of them.
            standards = (
                [{"standard": {"id": item}} for item in fields["standard"]["values"]]
                if "standard" in use.get("with_fields", ())
                else [{}]
            )
            results = [
                {
                    item.message
                    for item in analyze_label(
                        _fastener(subtype, base | extra | {name: value})
                    ).report.errors
                }
                for extra in standards
            ]
            reasons = min(
                results,
                key=lambda found: any("does not apply to a" in text for text in found),
            )
            if advertised:
                # Another field may still rule the pair out, such as a class
                # that applies to a different size; it never "does not apply".
                assert not any("does not apply to a" in text for text in reasons), (
                    name,
                    value,
                    reasons,
                )
            else:
                assert reasons, (name, value)


@pytest.mark.parametrize(("kind", "subtype"), FASTENERS)
def test_each_dimension_is_shown_or_reported(kind: str, subtype: str) -> None:
    use = DETAILS[kind]["by_subtype"][subtype]["fields"]["dimensions"]
    base = _fastener_base(subtype, METRIC)
    plain, _ = _probe(_fastener(subtype, base))
    for key in use["keys"]:
        path = f"labels[0].spec.dimensions.{key}"
        accepted = [
            (plan, ("W_FIELD_NOT_PRINTED", path) in found)
            for plan, found in (
                _probe(_fastener(subtype, base | {"dimensions": {key: size}}))
                for size in ("0.6 mm", "1.5 mm", "2.5 mm", "4 mm", "5 mm", "11 mm")
            )
            if plan is not None
        ]
        assert accepted, key
        if key in use.get("unprinted_keys", ()):
            assert all(reported for _, reported in accepted), key
            assert any(plan == plain for plan, _ in accepted), key
        else:
            assert not any(reported for _, reported in accepted), key
            assert any(plan != plain for plan, _ in accepted), key


def test_a_thread_length_is_reported_only_when_it_is_not_printed() -> None:
    inch = _fastener_base("hex_screw", INCH) | {
        "length": "3 in",
        "standard": {"id": "ASME B18.2.1"},
    }
    metric = _fastener_base("hex_screw", METRIC)
    for subtype, spec, printed in (
        ("hex_screw", inch | {"thread_length": "1 in"}, True),
        ("hex_screw", metric | {"thread_length": "30 mm"}, False),
        ("socket_cap_screw", metric | {"thread_length": "8 mm"}, True),
        ("socket_cap_screw", metric | {"thread_length": "30 mm"}, False),
        ("flat_point_set_screw", metric | {"thread_length": "30 mm"}, False),
    ):
        plan, found = _probe(_fastener(subtype, spec), "strict")
        assert plan is not None
        assert ("Thread Length = " in plan) == printed, (subtype, spec)
        codes = _codes_at(found, "labels[0].spec.thread_length")
        assert codes == (set() if printed else {"W_FIELD_NOT_PRINTED"})


@pytest.mark.parametrize(("kind", "subtype"), FASTENERS)
def test_fastener_fields_behave_as_advertised(kind: str, subtype: str) -> None:
    fields = DETAILS[kind]["by_subtype"][subtype]["fields"]
    base = _fastener_base(subtype, METRIC)
    plain, _ = _probe(_fastener(subtype, base))
    for name in DETAILS[kind]["spec_fields"]:
        if name in base:
            without = {key: value for key, value in base.items() if key != name}
            assert fields[name]["state"] == "required"
            assert _probe(_fastener(subtype, without))[0] is None, name
            continue
        specs = [base | {name: value} for value in _fastener_values(fields, name)]
        plans = [_probe(_fastener(subtype, spec))[0] for spec in specs]
        if name not in fields or fields[name].get("thread_family") == INCH:
            assert plans and not any(plans), name
        else:
            changed = any(plan not in (None, plain) for plan in plans)
            if name == "thread_length" and not changed:
                changed = _prints_with_a_standard(subtype, fields["standard"])
            assert changed == (fields[name]["state"] == "printed"), name


def _prints_with_a_standard(subtype: str, standard: dict[str, Any]) -> bool:
    """Whether a standard's coverage rule lets the form state a thread length."""
    return any(
        "Thread Length = " in str(_probe(_fastener(subtype, spec))[0])
        for spec in (
            _fastener_base(subtype, INCH)
            | {"length": "3 in", "thread_length": "1 in", "standard": {"id": item}}
            for item in standard.get("values", ())
        )
    )


def _fastener_values(fields: dict[str, Any], name: str) -> list[Any]:
    if name in FASTENER_SAMPLES:
        full = name == "thread_length"
        return [FASTENER_SAMPLES[name], *(["30 mm"] if full else [])]
    if name in ("thread", "nominal_size"):
        return ["M6"]
    if name == "standard":
        designations = [item["designation"] for item in CAPS["fasteners"]["standards"]]
        listed = fields.get(name, {}).get("values", [])
        return [{"id": item} for item in listed or designations]
    if name == "dimensions":
        keys = fields.get(name, {}).get("keys", ["nut_height"])
        return [{key: size} for key in keys for size in ("1.5 mm", "4 mm", "11 mm")]
    return (
        fields.get(name, {}).get("values") or CAPS["field_definitions"][name]["values"]
    )


# ------------------------------------------------------- agreement between tables


def test_contract_and_schema_name_the_same_fields_and_subtypes() -> None:
    for kind, contract in KIND_CONTRACTS.items():
        details = DETAILS[kind]
        assert set(contract.definitions) == set(details["spec_fields"]), kind
        assert set(contract.subtypes) == set(details["subtypes"]["values"]), kind
    assert set(KIND_CONTRACTS["fastener"].subtypes) == {
        item.value for item in fastener_subtype_t
    }


def test_drop_order_lists_only_optional_printed_ratings() -> None:
    for kind, contract in KIND_CONTRACTS.items():
        for name, subtype in contract.subtypes.items():
            assert len(set(subtype.drop_order)) == len(subtype.drop_order)
            for field in subtype.drop_order:
                use = subtype.fields[field]
                assert use.state == "printed" and use.caption, (kind, name, field)


def test_captions_are_plain_symbols() -> None:
    for contract in KIND_CONTRACTS.values():
        for subtype in contract.subtypes.values():
            for use in subtype.fields.values():
                assert use.caption is None or re.fullmatch(
                    r"[A-Za-zλθ]+(_[A-Za-z]+)?(\([A-Za-z]+\))?", use.caption
                )
