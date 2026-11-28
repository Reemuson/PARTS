"""Pure typed transistor symbol composition."""

from dataclasses import dataclass
from typing import Literal

from src.drawing.primitives import (
    circle_t,
    line_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
)
from src.planning.geometry import point_t, rect_t
from src.symbols.composers.common import (
    BAR,
    CATHODE,
    FILL,
    STROKE,
    arrowhead,
    frame,
    plan,
)
from src.symbols.models import (
    bjt_symbol_parameters_t,
    channel_t,
    fet_mode_t,
    fixed_symbol_parameters_t,
    igbt_symbol_parameters_t,
    jfet_symbol_parameters_t,
    mosfet_symbol_parameters_t,
    polarity_t,
    symbol_parameters_t,
)

_MIN_TERMINAL_COUNT = 1
_MAX_BASE_COUNT = 5
_MAX_OUTPUT_COUNT = 3
_MAX_INSULATED_GATE_COUNT = 3

# Proportions are ratios of the enclosing circle radius ``r`` and follow the
# legacy renderer (docs/visual-design.md section 5). Legacy used
# r = 0.40 x min(rect); 0.80 of the half-frame is the same radius while
# keeping the 1.2 r terminals inside the planned bounds.
_CIRCLE_RADIUS_SCALE = 0.80
_TERMINAL_OFFSET = 1.2

_BASE_X = -0.25
_BASE_HALF_HEIGHT = 0.70
_BASE_TERMINAL_OUTER_Y = 0.48

_BIPOLAR_OUTPUT_X = 0.45
_BIPOLAR_START_Y = 0.30
_BIPOLAR_KNEE_Y = 0.90
_DARLINGTON_STAGE_Y_OFFSET = -0.30

# Arrowheads are anchored on their longitudinal centre. Complementary devices
# reverse direction about the same anchor (approved WP-04d decision 5).
_EMITTER_ARROW_CENTRE_FRACTION = 0.56
_EMITTER_ARROW_LENGTH = 0.22
_EMITTER_ARROW_MULTI_LENGTH = 0.18

# Multi-output bipolar branches fan out from distinct base-plate take-offs to
# distinct knees on an inner arc (radius 0.92 r), so neighbouring conductors
# stay about 0.3-0.4 r apart and every knee stays inside the enclosure. Values are
# (take-off |y|, knee x) ratios; the take-off nearest the centre feeds the
# outermost knee so branches never cross. Knee |y| = sqrt(0.92^2 - x^2).
_MULTI_KNEE_ARC = 0.92
_MULTI_EMITTER_ARROW_FRACTIONS = {2: (0.66, 0.42), 3: (0.70, 0.56, 0.32)}
_MULTI_BRANCHES = {
    2: ((0.15, 0.70), (0.62, 0.30)),
    3: ((0.05, 0.80), (0.37, 0.52), (0.69, 0.24)),
}

_FET_CHANNEL_X = -0.30
_FET_GATE_X = -0.55
_FET_TERMINAL_X = 0.45
_FET_GATE_HALF_HEIGHT = 0.70
_FET_GATE_PLATE_GAP = 0.10
_FET_CHANNEL_HALF_HEIGHT = 0.70
_FET_SPLIT_OUTER_GAP = 0.367
_FET_SPLIT_CENTRE_HALF_HEIGHT = 0.167
_FET_DRAIN_SOURCE_Y = (_FET_SPLIT_OUTER_GAP + _FET_CHANNEL_HALF_HEIGHT) / 2.0
_FET_ARROW_LENGTH = 0.19
_FET_ARROW_CENTRE_X = (_FET_CHANNEL_X + _FET_TERMINAL_X) / 2.0

_JFET_CHANNEL_X = -0.25
_JFET_ARROW_CENTRE_X = -0.55

_THYRISTOR_HALF_WIDTH = 0.34
_THYRISTOR_HALF_HEIGHT = 0.34
_THYRISTOR_GATE_KNEE_X = -0.55
_THYRISTOR_GATE_TAKEOFF_OFFSET = 0.08
_TRIAC_TRIANGLE_X_OFFSET = 0.23


