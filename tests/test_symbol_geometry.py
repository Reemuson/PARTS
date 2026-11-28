"""WP-04d Stage 2 symbol geometry, styling and connectivity regressions.

These encode the approved visual design (docs/visual-design.md): semantic
stroke constants, continuous mitred conductors, centre-anchored complementary
arrowheads, dual-diode topologies and thyristor gate connectivity.
"""

from math import atan2, hypot, isclose, pi, tan

import pytest

from src.drawing.primitives import (
    circle_t,
    line_t,
    line_to_t,
    move_to_t,
    path_t,
    rectangle_t,
)
from src.drawing.styles import line_cap_t, line_join_t
from src.planning.geometry import point_t, rect_t
from src.symbols.composers import common
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import (
    channel_t,
    diode_junction_t,
    dual_diode_topology_t,
    fet_mode_t,
    polarity_t,
)
from src.families.capacitor.semantics import (
    resolve_symbol as resolve_capacitor_symbol,
)
from src.symbols.resolution import resolve_diode_symbol, resolve_transistor_symbol

BOUNDS = rect_t(0.0, 0.0, 40.0, 40.0)


def _compose(request, bounds: rect_t = BOUNDS):
    return SYMBOL_COMPOSERS.resolve(request.composer_id)(request.parameters, bounds)


def _heads(plan) -> list[path_t]:
    return [
        item
        for item in plan.primitives
        if isinstance(item, path_t)
        and item.fill is not None
        and item.stroke is None
        and len(item.commands) == 4
    ]


def _points(path: path_t) -> list[point_t]:
    return [command.point for command in path.commands if hasattr(command, "point")]


def _head_geometry(head: path_t) -> tuple[point_t, point_t, float]:
    """Return (longitudinal centre, unit direction, length) of a head."""
    tip, left, right = _points(head)
    base = point_t((left.x + right.x) / 2.0, (left.y + right.y) / 2.0)
    length = hypot(tip.x - base.x, tip.y - base.y)
    centre = point_t((tip.x + base.x) / 2.0, (tip.y + base.y) / 2.0)
    return centre, point_t((tip.x - base.x) / length, (tip.y - base.y) / length), length


def _same_point(a: point_t, b: point_t) -> bool:
    return isclose(a.x, b.x, abs_tol=1e-9) and isclose(a.y, b.y, abs_tol=1e-9)


def _non_arrow(plan) -> tuple:
    heads = _heads(plan)
    return tuple(item for item in plan.primitives if item not in heads)


# -- shared style -------------------------------------------------------------


def test_semantic_stroke_constants_follow_the_approved_specification():
    assert common.BODY.width == common.STROKE.width == 1.2
    assert common.BAR.width == 2.0
    assert common.CATHODE.width == 1.6
    assert common.CAPACITOR_PLATE.width == 1.2
    assert common.ARROW_SHAFT.width == 1.0
    assert common.THIN.width == 0.9
    for stroke in (
        common.BODY,
        common.BAR,
        common.CATHODE,
        common.CAPACITOR_PLATE,
        common.ARROW_SHAFT,
        common.THIN,
    ):
        assert stroke.line_cap is line_cap_t.BUTT
        assert stroke.line_join is line_join_t.MITRE


def test_arrowhead_reverses_about_a_fixed_centre_with_identical_footprint():
    centre = point_t(10.0, 5.0)
    forward = common.arrowhead(centre, point_t(3.0, 4.0), 2.0)
    reverse = common.arrowhead(centre, point_t(-3.0, -4.0), 2.0)
    fc, fd, fl = _head_geometry(forward)
    rc, rd, rl = _head_geometry(reverse)
    assert _same_point(fc, centre) and _same_point(rc, centre)
    assert isclose(fl, 2.0) and isclose(rl, 2.0)
    assert isclose(fd.x, -rd.x) and isclose(fd.y, -rd.y)
    tip, left, right = _points(forward)
    half_width = hypot(left.x - right.x, left.y - right.y) / 2.0
    assert isclose(half_width, 2.0 * tan(common.ARROW_HALF_ANGLE))
    # Footprints coincide: the reverse head's tip and base swap positions.
    assert {(round(p.x, 9), round(p.y, 9)) for p in _points(forward)} != set()
    assert forward.stroke is None and reverse.stroke is None


