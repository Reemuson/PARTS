from dataclasses import FrozenInstanceError

import pytest

from src.config.models import decode_schema_v1
from src.core.errors import config_error_t
from src.packages.resolve import resolve_package
from src.packages.schema_v1 import (
    CATALOGUE,
    build_catalogue,
    resolve_schema_package,
    tabbed_package_parameters_t,
)


@pytest.mark.parametrize(
    ("raw", "canonical"),
    [("TO-220-AB", "TO-220-AB"), ("TO220", "TO-220-AB"), ("CAP-DISC", "CAP-DISC")],
)
def test_schema_v1_package_objects_resolve_to_typed_results(raw, canonical):
    result = resolve_schema_package({"id": raw})
    assert result.package.canonical_id == canonical
    assert isinstance(result.package.parameters, tabbed_package_parameters_t) is (
        canonical == "TO-220-AB"
    )
    assert result.package.terminals


def test_text_only_packages_warn_and_print_canonical_id():
    result = resolve_schema_package({"id": "DO-200"})
    assert result.package.support == "text_only"
    assert result.package.printable_id == "DO-200"
    assert [warning.message for warning in result.warnings] == [
        "package DO-200 is text-only; printing DO-200"
    ]


@pytest.mark.parametrize(
    "package",
    [
        "TO-220-AB",
        "TO-220-AB@glass",
        "missing-package",
        {"id": "TO-220-AB", "unknown": 1},
    ],
)
def test_invalid_schema_v1_package_references_have_stable_paths(package):
    raw = package if isinstance(package, dict) else package
    with pytest.raises(config_error_t) as error:
        resolve_schema_package(raw)
    assert error.value.detail.startswith("package")


def test_package_defaults_are_immutable_and_not_mutated():
    before = build_catalogue()
    resolved = resolve_schema_package({"id": "TO-220-AB", "pin_count": 4})
    after = build_catalogue()
    assert before["TO-220-AB"] == after["TO-220-AB"]
    assert resolved.package.parameters.pin_count == 4
    with pytest.raises(FrozenInstanceError):
        setattr(resolved.package.parameters, "pin_count", 2)


def test_package_is_decoded_inside_typed_job_boundary():
    job = {
        "schema_version": 1,
        "title": "package",
        "layout": "AVERY_L7144",
        "labels": [
            {
                "kind": "resistor",
                "subtype": "fixed",
                "package": {"id": "TO-220-AB"},
                "spec": {"resistance": "10 Ω"},
            }
        ],
    }
    assert decode_schema_v1(job).labels[0].package.canonical_id == "TO-220-AB"


@pytest.mark.parametrize(
    "legacy",
    [
        "DO-35@blue",
        "DO-41@glass",
        "DO-41@metallic",
        "TO-220-AB",
        "TO220",
        "CAP-DISC@p5@d4.5",
        "DO-27",
        "TO-92",
        "TO-247",
        "LED5MM",
    ],
)
def test_known_legacy_forms_remain_on_legacy_boundary(legacy):
    assert resolve_package(legacy) is not None


def test_catalogue_order_is_deterministic_and_drawers_are_declared():
    assert list(CATALOGUE) == sorted(CATALOGUE)
    assert all(
        entry.support in {"renderable", "text_only"} for entry in CATALOGUE.values()
    )
