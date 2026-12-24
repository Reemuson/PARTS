"""WP-02d core electrical acceptance: coverage, bounds and review galleries."""

from dataclasses import replace
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.drawing.primitives import primitive_bounds
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from tools.generate_review_galleries import generate, package_gallery_job

ROOT = Path(__file__).resolve().parents[1]
SHIPPED_JOBS = sorted((ROOT / "config").rglob("*.json"))
COVERAGE = ROOT / "config" / "examples" / "electrical_coverage.json"


def _coverage_labels():
    return [label for label in load_job_config(COVERAGE).labels if label is not None]


def test_coverage_includes_every_semiconductor_subtype():
    subtypes = {
        label.subtype for label in _coverage_labels() if label.kind == "transistor"
    }
    assert subtypes >= {"bjt", "darlington", "mosfet", "jfet", "igbt", "scr", "triac"}


def test_coverage_includes_every_polarised_capacitor_technology():
    subtypes = {
        label.subtype for label in _coverage_labels() if label.kind == "capacitor"
    }
    assert subtypes >= {
        "ceramic",
        "monolithic",
        "electrolytic",
        "polymer",
        "supercapacitor",
        "film",
        "tantalum",
    }


def test_package_gallery_covers_every_definition():
    labels = decode_schema_v1(package_gallery_job()).labels
    drawn = {
        label.package_instance.definition.package_id.value
        for label in labels
        if label is not None and label.package_instance is not None
    }
    assert drawn == {
        item.package_id.value for item in SHIPPED_PACKAGE_CATALOGUE.definitions
    }


@pytest.mark.parametrize(
    "job", SHIPPED_JOBS, ids=lambda path: f"{path.parent.name}/{path.name}"
)
@pytest.mark.parametrize("layout", get_paper_layouts())
def test_every_shipped_job_plans_within_label_bounds(job, layout):
    plan = preflight_job(replace(load_job_config(job), layout=layout))
    for page in plan.pages:
        for label in page.labels:
            for primitive in label.primitives:
                assert label.clip.contains(primitive_bounds(primitive))
            for illustration in label.illustrations:
                for primitive in illustration.primitives:
                    assert label.clip.contains(primitive_bounds(primitive))


def test_review_galleries_generate(tmp_path):
    paths = generate(tmp_path)
    assert [path.name for path in paths] == [
        "components.pdf",
        "packages.pdf",
        "symbols.pdf",
        "fasteners.pdf",
        "set-screws.pdf",
        "nuts.pdf",
        "washers.pdf",
        "imperial.pdf",
        "asme.pdf",
        "asme-nuts.pdf",
        "asme-washers.pdf",
        "vacuum-tubes.pdf",
        "resistor-bands.pdf",
        "led-packages.pdf",
        "vacuum-tube-symbols.pdf",
    ]
    for path in paths:
        assert path.read_bytes().startswith(b"%PDF-")
