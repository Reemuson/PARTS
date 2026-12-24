import copy
import json
from dataclasses import FrozenInstanceError, replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from src.drawing.styles import colour_t
from src.packages.annotations import (
    axial_appearance_t,
    package_annotation_t,
    surface_finish_t,
)
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.catalogue import (
    SHIPPED_ALIASES,
    SHIPPED_PACKAGE_CATALOGUE,
    package_catalogue_t,
)
from src.packages.composers.api import (
    composer_registration_t,
    package_composer_registry_t,
)
from src.packages.models import (
    axial_cylindrical_geometry_t,
    package_alias_t,
    package_body_colour_t,
    package_composer_id_t,
    package_definition_kind_t,
    package_definition_t,
    package_finish_t,
    package_geometry_kind_t,
    package_id_t,
    package_material_t,
    package_physical_defaults_t,
    package_reference_t,
    package_refinement_policy_t,
    package_refinement_t,
    printable_designation_t,
    radial_disc_geometry_t,
    terminal_id_t,
    terminal_t,
    terminal_topology_t,
    text_only_package_t,
)
from src.packages.resolution import (
    decode_package_reference,
    resolve_package_reference,
)
from src.config.models import decode_schema_v1
from src.core.errors import config_error_t
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.models import package_primitive_plan_t


def definition(package_id: str = "DO-204-AL") -> package_definition_t:
    return package_definition_t(
        package_id_t(package_id),
        printable_designation_t("DO-41"),
        package_geometry_kind_t.AXIAL_CYLINDRICAL,
        axial_cylindrical_geometry_t(Decimal("4.7"), Decimal("2.7")),
        terminal_topology_t(
            (
                terminal_t(terminal_id_t("1"), "terminal-1"),
                terminal_t(terminal_id_t("2"), "terminal-2"),
            )
        ),
        package_composer_id_t("axial-cylindrical"),
        package_physical_defaults_t(
            "axial-miniature",
            "test package definition",
            package_material_t.EPOXY,
            package_body_colour_t.BLACK,
            package_finish_t.MATTE,
        ),
        package_refinement_policy_t(
            allow_geometry=True, allow_material=True, allow_finish=True
        ),
    )


def test_alias_resolves_to_identical_canonical_definition_before_refinement():
    canonical = definition()
    catalogue = package_catalogue_t(
        (canonical,), aliases=(package_alias_t("DO-41", canonical.package_id),)
    )
    assert catalogue.resolve("DO-41") is canonical
    reference = decode_package_reference(
        {"id": "DO-41", "material": "glass"}, catalogue
    )
    resolved = resolve_package_reference(reference, catalogue)
    assert resolved.definition is canonical
    assert resolved.material is package_material_t.GLASS
    assert canonical.physical_defaults.material is package_material_t.EPOXY


def test_every_shipped_alias_returns_its_identical_canonical_definition():
    for alias in SHIPPED_ALIASES:
        assert SHIPPED_PACKAGE_CATALOGUE.resolve(
            alias.value
        ) is SHIPPED_PACKAGE_CATALOGUE.resolve(alias.canonical_id.value)


@pytest.mark.parametrize(
    "catalogue",
    (
        lambda item: package_catalogue_t((item, item)),
        lambda item: package_catalogue_t(
            (item,),
            aliases=(
                package_alias_t("DO-41", item.package_id),
                package_alias_t("DO-41", item.package_id),
            ),
        ),
        lambda item: package_catalogue_t(
            (item,), aliases=(package_alias_t(item.package_id.value, item.package_id),)
        ),
    ),
)
def test_catalogue_rejects_identity_and_alias_collisions(catalogue):
    with pytest.raises(ValueError):
        catalogue(definition())


def test_catalogue_rejects_missing_alias_target():
    with pytest.raises(ValueError, match="does not exist"):
        package_catalogue_t(
            (definition(),),
            aliases=(package_alias_t("missing", package_id_t("MISSING")),),
        )


def test_text_only_records_are_distinct_from_drawable_definitions():
    record = text_only_package_t(
        package_id_t("REFERENCE-ONLY"), printable_designation_t("Reference only")
    )
    catalogue = package_catalogue_t((), (record,))
    assert catalogue.resolve("REFERENCE-ONLY") is record
    with pytest.raises(TypeError, match="text-only"):
        catalogue.definition(record.package_id.value)


