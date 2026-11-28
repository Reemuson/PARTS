"""Focused geometry helpers shared by pure symbol composers."""

from math import hypot, tan

from src.drawing.primitives import (
    close_path_t,
    line_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import symbol_primitive_plan_t

BLACK = colour_t(0.0, 0.0, 0.0)

# Semantic symbol stroke weights recovered from the legacy renderer
# (docs/visual-design.md section 3). All use butt caps and mitred joins.
BODY_WIDTH = 1.2
BAR_WIDTH = 2.0
CATHODE_WIDTH = 1.6
CAPACITOR_PLATE_WIDTH = 1.2
ARROW_SHAFT_WIDTH = 1.0
THIN_WIDTH = 0.9

STROKE = stroke_t(BLACK, BODY_WIDTH)
BODY = STROKE
BAR = stroke_t(BLACK, BAR_WIDTH)
CATHODE = stroke_t(BLACK, CATHODE_WIDTH)
CAPACITOR_PLATE = stroke_t(BLACK, CAPACITOR_PLATE_WIDTH)
ARROW_SHAFT = stroke_t(BLACK, ARROW_SHAFT_WIDTH)
THIN = stroke_t(BLACK, THIN_WIDTH)
FILL = fill_t(BLACK)

# Legacy arrowhead half-angle (0.6 rad, about 34 degrees).
ARROW_HALF_ANGLE = 0.6


def frame(bounds: rect_t) -> tuple[rect_t, float, float, float]:
    margin = STROKE.width / 2.0 + 0.2
    if bounds.width <= margin * 2 or bounds.height <= margin * 2:
        raise ValueError("symbol bounds are too small")
    inner = rect_t(
        bounds.left + margin,
        bounds.bottom + margin,
        bounds.width - margin * 2,
        bounds.height - margin * 2,
    )
    return (
        inner,
        inner.left + inner.width / 2,
        inner.bottom + inner.height / 2,
        min(inner.width, inner.height) / 2,
    )


def arrowhead(centre: point_t, direction: point_t, length: float) -> path_t:
    """Return a filled arrowhead anchored on its longitudinal centre.

    ``centre`` is the midpoint between the tip and the base, so reversing
    ``direction`` mirrors the head about the same anchor and the footprint
    along the conductor is unchanged. The head is filled only; it is not
    stroked, so the drawn footprint is exactly the geometric one.
    """
    magnitude = hypot(direction.x, direction.y)
    if magnitude <= 0.0:
        raise ValueError("arrow direction must be non-zero")
    if length <= 0.0:
        raise ValueError("arrow length must be positive")
    ux, uy = direction.x / magnitude, direction.y / magnitude
    px, py = -uy, ux
    half = length / 2.0
    half_width = length * tan(ARROW_HALF_ANGLE)
    tip = point_t(centre.x + ux * half, centre.y + uy * half)
    base = point_t(centre.x - ux * half, centre.y - uy * half)
    return path_t(
        (
            move_to_t(tip),
            line_to_t(point_t(base.x + px * half_width, base.y + py * half_width)),
            line_to_t(point_t(base.x - px * half_width, base.y - py * half_width)),
            close_path_t(),
        ),
        fill=FILL,
    )


def arrow(start: point_t, end: point_t, size: float) -> tuple[primitive_t, ...]:
    """Create a filled arrow with a shaft terminating inside its head."""
    length = hypot(end.x - start.x, end.y - start.y)
    if length <= 0.0:
        raise ValueError("arrow endpoints must differ")
    if size <= 0.0:
        raise ValueError("arrow size must be positive")

    ux = (end.x - start.x) / length
    uy = (end.y - start.y) / length
    px = -uy
    py = ux

    base = point_t(
        end.x - ux * size,
        end.y - uy * size,
    )

    half_head_width = size * tan(ARROW_HALF_ANGLE)

    left = point_t(
        base.x + px * half_head_width,
        base.y + py * half_head_width,
    )
    right = point_t(
        base.x - px * half_head_width,
        base.y - py * half_head_width,
    )

    # Extend slightly into the filled head to avoid a visible seam,
    # while keeping the stroke end cap away from the arrow tip.
    shaft_overlap = size * 0.2
    shaft_end = point_t(
        base.x + ux * shaft_overlap,
        base.y + uy * shaft_overlap,
    )

    return (
        line_t(start, shaft_end, ARROW_SHAFT),
        path_t(
            (
                move_to_t(end),
                line_to_t(left),
                line_to_t(right),
                close_path_t(),
            ),
            fill=FILL,
        ),
    )


def plan(primitives: list[primitive_t], bounds: rect_t) -> symbol_primitive_plan_t:
    result = symbol_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result