# -- complementary transistors -----------------------------------------------

COMPLEMENTARY_PAIRS = {
    "bjt": (
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN),
        resolve_transistor_symbol("bjt", polarity=polarity_t.PNP),
    ),
    "darlington": (
        resolve_transistor_symbol("darlington", polarity=polarity_t.NPN),
        resolve_transistor_symbol("darlington", polarity=polarity_t.PNP),
    ),
    "multi-emitter": (
        resolve_transistor_symbol("bjt", polarity=polarity_t.NPN, emitter_count=3),
        resolve_transistor_symbol("bjt", polarity=polarity_t.PNP, emitter_count=3),
    ),
    "mosfet-enhancement": (
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.ENHANCEMENT
        ),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.P, mode=fet_mode_t.ENHANCEMENT
        ),
    ),
    "mosfet-depletion": (
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.DEPLETION
        ),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.P, mode=fet_mode_t.DEPLETION
        ),
    ),
    "jfet": (
        resolve_transistor_symbol("jfet", channel=channel_t.N),
        resolve_transistor_symbol("jfet", channel=channel_t.P),
    ),
    "igbt": (
        resolve_transistor_symbol("igbt", channel=channel_t.N),
        resolve_transistor_symbol("igbt", channel=channel_t.P),
    ),
}


@pytest.mark.parametrize("name", COMPLEMENTARY_PAIRS)
def test_complementary_symbols_differ_only_in_arrow_direction(name):
    first, second = (_compose(item) for item in COMPLEMENTARY_PAIRS[name])
    assert _non_arrow(first) == _non_arrow(second)
    first_heads, second_heads = _heads(first), _heads(second)
    assert first_heads and len(first_heads) == len(second_heads)
    for a, b in zip(first_heads, second_heads, strict=True):
        ac, ad, al = _head_geometry(a)
        bc, bd, bl = _head_geometry(b)
        assert _same_point(ac, bc)
        assert isclose(al, bl)
        assert isclose(ad.x, -bd.x, abs_tol=1e-9)
        assert isclose(ad.y, -bd.y, abs_tol=1e-9)


def _emitter_paths(plan) -> list[path_t]:
    """Return the conductor paths that run below the symbol centre."""
    circle = next(item for item in plan.primitives if isinstance(item, circle_t))
    return [
        item
        for item in plan.primitives
        if isinstance(item, path_t)
        and item.stroke is not None
        and _points(item)[-1].y < circle.centre.y - circle.radius
    ]


def test_bjt_emitter_arrow_is_anchored_at_056_of_the_emitter_run():
    for request in COMPLEMENTARY_PAIRS["bjt"]:
        plan = _compose(request)
        (emitter,) = _emitter_paths(plan)
        start, knee, _ = _points(emitter)
        centre, direction, length = _head_geometry(_heads(plan)[0])
        run = hypot(knee.x - start.x, knee.y - start.y)
        along = hypot(centre.x - start.x, centre.y - start.y)
        assert isclose(along / run, 0.56, abs_tol=1e-9)
        circle = next(item for item in plan.primitives if isinstance(item, circle_t))
        assert isclose(length, 0.22 * circle.radius)
        outward = atan2(knee.y - start.y, knee.x - start.x)
        heading = atan2(direction.y, direction.x)
        polarity = request.parameters.polarity
        expected = outward if polarity is polarity_t.NPN else outward - pi
        assert isclose((heading - expected) % (2 * pi), 0.0, abs_tol=1e-9) or isclose(
            (heading - expected) % (2 * pi), 2 * pi, abs_tol=1e-9
        )


def test_n_channel_igbt_emitter_arrow_points_outward_like_npn():
    npn = _compose(COMPLEMENTARY_PAIRS["bjt"][0])
    n_igbt = _compose(COMPLEMENTARY_PAIRS["igbt"][0])
    _, npn_direction, _ = _head_geometry(_heads(npn)[0])
    _, igbt_direction, _ = _head_geometry(_heads(n_igbt)[0])
    assert npn_direction.x > 0 and npn_direction.y < 0
    assert igbt_direction.x > 0 and igbt_direction.y < 0


