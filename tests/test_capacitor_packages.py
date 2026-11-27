"""WP-02b capacitor package tests: MLCC, radial, box, axial and tantalum."""

from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.core.fonts import load_font_family
from src.drawing.primitives import rectangle_t, text_run_t
from src.drawing.styles import colour_t
from src.families.capacitor.handler import (
    CAPACITOR_FAMILY,
    LIGHT_STRIPE,
    TANTALUM_BAND,
)
from src.planning.geometry import rect_t
from src.planning.text_metrics import reportlab_font_metrics_t

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "config" / "examples" / "capacitor_packages.json"
METRICS = reportlab_font_metrics_t()
FONT = load_font_family()
BOUNDS = rect_t(0.0, 0.0, 50.0, 60.0)
BLACK = colour_t(0.0, 0.0, 0.0)
LABELS = [
    label
    for label in load_job_config(str(EXAMPLE)).typed_job.labels
    if label is not None
]


def _label(package_id: str, subtype: str):
    return next(
        label
        for label in LABELS
        if label.package_instance is not None
        and label.package_instance.definition.package_id.value == package_id
        and label.subtype == subtype
    )


def _package_plan(label):
    plans = CAPACITOR_FAMILY.compose_illustrations(label, BOUNDS, FONT, METRICS)
    return plans[-1]


def _band(label):
    bands = [
        item
        for item in _package_plan(label).primitives
        if isinstance(item, rectangle_t)
        and item.fill is not None
        # The shared axial helper draws bands on blue sleeves in black.
        and item.fill.colour in {LIGHT_STRIPE, TANTALUM_BAND, BLACK}
    ]
    assert len(bands) == 1
    return bands[0].bounds


def _captions(label):
    return {
        item.text: item.bounds
        for item in _package_plan(label).primitives
        if isinstance(item, text_run_t)
    }


def _centre(bounds: rect_t) -> float:
    return bounds.left + bounds.width / 2.0


@pytest.mark.parametrize(
    ("package_id", "subtype", "marked"),
    (
        ("CAP-RADIAL", "electrolytic", "−"),
        ("CAP-RADIAL", "polymer", "−"),
        ("CAP-RADIAL", "supercapacitor", "−"),
        ("CAP-AXIAL", "electrolytic", "−"),
        ("EIA-3528-21", "tantalum", "+"),
        ("EIA-7343-31", "tantalum", "+"),
    ),
)
def test_polarity_mark_follows_technology_convention(package_id, subtype, marked):
    """Aluminium and supercaps mark negative; tantalum marks positive."""
    label = _label(package_id, subtype)
    band = _centre(_band(label))
    captions = _captions(label)
    assert set(captions) >= {"+", "−"}
    other = "+" if marked == "−" else "−"
    assert abs(band - _centre(captions[marked])) < abs(band - _centre(captions[other]))


def test_dipped_tantalum_bead_has_captions_but_no_stripe():
    label = _label("CAP-BEAD", "tantalum")
    assert set(_captions(label)) >= {"+", "−"}
    assert not [
        item
        for item in _package_plan(label).primitives
        if isinstance(item, rectangle_t)
        and item.fill is not None
        and item.fill.colour == TANTALUM_BAND
    ]


@pytest.mark.parametrize("package_id", ("0805", "0603", "0402"))
def test_mlcc_reuses_chip_geometry_without_polarity_or_invented_marking(package_id):
    label = _label(package_id, "monolithic")
    assert label.package_instance.composer_id.value == "two-terminal-smd"
    assert CAPACITOR_FAMILY.present(label).secondary_text.startswith("MLCC  ")
    assert _captions(label) == {}


def test_polymer_keeps_aluminium_base_technology():
    content = CAPACITOR_FAMILY.present(_label("CAP-RADIAL", "polymer"))
    assert content.secondary_text == "Aluminium Polymer"


def test_box_film_is_non_polarised():
    label = _label("CAP-BOX", "film")
    assert label.pinout == ()
    assert _captions(label) == {}
    assert CAPACITOR_FAMILY.present(label).secondary_text == "Film  PET"


def test_tantalum_case_aliases_resolve_to_eia_identity():
    label = _label("EIA-7343-31", "tantalum")
    assert label.package_instance.definition.printable_designation.value == (
        "EIA-7343-31"
    )
