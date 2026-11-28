"""Pure fixed, polarised, variable, and trimmer capacitor symbols."""

from src.drawing.primitives import line_t, primitive_t, rectangle_t
from src.drawing.styles import colour_t, fill_t
from src.planning.geometry import point_t, rect_t
from src.symbols.composers.adjustment import (
    trimmer_adjustment,
    variable_adjustment,
)
from src.symbols.composers.common import (
    CAPACITOR_PLATE,
    CAPACITOR_PLATE_WIDTH,
    STROKE,
    THIN,
    frame,
    plan,
)
from src.symbols.models import (
    capacitor_function_t,
    capacitor_polarisation_t,
    capacitor_symbol_parameters_t,
    symbol_parameters_t,
)

WHITE = colour_t(1.0, 1.0, 1.0)
BLACK = colour_t(0.0, 0.0, 0.0)

_PLATE_HALF_GAP = 0.12
_PLATE_HALF_HEIGHT = 0.55
_POLARISED_PLATE_THICKNESS = 0.16


def compose_capacitor(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a capacitor symbol within the supplied bounds.

    Args:
        parameters: Validated capacitor symbol parameters.
        bounds: Rectangle available for symbol composition.

    Returns:
        An immutable drawing plan for the capacitor symbol.

    Raises:
        TypeError: If parameters are not capacitor symbol parameters.
    """
    if not isinstance(parameters, capacitor_symbol_parameters_t):
        raise TypeError("capacitor composer requires capacitor parameters")

    _, cx, cy, r = frame(bounds)

    # Legacy thin-plate proportions (docs/visual-design.md section 5).
    plate_gap = r * _PLATE_HALF_GAP
    plate_half_height = r * _PLATE_HALF_HEIGHT

    primitives: list[primitive_t] = [
        line_t(point_t(cx - r, cy), point_t(cx - plate_gap, cy), STROKE),
        line_t(point_t(cx + plate_gap, cy), point_t(cx + r, cy), STROKE),
    ]

    if parameters.polarisation is capacitor_polarisation_t.POLARISED:
        # IEC 60617 S00568 style: hollow positive plate on the left
        # (terminal 1 = +), solid negative plate on the right, and a + sign.
        # Both plates share one modest thickness so the pair stays balanced.
        thickness = max(r * _POLARISED_PLATE_THICKNESS, CAPACITOR_PLATE_WIDTH)
        gap = plate_gap + thickness / 2.0
        primitives[0] = line_t(
            point_t(cx - r, cy), point_t(cx - gap - thickness / 2.0, cy), STROKE
        )
        primitives[1] = line_t(
            point_t(cx + gap + thickness / 2.0, cy), point_t(cx + r, cy), STROKE
        )
        primitives.extend(
            (
                rectangle_t(
                    rect_t(
                        cx - gap - thickness / 2.0,
                        cy - plate_half_height,
                        thickness,
                        2.0 * plate_half_height,
                    ),
                    stroke=THIN,
                    fill=fill_t(WHITE),
                ),
                rectangle_t(
                    rect_t(
                        cx + gap - thickness / 2.0,
                        cy - plate_half_height,
                        thickness,
                        2.0 * plate_half_height,
                    ),
                    fill=fill_t(BLACK),
                ),
            )
        )
        plus_half_size = r * 0.16
        plus_centre = point_t(
            cx - gap - thickness - plus_half_size * 1.6,
            cy + plate_half_height * 0.65,
        )
        primitives.extend(
            (
                line_t(
                    point_t(plus_centre.x - plus_half_size, plus_centre.y),
                    point_t(plus_centre.x + plus_half_size, plus_centre.y),
                    THIN,
                ),
                line_t(
                    point_t(plus_centre.x, plus_centre.y - plus_half_size),
                    point_t(plus_centre.x, plus_centre.y + plus_half_size),
                    THIN,
                ),
            )
        )
    else:
        primitives.extend(
            line_t(
                point_t(x, cy - plate_half_height),
                point_t(x, cy + plate_half_height),
                CAPACITOR_PLATE,
            )
            for x in (cx - plate_gap, cx + plate_gap)
        )

    if parameters.function is capacitor_function_t.VARIABLE:
        primitives.extend(variable_adjustment(cx, cy, r))
    elif parameters.function is capacitor_function_t.TRIMMER:
        primitives.extend(trimmer_adjustment(cx, cy, r))

    return plan(primitives, bounds)