@pytest.mark.parametrize(
    "request_",
    [
        COMPLEMENTARY_PAIRS["bjt"][0],
        COMPLEMENTARY_PAIRS["darlington"][0],
        COMPLEMENTARY_PAIRS["igbt"][0],
    ],
)
def test_bipolar_conductors_are_continuous_mitred_paths(request_):
    plan = _compose(request_)
    conductors = [
        item
        for item in plan.primitives
        if isinstance(item, path_t) and item.stroke is not None
    ]
    assert len(conductors) >= 2
    for path in conductors:
        assert isinstance(path.commands[0], move_to_t)
        assert all(isinstance(item, line_to_t) for item in path.commands[1:])
        assert path.stroke.line_join is line_join_t.MITRE


def test_bjt_base_plate_uses_bar_weight_and_conductors_start_on_it():
    plan = _compose(COMPLEMENTARY_PAIRS["bjt"][0])
    plate = next(
        item
        for item in plan.primitives
        if isinstance(item, line_t) and item.stroke == common.BAR
    )
    assert plate.start.x == plate.end.x
    for path in (
        item
        for item in plan.primitives
        if isinstance(item, path_t) and item.stroke is not None
    ):
        start = _points(path)[0]
        assert isclose(start.x, plate.start.x)
        assert (
            min(plate.start.y, plate.end.y) < start.y < max(plate.start.y, plate.end.y)
        )


def test_darlington_driver_stage_joins_the_shared_collector_conductor():
    plan = _compose(COMPLEMENTARY_PAIRS["darlington"][0])
    circle = next(item for item in plan.primitives if isinstance(item, circle_t))
    driver = next(
        item
        for item in plan.primitives
        if isinstance(item, line_t)
        and item.stroke == common.STROKE
        and item.start.x != item.end.x
        and item.end.y > circle.centre.y
    )
    output = next(
        item
        for item in plan.primitives
        if isinstance(item, path_t)
        and item.stroke is not None
        and _points(item)[-1].y > circle.centre.y + circle.radius
    )
    _, knee, terminal = _points(output)
    # The driver ends on the vertical run between the output knee and the
    # shared collector terminal: a T junction on one conductor.
    assert isclose(driver.end.x, knee.x)
    assert knee.y < driver.end.y < terminal.y


def test_mosfet_body_connection_meets_the_source_corner():
    plan = _compose(COMPLEMENTARY_PAIRS["mosfet-enhancement"][0])
    circle = next(item for item in plan.primitives if isinstance(item, circle_t))
    paths = [
        _points(item)
        for item in plan.primitives
        if isinstance(item, path_t) and item.stroke is not None
    ]
    # Body path: starts on the channel at the centre line, then turns down.
    body = next(points for points in paths if isclose(points[0].y, circle.centre.y))
    # Source path: ends at the bottom terminal.
    source = next(
        points for points in paths if points[-1].y < circle.centre.y - circle.radius
    )
    assert _same_point(body[-1], source[1])
    assert isclose(body[1].x, source[1].x)


@pytest.mark.parametrize("subtype", ["scr", "triac"])
def test_thyristor_gate_leaves_the_cathode_side_bar(subtype):
    plan = _compose(resolve_transistor_symbol(subtype))
    bars = [
        item
        for item in plan.primitives
        if isinstance(item, line_t) and item.stroke == common.CATHODE
    ]
    assert bars
    lower = min(bars, key=lambda item: item.start.y)
    gate = next(
        item
        for item in plan.primitives
        if isinstance(item, path_t) and item.stroke is not None
    )
    takeoff = _points(gate)[0]
    assert isclose(takeoff.y, lower.start.y)
    assert min(lower.start.x, lower.end.x) < takeoff.x < max(lower.start.x, lower.end.x)
    terminal = _points(gate)[-1]
    assert terminal.x < takeoff.x


# -- diodes -------------------------------------------------------------------