@dataclass(frozen=True, slots=True)
class _branch_t:
    """Geometry for one collector or emitter branch."""

    internal_start: point_t
    knee: point_t
    terminal: point_t


def _circle(
    bounds: rect_t,
    scale: float = _CIRCLE_RADIUS_SCALE,
) -> tuple[float, float, float, list[primitive_t]]:
    """Return the symbol frame and its enclosing circle primitive."""
    if not 0.0 < scale <= 1.0:
        raise ValueError("circle scale must be greater than zero and at most one")

    _, cx, cy, radius = frame(bounds)
    r = radius * scale
    return cx, cy, r, [circle_t(point_t(cx, cy), r, stroke=STROKE)]


def _point_along(start: point_t, end: point_t, fraction: float) -> point_t:
    """Return a point at a fractional distance along a line segment."""
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must be between zero and one")

    return point_t(
        start.x + (end.x - start.x) * fraction,
        start.y + (end.y - start.y) * fraction,
    )


def _symmetric_offsets(count: int, outer_offset: float) -> tuple[float, ...]:
    """Return evenly spaced offsets centred on zero.

    A single item is centred. Two items occupy the outer positions, three add
    the centre, and even counts remain symmetric without a centre item.
    """
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError("count must be an integer")
    if count < _MIN_TERMINAL_COUNT:
        raise ValueError("count must be at least one")
    if outer_offset < 0.0:
        raise ValueError("outer_offset must not be negative")
    if count == 1:
        return (0.0,)

    step = (2.0 * outer_offset) / float(count - 1)
    return tuple(-outer_offset + step * index for index in range(count))