def test_job_package_decodes_to_canonical_typed_instance():
    job = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "SOT-89",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "transistor",
                    "subtype": "bjt",
                    "part_number": "Q1",
                    "package": {"id": "TO-243-AA"},
                    "spec": {"polarity": "npn"},
                }
            ],
        }
    )
    label = job.labels[0]
    assert label is not None
    assert label.package_instance is not None
    assert label.package_instance.definition.package_id.value == "TO-243-AA"


def test_job_package_rejects_unknown_ids_and_undeclared_refinements():
    base: dict[str, Any] = {
        "schema_version": 1,
        "title": "invalid package",
        "layout": "AVERY_L7144",
        "labels": [
            {
                "kind": "resistor",
                "subtype": "fixed",
                "package": {"id": "DO-204-AL"},
                "spec": {"resistance": "10 Ω"},
            }
        ],
    }
    unknown = copy.deepcopy(base)
    unknown["labels"][0]["package"]["id"] = "UNKNOWN-PACKAGE"
    with pytest.raises(config_error_t, match="Invalid schema-v1 semantic data"):
        decode_schema_v1(unknown)

    invalid_refinement = copy.deepcopy(base)
    invalid_refinement["labels"][0]["package"]["body_width_mm"] = 3
    with pytest.raises(config_error_t, match="Invalid schema-v1 semantic data"):
        decode_schema_v1(invalid_refinement)


def test_standard_definition_accepts_only_declared_typed_refinements():
    catalogue = package_catalogue_t((definition(),))
    reference = decode_package_reference(
        {
            "id": "DO-204-AL",
            "body_length_mm": 5.0,
            "material": "metallic",
        },
        catalogue,
    )
    resolved = resolve_package_reference(reference, catalogue)
    assert resolved.geometry == axial_cylindrical_geometry_t(
        Decimal("5.0"), Decimal("2.7")
    )
    assert resolved.material is package_material_t.METAL
    assert resolved.body_colour is package_body_colour_t.METALLIC
    with pytest.raises(ValueError, match="undeclared"):
        decode_package_reference({"id": "DO-204-AL", "pin_count": 3}, catalogue)
    with pytest.raises(ValueError, match="undeclared"):
        decode_package_reference({"id": "DO-204-AL", "composer_id": "other"}, catalogue)


@pytest.mark.parametrize(
    "kind",
    (
        package_definition_kind_t.MANUFACTURER_SPECIFIC,
        package_definition_kind_t.CUSTOM,
    ),
)
def test_definition_kinds_use_their_declared_typed_policy(kind):
    specialised = replace(definition(), package_id=package_id_t(kind.value), kind=kind)
    catalogue = package_catalogue_t((specialised,))
    resolved = resolve_package_reference(
        decode_package_reference({"id": kind.value, "material": "glass"}, catalogue),
        catalogue,
    )
    assert resolved.definition.kind is kind
    assert resolved.material is package_material_t.GLASS


@pytest.mark.parametrize("value", (0, -1, "NaN", "Infinity"))
def test_refined_dimensions_must_be_finite_and_positive(value):
    with pytest.raises(ValueError, match="finite and positive"):
        decode_package_reference(
            {"id": "DO-204-AL", "body_length_mm": value},
            package_catalogue_t((definition(),)),
        )


def test_parametric_definition_can_require_complete_instance_geometry():
    parametric = package_definition_t(
        package_id_t("CUSTOM-DISC"),
        printable_designation_t("Custom disc"),
        package_geometry_kind_t.RADIAL_DISC,
        None,
        definition().topology,
        package_composer_id_t("capacitor-disc"),
        definition().physical_defaults,
        package_refinement_policy_t(allow_geometry=True, require_geometry=True),
        package_definition_kind_t.CUSTOM,
    )
    catalogue = package_catalogue_t((parametric,))
    with pytest.raises(ValueError, match="required parametric geometry"):
        decode_package_reference({"id": "CUSTOM-DISC"}, catalogue)
    reference = decode_package_reference(
        {
            "id": "CUSTOM-DISC",
            "body_diameter_mm": 5,
            "lead_pitch_mm": 2.5,
            "lead_diameter_mm": 0.5,
        },
        catalogue,
    )
    assert isinstance(
        resolve_package_reference(reference, catalogue).geometry,
        radial_disc_geometry_t,
    )


