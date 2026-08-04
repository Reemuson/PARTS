"""Shared variable and pre-set adjustment qualifiers for passive symbols."""

from src.drawing.primitives import line_t, primitive_t
from src.planning.geometry import point_t
from src.symbols.composers.common import STROKE, arrow

_ADJUSTMENT_OFFSET_RATIO = 0.55
_ADJUSTMENT_ARROW_SIZE_RATIO = 0.22
_TRIMMER_BAR_HALF_COMPONENT_RATIO = 0.11


def _validate_radius(radius: float) -> None:
    """Reject geometry that cannot produce a visible adjustment qualifier."""
    if radius <= 0.0:
        raise ValueError("adjustment qualifier radius must be positive")


def _adjustment_endpoints(
    cx: float,
    cy: float,
    radius: float,
) -> tuple[point_t, point_t]:
    """Return the standard lower-left to upper-right adjustment diagonal."""
    _validate_radius(radius)
    offset = radius * _ADJUSTMENT_OFFSET_RATIO
    return (
        point_t(cx - offset, cy - offset),
        point_t(cx + offset, cy + offset),
    )


def variable_adjustment(
    cx: float,
    cy: float,
    radius: float,
) -> tuple[primitive_t, ...]:
    """Return the arrow qualifier for a continuously variable component."""
    adjustment_start, adjustment_end = _adjustment_endpoints(cx, cy, radius)
    return tuple(
        arrow(
            adjustment_start,
            adjustment_end,
            radius * _ADJUSTMENT_ARROW_SIZE_RATIO,
        )
    )


def trimmer_adjustment(
    cx: float,
    cy: float,
    radius: float,
) -> tuple[primitive_t, ...]:
    """Return the barred qualifier for an occasionally adjusted component."""
    adjustment_start, adjustment_end = _adjustment_endpoints(cx, cy, radius)
    bar_half_component = radius * _TRIMMER_BAR_HALF_COMPONENT_RATIO
    return (
        line_t(adjustment_start, adjustment_end, STROKE),
        line_t(
            point_t(
                adjustment_end.x - bar_half_component,
                adjustment_end.y + bar_half_component,
            ),
            point_t(
                adjustment_end.x + bar_half_component,
                adjustment_end.y - bar_half_component,
            ),
            STROKE,
        ),
    )
