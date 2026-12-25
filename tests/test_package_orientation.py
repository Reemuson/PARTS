"""In-line views keep the body left; a can turns to agree with its symbol."""

import json
from itertools import permutations
from math import cos, radians, sin
from pathlib import Path

import pytest

from src.api import analyze_label
from src.drawing.primitives import (
    circle_t,
    path_t,
    primitive_bounds,
    text_run_t,
)
from src.families.captions import prepare_pin_caption
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    round_can_appearance_t,
    terminal_caption_t,
)
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.packages.materials import EPOXY, TIN_LEAD
from src.packages.models import package_geometry_kind_t, package_reference_t
from src.packages.reference_artwork import reference_package_label
from src.packages.orientation import resolve_view_turn, view_turn_t
from src.packages.resolution import resolve_package_reference
from src.packages.visual_profiles import nominal_package_profile
from src.planning.geometry import rect_t
from src.planning.text_metrics import reportlab_font_metrics_t

LAYOUTS = ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24", "AVERY_5260")
INLINE = (
    "TO-226-AA",
    "TO-218-AA",
    "TO-220-AB",
    "TO-225-AA",
    "TO-243-AA",
    "TO-247",
    "TO-264",
)
CANS = ("TO-205-AD", "TO-206-AA")
_BOUNDS = rect_t(10.0, 20.0, 60.0, 30.0)


def _compose(package_id, turn):
    instance = resolve_package_reference(
        package_reference_t(package_id), SHIPPED_PACKAGE_CATALOGUE
    )
    metrics = reportlab_font_metrics_t()
    captions = tuple(
        terminal_caption_t(
            item.terminal_id,
            prepare_pin_caption(f"P{item.terminal_id.value}", "", metrics),
        )
        for item in instance.topology.terminals
    )
    appearance = (
        round_can_appearance_t(TIN_LEAD, TIN_LEAD, EPOXY)
        if instance.composer_id.value == "round-can"
        else body_lead_appearance_t(EPOXY, TIN_LEAD)
    )
    return PACKAGE_COMPOSERS.resolve(instance.composer_id)(
        instance,
        appearance,
        package_annotation_t(captions, view_turn=turn),
        _BOUNDS,
        nominal_package_profile(1.0),
    ).primitives


def _points(primitive):
    if isinstance(primitive, path_t):
        return [
            (c.point.x, c.point.y) for c in primitive.commands if hasattr(c, "point")
        ]
    if isinstance(primitive, circle_t):
        return [(primitive.centre.x, primitive.centre.y)]
    box = (
        primitive_bounds(primitive)
        if not hasattr(primitive, "bounds")
        else (primitive.bounds)
    )
    return [(box.left + box.width / 2, box.bottom + box.height / 2)]


@pytest.mark.parametrize(
    "turn", (view_turn_t.QUARTER, view_turn_t.HALF, view_turn_t.THREE_QUARTER)
)
@pytest.mark.parametrize("package_id", INLINE)
def test_inline_outline_refuses_a_turn(package_id, turn):
    with pytest.raises(ValueError, match="does not turn"):
        _compose(package_id, turn)


@pytest.mark.parametrize("package_id", INLINE)
def test_inline_leads_are_in_pin_order_from_the_bottom(package_id):
    runs = [
        p for p in _compose(package_id, view_turn_t.NONE) if isinstance(p, text_run_t)
    ]
    names = [r.text for r in sorted(runs, key=lambda r: r.bounds.bottom)]
    assert names == ["P1", "P2", "P3"]


def _can(package_id, turn):
    """Pins, tab and captions about the can centre, in can radii."""
    primitives = _compose(package_id, turn)
    tab, can = primitives[0], primitives[1]
    centre, radius = can.centre, can.radius

    def local(x, y):
        return ((x - centre.x) / radius, (y - centre.y) / radius)

    # Each pin is a seal ring and a core about one centre.
    pins = [local(p.centre.x, p.centre.y) for p in primitives[3:8:2]]
    captions = {
        p.text: local(*_points(p)[0]) for p in primitives if isinstance(p, text_run_t)
    }
    return pins, [local(x, y) for x, y in _points(tab)], captions


def _rotate(point, turn):
    angle = radians(90 * turn.value)
    x, y = point
    return (x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle))


@pytest.mark.parametrize("turn", tuple(view_turn_t))
@pytest.mark.parametrize("package_id", CANS)
def test_can_pins_tab_and_captions_turn_together(package_id, turn):
    pins, tab, captions = _can(package_id, view_turn_t.NONE)
    turned_pins, turned_tab, turned_captions = _can(package_id, turn)
    for before, after in zip(pins + tab, turned_pins + turned_tab, strict=True):
        assert after == pytest.approx(_rotate(before, turn), abs=1e-6)
    # Captions stay radially outside their own pin.
    for number, pin in enumerate(turned_pins, start=1):
        x, y = turned_captions[f"P{number}"]
        assert x * pin[0] + y * pin[1] > 0.0
        assert x * pin[1] - y * pin[0] == pytest.approx(0.0, abs=1e-6)


@pytest.mark.parametrize(
    ("functions", "turn"),
    (
        ("CBE", view_turn_t.THREE_QUARTER),
        ("EBC", view_turn_t.QUARTER),
        ("ECB", view_turn_t.QUARTER),
        (("MT1", "G", "MT2"), view_turn_t.QUARTER),
        (("T1", "G", "T2"), view_turn_t.QUARTER),
        (("A1", "G", "A2"), view_turn_t.QUARTER),
    ),
)
def test_a_can_follows_the_main_pair(functions, turn):
    terminals = ("1", "2", "3")
    pins = dict(zip(terminals, functions, strict=True))
    assert resolve_view_turn(package_geometry_kind_t.ROUND_CAN, terminals, pins) is turn


