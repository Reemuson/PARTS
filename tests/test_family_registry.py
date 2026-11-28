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
from src.families.thyristor.handler import THYRISTOR_FAMILY
from src.families.transistor.handler import TRANSISTOR_FAMILY

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "tests" / "fixtures" / "jobs"


def _first_label(filename: str):
    job = load_job_config(JOBS / filename)
    return next(label for label in job.labels if label is not None)


def test_registry_resolves_supported_families_without_planner_dispatch():
    resistor = _first_label("resistors_e12_config.json")
    diode = _first_label("diodes_config.json")
    assert FAMILY_HANDLERS.resolve(resistor) is RESISTOR_FAMILY
    assert FAMILY_HANDLERS.resolve(diode) is DIODE_FAMILY


def test_every_shipped_label_presents_via_family_handlers():
    presented = 0
    for path in JOBS.glob("*.json"):
        for label in load_job_config(path).labels:
            if label is None:
                continue
            content = FAMILY_HANDLERS.resolve(label).present(label)
            assert content.title.strip()
            presented += 1
    assert presented > 0


def test_transistors_and_thyristors_resolve_to_separate_families():
    job = load_job_config(JOBS / "transistors_config.json")
    transistor = next(label for label in job.labels if label is not None)
    assert FAMILY_HANDLERS.resolve(transistor) is TRANSISTOR_FAMILY
    for subtype in ("scr", "triac"):
        thyristor = replace(transistor, subtype=subtype)
        assert FAMILY_HANDLERS.resolve(thyristor) is THYRISTOR_FAMILY
    with pytest.raises(TypeError, match="SCR or TRIAC"):
        THYRISTOR_FAMILY.present(transistor)


def test_family_registry_rejects_duplicate_ids():
    registration = family_registration_t("resistor", RESISTOR_FAMILY)
    with pytest.raises(ValueError, match="duplicate component-family"):
        family_registry_t((registration, registration))


def test_family_layout_rejects_non_fractional_widths():
    with pytest.raises(ValueError, match="between zero and one"):
        family_layout_t(1.0)


def test_generic_preflight_has_no_component_type_dispatch():
    source = (ROOT / "src" / "planning" / "preflight.py").read_text(encoding="utf-8")
    assert "resistor_label_t" not in source
    assert "diode_label_t" not in source