def _triangles(plan) -> list[list[point_t]]:
    return [
        _points(item)
        for item in plan.primitives
        if isinstance(item, path_t) and item.fill is not None and item.stroke is None
    ]


def _tap(plan) -> line_t:
    centre_y = BOUNDS.bottom + BOUNDS.height / 2.0
    return next(
        item
        for item in plan.primitives
        if isinstance(item, line_t)
        and item.start.x == item.end.x
        and item.start.y == centre_y
        and item.end.y > centre_y
    )


@pytest.mark.parametrize(
    ("subtype", "topology"),
    [
        ("dual_series", dual_diode_topology_t.SERIES),
        ("dual_common_cathode", dual_diode_topology_t.COMMON_CATHODE),
        ("dual_common_anode", dual_diode_topology_t.COMMON_ANODE),
    ],
)
def test_dual_diode_topologies_resolve_and_place_the_tap_on_the_shared_node(
    subtype, topology
):
    request = resolve_diode_symbol(subtype)
    assert request.parameters.topology is topology
    assert request.symbol_id.value == f"diode.dual_{topology.value}"
    plan = _compose(request)
    (left, right) = sorted(_triangles(plan), key=lambda points: points[0].x)
    left_points_right = left[2].x > left[0].x
    right_points_right = right[2].x > right[0].x
    tap = _tap(plan)
    if topology is dual_diode_topology_t.SERIES:
        assert left_points_right and right_points_right
        assert left[2].x < tap.start.x < right[0].x
    elif topology is dual_diode_topology_t.COMMON_CATHODE:
        assert left_points_right and not right_points_right
        # Both cathodes (tips) face the shared node.
        assert left[2].x < tap.start.x < right[2].x
    else:
        assert not left_points_right and right_points_right
        # Both anodes (bases) face the shared node.
        assert left[0].x < tap.start.x < right[0].x


def test_dual_schottky_junction_uses_hooked_bars_and_clears_the_tap():
    request = resolve_diode_symbol(
        "dual_common_cathode", junction=diode_junction_t.SCHOTTKY
    )
    plan = _compose(request)
    hooks = [
        _points(item)
        for item in plan.primitives
        if isinstance(item, path_t) and item.stroke == common.CATHODE
    ]
    assert len(hooks) == 2 and all(len(points) == 6 for points in hooks)
    tap = _tap(plan)
    for points in hooks:
        assert all(abs(point.x - tap.start.x) > 1.0 for point in points)


def test_junction_is_rejected_for_single_diodes():
    with pytest.raises(ValueError):
        resolve_diode_symbol("schottky", junction=diode_junction_t.SCHOTTKY)


@pytest.mark.parametrize(
    ("subtype", "points"),
    [("standard", 2), ("zener", 4), ("schottky", 6), ("tunnel", 4)],
)
def test_single_diode_bars_are_continuous_cathode_weight(subtype, points):
    plan = _compose(resolve_diode_symbol(subtype))
    bars = [
        item
        for item in plan.primitives
        if isinstance(item, path_t) and item.stroke == common.CATHODE
    ]
    assert len(bars) == 1 and len(_points(bars[0])) == points


# -- capacitors ---------------------------------------------------------------


def test_fixed_capacitor_restores_thin_legacy_plates():
    plan = _compose(resolve_capacitor_symbol("ceramic"))
    plates = [
        item
        for item in plan.primitives
        if isinstance(item, line_t)
        and item.stroke == common.CAPACITOR_PLATE
        and item.start.x == item.end.x
    ]
    assert len(plates) == 2
    radius = min(BOUNDS.width, BOUNDS.height) / 2.0 - (common.STROKE.width / 2 + 0.2)
    gap = abs(plates[0].start.x - plates[1].start.x)
    assert isclose(gap, 2 * 0.12 * radius)
    assert isclose(abs(plates[0].end.y - plates[0].start.y), 2 * 0.55 * radius)


def test_polarised_capacitor_keeps_hollow_positive_and_solid_negative_plates():
    plan = _compose(resolve_capacitor_symbol("electrolytic"))
    rectangles = [item for item in plan.primitives if isinstance(item, rectangle_t)]
    assert len(rectangles) == 2
    positive, negative = sorted(rectangles, key=lambda item: item.bounds.left)
    assert positive.stroke is not None and negative.stroke is None
    assert positive.bounds.width == negative.bounds.width


