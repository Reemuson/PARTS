"""Dipped radial ceramic capacitors with formed leads (legacy construction).

Shared by the ceramic disc (``DISC``) and the rectangular dipped monolithic
THT ceramic (``BLOCK``, catalogue ``CAP-BEAD``). Front view, leads down:

* the body carries a 1 pt rim in its ink colour;
* each lead leaves the body bottom near the centre, bends 45 degrees out (or
  in) to the lead pitch, then runs straight down; the upper half of each bend
  carries a coating sleeve in the ink colour;
* a body marking (ink chosen by the family for contrast) is centred on the
  body when it stays legible at ``MIN_MARKING_SIZE``; otherwise it moves
  below the leads at its prepared size;
* a calculated reference code (``annotation.reference_label`` set) is drawn
  the same way, and the ``REF.`` label always sits outside the body below the
  leads, beside the code when the code itself falls back outside.

See docs/visual-design.md §6–7. This is a physical package form, not a
statement about multilayer construction.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import hypot

from src.packages.materials import TIN_LEAD
from src.drawing.primitives import (
    circle_t,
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
MIN_MARKING_SIZE = 3.0
MARKING_GAP = 1.0
_PADDING = 0.6
# Lead strokes end at the bottom; leave room for their half-width.
_BOTTOM_PADDING = 1.4
_STRAIGHT_LEAD_BODY_FRACTION = 0.1
_DISC_EXIT = 0.28
_BLOCK_EXIT = 0.55
_BLOCK_CORNER = 0.18
_SLEEVE_WIDTH = 1.25
_MIN_LEAD_WIDTH = 0.8


class dipped_body_t(Enum):
    DISC = "disc"
    BLOCK = "block"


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
    reference = annotation.reference_label
    base = caption_row_height(annotation)
    reserve = base
    side = reference.width + MARKING_GAP if reference is not None else 0.0
    layout = _layout(
        bounds,
        reserve,
        profile,
        body,
        body_width_mm,
        body_height_mm,
        lead_pitch_mm,
        side,
    )
    marking = annotation.body_marking
    on_body = marking is not None and _fits_on_body(marking, layout.body, body)
    if marking is not None and not on_body:
        row_height = (
            marking.height
            if reference is None
            else max(marking.height, reference.height)
        )
        reserve = base + row_height + MARKING_GAP
        layout = _layout(
            bounds, reserve, profile, body, body_width_mm, body_height_mm, lead_pitch_mm
        )
    scale = layout.scale
    lead_width = max(_MIN_LEAD_WIDTH, lead_diameter_mm * scale)
    primitives: list[primitive_t] = []
    lead_ends: list[point_t] = []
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
        primitives.extend(_sleeve(exit_point, bend, lead_width, ink, layout))
    primitives.append(_body(body, layout.body, appearance.body_colour, ink))
    if marking is not None:
        if on_body:
            primitives.append(
                centred_prepared_text(
                    _on_body_marking(marking, layout.body, body), layout.body_centre
                )
            )
            if reference is not None:
                # REF. sits outside the body, beside it at mid-height.
                primitives.append(
                    centred_prepared_text(
                        reference,
                        point_t(
                            layout.body.right + MARKING_GAP + reference.width / 2.0,
                            layout.body_centre.y,
                        ),
                    )
                )
        else:
            row = (marking,) if reference is None else (reference, marking)
            primitives.extend(
                _text_row(row, layout.cx, bounds.bottom + base + MARKING_GAP / 2.0)
            )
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
    side: float = 0.0,
) -> _layout_t:
    exit_mm = (_DISC_EXIT if body is dipped_body_t.DISC else _BLOCK_EXIT) * (
        width_mm / 2.0
    )
    kink_mm = abs(pitch_mm / 2.0 - exit_mm)
    straight_mm = height_mm * _STRAIGHT_LEAD_BODY_FRACTION
    total_w = max(width_mm, pitch_mm + 1.0)
    total_h = height_mm + kink_mm + straight_mm
    available = rect_t(
        bounds.left + _PADDING,
        bounds.bottom + reserve + _BOTTOM_PADDING,
        bounds.width - 2.0 * _PADDING - side,
        bounds.height - reserve - _PADDING - _BOTTOM_PADDING,
    )
    if available.width <= 0.0 or available.height <= 0.0:
        raise ValueError("dipped radial bounds are too small")
    scale = min(
        float(profile.nominal_points_per_mm) * float(profile.maximum_fit_scale),
        available.width / total_w,
        available.height / total_h,
    )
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


def _fits_on_body(marking: prepared_text_t, box: rect_t, body: dipped_body_t) -> bool:
    return _on_body_marking(marking, box, body).style.font_size >= MIN_MARKING_SIZE


def _sleeve(
    exit_point: point_t,
    bend: point_t,
    lead_width: float,
    ink: colour_t,
    layout: _layout_t,
) -> list[primitive_t]:
    """Coating run-down over the upper half of the bend (legacy sleeve)."""
    dx, dy = bend.x - exit_point.x, bend.y - exit_point.y
    length = hypot(dx, dy)
    if length <= 1e-9:
        return []
    ux, uy = dx / length, dy / length
    overlap = min(layout.body.width, layout.body.height) * 0.05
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
    return rounded_rectangle_t(
        box, min(box.width, box.height) * _BLOCK_CORNER, stroke=rim, fill=fill_t(colour)
    )


def _text_row(
    texts: tuple[prepared_text_t, ...], centre_x: float, bottom: float
) -> list[primitive_t]:
    """Centre prepared texts side by side on one row, aligned on centres."""
    width = sum(item.width for item in texts) + MARKING_GAP * (len(texts) - 1)
    height = max(item.height for item in texts)
    left = centre_x - width / 2.0
    result: list[primitive_t] = []
    for item in texts:
        result.append(
            centred_prepared_text(
                item, point_t(left + item.width / 2.0, bottom + height / 2.0)
            )
        )
        left += item.width + MARKING_GAP
    return result