def test_resolver_rejects_typed_identity_changing_refinement():
    catalogue = package_catalogue_t((definition(),))
    reference = package_reference_t(
        "DO-204-AL",
        package_refinement_t(
            geometry=radial_disc_geometry_t(
                Decimal("5"), Decimal("2.5"), Decimal("0.5")
            )
        ),
    )
    with pytest.raises(ValueError, match="geometry family"):
        resolve_package_reference(reference, catalogue)


def test_to243_is_sourced_three_terminal_sot89_without_fourth_tab_terminal():
    definition = SHIPPED_PACKAGE_CATALOGUE.definition("TO-243-AA")
    assert tuple(
        terminal.terminal_id.value for terminal in definition.topology.terminals
    ) == ("1", "2", "3")
    assert definition.composer_id.value == "to243"
    assert "Vishay" in definition.physical_defaults.provenance


def test_every_shipped_reference_resolves_to_complete_immutable_instance():
    counts = {"standard": 0, "parametric": 0, "material": 0}
    seen = 0
    definitions_before = SHIPPED_PACKAGE_CATALOGUE.definitions
    # Every definition must name a registered composer, except the explicitly
    # pending composers (none since WP-02c).
    pending: set[str] = set()
    unregistered = set()
    for item in definitions_before:
        try:
            PACKAGE_COMPOSERS.resolve(item.composer_id)
        except KeyError:
            unregistered.add(item.composer_id.value)
    assert unregistered == pending
    for path in Path("tests/fixtures/jobs").glob("*.json"):
        job = json.loads(path.read_text(encoding="utf-8"))
        for label in job["labels"]:
            if not isinstance(label, dict) or "package" not in label:
                continue
            raw = label["package"]
            reference = decode_package_reference(raw, SHIPPED_PACKAGE_CATALOGUE)
            resolved = resolve_package_reference(reference, SHIPPED_PACKAGE_CATALOGUE)
            assert resolved.geometry is not None
            assert resolved.topology.terminals
            assert resolved.composer_id.value
            seen += 1
            if "material" in raw:
                counts["material"] += 1
            elif resolved.definition.kind is package_definition_kind_t.PARAMETRIC:
                counts["parametric"] += 1
            else:
                counts["standard"] += 1
    assert seen == 231
    assert counts == {"standard": 144, "parametric": 56, "material": 31}
    assert SHIPPED_PACKAGE_CATALOGUE.definitions is definitions_before


def test_topology_is_explicit_immutable_and_rejects_duplicate_terminals():
    topology = definition().topology
    with pytest.raises(FrozenInstanceError):
        topology.terminals = ()  # type: ignore[misc]
    terminal = terminal_t(terminal_id_t("1"), "lead")
    with pytest.raises(ValueError, match="duplicate"):
        terminal_topology_t((terminal, terminal))


def test_composer_registry_rejects_duplicates_and_returns_typed_callable():
    def compose(instance, appearance, annotation, bounds, visual_profile):
        return package_primitive_plan_t(())

    composer_id = package_composer_id_t("axial-cylindrical")
    registration = composer_registration_t(composer_id, compose)
    registry = package_composer_registry_t((registration,))
    assert registry.resolve(composer_id) is compose
    with pytest.raises(ValueError, match="duplicate"):
        package_composer_registry_t((registration, registration))


def test_appearance_annotation_and_visual_profile_are_typed_and_immutable():
    black = colour_t(0.0, 0.0, 0.0)
    appearance = axial_appearance_t(black, black, surface_finish_t.MATTE)
    annotation = package_annotation_t()
    profile = package_visual_profile_t(
        "axial-miniature", Decimal("2.0"), Decimal("1.0")
    )
    assert appearance.finish is surface_finish_t.MATTE
    assert annotation.body_marking is None
    with pytest.raises(FrozenInstanceError):
        profile.profile_id = "changed"  # type: ignore[misc]