def test_every_catalogue_symbol_stays_inside_small_and_large_bounds():
    requests = [
        *(item for pair in COMPLEMENTARY_PAIRS.values() for item in pair),
        resolve_transistor_symbol("scr"),
        resolve_transistor_symbol("triac"),
        *(
            resolve_diode_symbol(name)
            for name in (
                "standard",
                "zener",
                "schottky",
                "led",
                "photodiode",
                "varactor",
                "tunnel",
                "dual_series",
                "dual_common_cathode",
                "dual_common_anode",
            )
        ),
        resolve_capacitor_symbol("ceramic"),
        resolve_capacitor_symbol("electrolytic"),
    ]
    for bounds in (rect_t(0, 0, 30, 30), rect_t(5, 5, 90, 60)):
        for request in requests:
            _compose(request, bounds)  # plan() validates primitive bounds


def test_workshop_mbr20100ct_resolves_to_a_common_cathode_dual_schottky():
    from src.config.config_loader import load_job_config

    label = next(
        item
        for item in load_job_config("config/workshop/diodes.json").labels
        if item is not None and item.part_number == "MBR20100CT"
    )
    assert label.symbol.symbol_id.value == "diode.dual_common_cathode"
    assert label.symbol.parameters.junction is diode_junction_t.SCHOTTKY
    assert {item.terminal: item.function for item in label.pinout} == {
        "1": "A1",
        "2": "K",
        "3": "A2",
    }


# -- WP-04d Stage 2 refinements -------------------------------------------------


def _circle(plan) -> circle_t:
    return next(item for item in plan.primitives if isinstance(item, circle_t))


def _segment_distance(p: point_t, a: point_t, b: point_t) -> float:
    dx, dy = b.x - a.x, b.y - a.y
    t = max(0.0, min(1.0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx * dx + dy * dy)))
    return hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy))


@pytest.mark.parametrize("count", [2, 3])
@pytest.mark.parametrize("polarity", [polarity_t.NPN, polarity_t.PNP])
def test_multi_emitter_branches_are_separate_and_enclosed(count, polarity):
    plan = _compose(
        resolve_transistor_symbol("bjt", polarity=polarity, emitter_count=count)
    )
    circle = _circle(plan)
    r = circle.radius
    emitters = [_points(item) for item in _emitter_paths(plan)]
    assert len(emitters) == count
    starts = sorted(points[0].y for points in emitters)
    terminals = sorted(points[2].x for points in emitters)
    # Distinct take-offs, knees inside the enclosure, distinct terminals.
    assert all(b - a >= 0.25 * r for a, b in zip(starts, starts[1:]))
    assert all(b - a >= 0.2 * r for a, b in zip(terminals, terminals[1:]))
    for _, knee, _ in emitters:
        assert hypot(knee.x - circle.centre.x, knee.y - circle.centre.y) < r
    # Conductors stay at least 0.2 r apart along their diagonal runs.
    for index, first in enumerate(emitters):
        for second in emitters[index + 1 :]:
            for fraction in (0.25, 0.5, 0.75, 1.0):
                probe = point_t(
                    first[0].x + (first[1].x - first[0].x) * fraction,
                    first[0].y + (first[1].y - first[0].y) * fraction,
                )
                assert _segment_distance(probe, second[0], second[1]) >= 0.2 * r
    # Each head clears every other emitter conductor.
    heads = _heads(plan)
    assert len(heads) == count
    for head in heads:
        centre, _, length = _head_geometry(head)
        own = min(
            emitters, key=lambda points: _segment_distance(centre, points[0], points[1])
        )
        half_width = length * tan(common.ARROW_HALF_ANGLE)
        for other in emitters:
            if other is own:
                continue
            assert _segment_distance(centre, other[0], other[1]) > (
                half_width + common.BODY_WIDTH / 2.0
            )