def _validate_terminal_count(name: str, count: int, maximum: int) -> None:
    """Validate a bounded transistor terminal count."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{name} must be an integer")
    if not _MIN_TERMINAL_COUNT <= count <= maximum:
        raise ValueError(f"{name} must be between {_MIN_TERMINAL_COUNT} and {maximum}")


def _append_bases(
    primitives: list[primitive_t],
    cx: float,
    cy: float,
    r: float,
    count: int,
) -> None:
    """Append one to five base terminals and the shared internal base plate."""
    _validate_terminal_count("base_count", count, _MAX_BASE_COUNT)

    base_x = cx + r * _BASE_X
    terminal_x = cx - r * _TERMINAL_OFFSET
    terminal_offsets = _symmetric_offsets(count, r * _BASE_TERMINAL_OUTER_Y)

    primitives.extend(
        line_t(
            point_t(terminal_x, cy + offset),
            point_t(base_x, cy + offset),
            STROKE,
        )
        for offset in terminal_offsets
    )
    primitives.append(
        line_t(
            point_t(base_x, cy - r * _BASE_HALF_HEIGHT),
            point_t(base_x, cy + r * _BASE_HALF_HEIGHT),
            BAR,
        )
    )


def _bipolar_branches(
    cx: float,
    cy: float,
    r: float,
    count: int,
    direction: Literal[-1, 1],
    *,
    start_x_ratio: float = _BASE_X,
) -> tuple[_branch_t, ...]:
    """Build one to three collector or emitter branches.

    ``direction`` is +1 for collectors and -1 for emitters. A single branch
    uses the legacy reference geometry. Multiple branches use the fan table
    ``_MULTI_BRANCHES``: each has its own take-off, knee and terminal, with
    clear separation and knees inside the enclosure. Branches are returned
    from the outermost terminal inwards for count > 1.
    """
    _validate_terminal_count("output count", count, _MAX_OUTPUT_COUNT)
    if direction not in (-1, 1):
        raise ValueError("direction must be -1 or +1")

    base_x = cx + r * start_x_ratio
    terminal_y = cy + direction * r * _TERMINAL_OFFSET
    if count == 1:
        output_x = cx + r * _BIPOLAR_OUTPUT_X
        return (
            _branch_t(
                internal_start=point_t(base_x, cy + direction * r * _BIPOLAR_START_Y),
                knee=point_t(output_x, cy + direction * r * _BIPOLAR_KNEE_Y),
                terminal=point_t(output_x, terminal_y),
            ),
        )

    branches = []
    for takeoff, knee_x in _MULTI_BRANCHES[count]:
        knee_y = (_MULTI_KNEE_ARC**2 - knee_x**2) ** 0.5
        branches.append(
            _branch_t(
                internal_start=point_t(base_x, cy + direction * r * takeoff),
                knee=point_t(cx + r * knee_x, cy + direction * r * knee_y),
                terminal=point_t(cx + r * knee_x, terminal_y),
            )
        )
    return tuple(branches)


def _bipolar_branch_slope() -> float:
    """Return the common collector/emitter diagonal slope."""
    reference_run = _BIPOLAR_OUTPUT_X - _BASE_X
    reference_rise = _BIPOLAR_KNEE_Y - _BIPOLAR_START_Y
    if reference_run <= 0.0:
        raise ValueError("bipolar branch reference run must be positive")
    return reference_rise / reference_run


def _offset_branch_stage(
    branch: _branch_t,
    *,
    y_offset: float,
) -> _branch_t:
    """Return a parallel internal stage sharing ``branch``'s terminal.

    Translating both internal points by the same amount preserves the exact
    conductor angle. The external terminal is intentionally unchanged because
    Darlington collector stages are electrically shared, not separate package
    terminals.
    """
    return _branch_t(
        internal_start=point_t(
            branch.internal_start.x,
            branch.internal_start.y + y_offset,
        ),
        knee=point_t(branch.knee.x, branch.knee.y + y_offset),
        terminal=branch.terminal,
    )


def _append_branch_conductor(
    primitives: list[primitive_t],
    branch: _branch_t,
) -> None:
    """Append a branch as one continuous, mitred conductor path."""
    primitives.append(
        path_t(
            (
                move_to_t(branch.internal_start),
                line_to_t(branch.knee),
                line_to_t(branch.terminal),
            ),
            stroke=STROKE,
        )
    )


def _append_collectors(
    primitives: list[primitive_t],
    cx: float,
    cy: float,
    r: float,
    count: int,
    *,
    darlington: bool = False,
    start_x_ratio: float = _BASE_X,
) -> None:
    """Append one to three collector branches."""
    branches = _bipolar_branches(
        cx,
        cy,
        r,
        count,
        direction=1,
        start_x_ratio=start_x_ratio,
    )

    for branch in branches:
        if not darlington:
            _append_branch_conductor(primitives, branch)
            continue

        # The output stage runs continuously from the base plate through its
        # knee to the shared collector terminal. The driver stage ends on that
        # vertical conductor at its own knee (a T junction, not a corner).
        secondary_stage = _offset_branch_stage(
            branch,
            y_offset=r * _DARLINGTON_STAGE_Y_OFFSET,
        )
        primitives.extend(
            (
                line_t(branch.internal_start, branch.knee, STROKE),
                path_t(
                    (
                        move_to_t(secondary_stage.internal_start),
                        line_to_t(secondary_stage.knee),
                        line_to_t(branch.terminal),
                    ),
                    stroke=STROKE,
                ),
            )
        )


def _append_emitters(
    primitives: list[primitive_t],
    cx: float,
    cy: float,
    r: float,
    count: int,
    *,
    arrows_point_inward: bool,
    start_x_ratio: float = _BASE_X,
) -> None:
    """Append one to three emitter branches with centre-anchored arrows.

    Each arrowhead is anchored at a fixed fraction of its emitter's diagonal
    run. Outward (NPN, N-channel IGBT) and inward (PNP, P-channel IGBT) heads
    share that anchor and footprint and differ only in direction.
    """
    branches = _bipolar_branches(
        cx,
        cy,
        r,
        count,
        direction=-1,
        start_x_ratio=start_x_ratio,
    )

    for index, branch in enumerate(branches):
        _append_branch_conductor(primitives, branch)
        primitives.append(
            arrowhead(
                _point_along(
                    branch.internal_start,
                    branch.knee,
                    _emitter_arrow_fraction(count, index),
                ),
                _emitter_arrow_direction(branch, inward=arrows_point_inward),
                r
                * (
                    _EMITTER_ARROW_LENGTH
                    if count == 1
                    else _EMITTER_ARROW_MULTI_LENGTH
                ),
            )
        )


def _emitter_arrow_fraction(count: int, index: int) -> float:
    """Return the arrow anchor along one emitter's diagonal run.

    A single emitter uses the approved 0.56 anchor. Fanned emitters stagger
    their anchors (outermost branch furthest out) so every head occupies its
    own region, clear of its neighbours and their conductors.
    """
    if count == 1:
        return _EMITTER_ARROW_CENTRE_FRACTION
    return _MULTI_EMITTER_ARROW_FRACTIONS[count][index]


def _emitter_arrow_direction(branch: _branch_t, *, inward: bool) -> point_t:
    dx = branch.knee.x - branch.internal_start.x
    dy = branch.knee.y - branch.internal_start.y
    return point_t(-dx, -dy) if inward else point_t(dx, dy)


def compose_bjt(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose a BJT or Darlington transistor symbol."""
    if not isinstance(parameters, bjt_symbol_parameters_t):
        raise TypeError("BJT composer requires BJT parameters")

    cx, cy, r, primitives = _circle(bounds)
    _append_bases(primitives, cx, cy, r, parameters.base_count)
    _append_collectors(
        primitives,
        cx,
        cy,
        r,
        parameters.collector_count,
        darlington=parameters.darlington,
    )
    _append_emitters(
        primitives,
        cx,
        cy,
        r,
        parameters.emitter_count,
        arrows_point_inward=parameters.polarity is polarity_t.PNP,
    )

    return plan(primitives, bounds)