@pytest.mark.parametrize(
    ("kind", "functions"),
    (
        (package_geometry_kind_t.ROUND_CAN, {}),
        (package_geometry_kind_t.ROUND_CAN, {"1": "1", "2": "2", "3": "3"}),
        (package_geometry_kind_t.ROUND_CAN, {"1": "A1", "2": "K", "3": "A2"}),
        (package_geometry_kind_t.ROUND_CAN, {"1": "C", "2": "B", "3": "E1"}),
        (package_geometry_kind_t.INLINE, {"1": "C", "2": "B", "3": "E"}),
        (package_geometry_kind_t.TABBED_INLINE, {"1": "C", "2": "B", "3": "E"}),
        (package_geometry_kind_t.TO220, {"1": "G", "2": "D", "3": "S"}),
        (package_geometry_kind_t.LARGE_TABBED, {"1": "B", "2": "C", "3": "E"}),
        (package_geometry_kind_t.TO243, {"1": "B", "2": "C", "3": "E"}),
        (package_geometry_kind_t.TO204, {"1": "C", "2": "B", "3": "E"}),
        (package_geometry_kind_t.THREE_TERMINAL_SMD, {"1": "C", "2": "B", "3": "E"}),
    ),
)
def test_standard_view_is_kept(kind, functions):
    terminals = ("1", "2", "3")
    assert resolve_view_turn(kind, terminals, functions) is view_turn_t.NONE


_ORDERS = {
    "bjt": ("CEB", {"polarity": "npn"}),
    "igbt": ("CEG", {"channel": "n"}),
    "mosfet": ("DSG", {"channel": "n", "mode": "enhancement"}),
    "jfet": ("DSG", {"channel": "n"}),
    "scr": ("AKG", {}),
    "triac": (("MT2", "MT1", "G"), {}),
}


def _drawn(label, layout):
    """The caption heights by name, and the package's own caption centres."""
    result = analyze_label(label, layout=layout)
    assert result.plan is not None, result.report.errors
    runs = [
        (run, illustration)
        for illustration in result.plan.illustrations
        for run in illustration.primitives
        if isinstance(run, text_run_t)
    ]
    heights = {r.text: r.bounds.bottom + r.bounds.height / 2 for r, _ in runs}
    return heights, runs


def _assert_body_left(label, layout):
    """Pin 1 lowest, and every caption right of everything else drawn."""
    heights, runs = _drawn(label, layout)
    order = [label["pinout"][pin].upper() for pin in "123"]
    assert sorted(heights, key=heights.__getitem__) == order
    illustration = runs[0][1]
    captions = [run.bounds for run, _ in runs]
    bodies = [p for p in illustration.primitives if not isinstance(p, text_run_t)]
    left = min(primitive_bounds(p).left for p in bodies)
    right = max(primitive_bounds(p).left + primitive_bounds(p).width for p in bodies)
    assert min(c.left for c in captions) > (left + right) / 2


@pytest.mark.parametrize("subtype", tuple(_ORDERS))
@pytest.mark.parametrize("package_id", INLINE + CANS)
def test_every_pin_order_of_every_device(package_id, subtype):
    """All six orders: in-line bodies stay left, cans agree with the symbol."""
    names, spec = _ORDERS[subtype]
    for order in permutations(names):
        label = {
            "kind": "transistor",
            "subtype": subtype,
            "part_number": "X",
            "package": {"id": package_id},
            "spec": spec,
            "pinout": dict(zip("123", (name.lower() for name in order), strict=True)),
        }
        if package_id in INLINE:
            _assert_body_left(label, "AVERY_L7157")
        else:
            heights, _ = _drawn(label, "AVERY_L7157")
            assert set(heights) == set(names)
            assert heights[names[0]] > heights[names[1]], order


def _package_id(label):
    package = label["package"]
    package_id = package["id"] if isinstance(package, dict) else package
    resolved = resolve_package_reference(
        package_reference_t(package_id), SHIPPED_PACKAGE_CATALOGUE
    )
    return resolved.definition.package_id.value


def _inline_transistor_labels():
    for path in sorted(
        [
            *Path("config/examples").glob("*.json"),
            *Path("tests/fixtures/jobs").glob("*.json"),
        ]
    ):
        job = json.loads(path.read_text(encoding="utf-8"))
        for index, label in enumerate(job.get("labels", ())):
            if (
                isinstance(label, dict)
                and label.get("kind") == "transistor"
                and label.get("pinout")
                and _package_id(label) in INLINE
            ):
                yield pytest.param(label, id=f"{path.stem}-{index}")


@pytest.mark.parametrize("label", tuple(_inline_transistor_labels()))
def test_every_shipped_inline_transistor_has_its_body_left(label):
    for layout in LAYOUTS:
        _assert_body_left(label, layout)


@pytest.mark.parametrize("package_id", INLINE + CANS)
def test_reference_artwork_follows_the_same_rule(package_id):
    """The E-B-C reference: in-line views stand as they are, cans turn once."""
    definition = SHIPPED_PACKAGE_CATALOGUE.definition(package_id)
    terminals = tuple(item.terminal_id.value for item in definition.topology.terminals)
    pinout = reference_package_label(definition).get("pinout", {})
    turn = resolve_view_turn(definition.geometry_kind, terminals, pinout)
    assert turn is (view_turn_t.QUARTER if package_id in CANS else view_turn_t.NONE)