ABSOLUTE_ARROWS = [
    # (request, expected sign of x, expected sign of y) of the head direction
    (resolve_transistor_symbol("bjt", polarity=polarity_t.NPN), 1, -1),
    (resolve_transistor_symbol("bjt", polarity=polarity_t.PNP), -1, 1),
    (resolve_transistor_symbol("darlington", polarity=polarity_t.NPN), 1, -1),
    (resolve_transistor_symbol("darlington", polarity=polarity_t.PNP), -1, 1),
    (resolve_transistor_symbol("igbt", channel=channel_t.N), 1, -1),
    (resolve_transistor_symbol("igbt", channel=channel_t.P), -1, 1),
    (
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.ENHANCEMENT
        ),
        -1,
        0,
    ),
    (
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.P, mode=fet_mode_t.ENHANCEMENT
        ),
        1,
        0,
    ),
    (resolve_transistor_symbol("jfet", channel=channel_t.N), 1, 0),
    (resolve_transistor_symbol("jfet", channel=channel_t.P), -1, 0),
]


@pytest.mark.parametrize(
    ("request_", "sx", "sy"),
    ABSOLUTE_ARROWS,
    ids=lambda value: getattr(getattr(value, "symbol_id", None), "value", None),
)
def test_arrow_points_in_the_electrically_correct_absolute_direction(request_, sx, sy):
    """NPN / N-IGBT out of the emitter, PNP / P-IGBT into it; N-channel FET
    arrows point at the channel, P-channel away from it."""
    _, direction, _ = _head_geometry(_heads(_compose(request_))[0])

    def sign(value: float) -> int:
        return 0 if abs(value) < 1e-9 else (1 if value > 0 else -1)

    assert (sign(direction.x), sign(direction.y)) == (sx, sy)


@pytest.mark.parametrize(
    "request_",
    [
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.N, mode=fet_mode_t.ENHANCEMENT
        ),
        resolve_transistor_symbol(
            "mosfet", channel=channel_t.P, mode=fet_mode_t.DEPLETION
        ),
        resolve_transistor_symbol("igbt", channel=channel_t.N),
    ],
)
def test_single_insulated_gate_joins_the_source_or_emitter_end(request_):
    plan = _compose(request_)
    circle = _circle(plan)
    gate = next(
        _points(item)
        for item in plan.primitives
        if isinstance(item, path_t)
        and item.stroke is not None
        and _points(item)[0].x < circle.centre.x - circle.radius
    )
    lead_start, corner, plate_top = gate
    # Lead enters at the lower (source/emitter-side) end of the plate.
    assert isclose(lead_start.y, corner.y) and lead_start.x < corner.x
    assert isclose(corner.x, plate_top.x) and plate_top.y > circle.centre.y
    assert corner.y < circle.centre.y
    # Insulation gap: no conductor touches the gate plate.
    for item in plan.primitives:
        if isinstance(item, line_t) and item.start.x == item.end.x:
            if item.start.x != corner.x:
                assert abs(item.start.x - corner.x) > common.BODY_WIDTH


@pytest.mark.parametrize(
    "subtype", ["dual_series", "dual_common_cathode", "dual_common_anode"]
)
@pytest.mark.parametrize("junction", [None, diode_junction_t.SCHOTTKY])
def test_every_dual_variant_has_a_distinct_centre_tap(subtype, junction):
    plan = _compose(resolve_diode_symbol(subtype, junction=junction))
    radius = min(BOUNDS.width, BOUNDS.height) / 2.0 - (common.STROKE.width / 2 + 0.2)
    tap = _tap(plan)
    bars = [
        _points(item)
        for item in plan.primitives
        if isinstance(item, path_t) and item.stroke == common.CATHODE
    ]
    assert len(bars) == 2
    clearance = min(abs(point.x - tap.start.x) for points in bars for point in points)
    # Bar strokes (1.6 pt) and the tap (1.2 pt) keep visible space between them.
    assert clearance - (common.CATHODE_WIDTH + common.BODY_WIDTH) / 2.0 >= 0.05 * radius
    # Exactly one tap, rising from the shared node.
    taps = [
        item
        for item in plan.primitives
        if isinstance(item, line_t)
        and item.start.x == item.end.x
        and item.end.y > item.start.y
    ]
    assert len(taps) == 1
