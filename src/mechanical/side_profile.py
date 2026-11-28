"""Socket cap screw side profile on the right-hand tip datum (§6–§7).

Pure composition from reusable foundations: head profile, threaded and plain
shank, chamfered point, optional hex-socket end view. The whole assembly is
drawn at one uniform physical scale: nominal 1:2, reduced uniformly when the
envelope does not fit, with a compact percentage mark (D2, D3). The end view
sits immediately left of the head and is drawn only where the whole
composition fits without reducing the side profile (D10).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from src.drawing.primitives import (
    close_path_t,
    circle_t,
    line_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, fill_t, line_join_t, stroke_t, text_style_t
from src.mechanical.appearance import appearance_t
from src.mechanical.resolution import socket_cap_geometry_t
from src.planning.geometry import point_t, rect_t
from src.planning.text_metrics import font_metrics_t

POINTS_PER_MM = 72.0 / 25.4
NOMINAL_SCALE = 0.5  # drawn mm per part mm (1:2), subject to visual acceptance
EDGE_WIDTH = 0.3  # pt at layout scale 1
SCALE_MARK_SIZE = 4.5  # pt at layout scale 1
_GAP = 2.0  # pt at layout scale 1, between end view / mark and profile
_DATUM_CLEARANCE = 0.5  # pt at layout scale 1
# Drawn pitch (pt) at or above which the V profile is drawn; below it the
# thread is simplified to a band with crest lines at a legible spacing.
_PROFILE_PITCH = 1.2
_MINIMUM_CREST_SPACING = 1.0
_CHAMFER_PITCHES = 1.0
_HEAD_EDGE_RADIUS = 0.08  # fraction of head height


@dataclass(frozen=True, slots=True)
class side_profile_t:
    primitives: tuple[primitive_t, ...]
    scale: float  # drawn mm per part mm
    end_view: bool


def compose_socket_cap(
    geometry: socket_cap_geometry_t,
    appearance: appearance_t,
    bounds: rect_t,
    font_name: str,
    metrics: font_metrics_t,
    layout_scale: float = 1.0,
) -> side_profile_t:
    length = geometry.length.value_mm
    dk = geometry.head_diameter.value_mm
    k = geometry.head_height.value_mm
    overall = length + k
    clearance = _DATUM_CLEARANCE * layout_scale
    gap = _GAP * layout_scale
    stroke_allowance = EDGE_WIDTH * layout_scale
    width = bounds.width - clearance - stroke_allowance
    height = bounds.height - stroke_allowance
    nominal = NOMINAL_SCALE * POINTS_PER_MM
    scale = min(nominal, width / overall, height / dk)
    mark: text_run_t | None = None
    if scale < nominal - 1e-9:
        mark_size = SCALE_MARK_SIZE * layout_scale
        text = f"{_percent(scale)}%"
        mark_width = metrics.text_width(text, font_name, mark_size)
        scale = min(width / overall, height / dk)
        scale = min(scale, (width - mark_width - gap) / overall)
        if scale <= 0.0:
            raise ValueError("fastener illustration does not fit its region")
        text = f"{_percent(scale)}%"
        mark = _scale_mark(text, bounds, font_name, mark_size, metrics, appearance)
    datum = bounds.right - clearance
    axis = bounds.bottom + bounds.height / 2.0
    edge = stroke_t(
        appearance.edge, EDGE_WIDTH * layout_scale, line_join=line_join_t.ROUND
    )
    primitives: list[primitive_t] = []
    profile_left = datum - overall * scale
    # The end view sits immediately left of the head at one consistent gap and
    # is added only when the whole composition already fits: the primary view
    # is never reduced for it, and the scale mark and clearances are kept.
    end_box = rect_t(
        profile_left - gap - dk * scale, axis - dk * scale / 2.0, dk * scale, dk * scale
    )
    end_view = end_box.left >= bounds.left + stroke_allowance / 2.0 and (
        mark is None or not _overlaps(end_box, mark.bounds, gap)
    )
    if end_view:
        primitives.extend(
            _end_view(geometry, appearance, edge, end_box.left, axis, scale)
        )
    primitives.extend(_shank(geometry, appearance, edge, datum, axis, scale))
    primitives.extend(_head(geometry, appearance, edge, profile_left, axis, scale))
    if mark is not None:
        primitives.append(mark)
    result = tuple(primitives)
    validate_primitive_bounds(result, bounds)
    return side_profile_t(result, scale / POINTS_PER_MM, end_view)


def _overlaps(box: rect_t, other: rect_t, margin: float) -> bool:
    """Whether the boxes come within ``margin`` of each other."""
    return not (
        box.right + margin <= other.left
        or other.right + margin <= box.left
        or box.top + margin <= other.bottom
        or other.top + margin <= box.bottom
    )


def uses_detailed_thread(drawn_pitch_pt: float) -> bool:
    """V thread profile at or above the legible drawn pitch, else simplified."""
    return drawn_pitch_pt >= _PROFILE_PITCH


def _percent(scale: float) -> int:
    return max(1, math.floor(scale / POINTS_PER_MM * 100.0))


def _scale_mark(text, bounds, font, size, metrics, appearance) -> text_run_t:
    ascent, descent = metrics.ascent_descent(font, size)
    width = metrics.text_width(text, font, size)
    origin = point_t(bounds.left, bounds.bottom - descent)
    return text_run_t(
        text,
        origin,
        rect_t(bounds.left, bounds.bottom, width, ascent - descent),
        text_style_t(font, size, fill_t(colour_t(0.0, 0.0, 0.0))),
    )


def _head(geometry, appearance, edge, left, axis, scale) -> list[primitive_t]:
    dk = geometry.head_diameter.value_mm * scale
    k = geometry.head_height.value_mm * scale
    body = rect_t(left, axis - dk / 2.0, k, dk)
    radius = min(_HEAD_EDGE_RADIUS * k * 4.0, k / 2.0, dk / 2.0) * 0.5
    head = rounded_rectangle_t(body, radius, stroke=edge, fill=fill_t(appearance.body))
    return [head]


def _shank(geometry, appearance, edge, datum, axis, scale) -> list[primitive_t]:
    length = geometry.length.value_mm * scale
    r = geometry.major_diameter.value_mm * scale / 2.0
    r_minor = geometry.external_minor_diameter.value_mm * scale / 2.0
    pitch = geometry.pitch.value_mm * scale
    threaded = min(geometry.threaded_length.value_mm * scale, length)
    start = datum - length
    thread_start = datum - threaded
    result: list[primitive_t] = []
    if thread_start - start > 1e-6:
        result.append(
            rectangle_t(
                rect_t(start, axis - r, thread_start - start, 2.0 * r),
                stroke=edge,
                fill=fill_t(appearance.body),
            )
        )
    chamfer = min(_CHAMFER_PITCHES * pitch, threaded / 2.0)
    crest_end = datum - chamfer
    profile = uses_detailed_thread(pitch)
    top = _edge(thread_start, crest_end, r, r_minor, pitch, profile)
    commands: list = [move_to_t(point_t(thread_start, axis + r))]
    commands.extend(line_to_t(point_t(x, axis + y)) for x, y in top[1:])
    commands.append(line_to_t(point_t(datum, axis + r_minor)))
    commands.append(line_to_t(point_t(datum, axis - r_minor)))
    commands.extend(line_to_t(point_t(x, axis - y)) for x, y in reversed(top))
    commands.append(close_path_t())
    result.append(path_t(tuple(commands), stroke=edge, fill=fill_t(appearance.thread)))
    mark = stroke_t(appearance.edge, edge.width * 0.7)
    spacing = pitch if profile else pitch * math.ceil(_MINIMUM_CREST_SPACING / pitch)
    if not profile:
        # Simplified thread: conventional minor-diameter lines.
        result.append(
            line_t(
                point_t(thread_start, axis + r_minor),
                point_t(crest_end, axis + r_minor),
                mark,
            )
        )
        result.append(
            line_t(
                point_t(thread_start, axis - r_minor),
                point_t(crest_end, axis - r_minor),
                mark,
            )
        )
    # Slanted crest lines (half-pitch lead across the diameter).
    x = crest_end - spacing
    while x - spacing / 2.0 > thread_start + 1e-6:
        result.append(
            line_t(point_t(x - pitch / 2.0, axis + r), point_t(x, axis - r), mark)
        )
        x -= spacing
    return result


def _edge(left, right, r, r_minor, pitch, profile) -> list[tuple[float, float]]:
    """Upper silhouette from left to right: straight, or V crests and roots."""
    if not profile:
        return [(left, r), (right, r)]
    points = [(left, r)]
    x = left
    while x + pitch <= right + 1e-9:
        points.append((x + pitch / 2.0, r_minor + (r - r_minor) * 0.25))
        points.append((x + pitch, r))
        x += pitch
    if right - x > 1e-9:
        points.append((right, r))
    return points


def _end_view(geometry, appearance, edge, left, axis, scale) -> list[primitive_t]:
    radius = geometry.head_diameter.value_mm * scale / 2.0
    centre = point_t(left + radius, axis)
    circumradius = geometry.socket_size.value_mm * scale / math.sqrt(3.0)
    commands: list = []
    for index in range(6):
        angle = math.pi / 6.0 + index * math.pi / 3.0
        point = point_t(
            centre.x + circumradius * math.cos(angle),
            centre.y + circumradius * math.sin(angle),
        )
        commands.append(move_to_t(point) if index == 0 else line_to_t(point))
    commands.append(close_path_t())
    return [
        circle_t(
            centre, radius - edge.width / 2.0, stroke=edge, fill=fill_t(appearance.body)
        ),
        path_t(tuple(commands), stroke=edge, fill=fill_t(appearance.recess)),
    ]
