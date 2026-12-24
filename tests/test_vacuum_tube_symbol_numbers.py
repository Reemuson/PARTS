"""Pin numbers on a tube symbol beside a base view cost no information."""

from __future__ import annotations

from collections import Counter
from math import hypot
from typing import Any

import pytest

from src.api import (
    analyze_label,
    label_analysis_t,
    label_from_vacuum_tube_preset,
    vacuum_tube_presets,
)
from src.config.models import decode_schema_v1
from src.core.fonts import load_regular_font
from src.drawing.primitives import (
    line_t,
    polyline_t,
    primitive_bounds,
    primitive_t,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.families.vacuum_tube.artwork import CAPTION_FLOOR, _parted, number_symbol
from src.families.vacuum_tube.handler import MINIMUM_NUMBERED_HEIGHT
from src.families.vacuum_tube.models import vacuum_tube_label_t
from src.families.vacuum_tube.symbol import compose_tube_symbol
from src.families.vacuum_tube.symbol_models import tube_symbol_t
from src.families.vacuum_tube.topology import UNCONNECTED
from src.planning.models import (
    label_plan_t,
    package_primitive_plan_t,
    symbol_primitive_plan_t,
)
from src.planning.geometry import point_t
from src.planning.text_metrics import reportlab_font_metrics_t
from tools.generate_review_galleries import vacuum_tube_symbol_entries

PRESET_IDS = [preset.preset_id for preset in vacuum_tube_presets()]
DRAWN_LAYOUTS = ("AVERY_L7157", "EJ_RANGE_24", "AVERY_5260")
LAYOUTS = (*DRAWN_LAYOUTS, "AVERY_L7144")
METRICS = reportlab_font_metrics_t()
CAP_HEIGHT = 0.72
# Without numbers, and why: everything else must have them.
UNNUMBERED = {
    ("ecl82", "AVERY_L7157"): "a value would be left off to make room for them",
    ("ecl82", "AVERY_5260"): "a value would be left off to make room for them",
    ("ech81", "AVERY_L7157"): "a value would be left off to make room for them",
    ("ech81", "AVERY_5260"): "a value would be left off to make room for them",
    ("zm1020", "AVERY_L7157"): "there is no room for each number at its own lead",
    ("zm1020", "AVERY_5260"): "there is no room for each number at its own lead",
    ("zm1040", "AVERY_L7157"): "there is no room for each number at its own lead",
    ("zm1040", "AVERY_5260"): "there is no room for each number at its own lead",
    ("zm1040", "EJ_RANGE_24"): "there is no room for each number at its own lead",
    ("5636", "AVERY_L7157"): "there is no room for each number at its own lead",
    ("5636", "EJ_RANGE_24"): "there is no clear space for them beside the base view",
    ("6ak5", "AVERY_L7157"): "there is no room for each number at its own lead",
    ("6ak5", "AVERY_5260"): "there is no room for each number at its own lead",
    ("6ak5", "EJ_RANGE_24"): "there is no clear space for them beside the base view",
}
rect = tuple[float, float, float, float]


def _analyses(
    preset_id: str, layout: str, mode: str, monkeypatch: pytest.MonkeyPatch
) -> tuple[label_analysis_t, label_analysis_t]:
    """The label as printed, and as it would be without numbers on the symbol."""
    label = label_from_vacuum_tube_preset(preset_id)
    label |= {"illustration": mode, "on_unfit": "text_only"}
    planner = "src.families.vacuum_tube.handler._planner_t"
    printed = analyze_label(label, layout=layout)
    with monkeypatch.context() as patch:
        patch.setattr(f"{planner}.numbered", lambda self, symbol, plain: plain)
        patch.setattr(f"{planner}.spread", _raise_failure)
        return printed, analyze_label(label, layout=layout)


def _raise_failure(self: object, symbol: object, failure: ValueError) -> None:
    raise failure


def _plan(analysis: label_analysis_t) -> label_plan_t:
    assert analysis.plan is not None
    return analysis.plan


def _left_off(analysis: label_analysis_t) -> Counter[tuple[str | None, str]]:
    """Each value and condition that is reported as not printed, by name."""
    return Counter(
        (item.path, item.message)
        for item in analysis.report.diagnostics
        if item.code == "W_FIELD_NOT_PRINTED"
    )


def _reasons(analysis: label_analysis_t) -> list[str]:
    return [
        item.message
        for item in analysis.report.diagnostics
        if item.code == "I_DETAIL_NOT_PRINTED" and "no pin numbers" in item.message
    ]


def _parts(
    plan: label_plan_t,
) -> tuple[tuple[primitive_t, ...], tuple[primitive_t, ...]]:
    """What the symbol and the base view of a label draw."""
    symbol, base = plan.illustrations
    assert isinstance(symbol, symbol_primitive_plan_t)
    assert isinstance(base, package_primitive_plan_t)
    return symbol.primitives, base.primitives


def _runs(items: tuple[primitive_t, ...]) -> list[text_run_t]:
    return [item for item in items if isinstance(item, text_run_t)]


def _numbers(items: tuple[primitive_t, ...], label: dict[str, Any]) -> list[text_run_t]:
    """The numbers of a symbol: its last texts, after the numerals it shows."""
    numerals = 0
    if label["subtype"] == "numeric_indicator":
        numerals = sum(role.startswith("k@") for role in label["pinout"].values())
    return _runs(items)[numerals:]


def _ink(item: primitive_t) -> rect:
    bounds = primitive_bounds(item)
    if isinstance(item, text_run_t):
        top = item.origin.y + CAP_HEIGHT * item.style.font_size
        return bounds.left, item.origin.y, bounds.right, top
    return bounds.left, bounds.bottom, bounds.right, bounds.top


def _strokes(items: tuple[primitive_t, ...]) -> list[rect]:
    """The box of each straight piece of each stroke."""
    found: list[rect] = []
    for item in items:
        if isinstance(item, line_t):
            points: tuple[point_t, ...] = (item.start, item.end)
        elif isinstance(item, polyline_t):
            points = item.points
        else:
            continue
        half = item.stroke.width / 2.0
        for a, b in zip(points, points[1:], strict=False):
            left, right = sorted((a.x, b.x))
            bottom, top = sorted((a.y, b.y))
            found.append((left - half, bottom - half, right + half, top + half))
    return found


def _gap(first: rect, second: rect) -> float:
    return hypot(
        max(first[0] - second[2], second[0] - first[2], 0.0),
        max(first[1] - second[3], second[1] - first[3], 0.0),
    )


def _symbol(label: dict[str, Any]) -> tube_symbol_t:
    """The symbol of a label in its own units."""
    job = {"schema_version": 1, "title": "T", "layout": "AVERY_L7157"}
    tube = decode_schema_v1(job | {"labels": [label]}).labels[0]
    assert isinstance(tube, vacuum_tube_label_t) and tube.topology is not None
    return compose_tube_symbol(tube.topology)


def _assert_each_lead_reads_its_number(
    symbol: tube_symbol_t, items: tuple[primitive_t, ...]
) -> None:
    """A drawn lead ends within the span of its own number, and near no other."""
    runs = _runs(items)[len(symbol.glyphs) :]
    if not runs:
        return
    envelope = items[0]
    assert isinstance(envelope, rounded_rectangle_t)
    bounds = envelope.bounds
    unit = bounds.height / (symbol.top - symbol.bottom)
    corners = [
        corner
        for left, bottom, right, top in _strokes(items)
        for corner in ((left, bottom), (left, top), (right, bottom), (right, top))
    ]
    boxes = {run.text: _ink(run) for run in runs}
    assert len(boxes) == len(runs) == len(symbol.terminals)
    for lead in symbol.terminals:
        x = (bounds.left + bounds.right) / 2.0 + unit * lead.at[0]
        y = bounds.bottom + unit * (lead.at[1] - symbol.bottom)
        # A drawn stroke has its end there.
        assert min(hypot(a - x, b - y) for a, b in corners) < 1.5
        name = ",".join(lead.pins)
        left, bottom, right, top = boxes[name]
        low, high, place = left, right, x
        if lead.side in ("left", "right"):
            low, high, place = bottom, top, y
        assert low - 0.1 - 1e-6 <= place <= high + 0.1 + 1e-6, name
        distances = {text: _gap((x, y, x, y), box) for text, box in boxes.items()}
        own = distances.pop(name)
        assert all(1.5 * own <= other + 1e-6 for other in distances.values()), name


def _envelope_height(items: tuple[primitive_t, ...]) -> float:
    assert isinstance(items[0], rounded_rectangle_t)
    return items[0].bounds.height


def _text_sizes(plan: label_plan_t) -> dict[str, list[float]]:
    """The sizes in which each word beside the drawings prints."""
    sizes: dict[str, list[float]] = {}
    for run in _runs(plan.primitives):
        # By word, because a condition may break into lines at another place.
        for word in run.text.split():
            sizes.setdefault(word, []).append(run.style.font_size)
    return {word: sorted(found) for word, found in sizes.items()}


@pytest.mark.parametrize("mode", ["auto", "symbol_base", "symbol"])
@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_numbers_leave_no_value_off(preset_id, layout, mode, monkeypatch):
    printed, plain = _analyses(preset_id, layout, mode, monkeypatch)
    new = _left_off(printed) - _left_off(plain)
    assert not new
    assert len(_plan(printed).illustrations) >= len(_plan(plain).illustrations)
    for item in _plan(printed).illustrations:
        if isinstance(item, symbol_primitive_plan_t):
            symbol = _symbol(label_from_vacuum_tube_preset(preset_id))
            _assert_each_lead_reads_its_number(symbol, item.primitives)


@pytest.mark.parametrize("layout", DRAWN_LAYOUTS)
@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_numbers_keep_their_distance_and_the_sizes(preset_id, layout, monkeypatch):
    label = label_from_vacuum_tube_preset(preset_id)
    printed, plain = _analyses(preset_id, layout, "symbol_base", monkeypatch)
    plan, before = _plan(printed), _plan(plain)
    if (preset_id, layout) in UNNUMBERED:
        reason = UNNUMBERED[preset_id, layout]
        assert _reasons(printed) == [f"the symbol has no pin numbers: {reason}"]
        assert plan == before
        return
    assert _reasons(printed) == []
    tags, old_tags = (
        [item.bounds for item in each.primitives if isinstance(item, rectangle_t)]
        for each in (plan, before)
    )
    assert len(tags) == len(old_tags)
    # The rating tag stays on its row.
    assert all(
        abs(new.top - old.top) < 2.0 for new, old in zip(tags, old_tags, strict=True)
    )
    symbol, base = _parts(plan)
    old_symbol, old_base = _parts(before)
    assert base == old_base
    sizes = _text_sizes(plan)
    for word, old_sizes in _text_sizes(before).items():
        for new_size, old_size in zip(sizes[word], old_sizes, strict=True):
            assert new_size >= old_size - 0.3 - 1e-9, word
    least = MINIMUM_NUMBERED_HEIGHT * _envelope_height(old_symbol)
    assert _envelope_height(symbol) >= least - 1e-9

    _assert_each_lead_reads_its_number(_symbol(label), symbol)
    numbers = _numbers(symbol, label)
    connected: dict[str, list[str]] = {}
    for pin, role in label["pinout"].items():
        if role not in UNCONNECTED:
            connected.setdefault(role, []).append(pin)
    # Pins of one electrode may share a lead or have one each.
    shown = Counter(pin for run in numbers for pin in run.text.split(","))
    assert shown == Counter(pin for pins in connected.values() for pin in pins)
    for run in numbers:
        assert len({label["pinout"][pin] for pin in run.text.split(",")}) == 1

    captions = _runs(base)
    strokes = _strokes(symbol)
    others = [
        _ink(item)
        for item in (*plan.primitives, *base)
        if not isinstance(item, text_run_t) or item not in captions
    ]
    for index, run in enumerate(numbers):
        assert run.style.font_size >= CAPTION_FLOOR - 1e-9
        ink = _ink(run)
        size = max(run.style.font_size, *(item.style.font_size for item in captions))
        two_spaces = 2.0 * METRICS.text_width(" ", load_regular_font(), size)
        gaps = [_gap(ink, _ink(item)) for item in captions]
        assert min(gaps) >= two_spaces - 1e-6
        assert all(_gap(ink, _ink(item)) > 0.5 for item in numbers[index + 1 :])
        assert all(_gap(ink, item) > 0.2 for item in strokes)
        assert all(_gap(ink, item) > 1.0 for item in others)


@pytest.mark.parametrize("strictness", ["strict", "compat"])
def test_a_symbol_without_numbers_says_so(strictness):
    label = label_from_vacuum_tube_preset("ecl82") | {"on_unfit": "text_only"}
    report = analyze_label(label, layout="AVERY_L7157", strictness=strictness).report
    notes = [item for item in report.diagnostics if "no pin numbers" in item.message]
    assert [(item.code, item.severity, item.path) for item in notes] == [
        ("I_DETAIL_NOT_PRINTED", "info", "labels[0].illustration")
    ]


@pytest.mark.parametrize("layout", ["AVERY_L7157", "AVERY_5260"])
@pytest.mark.parametrize("preset_id", ["5636", "6ak5"])
def test_parted_numbers_gain_a_symbol(preset_id, layout, monkeypatch):
    label = label_from_vacuum_tube_preset(preset_id)
    printed, plain = _analyses(preset_id, layout, "symbol", monkeypatch)
    assert _plan(plain).illustrations == ()
    (symbol,) = _plan(printed).illustrations
    assert isinstance(symbol, symbol_primitive_plan_t)
    pins = [pin for run in _runs(symbol.primitives) for pin in run.text.split(",")]
    wanted = [pin for pin, role in label["pinout"].items() if role not in UNCONNECTED]
    assert sorted(pins) == sorted(wanted)


@pytest.mark.parametrize(
    "tube",
    [
        pytest.param(tube, id=f"{tube.subtype}-{example}-{index}")
        for index, (_, example, tube) in enumerate(vacuum_tube_symbol_entries())
    ],
)
def test_numbers_of_every_subtype_part(tube):
    assert tube.topology is not None
    symbol = compose_tube_symbol(tube.topology)
    drawn = number_symbol(symbol, 90.0, 1.35, METRICS)
    plan = drawn.draw(100.0, 100.0, 1.35, METRICS)
    numbers = _runs(plan.primitives)[len(symbol.glyphs) :]
    assert Counter(run.text for run in numbers) == Counter(
        ",".join(item.pins) for item in symbol.terminals
    )
    _assert_each_lead_reads_its_number(symbol, plan.primitives)
    strokes = _strokes(plan.primitives)
    for index, run in enumerate(numbers):
        ink = _ink(run)
        assert all(_gap(ink, _ink(item)) > 0.5 for item in numbers[index + 1 :])
        assert all(_gap(ink, item) > 0.2 for item in strokes)


@pytest.mark.parametrize(
    ("preset_id", "layout", "part_number"),
    [
        ("ef86", "AVERY_L7157", "ECC83-SELECTED-GOL"),
        ("ef86", "AVERY_5260", "ECC83-SELECTED-GOL"),
        ("300b", "EJ_RANGE_24", "ECC83-SELECTED-G"),
    ],
)
def test_a_long_part_number_keeps_its_size(preset_id, layout, part_number, monkeypatch):
    label = label_from_vacuum_tube_preset(preset_id)
    label |= {"part_number": part_number, "illustration": "symbol_base"}
    printed = analyze_label(label, layout=layout)
    planner = "src.families.vacuum_tube.handler._planner_t.numbered"
    monkeypatch.setattr(planner, lambda self, symbol, plain: plain)
    plain = analyze_label(label, layout=layout)
    assert _reasons(printed) == []
    title, designation = _runs(_plan(printed).primitives)[:2]
    old_title, old_designation = _runs(_plan(plain).primitives)[:2]
    assert title.text == old_title.text == part_number
    assert title.style.font_size >= old_title.style.font_size - 1e-9
    assert designation.text == old_designation.text
    assert designation.style.font_size >= old_designation.style.font_size - 1e-9


def test_equivalents_that_do_not_fit_are_reported_once():
    label = label_from_vacuum_tube_preset("ecc83")
    names = [f"CV4004-S{index}" for index in range(12)]
    label["spec"] = label["spec"] | {"equivalents": names}
    analysis = analyze_label(label, layout="AVERY_L7157")
    assert _reasons(analysis) == []
    (message,) = [
        text
        for path, text in _left_off(analysis)
        if path == "labels[0].spec.equivalents"
    ]
    printed = "".join(run.text for run in _runs(_plan(analysis).primitives))
    for name in names:
        assert message.count(name + "/") + message.count(name + "'") == 1
        assert name not in printed


def test_parted_centres_stay_as_near_as_possible():
    assert _parted([0.0, 10.0], [2.0, 2.0], 1.0) == [0.0, 10.0]
    assert _parted([0.0, 1.0], [2.0, 2.0], 1.0) == pytest.approx([-1.0, 2.0])
    assert _parted([0.0, 0.0, 9.0], [2.0, 2.0, 2.0], 1.0) == pytest.approx(
        [-1.5, 1.5, 9.0]
    )
    assert _parted([], [], 1.0) == []
