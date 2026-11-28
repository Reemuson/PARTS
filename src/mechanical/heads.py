"""Head side profiles and head end views (docs/mechanical-fasteners.md §13).

Reusable foundations, one per head shape, drawn in side-profile coordinates:
``left`` is the top of the head, the bearing face is at ``left + k``, and
``axis`` is the screw axis. Forms share foundations: both hexagon-head forms
use one hexagon head, both button forms one dome (the flanged form adds a
collar under it), and every hexagon-socket head uses one socket end view.
"""

from __future__ import annotations

import math

from src.drawing.primitives import (
    circle_t,
    close_path_t,
    curve_to_t,
    line_t,
    line_to_t,
    move_to_t,
    path_command_t,
    path_t,
    primitive_t,
    rectangle_t,
    rounded_rectangle_t,
)
from src.drawing.styles import fill_t, stroke_t
from src.mechanical.appearance import appearance_t
from src.mechanical.forms import drive_t, head_shape_t
from src.mechanical.resolution import screw_geometry_t
from src.planning.geometry import point_t, rect_t

_HEAD_EDGE_RADIUS = 0.08  # fraction of head height
_KAPPA = 0.5522847498  # cubic Bezier quarter-ellipse control factor
_MARK_WIDTH = 0.7  # face and chamfer lines, fraction of the edge width


def side_head(
    geometry: screw_geometry_t,
    appearance: appearance_t,
    edge: stroke_t,
    left: float,
    axis: float,
    scale: float,
) -> list[primitive_t]:
    head = geometry.head
    shape = head.shape
    if shape is head_shape_t.HEADLESS:
        return []  # the threaded body is the whole side profile
    k = head.height.value_mm * scale
    body = fill_t(appearance.body)
    if shape is head_shape_t.HEXAGON:
        return _hexagon_side(geometry, appearance, edge, left, axis, scale)
    assert head.diameter is not None
    dk = head.diameter.value_mm * scale
    if shape is head_shape_t.CYLINDRICAL:
        bounds = rect_t(left, axis - dk / 2.0, k, dk)
        radius = min(_HEAD_EDGE_RADIUS * k * 4.0, k / 2.0, dk / 2.0) * 0.5
        return [rounded_rectangle_t(bounds, radius, stroke=edge, fill=body)]
    if shape is head_shape_t.COUNTERSUNK:
        r = geometry.major_diameter.value_mm * scale / 2.0
        bearing = left + k
        commands: tuple[path_command_t, ...] = (
            move_to_t(point_t(left, axis + dk / 2.0)),
            line_to_t(point_t(bearing, axis + r)),
            line_to_t(point_t(bearing, axis - r)),
            line_to_t(point_t(left, axis - dk / 2.0)),
            close_path_t(),
        )
        return [path_t(commands, stroke=edge, fill=body)]
    bearing = left + k
    result: list[primitive_t] = []
    if shape is head_shape_t.FLANGED_BUTTON:
        assert head.flange_diameter is not None and head.flange_thickness is not None
        dc = head.flange_diameter.value_mm * scale
        c = head.flange_thickness.value_mm * scale
        bearing -= c
        result.append(
            rectangle_t(rect_t(bearing, axis - dc / 2.0, c, dc), stroke=edge, fill=body)
        )
    result.insert(0, _dome(bearing, bearing - left, dk / 2.0, axis, edge, body))
    return result


def _dome(
    base: float, height: float, radius: float, axis: float, edge: stroke_t, body
) -> path_t:
    """Rounded button head: a half-ellipse from the base plane to the apex."""
    apex = base - height
    commands: tuple[path_command_t, ...] = (
        move_to_t(point_t(base, axis + radius)),
        curve_to_t(
            point_t(base - _KAPPA * height, axis + radius),
            point_t(apex, axis + _KAPPA * radius),
            point_t(apex, axis),
        ),
        curve_to_t(
            point_t(apex, axis - _KAPPA * radius),
            point_t(base - _KAPPA * height, axis - radius),
            point_t(base, axis - radius),
        ),
        close_path_t(),
    )
    return path_t(commands, stroke=edge, fill=body)


def _hexagon_side(geometry, appearance, edge, left, axis, scale) -> list[primitive_t]:
    """External hexagon seen across corners: height e, face edges at ±e/4."""
    head = geometry.head
    assert head.across_corners is not None
    k = head.height.value_mm * scale
    e = head.across_corners.value_mm * scale
    mark = stroke_t(appearance.edge, edge.width * _MARK_WIDTH)
    result: list[primitive_t] = [
        rectangle_t(
            rect_t(left, axis - e / 2.0, k, e),
            stroke=edge,
            fill=fill_t(appearance.body),
        )
    ]
    for offset in (e / 4.0, -e / 4.0):
        result.append(
            line_t(point_t(left, axis + offset), point_t(left + k, axis + offset), mark)
        )
    return result


def end_view(
    geometry: screw_geometry_t,
    appearance: appearance_t,
    edge: stroke_t,
    left: float,
    axis: float,
    scale: float,
) -> list[primitive_t]:
    """Head seen from above, filling a square of the envelope diameter."""
    head = geometry.head
    radius = geometry.envelope_diameter_mm * scale / 2.0
    centre = point_t(left + radius, axis)
    body = fill_t(appearance.body)
    if head.shape is head_shape_t.HEXAGON:
        # Corners up and down, matching the across-corners side view.
        hexagon = _hexagon(centre, radius - edge.width / 2.0, math.pi / 2.0)
        return [path_t(hexagon, stroke=edge, fill=body)]
    result: list[primitive_t] = [
        circle_t(centre, radius - edge.width / 2.0, stroke=edge, fill=body)
    ]
    if head.shape is head_shape_t.HEADLESS:
        # Thread root circle: the end of a headless screw is its threaded body.
        root = geometry.external_minor_diameter.value_mm * scale / 2.0
        result.append(
            circle_t(centre, root, stroke_t(appearance.edge, edge.width * _MARK_WIDTH))
        )
    if head.flange_diameter is not None and head.diameter is not None:
        mark = stroke_t(appearance.edge, edge.width * _MARK_WIDTH)
        result.append(circle_t(centre, head.diameter.value_mm * scale / 2.0, mark))
    drive = geometry.drive
    if drive is not None and drive.kind is drive_t.HEX_SOCKET:
        circumradius = drive.size.value_mm * scale / math.sqrt(3.0)
        result.append(
            path_t(
                _hexagon(centre, circumradius, math.pi / 6.0),
                stroke=edge,
                fill=fill_t(appearance.recess),
            )
        )
    return result


def _hexagon(
    centre: point_t, circumradius: float, start: float
) -> tuple[path_command_t, ...]:
    commands: list[path_command_t] = []
    for index in range(6):
        angle = start + index * math.pi / 3.0
        point = point_t(
            centre.x + circumradius * math.cos(angle),
            centre.y + circumradius * math.sin(angle),
        )
        commands.append(move_to_t(point) if index == 0 else line_to_t(point))
    commands.append(close_path_t())
    return tuple(commands)
