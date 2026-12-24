"""WP-01c regression tests: transistor pin captions, TO-204 topology, arrows."""

from math import hypot
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.drawing.primitives import circle_t, path_t, text_run_t
from src.families.transistor.handler import TRANSISTOR_FAMILY
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.planning.geometry import rect_t
from src.planning.text_metrics import reportlab_font_metrics_t

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "tests" / "fixtures" / "jobs"
METRICS = reportlab_font_metrics_t()
BOUNDS = rect_t(0.0, 0.0, 40.0, 60.0)
LABELS = tuple(
    label
    for label in load_job_config(str(JOBS / "transistors_config.json")).labels
    if label is not None
)


def _plans(label):
    return TRANSISTOR_FAMILY.compose_illustrations(label, BOUNDS, "Helvetica", METRICS)


@pytest.mark.parametrize("label", LABELS, ids=lambda label: label.part_number)
def test_every_shipped_transistor_shows_its_pinout_without_overlap(label):
    package = _plans(label)[-1]
    captions = [item for item in package.primitives if isinstance(item, text_run_t)]
    assert sorted(item.text for item in captions) == sorted(
        item.function.upper() for item in label.pinout
    )
    for index, first in enumerate(captions):
        for second in captions[index + 1 :]:
            assert (
                first.bounds.right <= second.bounds.left
                or second.bounds.right <= first.bounds.left
                or first.bounds.top <= second.bounds.bottom
                or second.bounds.top <= first.bounds.bottom
            )


def test_to220_captions_follow_lead_order():
    label = next(item for item in LABELS if item.part_number == "TIP31C")
    captions = sorted(
        (item for item in _plans(label)[-1].primitives if isinstance(item, text_run_t)),
        key=lambda item: item.bounds.bottom,
        reverse=True,
    )
    # Body left, marked face towards the reader: pin 1 is the bottom lead.
    assert [item.text for item in captions] == ["E", "C", "B"]


def test_to204_uses_manufacturer_pins_plus_case():
    definition = SHIPPED_PACKAGE_CATALOGUE.definition("TO-204-AA")
    terminals = [
        (item.terminal_id.value, item.conductive_group)
        for item in definition.topology.terminals
    ]
    assert terminals == [("1", "terminal-1"), ("2", "terminal-2"), ("case", "case")]
    # onsemi CASE 1-07 Style 1 (2N3055, MJ2955, MJ15003, MJ10012, 2N3773):
    # pin 1 base, pin 2 emitter, case collector.
    for part_number in ("MJ10012", "MJ15003", "MJ2955", "2N3055A", "2N3773"):
        label = next(item for item in LABELS if item.part_number == part_number)
        assert {item.terminal: item.function for item in label.pinout} == {
            "1": "b",
            "2": "e",
            "case": "c",
        }


def _arrow_tip_distance_from_centre(label) -> float:
    symbol = _plans(label)[0]
    arrow = next(
        item
        for item in symbol.primitives
        if isinstance(item, path_t) and item.fill is not None
    )
    tip = arrow.commands[0].point
    centre_x = BOUNDS.left + BOUNDS.width / 2.0
    centre_y = BOUNDS.top - (BOUNDS.height - 3.0) / 4.0
    return hypot(tip.x - centre_x, tip.y - centre_y)


def test_pnp_arrow_points_inward_and_npn_outward():
    pnp = next(item for item in LABELS if item.part_number == "BC327")
    npn = next(item for item in LABELS if item.part_number == "BC337")
    assert _arrow_tip_distance_from_centre(pnp) < _arrow_tip_distance_from_centre(npn)


def test_emitter_arrow_is_legible_relative_to_symbol():
    label = next(item for item in LABELS if item.part_number == "BC547")
    symbol = _plans(label)[0]
    arrow = next(
        item
        for item in symbol.primitives
        if isinstance(item, path_t) and item.fill is not None
    )
    points = [command.point for command in arrow.commands if hasattr(command, "point")]
    width = max(p.x for p in points) - min(p.x for p in points)
    height = max(p.y for p in points) - min(p.y for p in points)
    radius = next(
        item for item in symbol.primitives if isinstance(item, circle_t)
    ).radius
    # WP-04d restores the legacy head (length 0.22 r, half-angle 0.6 rad);
    # its largest extent on the diagonal emitter is about 0.26 r.
    assert max(width, height) >= 0.25 * radius