def _append_insulated_gates(
    primitives: list[primitive_t],
    cx: float,
    cy: float,
    r: float,
    count: int,
) -> None:
    """Append one to three electrically independent insulated gates.

    The one-gate case retains the original full-height plate. For multiple
    gates, the available plate height is divided into equal collinear sections
    separated by a fixed gap. Each section has its own horizontal terminal at
    its centre, so no lead crosses or touches another gate plate.
    """
    _validate_terminal_count(
        "gate_count",
        count,
        _MAX_INSULATED_GATE_COUNT,
    )

    gate_x = cx + r * _FET_GATE_X
    terminal_x = cx - r * _TERMINAL_OFFSET

    gate_sections: tuple[tuple[float, float], ...]
    if count == 1:
        gate_sections = ((cy, r * _FET_GATE_HALF_HEIGHT),)
    else:
        available_height_ratio = 2.0 * _FET_GATE_HALF_HEIGHT
        total_gap_ratio = _FET_GATE_PLATE_GAP * (count - 1)
        section_height_ratio = (available_height_ratio - total_gap_ratio) / count
        if section_height_ratio <= 0.0:
            raise ValueError("insulated gate sections require positive height")

        section_half_height = r * section_height_ratio / 2.0
        outer_centre_offset = r * _FET_GATE_HALF_HEIGHT - section_half_height
        gate_sections = tuple(
            (cy + offset, section_half_height)
            for offset in _symmetric_offsets(count, outer_centre_offset)
        )

    if count == 1:
        # Legacy source-offset gate: the lead joins the source/emitter end
        # of the plate as one mitred L. The insulation gap to the channel is
        # unchanged.
        half = r * _FET_GATE_HALF_HEIGHT
        primitives.append(
            path_t(
                (
                    move_to_t(point_t(terminal_x, cy - half)),
                    line_to_t(point_t(gate_x, cy - half)),
                    line_to_t(point_t(gate_x, cy + half)),
                ),
                stroke=STROKE,
            )
        )
        return

    for gate_centre_y, gate_half_height in gate_sections:
        primitives.extend(
            (
                line_t(
                    point_t(terminal_x, gate_centre_y),
                    point_t(gate_x, gate_centre_y),
                    STROKE,
                ),
                line_t(
                    point_t(gate_x, gate_centre_y - gate_half_height),
                    point_t(gate_x, gate_centre_y + gate_half_height),
                    STROKE,
                ),
            )
        )


