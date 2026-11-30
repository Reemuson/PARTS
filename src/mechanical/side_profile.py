"""Screw and bolt side profile on the right-hand tip datum (§6–§7, §13).

Pure composition from reusable foundations: head profile and head end view
(``heads.py``), threaded and plain shank, chamfered point. The whole assembly is
drawn at one uniform physical scale: nominal 1:2, otherwise the largest
5-point percentage that fits (never rounded up), applied to the whole geometry
and printed as a compact mark (D2, D3). The end view sits immediately left of
the head and is drawn only where the whole
composition fits without reducing the side profile (D10).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from src.core.units import POINTS_PER_MM

from src.drawing.primitives import (
    close_path_t,
    line_t,
    line_to_t,
    move_to_t,
    path_command_t,
    path_t,
    primitive_t,
    rectangle_t,
    text_run_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, fill_t, line_join_t, stroke_t, text_style_t
from src.mechanical import points
from src.mechanical.appearance import appearance_t
from src.mechanical.forms import point_shape_t
from src.mechanical.heads import end_view as _head_end_view
from src.mechanical.heads import side_head
from src.mechanical.resolution import screw_geometry_t
from src.planning.geometry import point_t, rect_t
from src.planning.text_metrics import font_metrics_t

NOMINAL_SCALE = 0.5  # drawn mm per part mm (1:2), subject to visual acceptance
EDGE_WIDTH = 0.3  # pt at layout scale 1
SCALE_STEP_PERCENT = 5  # reductions are whole multiples of this many points
MINIMUM_PERCENT = 10  # below this an illustration is rejected, not drawn
SCALE_MARK_SIZE = 4.5  # pt at layout scale 1
GAP = 2.0  # pt at layout scale 1, between end view / mark and profile
DATUM_CLEARANCE = 0.5  # pt at layout scale 1
# Drawn pitch (pt) at or above which the V profile is drawn; below it the
# thread is simplified to a band with crest lines at a legible spacing.
_PROFILE_PITCH = 0.9
_THREAD_OUTLINE_WIDTH = 0.20  # pt at layout scale 1
_THREAD_INTERNAL_WIDTH = 0.14  # pt at layout scale 1
_MINIMUM_CREST_SPACING = 1.0
_CHAMFER_PITCHES = 1.0
_MARK_WIDTH = 0.7  # cup recess line, fraction of the edge width


@dataclass(frozen=True, slots=True)
class side_profile_t:
    primitives: tuple[primitive_t, ...]
    scale: float  # drawn mm per part mm
    end_view: bool


def compose_screw(
    geometry: screw_geometry_t,
    appearance: appearance_t,
    bounds: rect_t,
    font_name: str,
    metrics: font_metrics_t,
    layout_scale: float = 1.0,
) -> side_profile_t:
    overall = geometry.overall_length_mm
    dk = geometry.envelope_diameter_mm
    clearance = DATUM_CLEARANCE * layout_scale
    gap = GAP * layout_scale
    scale, mark = drawing_scale(
        overall, dk, bounds, font_name, metrics, appearance, layout_scale
    )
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
    end_view = secondary_view_fits(end_box, bounds, mark, layout_scale)
    if end_view:
        primitives.extend(
            _head_end_view(geometry, appearance, edge, end_box.left, axis, scale)
        )
    primitives.extend(
        _shank(geometry, appearance, edge, datum, axis, scale, layout_scale)
    )
    primitives.extend(side_head(geometry, appearance, edge, profile_left, axis, scale))
    if mark is not None:
        primitives.append(mark)
    result = tuple(primitives)
    validate_primitive_bounds(result, bounds)
    return side_profile_t(result, scale / POINTS_PER_MM, end_view)


def drawing_scale(
    extent_mm: float,
    envelope_mm: float,
    bounds: rect_t,
    font_name: str,
    metrics: font_metrics_t,
    appearance: appearance_t,
    layout_scale: float = 1.0,
) -> tuple[float, text_run_t | None]:
    """Uniform scale (pt per part mm) and optional mark for a primary view.

    ``extent_mm`` is the primary view's width along the datum, ``envelope_mm``
    its height. Nominal 1:2 when it fits; otherwise the largest 5-point
    percentage not above the fit, reduced further until the ``NN%`` mark fits
    beside the view at one gap (§14.1). Secondary views never enter the fit.
    """
    clearance = DATUM_CLEARANCE * layout_scale
    gap = GAP * layout_scale
    stroke_allowance = EDGE_WIDTH * layout_scale
    width = bounds.width - clearance - stroke_allowance
    height = bounds.height - stroke_allowance
    nominal = NOMINAL_SCALE * POINTS_PER_MM
    fit = min(width / extent_mm, height / envelope_mm)
    scale = nominal
    mark: text_run_t | None = None
    if fit < nominal - 1e-9:
        mark_size = SCALE_MARK_SIZE * layout_scale

        def mark_fits(percent: int) -> bool:
            text = f"{percent}%"
            mark_width = metrics.text_width(text, font_name, mark_size)
            drawn = percent / 100.0 * POINTS_PER_MM
            return drawn * extent_mm <= width - mark_width - gap

        percent = quantised_percent(fit)
        while percent >= MINIMUM_PERCENT and not mark_fits(percent):
            percent -= SCALE_STEP_PERCENT
        if percent < MINIMUM_PERCENT:
            raise ValueError(
                "fastener illustration does not fit its region at the minimum "
                f"legible scale of {MINIMUM_PERCENT}%"
            )
        scale = percent / 100.0 * POINTS_PER_MM
        mark = _scale_mark(
            f"{percent}%", bounds, font_name, mark_size, metrics, appearance
        )
    return scale, mark


def secondary_view_fits(
    box: rect_t, bounds: rect_t, mark: text_run_t | None, layout_scale: float
) -> bool:
    """A secondary view is drawn only inside the bounds and clear of the mark."""
    stroke_allowance = EDGE_WIDTH * layout_scale
    return box.left >= bounds.left + stroke_allowance / 2.0 and (
        mark is None or not _overlaps(box, mark.bounds, GAP * layout_scale)
    )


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


def quantised_percent(scale: float) -> int:
    """Largest whole multiple of the scale step not above ``scale`` (pt/mm).

    Never rounds upwards; the tolerance only absorbs float noise in an exact
    multiple. Returns 0 when even one step does not fit.
    """
    steps = math.floor(scale / POINTS_PER_MM * 100.0 / SCALE_STEP_PERCENT + 1e-9)
    return steps * SCALE_STEP_PERCENT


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


def _shank(
    geometry, appearance, edge, datum, axis, scale, layout_scale
) -> list[primitive_t]:
    length = geometry.shank_length_mm * scale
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
    tip = _tip_profile(geometry, pitch, threaded, scale)
    crest_end = datum - tip[-1][0]
    profile = uses_detailed_thread(pitch)
    top = _edge(thread_start, crest_end, r, r_minor, pitch, profile)
    # Tip vertices from the thread crest to the tip, then mirrored back.
    approach = [(datum - x, y) for x, y in reversed(tip[:-1])]
    commands: list = [move_to_t(point_t(thread_start, axis + r))]
    commands.extend(line_to_t(point_t(x, axis + y)) for x, y in top[1:])
    commands.extend(line_to_t(point_t(x, axis + y)) for x, y in approach)
    commands.extend(line_to_t(point_t(x, axis - y)) for x, y in reversed(approach))
    commands.extend(line_to_t(point_t(x, axis - y)) for x, y in reversed(top))
    commands.append(close_path_t())
    outline = stroke_t(
        appearance.edge,
        _THREAD_OUTLINE_WIDTH * layout_scale,
        line_join=line_join_t.ROUND,
    )
    result.append(
        path_t(tuple(commands), stroke=outline, fill=fill_t(appearance.thread))
    )
    point = geometry.point
    if point is not None and point.shape is point_shape_t.CUP:
        result.append(_cup_recess(point, appearance, edge, datum, axis, scale))
    mark = stroke_t(appearance.edge, _THREAD_INTERNAL_WIDTH * layout_scale)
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


def _tip_profile(
    geometry: screw_geometry_t, pitch: float, threaded: float, scale: float
) -> tuple[tuple[float, float], ...]:
    """Half-profile ``(x from the tip, radius)`` of the end, drawn units.

    A set screw takes its reusable point profile (``points.py``). Every other
    screw ends in the one-pitch chamfer to the minor radius.
    """
    r = geometry.major_diameter.value_mm * scale / 2.0
    point = geometry.point
    if point is None:
        r_minor = geometry.external_minor_diameter.value_mm * scale / 2.0
        chamfer = min(_CHAMFER_PITCHES * pitch, threaded / 2.0)
        return ((0.0, r_minor), (chamfer, r))
    return tuple((x * scale, radius * scale) for x, radius in point.half_profile_mm)


def _cup_recess(point, appearance, edge, datum, axis, scale) -> primitive_t:
    """Cup point shown as a cutaway recess in the end face."""
    outline = points.cup_recess(point.diameter.value_mm * scale / 2.0)
    commands: list[path_command_t] = [
        move_to_t(point_t(datum - outline[0][0], axis + outline[0][1]))
    ]
    commands.append(line_to_t(point_t(datum - outline[1][0], axis + outline[1][1])))
    commands.append(line_to_t(point_t(datum - outline[0][0], axis - outline[0][1])))
    commands.append(close_path_t())
    return path_t(
        tuple(commands),
        stroke=stroke_t(appearance.edge, edge.width * _MARK_WIDTH),
        fill=fill_t(appearance.recess),
    )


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
