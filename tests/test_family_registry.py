from dataclasses import replace
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.families.api import family_layout_t
from src.families.diode.handler import DIODE_FAMILY
from src.families.registry import (
    FAMILY_HANDLERS,
    family_registration_t,
    family_registry_t,
)
from src.families.resistor.handler import RESISTOR_FAMILY
from src.presentation.presenters import present_label

ROOT = Path(__file__).resolve().parents[1]


def _first_label(filename: str):
    job = load_job_config(str(ROOT / "config" / filename)).typed_job
    return next(label for label in job.labels if label is not None)


def test_registry_resolves_migrated_families_without_planner_dispatch():
    resistor = _first_label("resistors_e12_config.json")
    diode = _first_label("diodes_config.json")
    assert FAMILY_HANDLERS.resolve(resistor) is RESISTOR_FAMILY
    assert FAMILY_HANDLERS.resolve(diode) is DIODE_FAMILY


def test_family_presenters_preserve_authoritative_visible_content():
    for filename in ("resistors_e12_config.json", "diodes_config.json"):
        label = _first_label(filename)
        assert FAMILY_HANDLERS.resolve(label).present(label) == present_label(label)


def test_unmigrated_family_is_explicit_and_thyristors_are_not_transistors():
    job = load_job_config(str(ROOT / "config" / "transistors_config.json")).typed_job
    transistor = next(label for label in job.labels if label is not None)
    thyristor = replace(transistor, subtype="scr")
    for label in (transistor, thyristor):
        with pytest.raises(ValueError, match="component kind is not migrated"):
            FAMILY_HANDLERS.resolve(label)


def test_family_registry_rejects_duplicate_ids():
    registration = family_registration_t("resistor", RESISTOR_FAMILY)
    with pytest.raises(ValueError, match="duplicate component-family"):
        family_registry_t((registration, registration))


def test_family_layout_rejects_non_fractional_widths():
    with pytest.raises(ValueError, match="between zero and one"):
        family_layout_t(1.0)


def test_generic_preflight_has_no_component_type_dispatch():
    source = (ROOT / "src" / "planning" / "preflight_v02.py").read_text(
        encoding="utf-8"
    )
    assert "resistor_label_t" not in source
    assert "diode_label_t" not in source
