"""Focused geometry helpers shared by pure symbol composers."""

from math import hypot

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
STROKE = stroke_t(BLACK, 1.2)
DOUBLE_STROKE = stroke_t(BLACK, 2.4)
TRIPLE_STROKE = stroke_t(BLACK, 3.6)
FILL = fill_t(BLACK)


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

    half_head_width = size * 0.45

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
        line_t(start, shaft_end, STROKE),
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
