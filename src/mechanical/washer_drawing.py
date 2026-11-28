"""Washer face view and edge view (docs/mechanical-fasteners.md §16).

The primary illustration is the face view: an annulus with a clear open bore,
right-aligned on the shared datum and scaled by the shared rule
(``side_profile.drawing_scale``): nominal 1:2, otherwise the largest 5-point
percentage that fits, with the ``NN%`` mark. The edge view sits immediately to
its left at the same scale. It is drawn only when it fits without reducing the
face view and its drawn thickness is legible.

One annular foundation serves every washer form: plain and chamfered washers,
and every series, differ only in their resolved diameters, thickness and the
optional outside-diameter chamfer (drawn on the face shown to the viewer).
"""

from __future__ import annotations

from dataclasses import dataclass

from src.drawing.primitives import (
    circle_t,
    close_path_t,
    line_to_t,
    move_to_t,
    path_command_t,
    path_t,
    primitive_t,
    rectangle_t,
    validate_primitive_bounds,
)
from src.drawing.styles import fill_t, line_join_t, stroke_t
from src.mechanical.appearance import OPEN_BORE, appearance_t
from src.mechanical.side_profile import (
    DATUM_CLEARANCE,
    EDGE_WIDTH,
    GAP,
    POINTS_PER_MM,
    drawing_scale,
    secondary_view_fits,
)
from src.mechanical.washers import washer_geometry_t
from src.planning.geometry import point_t, rect_t
from src.planning.text_metrics import font_metrics_t

_MARK_WIDTH = 0.7  # the chamfer circle, of the edge width
# The edge view is omitted below this drawn thickness (of the edge width): a
# thinner rectangle would read as a stroke, not as a thickness.
_MINIMUM_EDGE_VIEW = 2.0


@dataclass(frozen=True, slots=True)
class washer_drawing_t:
    primitives: tuple[primitive_t, ...]
    scale: float  # drawn mm per part mm
    edge_view: bool


def compose_washer(
    geometry: washer_geometry_t,
    appearance: appearance_t,
    bounds: rect_t,
    font_name: str,
    metrics: font_metrics_t,
    layout_scale: float = 1.0,
) -> washer_drawing_t:
    diameter = geometry.envelope_diameter_mm
    scale, mark = drawing_scale(
        diameter, diameter, bounds, font_name, metrics, appearance, layout_scale
    )
    datum = bounds.right - DATUM_CLEARANCE * layout_scale
    axis = bounds.bottom + bounds.height / 2.0
    edge = stroke_t(
        appearance.edge, EDGE_WIDTH * layout_scale, line_join=line_join_t.ROUND
    )
    face_left = datum - diameter * scale
    thickness = geometry.thickness.value_mm * scale
    side_box = rect_t(
        face_left - GAP * layout_scale - thickness,
        axis - diameter * scale / 2.0,
        thickness,
        diameter * scale,
    )
    edge_view = thickness >= _MINIMUM_EDGE_VIEW * edge.width and secondary_view_fits(
        side_box, bounds, mark, layout_scale
    )
    primitives: list[primitive_t] = []
    if edge_view:
        primitives.extend(
            edge_profile(geometry, appearance, edge, side_box.left, axis, scale)
        )
    primitives.extend(face_view(geometry, appearance, edge, face_left, axis, scale))
    if mark is not None:
        primitives.append(mark)
    result = tuple(primitives)
    validate_primitive_bounds(result, bounds)
    return washer_drawing_t(result, scale / POINTS_PER_MM, edge_view)


def face_view(
    geometry: washer_geometry_t,
    appearance: appearance_t,
    edge: stroke_t,
    left: float,
    axis: float,
    scale: float,
) -> list[primitive_t]:
    """The washer seen along its axis, from the chamfered face when it has one:
    the body disc, the chamfer circle, then the clear open bore."""
    radius = geometry.outer_diameter.value_mm * scale / 2.0
    centre = point_t(left + radius, axis)
    result: list[primitive_t] = [
        circle_t(centre, radius - edge.width / 2.0, edge, fill_t(appearance.body))
    ]
    if geometry.chamfer is not None:
        mark = stroke_t(appearance.edge, edge.width * _MARK_WIDTH)
        result.append(
            circle_t(centre, radius - geometry.chamfer.value_mm * scale, mark)
        )
    result.append(
        circle_t(
            centre,
            geometry.inner_diameter.value_mm * scale / 2.0,
            edge,
            fill_t(OPEN_BORE),
        )
    )
    return result


def edge_profile(
    geometry: washer_geometry_t,
    appearance: appearance_t,
    edge: stroke_t,
    left: float,
    axis: float,
    scale: float,
) -> list[primitive_t]:
    """Edge view across the diameter: a rectangle of thickness h and height
    d2. The chamfered face is on the right, towards the face view, and its
    outside corners are cut."""
    height = geometry.outer_diameter.value_mm * scale
    length = geometry.thickness.value_mm * scale
    body = fill_t(appearance.body)
    if geometry.chamfer is None:
        return [
            rectangle_t(
                rect_t(left, axis - height / 2.0, length, height),
                stroke=edge,
                fill=body,
            )
        ]
    cut = min(geometry.chamfer.value_mm * scale, length / 2.0)
    right, top, bottom = left + length, axis + height / 2.0, axis - height / 2.0
    vertices = (
        (left, top),
        (right - cut, top),
        (right, top - cut),
        (right, bottom + cut),
        (right - cut, bottom),
        (left, bottom),
    )
    commands: list[path_command_t] = [move_to_t(point_t(*vertices[0]))]
    commands.extend(line_to_t(point_t(*vertex)) for vertex in vertices[1:])
    commands.append(close_path_t())
    return [path_t(tuple(commands), stroke=edge, fill=body)]


__all__ = ("compose_washer", "edge_profile", "face_view", "washer_drawing_t")