def _append_vertical_channel(
    primitives: list[primitive_t],
    channel_x: float,
    cy: float,
    r: float,
    sections: tuple[tuple[float, float], ...],
    *,
    double_stroke: bool = False,
) -> None:
    """Append one or more vertical channel sections."""
    stroke = BAR if double_stroke else STROKE
    primitives.extend(
        line_t(
            point_t(channel_x, cy + r * start),
            point_t(channel_x, cy + r * end),
            stroke,
        )
        for start, end in sections
    )


def _append_fet_output_terminals(
    primitives: list[primitive_t],
    cx: float,
    cy: float,
    r: float,
    channel_x_ratio: float = _FET_CHANNEL_X,
) -> None:
    """Append the shared drain and source right-angle terminal paths."""
    channel_x = cx + r * channel_x_ratio
    terminal_x = cx + r * _FET_TERMINAL_X
    drain_y = cy + r * _FET_DRAIN_SOURCE_Y
    source_y = cy - r * _FET_DRAIN_SOURCE_Y

    primitives.extend(
        (
            path_t(
                (
                    move_to_t(point_t(channel_x, drain_y)),
                    line_to_t(point_t(terminal_x, drain_y)),
                    line_to_t(point_t(terminal_x, cy + r * _TERMINAL_OFFSET)),
                ),
                stroke=STROKE,
            ),
            path_t(
                (
                    move_to_t(point_t(channel_x, source_y)),
                    line_to_t(point_t(terminal_x, source_y)),
                    line_to_t(point_t(terminal_x, cy - r * _TERMINAL_OFFSET)),
                ),
                stroke=STROKE,
            ),
        )
    )


def _append_fet_body_connection(
    primitives: list[primitive_t],
    cx: float,
    cy: float,
    r: float,
) -> None:
    """Connect the MOSFET body (centre channel section) to the source.

    One continuous path runs from the channel along the body line and turns
    down with a mitred corner to meet the source conductor at its corner.
    """
    channel_x = cx + r * _FET_CHANNEL_X
    terminal_x = cx + r * _FET_TERMINAL_X
    source_y = cy - r * _FET_DRAIN_SOURCE_Y

    primitives.append(
        path_t(
            (
                move_to_t(point_t(channel_x, cy)),
                line_to_t(point_t(terminal_x, cy)),
                line_to_t(point_t(terminal_x, source_y)),
            ),
            stroke=STROKE,
        )
    )


def _fet_base(
    bounds: rect_t,
    channel: channel_t,
    split: bool,
    gate_count: int,
) -> list[primitive_t]:
    """Compose the insulated-gate FET geometry used by MOSFET symbols."""
    cx, cy, r, primitives = _circle(bounds)

    channel_x = cx + r * _FET_CHANNEL_X

    _append_insulated_gates(primitives, cx, cy, r, gate_count)
    _append_fet_output_terminals(primitives, cx, cy, r)
    _append_fet_body_connection(primitives, cx, cy, r)

    channel_sections = (
        (
            (-_FET_CHANNEL_HALF_HEIGHT, -_FET_SPLIT_OUTER_GAP),
            (
                -_FET_SPLIT_CENTRE_HALF_HEIGHT,
                _FET_SPLIT_CENTRE_HALF_HEIGHT,
            ),
            (_FET_SPLIT_OUTER_GAP, _FET_CHANNEL_HALF_HEIGHT),
        )
        if split
        else ((-_FET_CHANNEL_HALF_HEIGHT, _FET_CHANNEL_HALF_HEIGHT),)
    )
    _append_vertical_channel(primitives, channel_x, cy, r, channel_sections)

    # N-channel points towards the channel and P-channel away from it, about
    # one shared anchor on the body connection.
    primitives.append(
        arrowhead(
            point_t(cx + r * _FET_ARROW_CENTRE_X, cy),
            point_t(-1.0 if channel is channel_t.N else 1.0, 0.0),
            r * _FET_ARROW_LENGTH,
        )
    )

    return primitives


def compose_mosfet(parameters: symbol_parameters_t, bounds: rect_t):
    if not isinstance(parameters, mosfet_symbol_parameters_t):
        raise TypeError("MOSFET composer requires MOSFET parameters")
    return plan(
        _fet_base(
            bounds,
            parameters.channel,
            parameters.mode is fet_mode_t.ENHANCEMENT,
            parameters.gate_count,
        ),
        bounds,
    )


