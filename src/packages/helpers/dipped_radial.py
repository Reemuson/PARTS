"""Dipped radial capacitors with formed leads (legacy construction).

Shared by the ceramic disc (``DISC``), the rectangular dipped monolithic THT
ceramic (``BLOCK``, catalogue ``CAP-BEAD``) and the dipped tantalum (``DROP``,
catalogue ``CAP-TANTALUM``), whose body narrows to straight leads and carries a
``+`` beside the positive lead when it is known. Front view, leads down:

* the body carries a 1 pt rim in its ink colour;
* each lead leaves the body bottom near the centre, bends 45 degrees out (or
  in) to the lead pitch, then runs straight down; the upper half of each bend
  carries a coating sleeve in the ink colour;
* a body marking is fitted to the centre of the body. The family owns
  external placement for markings that become too small.
* a calculated reference code follows the same placement rules.

See docs/visual-design.md §6–7. This is a physical package form, not a
statement about multilayer construction.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from math import hypot

from src.packages.materials import TIN_LEAD
from src.drawing.primitives import (
    circle_t,
    close_path_t,
    curve_to_t,
    line_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
    rounded_rectangle_t,
)
from src.drawing.styles import colour_t, fill_t, line_cap_t, stroke_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    prepared_text_t,
)
from src.packages.helpers.annotations import (
    append_lead_caption_row,
    caption_row_height,
    package_plan,
)
from src.packages.helpers.placement import centred_prepared_text, scaled_to_fit
from src.packages.models import resolved_package_instance_t
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

LEAD_COLOUR = TIN_LEAD
RIM_WIDTH = 1.0
_PADDING = 0.6
# Lead strokes end at the bottom; leave room for their half-width.
_BOTTOM_PADDING = 1.4
_STRAIGHT_LEAD_BODY_FRACTION = 0.24
# A dipped block's long legs take spare height, up to this multiple of the body.
_BLOCK_LONG_LEG_BODY_FRACTION = 1.2
_DISC_EXIT = 0.28
_BLOCK_EXIT = 0.55
_BLOCK_CORNER = 0.18
# Width of the lead end of a drop, as a fraction of its largest width.
_DROP_FOOT = 0.62
_QUARTER_CIRCLE = 0.5523
_SLEEVE_WIDTH = 1.25
_MIN_LEAD_WIDTH = 0.8
_CALCULATED_INK = fill_t(colour_t(0.25, 0.25, 0.25))


class dipped_body_t(Enum):
    DISC = "disc"
    BLOCK = "block"
    DROP = "drop"


def compose_dipped_radial(
    instance: resolved_package_instance_t,
    appearance: body_lead_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    profile: package_visual_profile_t,
    *,
    body: dipped_body_t,
    body_width_mm: float,
    body_height_mm: float,
    lead_pitch_mm: float,
    lead_diameter_mm: float,
) -> package_primitive_plan_t:
    if len(instance.topology.terminals) != 2:
        raise ValueError("dipped radial composer requires two terminals")
    ink = appearance.outline_colour or appearance.body_colour
    base = caption_row_height(annotation)
    layout = _layout(
        bounds,
        base,
        profile,
        body,
        body_width_mm,
        body_height_mm,
        lead_pitch_mm,
    )
    scale = layout.scale
    lead_width = max(_MIN_LEAD_WIDTH, lead_diameter_mm * scale)
    primitives: list[primitive_t] = []
    lead_ends: list[point_t] = []
    overlap = layout.body.height * (0.05 if body is dipped_body_t.DISC else 0.12)
    for side in (-1.0, 1.0):
        exit_point = point_t(layout.cx + side * layout.exit_dx, layout.body.bottom)
        foot_x = layout.cx + side * layout.half_pitch
        bend = point_t(foot_x, exit_point.y - abs(foot_x - exit_point.x))
        end = point_t(foot_x, layout.lead_bottom)
        lead_ends.append(end)
        primitives.append(
            path_t(
                (move_to_t(exit_point), line_to_t(bend), line_to_t(end)),
                stroke=stroke_t(LEAD_COLOUR, lead_width),
            )
        )
        primitives.extend(_sleeve(exit_point, bend, lead_width, ink, overlap))
    primitives.append(_body(body, layout.body, appearance.body_colour, ink))
    if body is dipped_body_t.DROP:
        primitives.extend(_positive_mark(instance, annotation, layout.body))
    if annotation.body_marking is not None:
        marking = _on_body_marking(annotation.body_marking, layout.body, body)
        if annotation.calculated_body_marking:
            marking = replace(
                marking, style=replace(marking.style, fill=_CALCULATED_INK)
            )
        primitives.append(centred_prepared_text(marking, layout.body_centre))
    append_lead_caption_row(
        primitives,
        instance,
        annotation,
        tuple(lead_ends),
        bounds,
    )
    return package_plan(primitives, bounds)


@dataclass(frozen=True, slots=True)
class _layout_t:
    body: rect_t
    body_centre: point_t
    cx: float
    exit_dx: float
    half_pitch: float
    lead_bottom: float
    scale: float


def _layout(
    bounds: rect_t,
    reserve: float,
    profile: package_visual_profile_t,
    body: dipped_body_t,
    width_mm: float,
    height_mm: float,
    pitch_mm: float,
) -> _layout_t:
    exit_mm = (_DISC_EXIT if body is dipped_body_t.DISC else _BLOCK_EXIT) * (
        width_mm / 2.0
    )
    if body is dipped_body_t.DROP:
        # Straight leads where the narrow end is wide enough for the pitch.
        exit_mm = min(pitch_mm / 2.0, exit_mm)
    kink_mm = abs(pitch_mm / 2.0 - exit_mm)
    straight_mm = height_mm * _STRAIGHT_LEAD_BODY_FRACTION
    total_w = max(width_mm, pitch_mm + 1.0)
    total_h = height_mm + kink_mm + straight_mm
    available = rect_t(
        bounds.left + _PADDING,
        bounds.bottom + reserve + _BOTTOM_PADDING,
        bounds.width - 2.0 * _PADDING,
        bounds.height - reserve - _PADDING - _BOTTOM_PADDING,
    )
    if available.width <= 0.0 or available.height <= 0.0:
        raise ValueError("dipped radial bounds are too small")
    scale = min(
        float(profile.nominal_points_per_mm) * float(profile.maximum_fit_scale),
        available.width / total_w,
        available.height / total_h,
    )
    if body is not dipped_body_t.DISC:
        # Lengthen the legs into spare height: body scale and pitch are kept.
        longest_mm = height_mm * _BLOCK_LONG_LEG_BODY_FRACTION
        spare_mm = available.height / scale - total_h
        straight_mm += max(0.0, min(spare_mm, longest_mm - straight_mm))
        total_h = height_mm + kink_mm + straight_mm
    cx = available.left + available.width / 2.0
    drawn_h = total_h * scale
    bottom = available.bottom + (available.height - drawn_h) / 2.0
    body_rect = rect_t(
        cx - width_mm * scale / 2.0,
        bottom + (kink_mm + straight_mm) * scale,
        width_mm * scale,
        height_mm * scale,
    )
    return _layout_t(
        body=body_rect,
        body_centre=point_t(cx, body_rect.bottom + body_rect.height / 2.0),
        cx=cx,
        exit_dx=exit_mm * scale,
        half_pitch=pitch_mm * scale / 2.0,
        lead_bottom=bottom,
        scale=scale,
    )


def _marking_box(box: rect_t, body: dipped_body_t) -> tuple[float, float]:
    if body is dipped_body_t.DISC:
        # Legacy disc marking: up to 0.75 r tall, inside the circle.
        radius = min(box.width, box.height) / 2.0
        return radius * 1.7, radius * 0.75
    return box.width * 0.85, box.height * 0.6


def _on_body_marking(
    marking: prepared_text_t, box: rect_t, body: dipped_body_t
) -> prepared_text_t:
    width, height = _marking_box(box, body)
    return scaled_to_fit(marking, width, height)


def _sleeve(
    exit_point: point_t,
    bend: point_t,
    lead_width: float,
    ink: colour_t,
    overlap: float,
) -> list[primitive_t]:
    """Coating run-down over the upper half of the bend (legacy sleeve)."""
    dx, dy = bend.x - exit_point.x, bend.y - exit_point.y
    length = hypot(dx, dy)
    if length <= 1e-9:
        return []
    ux, uy = dx / length, dy / length
    start = point_t(exit_point.x - ux * overlap, exit_point.y - uy * overlap)
    stop = point_t(exit_point.x + ux * length * 0.5, exit_point.y + uy * length * 0.5)
    return [
        line_t(
            start,
            stop,
            stroke_t(ink, lead_width * _SLEEVE_WIDTH, line_cap=line_cap_t.ROUND),
        )
    ]


def _body(
    body: dipped_body_t, box: rect_t, colour: colour_t, ink: colour_t
) -> primitive_t:
    rim = stroke_t(ink, RIM_WIDTH)
    if body is dipped_body_t.DISC:
        return circle_t(
            point_t(box.left + box.width / 2.0, box.bottom + box.height / 2.0),
            min(box.width, box.height) / 2.0,
            stroke=rim,
            fill=fill_t(colour),
        )
    if body is dipped_body_t.DROP:
        return _drop(box, rim, fill_t(colour))
    return rounded_rectangle_t(
        box, min(box.width, box.height) * _BLOCK_CORNER, stroke=rim, fill=fill_t(colour)
    )


def _drop(box: rect_t, rim: stroke_t, fill: fill_t) -> path_t:
    """Round head narrowing to the lead end (illustrative dipped profile)."""
    cx, right, top = box.left + box.width / 2.0, box.right, box.bottom + box.height
    foot = box.width * _DROP_FOOT / 2.0
    shoulder = top - box.width / 2.0
    lift = box.width / 2.0 * _QUARTER_CIRCLE
    waist = box.bottom + (shoulder - box.bottom) * 0.45

    def curve(*values: tuple[float, float]) -> curve_to_t:
        return curve_to_t(*(point_t(*value) for value in values))

    return path_t(
        (
            move_to_t(point_t(cx - foot, box.bottom)),
            line_to_t(point_t(cx + foot, box.bottom)),
            curve((cx + foot * 1.15, box.bottom), (right, waist), (right, shoulder)),
            curve((right, shoulder + lift), (cx + lift, top), (cx, top)),
            curve((cx - lift, top), (box.left, shoulder + lift), (box.left, shoulder)),
            curve(
                (box.left, waist),
                (cx - foot * 1.15, box.bottom),
                (cx - foot, box.bottom),
            ),
            close_path_t(),
        ),
        stroke=rim,
        fill=fill,
    )


def _positive_mark(
    instance: resolved_package_instance_t, annotation: package_annotation_t, box: rect_t
) -> list[primitive_t]:
    band = annotation.polarity_band
    if band is None:
        return []
    ids = tuple(item.terminal_id for item in instance.topology.terminals)
    if band.terminal_id not in ids:
        raise ValueError("polarity band terminal is not in package topology")
    side = -1.0 if ids.index(band.terminal_id) == 0 else 1.0
    x = box.left + box.width / 2.0 + side * box.width * 0.17
    y = box.bottom + box.height * 0.32
    half = box.width * 0.13
    stroke = stroke_t(band.colour, max(0.5, box.width * 0.07))
    return [
        line_t(point_t(x - half, y), point_t(x + half, y), stroke),
        line_t(point_t(x, y - half), point_t(x, y + half), stroke),
    ]
