"""WP-02c thyristor tests: datasheet pinouts, captions, symbols, SOT-89."""

from decimal import Decimal
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.core.fonts import load_font_family
from src.drawing.primitives import text_run_t
from src.families.thyristor.handler import THYRISTOR_FAMILY
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    prepared_text_t,
    terminal_caption_t,
)
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.models import terminal_id_t
from src.packages.resolution import decode_package_reference, resolve_package_reference
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import rect_t
from src.planning.text_metrics import reportlab_font_metrics_t
from src.drawing.styles import colour_t, fill_t, text_style_t

ROOT = Path(__file__).resolve().parents[1]
MIXED = ROOT / "config" / "examples" / "mixed_components.json"
METRICS = reportlab_font_metrics_t()
FONT = load_font_family()
BOUNDS = rect_t(0.0, 0.0, 40.0, 60.0)
LABELS = {
    label.part_number: label
    for label in load_job_config(MIXED).labels
    if label is not None
}


@pytest.mark.parametrize(
    ("part_number", "package_id", "pinout"),
    (
        # NXP/WeEn BT136-600E, SOT78 (TO-220AB): 1 T1, 2 T2, 3 G; tab T2.
        ("BT136-600E", "TO-220-AB", {"1": "mt1", "2": "mt2", "3": "g"}),
        # Littelfuse/onsemi C106D, TO-225AA Style 2: 1 K, 2 A, 3 G; tab A.
        ("C106D", "TO-225-AA", {"1": "k", "2": "a", "3": "g"}),
    ),
)
def test_thyristor_package_and_pinout_match_datasheets(part_number, package_id, pinout):
    label = LABELS[part_number]
    assert label.package_instance.definition.package_id.value == package_id
    assert {item.terminal: item.function for item in label.pinout} == pinout


@pytest.mark.parametrize(
    ("part_number", "captions"),
    (("BT136-600E", ["MT1", "MT2", "G"]), ("C106D", ["K", "A", "G"])),
)
def test_thyristor_captions_follow_lead_order_without_overlap(part_number, captions):
    plans = THYRISTOR_FAMILY.compose_illustrations(
        LABELS[part_number], BOUNDS, FONT, METRICS
    )
    # WP-04d horizontal side view: terminal 1 is the lowest lead and the
    # captions stack bottom-to-top in terminal order without overlap.
    runs = sorted(
        (item for item in plans[-1].primitives if isinstance(item, text_run_t)),
        key=lambda item: item.bounds.bottom,
    )
    assert [item.text for item in runs] == captions
    for lower, upper in zip(runs, runs[1:]):
        assert lower.bounds.top <= upper.bounds.bottom


def test_thyristor_ratings_use_thyristor_symbols():
    content = THYRISTOR_FAMILY.present(LABELS["C106D"])
    assert content.specification_lines == (
        "V_DRM = 400 V",
        "I_T(RMS) = 4 A",
        "I_GT = 200 µA",
    )


def test_sot89_composes_with_captions():
    instance = resolve_package_reference(
        decode_package_reference({"id": "SOT-89"}, SHIPPED_PACKAGE_CATALOGUE),
        SHIPPED_PACKAGE_CATALOGUE,
    )
    style = text_style_t(FONT, 4.5, fill_t(colour_t(0, 0, 0)))
    captions = tuple(
        terminal_caption_t(
            terminal_id_t(terminal),
            prepared_text_t(text, METRICS.text_width(text, FONT, 4.5), 5.0, style, 1.0),
        )
        for terminal, text in (("1", "B"), ("2", "C"), ("3", "E"))
    )
    plan = PACKAGE_COMPOSERS.resolve(instance.composer_id)(
        instance,
        body_lead_appearance_t(colour_t(0, 0, 0), colour_t(0.75, 0.75, 0.75)),
        package_annotation_t(captions),
        rect_t(0.0, 0.0, 40.0, 30.0),
        package_visual_profile_t("package-miniature", Decimal("3"), Decimal("1")),
    )
    texts = sorted(
        (item for item in plan.primitives if isinstance(item, text_run_t)),
        key=lambda item: item.bounds.left,
    )
    assert [item.text for item in texts] == ["B", "C", "E"]
