"""Pure diode-family symbol composition."""

from src.drawing.primitives import line_t, line_to_t, move_to_t, path_t, primitive_t
from src.planning.geometry import point_t, rect_t
from src.symbols.composers.common import FILL, STROKE, DOUBLE_STROKE, arrow, frame, plan
from src.symbols.models import (
    diode_symbol_parameters_t,
    directionality_t,
    fixed_symbol_parameters_t,
    symbol_parameters_t,
)


def _body(
    bounds: rect_t,
    *,
    include_cathode: bool = True,
    include_right_lead: bool = True,
) -> tuple[list[primitive_t], float, float, float]:
    """Compose the shared diode body geometry."""
    _, cx, cy, radius = frame(bounds)

    s = radius * 0.42
    left = cx - s
    right = cx + s

    primitives: list[primitive_t] = [
        line_t(
            point_t(cx - radius, cy),
            point_t(left, cy),
            STROKE,
        ),
        path_t(
            (
                move_to_t(point_t(left, cy - s)),
                line_to_t(point_t(left, cy + s)),
                line_to_t(point_t(right, cy)),
            ),
            fill=FILL,
        ),
    ]

    if include_cathode:
        primitives.append(
            line_t(
                point_t(right, cy - s),
                point_t(right, cy + s),
                STROKE,
            )
        )

    if include_right_lead:
        primitives.append(
            line_t(
                point_t(right, cy),
                point_t(cx + radius, cy),
                STROKE,
            )
        )

    return primitives, cx, cy, s


def _parameters(parameters: symbol_parameters_t) -> diode_symbol_parameters_t:
    if not isinstance(parameters, diode_symbol_parameters_t):
        raise TypeError("diode composer requires diode parameters")
    return parameters


def _zener_bar(
    x: float,
    cy: float,
    half_height: float,
) -> path_t:
    """Create a continuous Zener-style cathode bar."""
    hook_offset = half_height * 0.35

    return path_t(
        (
            move_to_t(point_t(x + hook_offset, cy + half_height)),
            line_to_t(point_t(x, cy + half_height)),
            line_to_t(point_t(x, cy - half_height)),
            line_to_t(point_t(x - hook_offset, cy - half_height)),
        ),
        stroke=STROKE,
    )


def compose_standard(parameters: symbol_parameters_t, bounds: rect_t):
    _parameters(parameters)
    primitives, _, _, _ = _body(bounds)
    return plan(primitives, bounds)