def compose_jfet(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose a JFET with the arrow placed on the gate connection."""
    if not isinstance(parameters, jfet_symbol_parameters_t):
        raise TypeError("JFET composer requires JFET parameters")

    cx, cy, r, primitives = _circle(bounds)

    channel_x = cx + r * _JFET_CHANNEL_X
    source_y = cy - r * _FET_DRAIN_SOURCE_Y
    gate_y = source_y
    gate_terminal = point_t(cx - r * _TERMINAL_OFFSET, gate_y)
    gate_channel = point_t(channel_x, gate_y)

    _append_vertical_channel(
        primitives,
        channel_x,
        cy,
        r,
        ((-_FET_CHANNEL_HALF_HEIGHT, _FET_CHANNEL_HALF_HEIGHT),),
        double_stroke=True,
    )
    _append_fet_output_terminals(
        primitives, cx, cy, r, channel_x_ratio=_JFET_CHANNEL_X
    )
    primitives.append(line_t(gate_terminal, gate_channel, STROKE))

    # N-channel points into the channel and P-channel out of it, about one
    # shared anchor on the gate conductor.
    primitives.append(
        arrowhead(
            point_t(cx + r * _JFET_ARROW_CENTRE_X, gate_y),
            point_t(1.0 if parameters.channel is channel_t.N else -1.0, 0.0),
            r * _FET_ARROW_LENGTH,
        )
    )

    return plan(primitives, bounds)


def compose_igbt(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose an IGBT with an insulated gate and bipolar output stage."""
    if not isinstance(parameters, igbt_symbol_parameters_t):
        raise TypeError("IGBT composer requires IGBT parameters")

    cx, cy, r, primitives = _circle(bounds)

    channel_x = cx + r * _FET_CHANNEL_X
    _append_insulated_gates(
        primitives,
        cx,
        cy,
        r,
        parameters.gate_count,
    )
    _append_vertical_channel(
        primitives,
        channel_x,
        cy,
        r,
        ((-_BASE_HALF_HEIGHT, _BASE_HALF_HEIGHT),),
    )
    _append_collectors(
        primitives,
        cx,
        cy,
        r,
        1,
        start_x_ratio=_FET_CHANNEL_X,
    )
    # As for NPN, an N-channel IGBT emitter arrow points outward and a
    # P-channel arrow inward. (Before WP-04d these directions were reversed.)
    _append_emitters(
        primitives,
        cx,
        cy,
        r,
        1,
        arrows_point_inward=parameters.channel is channel_t.P,
        start_x_ratio=_FET_CHANNEL_X,
    )

    return plan(primitives, bounds)


def _thyristor_triangle(
    base_start: point_t,
    base_end: point_t,
    tip: point_t,
) -> path_t:
    """Return one filled thyristor anode triangle."""
    return path_t(
        (
            move_to_t(base_start),
            line_to_t(base_end),
            line_to_t(tip),
        ),
        fill=FILL,
    )


def _thyristor_gate_branch(
    cx: float,
    r: float,
    cathode_point: point_t,
) -> _branch_t:
    """Build a cathode-connected gate with the BJT branch angle.

    The diagonal uses the same slope as the BJT collector and emitter
    conductors. The final section is horizontal so the gate reaches the left
    symbol terminal without changing that angle.
    """
    knee_x = cx + r * _THYRISTOR_GATE_KNEE_X
    if knee_x >= cathode_point.x:
        raise ValueError("thyristor gate knee must be left of its cathode point")

    diagonal_run = cathode_point.x - knee_x
    knee_y = cathode_point.y - _bipolar_branch_slope() * diagonal_run
    return _branch_t(
        internal_start=cathode_point,
        knee=point_t(knee_x, knee_y),
        terminal=point_t(cx - r * _TERMINAL_OFFSET, knee_y),
    )


def _append_scr_core(
    primitives: list[primitive_t],
    cx: float,
    cy: float,
    r: float,
) -> None:
    """Append the unidirectional SCR body and cathode-connected gate."""
    half_width = r * _THYRISTOR_HALF_WIDTH
    half_height = r * _THYRISTOR_HALF_HEIGHT
    anode_y = cy + half_height
    cathode_y = cy - half_height
    triangle_tip = point_t(cx, cathode_y)
    gate_takeoff = point_t(
        cx - r * _THYRISTOR_GATE_TAKEOFF_OFFSET,
        cathode_y,
    )

    primitives.extend(
        (
            _thyristor_triangle(
                point_t(cx - half_width, anode_y),
                point_t(cx + half_width, anode_y),
                triangle_tip,
            ),
            line_t(
                point_t(cx - half_width, cathode_y),
                point_t(cx + half_width, cathode_y),
                CATHODE,
            ),
        )
    )
    _append_branch_conductor(
        primitives,
        _thyristor_gate_branch(cx, r, gate_takeoff)
    )


def _append_triac_core(
    primitives: list[primitive_t],
    cx: float,
    cy: float,
    r: float,
) -> None:
    """Append two full-size, laterally offset thyristor halves and one gate."""
    half_width = r * _THYRISTOR_HALF_WIDTH
    half_height = r * _THYRISTOR_HALF_HEIGHT
    triangle_x_offset = r * _TRIAC_TRIANGLE_X_OFFSET
    bar_half_width = half_width + triangle_x_offset
    upper_bar_y = cy + half_height
    lower_bar_y = cy - half_height

    # Each TRIAC half uses the same full base width and height as the SCR
    # triangle. Translating the complete triangles in opposite X directions
    # keeps them distinct without making either half artificially narrow.
    upward_centre_x = cx + triangle_x_offset
    downward_centre_x = cx - triangle_x_offset
    primitives.extend(
        (
            _thyristor_triangle(
                point_t(upward_centre_x - half_width, lower_bar_y),
                point_t(upward_centre_x + half_width, lower_bar_y),
                point_t(upward_centre_x, upper_bar_y),
            ),
            _thyristor_triangle(
                point_t(downward_centre_x - half_width, upper_bar_y),
                point_t(downward_centre_x + half_width, upper_bar_y),
                point_t(downward_centre_x, lower_bar_y),
            ),
            line_t(
                point_t(cx - bar_half_width, upper_bar_y),
                point_t(cx + bar_half_width, upper_bar_y),
                CATHODE,
            ),
            line_t(
                point_t(cx - bar_half_width, lower_bar_y),
                point_t(cx + bar_half_width, lower_bar_y),
                CATHODE,
            ),
        )
    )

    # Leave a visible gap between the lower triangle tip and the gate take-off.
    # The take-off remains on the cathode-side bar and retains the BJT slope.
    gate_cathode_point = point_t(
        downward_centre_x - r * _THYRISTOR_GATE_TAKEOFF_OFFSET,
        lower_bar_y,
    )
    _append_branch_conductor(
        primitives,
        _thyristor_gate_branch(cx, r, gate_cathode_point)
    )


def _thyristor(
    parameters: symbol_parameters_t,
    bounds: rect_t,
    bidirectional: bool,
):
    """Compose an SCR or TRIAC inside the standard transistor circle."""
    if not isinstance(parameters, fixed_symbol_parameters_t):
        raise TypeError("thyristor composer requires fixed parameters")

    cx, cy, r, primitives = _circle(bounds)
    half_height = r * _THYRISTOR_HALF_HEIGHT
    primitives.extend(
        (
            line_t(
                point_t(cx, cy - r * _TERMINAL_OFFSET),
                point_t(cx, cy - half_height),
                STROKE,
            ),
            line_t(
                point_t(cx, cy + half_height),
                point_t(cx, cy + r * _TERMINAL_OFFSET),
                STROKE,
            ),
        )
    )

    if bidirectional:
        _append_triac_core(primitives, cx, cy, r)
    else:
        _append_scr_core(primitives, cx, cy, r)

    return plan(primitives, bounds)


def compose_scr(parameters: symbol_parameters_t, bounds: rect_t):
    return _thyristor(parameters, bounds, False)


def compose_triac(parameters: symbol_parameters_t, bounds: rect_t):
    return _thyristor(parameters, bounds, True)
