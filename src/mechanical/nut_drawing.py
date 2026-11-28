"""Nut face view and side profile (docs/mechanical-fasteners.md §15).

The primary illustration is the face view, right-aligned on the shared datum
and scaled by the shared rule (``side_profile.drawing_scale``): nominal 1:2,
otherwise the largest 5-point percentage that fits, with the ``NN%`` mark.
The side profile sits immediately to its left at the same scale and is drawn
only when it fits without reducing the face view.

Reusable foundations: the hexagon outline and prism (``heads.py``) shared with
hexagon heads, one internal threaded bore (ISO 724 D1 with the conventional
three-quarter major-diameter arc), chamfered faces, and one nylon insert
collar. Regular, high and thin nuts differ only in their resolved height.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from src.drawing.primitives import (
    arc_to_t,
    circle_t,
    close_path_t,
    line_to_t,
    move_to_t,
    path_command_t,
    path_t,
    primitive_t,
)
from src.drawing.styles import fill_t, line_join_t, stroke_t
from src.drawing.primitives import validate_primitive_bounds
from src.mechanical.appearance import INSERT_UNSPECIFIED, appearance_t
from src.mechanical.heads import hexagon_path, hexagon_prism_side
from src.mechanical.nuts import nut_geometry_t
from src.mechanical.side_profile import (
    DATUM_CLEARANCE,
    EDGE_WIDTH,
    GAP,
    POINTS_PER_MM,
    drawing_scale,
    secondary_view_fits,
)
from src.planning.geometry import point_t, rect_t
from src.planning.text_metrics import font_metrics_t

_MARK_WIDTH = 0.7  # thin lines (chamfer circle, thread arc), of the edge width
# Below this drawn radial gap (pt) between D1 and D the major-diameter arc is
# omitted: the bore circle alone stands for the internal thread.
_MINIMUM_THREAD_GAP = 0.3
_LIP_SHARE = 0.25  # crimped collar lip: axial cut / collar height


@dataclass(frozen=True, slots=True)
class nut_drawing_t:
    primitives: tuple[primitive_t, ...]
    scale: float  # drawn mm per part mm
    side_view: bool


def compose_nut(
    geometry: nut_geometry_t,
    appearance: appearance_t,
    bounds: rect_t,
    font_name: str,
    metrics: font_metrics_t,
    layout_scale: float = 1.0,
) -> nut_drawing_t:
    # Corners point up and down: the face view is s wide and e high.
    e = geometry.envelope_diameter_mm
    s = geometry.across_flats.value_mm
    scale, mark = drawing_scale(
        s, e, bounds, font_name, metrics, appearance, layout_scale
    )
    datum = bounds.right - DATUM_CLEARANCE * layout_scale
    axis = bounds.bottom + bounds.height / 2.0
    edge = stroke_t(
        appearance.edge, EDGE_WIDTH * layout_scale, line_join=line_join_t.ROUND
    )
    face_left = datum - s * scale
    height = geometry.height.value_mm * scale
    side_box = rect_t(
        face_left - GAP * layout_scale - height,
        axis - e * scale / 2.0,
        height,
        e * scale,
    )
    side_view = secondary_view_fits(side_box, bounds, mark, layout_scale)
    primitives: list[primitive_t] = []
    if side_view:
        primitives.extend(
            side_profile(geometry, appearance, edge, side_box.left, axis, scale)
        )
    primitives.extend(face_view(geometry, appearance, edge, face_left, axis, scale))
    if mark is not None:
        primitives.append(mark)
    result = tuple(primitives)
    validate_primitive_bounds(result, bounds)
    return nut_drawing_t(result, scale / POINTS_PER_MM, side_view)


def face_view(
    geometry: nut_geometry_t,
    appearance: appearance_t,
    edge: stroke_t,
    left: float,
    axis: float,
    scale: float,
) -> list[primitive_t]:
    """The nut seen along its axis, from the insert side when it has one.

    Corners point up and down, matching the across-corners side profile.
    """
    radius = geometry.envelope_diameter_mm * scale / 2.0
    centre = point_t(left + geometry.across_flats.value_mm * scale / 2.0, axis)
    mark = stroke_t(appearance.edge, edge.width * _MARK_WIDTH)
    result: list[primitive_t] = [
        path_t(
            hexagon_path(centre, radius - edge.width / 2.0, math.pi / 2.0),
            stroke=edge,
            fill=fill_t(appearance.body),
        )
    ]
    insert = geometry.insert
    minor = geometry.internal_minor_diameter.value_mm * scale / 2.0
    if insert is None:
        # Chamfered face: the bearing circle, then the threaded bore.
        result.append(
            circle_t(centre, geometry.bearing_diameter.value_mm * scale / 2.0, mark)
        )
        result.extend(
            threaded_bore(
                centre,
                minor,
                geometry.major_diameter.value_mm * scale / 2.0,
                appearance,
                edge,
                mark,
            )
        )
        return result
    # Insert side: metal collar with its crimped lip, then the nylon ring,
    # which covers the thread, and the insert bore (drawn at D1).
    result.append(
        circle_t(
            centre,
            insert.collar_diameter_mm * scale / 2.0,
            mark,
            fill_t(appearance.body),
        )
    )
    result.append(
        circle_t(
            centre,
            insert.ring_diameter_mm * scale / 2.0,
            mark,
            fill_t(INSERT_UNSPECIFIED),
        )
    )
    result.append(circle_t(centre, minor, edge, fill_t(appearance.recess)))
    return result


def threaded_bore(
    centre: point_t,
    minor_radius: float,
    major_radius: float,
    appearance: appearance_t,
    edge: stroke_t,
    mark: stroke_t,
) -> list[primitive_t]:
    """Internal thread end view: the D1 bore and a thin three-quarter arc at
    D (conventional representation), simplified to the bore when the two
    would not separate legibly."""
    result: list[primitive_t] = [
        circle_t(centre, minor_radius, edge, fill_t(appearance.recess))
    ]
    if major_radius - minor_radius < _MINIMUM_THREAD_GAP:
        return result
    box = rect_t(
        centre.x - major_radius,
        centre.y - major_radius,
        2.0 * major_radius,
        2.0 * major_radius,
    )
    # The open quarter faces up and to the right, by convention.
    start = math.radians(90.0)
    commands: tuple[path_command_t, ...] = (
        move_to_t(
            point_t(
                centre.x + major_radius * math.cos(start),
                centre.y + major_radius * math.sin(start),
            )
        ),
        arc_to_t(box, 90.0, 270.0),
    )
    result.append(path_t(commands, stroke=mark))
    return result


def side_profile(
    geometry: nut_geometry_t,
    appearance: appearance_t,
    edge: stroke_t,
    left: float,
    axis: float,
    scale: float,
) -> list[primitive_t]:
    """Across-corners side profile: bearing face on the left.

    A plain nut is chamfered on both faces. An insert nut is chamfered on the
    bearing face only, with the insert collar to the right (towards the face
    view, which shows the insert side).
    """
    e = geometry.envelope_diameter_mm * scale
    chamfer = max(
        (geometry.envelope_diameter_mm - geometry.bearing_diameter.value_mm)
        * scale
        / 2.0,
        0.0,
    )
    body = fill_t(appearance.body)
    mark = stroke_t(appearance.edge, edge.width * _MARK_WIDTH)
    hexagon = geometry.hexagon_height_mm * scale
    insert = geometry.insert
    result = hexagon_prism_side(
        left,
        hexagon,
        e,
        axis,
        edge,
        body,
        mark,
        chamfer,
        chamfer_right=insert is None,
    )
    if insert is None:
        return result
    collar_left = left + hexagon
    length = insert.height.value_mm * scale
    radius = insert.collar_diameter_mm * scale / 2.0
    lip = min(_LIP_SHARE * length, radius / 2.0)
    right = collar_left + length
    vertices = (
        (collar_left, axis + radius),
        (right - lip, axis + radius),
        (right, axis + radius - lip),
        (right, axis - radius + lip),
        (right - lip, axis - radius),
        (collar_left, axis - radius),
    )
    commands: list[path_command_t] = [move_to_t(point_t(*vertices[0]))]
    commands.extend(line_to_t(point_t(*vertex)) for vertex in vertices[1:])
    commands.append(close_path_t())
    result.append(path_t(tuple(commands), stroke=edge, fill=body))
    return result


__all__ = ("compose_nut", "face_view", "nut_drawing_t", "side_profile")
