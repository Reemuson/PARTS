"""The strokes of a tube symbol are joined without changing the symbol."""

from __future__ import annotations

from math import hypot

import pytest

from src.api import label_from_vacuum_tube_preset, plan_label
from src.drawing.primitives import line_t, path_t, polyline_t, primitive_bounds
from src.families.vacuum_tube.artwork import fit_symbol
from src.families.vacuum_tube.joins import corner_patch, join_strokes
from src.families.vacuum_tube.models import vacuum_tube_label_t
from src.families.vacuum_tube.symbol import compose_tube_symbol
from src.families.vacuum_tube.symbol_models import wire_t
from src.planning.geometry import rect_t
from src.planning.text_metrics import reportlab_font_metrics_t
from tools.generate_review_galleries import (
    _drawn_lead_ends,
    vacuum_tube_symbol_entries,
)

ENTRIES = [
    pytest.param(tube, id=f"{tube.subtype}-{example}-{index}")
    for index, (_, example, tube) in enumerate(vacuum_tube_symbol_entries())
]


def _lengths(wires: tuple[wire_t, ...]) -> dict[float, float]:
    """Total stroke length of each weight."""
    totals: dict[float, float] = {}
    for wire in wires:
        for (x0, y0), (x1, y1) in zip(wire.points, wire.points[1:], strict=False):
            length = hypot(x1 - x0, y1 - y0)
            totals[wire.weight] = totals.get(wire.weight, 0.0) + length
    return totals


@pytest.mark.parametrize("tube", ENTRIES)
def test_joined_strokes_keep_their_length_weight_and_corners(tube):
    assert isinstance(tube, vacuum_tube_label_t) and tube.topology is not None
    wires = compose_tube_symbol(tube.topology).wires
    strokes, corners = join_strokes(wires)
    assert _lengths(strokes) == pytest.approx(_lengths(wires))
    places = {point for wire in strokes for point in wire.points}
    assert places <= {point for wire in wires for point in wire.points}
    # A corner of one weight is part of a path; only the others are filled.
    assert all(c.first.weight != c.second.weight for c in corners)


@pytest.mark.parametrize("tube", ENTRIES)
def test_filled_corners_stay_within_the_ink_of_the_strokes(tube):
    assert tube.topology is not None
    symbol = compose_tube_symbol(tube.topology)
    drawing = fit_symbol(
        symbol,
        rect_t(0.0, 0.0, 90.0, 90.0),
        reportlab_font_metrics_t(),
        pin_numbers=False,
        scale=1.35,
    )
    lines = [i for i in drawing.primitives if isinstance(i, (line_t, polyline_t))]
    fills = [i for i in drawing.primitives if isinstance(i, path_t)]
    assert len(fills) == len(join_strokes(symbol.wires)[1])
    ink = [primitive_bounds(item) for item in lines]
    for fill in map(primitive_bounds, fills):
        assert fill.left >= min(item.left for item in ink) - 1e-9
        assert fill.right <= max(item.right for item in ink) + 1e-9
        assert fill.bottom >= min(item.bottom for item in ink) - 1e-9
        assert fill.top <= max(item.top for item in ink) + 1e-9
    # Every terminal still has exactly one drawn lead that ends there.
    assert len(_drawn_lead_ends(symbol, drawing)) == len(symbol.terminals)


def test_strokes_of_one_weight_become_one_path():
    first = wire_t(((0.0, 0.0), (1.0, 0.0)), node="k")
    second = wire_t(((1.0, 1.0), (1.0, 0.0)))
    strokes, corners = join_strokes((first, second))
    assert [wire.points for wire in strokes] == [((0.0, 0.0), (1.0, 0.0), (1.0, 1.0))]
    assert corners == ()


def test_strokes_that_cross_or_branch_stay_apart():
    bar = wire_t(((0.0, 0.0), (2.0, 0.0)))
    tap = wire_t(((1.0, 0.0), (1.0, 1.0)))
    assert join_strokes((bar, tap)) == ((bar, tap), ())


@pytest.mark.parametrize("is_tied", [False, True])
def test_a_corner_of_two_weights_is_filled_to_the_mitre_point(is_tied):
    """A bar of weight 2 and a lead of weight 1; a thin tie changes nothing."""
    wires = [
        wire_t(((0.0, 0.0), (5.0, 0.0)), weight=2.0),
        wire_t(((5.0, 0.0), (5.0, -5.0)), weight=1.0),
    ]
    if is_tied:
        wires.append(wire_t(((5.0, 0.0), (9.0, 0.0)), weight=0.5))
    strokes, corners = join_strokes(tuple(wires))
    assert strokes == tuple(wires)
    (corner,) = corners
    assert corner.at == (5.0, 0.0)
    patch = corner_patch(corner, 1.0, 0.0)
    assert patch[0] == pytest.approx((0.5, 1.0))
    assert {(round(x, 9), round(y, 9)) for x, y in patch} == {
        (0.5, 1.0),
        (0.0, 1.0),
        (0.0, 0.0),
        (0.5, 0.0),
    }


def test_a_label_draws_its_joined_symbol():
    plan = plan_label(label_from_vacuum_tube_preset("ecc83"), layout="AVERY_L7157")
    symbol = plan.illustrations[0].primitives
    assert sum(isinstance(item, path_t) for item in symbol) == 6