def compose_dual_series(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose two series diodes with their electrical midpoint brought out."""
    if not isinstance(parameters, fixed_symbol_parameters_t):
        raise TypeError("dual-series diode composer requires fixed parameters")
    _, cx, cy, radius = frame(bounds)
    first_base = cx - radius * 0.68
    junction = cx - radius * 0.08
    second_base = cx + radius * 0.08
    second_cathode = cx + radius * 0.68
    y_bottom, y_top = cy - radius * 0.30, cy + radius * 0.30
    primitives: list[primitive_t] = [
        line_t(point_t(cx - radius, cy), point_t(first_base, cy), STROKE),
        path_t(
            (
                move_to_t(point_t(first_base, y_bottom)),
                line_to_t(point_t(first_base, y_top)),
                line_to_t(point_t(junction, cy)),
            ),
            fill=FILL,
        ),
        line_t(point_t(junction, y_bottom), point_t(junction, y_top), STROKE),
        line_t(point_t(junction, cy), point_t(second_base, cy), STROKE),
        path_t(
            (
                move_to_t(point_t(second_base, y_bottom)),
                line_to_t(point_t(second_base, y_top)),
                line_to_t(point_t(second_cathode, cy)),
            ),
            fill=FILL,
        ),
        line_t(
            point_t(second_cathode, y_bottom),
            point_t(second_cathode, y_top),
            STROKE,
        ),
        line_t(
            point_t(second_cathode, cy), point_t(cx + radius, cy), STROKE
        ),
        line_t(
            point_t(junction, cy), point_t(junction, cy + radius * 0.72), STROKE
        ),
    ]
    return plan(primitives, bounds)


def compose_zener(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a Zener diode symbol."""
    _parameters(parameters)

    primitives, cx, cy, s = _body(
        bounds,
        include_cathode=False,
    )

    x = cx + s

    primitives.append(_zener_bar(x, cy, s))

    return plan(primitives, bounds)


def compose_schottky(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a Schottky diode symbol."""
    _parameters(parameters)

    primitives, cx, cy, s = _body(
        bounds,
        include_cathode=False,
    )

    x = cx + s
    hook_depth = s * 0.35

    primitives.append(
        path_t(
            (
                move_to_t(
                    point_t(
                        x + hook_depth,
                        cy + s * 0.65,
                    )
                ),
                line_to_t(
                    point_t(
                        x + hook_depth,
                        cy + s,
                    )
                ),
                line_to_t(
                    point_t(
                        x,
                        cy + s,
                    )
                ),
                line_to_t(
                    point_t(
                        x,
                        cy - s,
                    )
                ),
                line_to_t(
                    point_t(
                        x - hook_depth,
                        cy - s,
                    )
                ),
                line_to_t(
                    point_t(
                        x - hook_depth,
                        cy - s * 0.65,
                    )
                ),
            ),
            stroke=STROKE,
        )
    )

    return plan(primitives, bounds)


def _optical(parameters: symbol_parameters_t, bounds: rect_t, incoming: bool):
    _parameters(parameters)
    primitives, cx, cy, s = _body(bounds)
    for offset in (-0.35, 0.35):
        low = point_t(cx + offset * s, cy + s * 1.15)
        high = point_t(low.x + s * 0.75, low.y + s * 0.65)
        primitives.extend(
            arrow(high, low, s * 0.3) if incoming else arrow(low, high, s * 0.3)
        )
    return plan(primitives, bounds)


def compose_led(parameters: symbol_parameters_t, bounds: rect_t):
    return _optical(parameters, bounds, False)


def compose_photodiode(parameters: symbol_parameters_t, bounds: rect_t):
    return _optical(parameters, bounds, True)


def compose_varactor(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a varactor diode symbol."""
    _parameters(parameters)

    primitives, cx, cy, s = _body(
        bounds,
        include_right_lead=False,
    )

    _, _, _, radius = frame(bounds)
    outer_plate_x = cx + s * 1.5

    primitives.extend(
        (
            line_t(
                point_t(outer_plate_x, cy - s),
                point_t(outer_plate_x, cy + s),
                DOUBLE_STROKE,
            ),
            line_t(
                point_t(outer_plate_x, cy),
                point_t(cx + radius, cy),
                STROKE,
            ),
        )
    )

    return plan(primitives, bounds)


def compose_bidirectional_tvs(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose a bidirectional TVS diode symbol."""
    typed = _parameters(parameters)

    if typed.directionality is not directionality_t.BIDIRECTIONAL:
        raise ValueError("bidirectional TVS composer requires bidirectional parameters")

    _, cx, cy, radius = frame(bounds)
    s = radius * 0.28

    primitives: list[primitive_t] = [
        line_t(
            point_t(cx - radius, cy),
            point_t(cx - 2.0 * s, cy),
            STROKE,
        ),
        line_t(
            point_t(cx + 2.0 * s, cy),
            point_t(cx + radius, cy),
            STROKE,
        ),
    ]

    for centre, mirrored in (
        (cx - s, False),
        (cx + s, True),
    ):
        if mirrored:
            body_base_x = centre + s
            body_tip_x = centre - s
        else:
            body_base_x = centre - s
            body_tip_x = centre + s

        primitives.append(
            path_t(
                (
                    move_to_t(point_t(body_base_x, cy - s)),
                    line_to_t(point_t(body_base_x, cy + s)),
                    line_to_t(point_t(body_tip_x, cy)),
                ),
                fill=FILL,
            )
        )

    primitives.append(_zener_bar(cx, cy, s))

    return plan(primitives, bounds)


def compose_tunnel(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a Tunnel diode symbol."""
    _parameters(parameters)

    primitives, cx, cy, s = _body(
        bounds,
        include_cathode=False,
    )

    x = cx + s

    primitives.append(
        path_t(
            (
                move_to_t(
                    point_t(
                        x - s * 0.35,
                        cy + s,
                    )
                ),
                line_to_t(
                    point_t(
                        x,
                        cy + s,
                    )
                ),
                line_to_t(
                    point_t(
                        x,
                        cy - s,
                    )
                ),
                line_to_t(
                    point_t(
                        x - s * 0.35,
                        cy - s,
                    )
                ),
            ),
            stroke=DOUBLE_STROKE,
        )
    )

    return plan(primitives, bounds)
