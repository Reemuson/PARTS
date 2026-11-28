"""Horizontal construction for inline leaded semiconductor packages.

Legacy PARTS drew TO-92, TO-126/225, TO-220, TO-218, TO-247, TO-264 and
TO-243 horizontally: optional tab on the left, body, then the leads running
right with each pin caption at its lead end (docs/visual-design.md §6).

Viewing orientation: the standard front view (marked face towards the viewer,
leads down) rotated 90 degrees anticlockwise. Geometry and terminals rotate
together, so front-view terminal order left-to-right becomes bottom-to-top:
topology terminal 1 is the lowest lead. Rotation never reorders pins.

Captions: one column right of the lead ends. Each caption sits on its lead
when the lead pitch already clears the measured caption heights; otherwise
the captions spread symmetrically about the centre line just far enough to
clear, so an odd centre caption stays on the centre lead. No leaders.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.drawing.primitives import circle_t, primitive_t, rounded_rectangle_t
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    prepared_text_t,
)
from src.packages.helpers.annotations import package_plan
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
)
from src.packages.models import resolved_package_instance_t, terminal_id_t
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

# Legacy material palette (docs/visual-design.md §6).
TAB_COLOUR = colour_t(0.82, 0.82, 0.82)
HOLE_FILL = colour_t(1.0, 1.0, 1.0)
HOLE_OUTLINE = stroke_t(colour_t(0.55, 0.55, 0.55), 0.3)

CAPTION_LEAD_GAP = 0.8
CAPTION_MIN_GAP = 0.5
_LEAD_WIDTH_PITCH_FRACTION = 0.3
_MINIMUM_LEAD_WIDTH = 0.6


class side_body_t(Enum):
    MOULDED = "moulded"
    ROUNDED_FACE = "rounded_face"


@dataclass(frozen=True, slots=True)
class side_view_t:
    """Physical dimensions in millimetres, named in front-view terms.

    ``body_width_mm`` runs across the leads (vertical once rotated);
    ``body_length_mm`` and ``tab_length_mm`` run along them (horizontal).
    ``lead_slots`` are 0-based positions on the lead-pitch grid; ``None``
    places one lead per terminal on consecutive slots. A hole is drawn on the
    tab, or on the body when there is no tab.
    """

    body_width_mm: float
    body_length_mm: float
    tab_length_mm: float
    lead_length_mm: float
    lead_pitch_mm: float
    hole_diameter_mm: float | None = None
    tab_width_mm: float | None = None
    lead_slots: tuple[int, ...] | None = None
    body: side_body_t = side_body_t.MOULDED


def compose_leaded_side_view(
    instance: resolved_package_instance_t,
    appearance: body_lead_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    profile: package_visual_profile_t,
    view: side_view_t,
) -> package_primitive_plan_t:
    terminals = instance.topology.terminals
    slots = view.lead_slots or tuple(range(len(terminals)))
    if len(slots) != len(terminals):
        raise ValueError("side-view lead slots do not match package topology")
    captions = _captions_by_terminal(instance, annotation)
    column = max((item.width for item in captions.values()), default=0.0)
    column += CAPTION_LEAD_GAP if captions else 0.0

    slot_span = max(slots) - min(slots)
    across = max(
        view.body_width_mm,
        view.tab_width_mm or 0.0,
        view.lead_pitch_mm * (slot_span + 1),
    )
    along = view.tab_length_mm + view.body_length_mm + view.lead_length_mm
    drawing_bounds = rect_t(
        bounds.left, bounds.bottom, bounds.width - column, bounds.height
    )
    fitted, scale = fit_physical_rect(drawing_bounds, along, across, profile)
    cy = fitted.bottom + fitted.height / 2.0

    tab_w = view.tab_length_mm * scale
    body_w = view.body_length_mm * scale
    body_h = view.body_width_mm * scale
    tab_h = (view.tab_width_mm or view.body_width_mm * 0.9) * scale
    tab = rect_t(fitted.left, cy - tab_h / 2.0, tab_w, tab_h) if tab_w > 0.0 else None
    body = rect_t(fitted.left + tab_w, cy - body_h / 2.0, body_w, body_h)
    lead_left, lead_right = body.right, fitted.right
    pitch = view.lead_pitch_mm * scale
    lead_width = min(
        max(_MINIMUM_LEAD_WIDTH, pitch * _LEAD_WIDTH_PITCH_FRACTION), pitch * 0.6
    )
    centre_slot = (min(slots) + max(slots)) / 2.0
    lead_ys = tuple(cy + (slot - centre_slot) * pitch for slot in slots)

    primitives: list[primitive_t] = [
        filled_rect(
            rect_t(lead_left, y - lead_width / 2.0, lead_right - lead_left, lead_width),
            appearance.lead_colour,
        )
        for y in lead_ys
    ]
    if tab is not None:
        primitives.append(filled_rect(tab, TAB_COLOUR))
    primitives.append(_body(view.body, body, appearance.body_colour))
    if view.hole_diameter_mm:
        host = tab if tab is not None else body
        primitives.append(
            circle_t(
                point_t(host.left + host.width / 2.0, cy),
                view.hole_diameter_mm * scale / 2.0,
                stroke=HOLE_OUTLINE,
                fill=fill_t(HOLE_FILL),
            )
        )
    primitives.extend(
        _caption_column(terminals, captions, lead_ys, lead_right, cy, bounds)
    )
    return package_plan(primitives, bounds)


def caption_centres(
    lead_ys: tuple[float, ...], heights: tuple[float, ...], centre: float
) -> tuple[float, ...]:
    """Return caption centre y positions for ordered leads.

    Captions stay on their leads when every neighbouring pair clears; else
    all spread symmetrically about ``centre`` to the minimum clear pitch.
    """
    if len(lead_ys) != len(heights):
        raise ValueError("caption heights do not match leads")
    if len(lead_ys) < 2:
        return lead_ys
    required = max(heights) + CAPTION_MIN_GAP
    gaps = [b - a for a, b in zip(lead_ys, lead_ys[1:])]
    if min(gaps) >= required - 1e-9:
        return lead_ys
    mid = (len(lead_ys) - 1) / 2.0
    spread_pitch = max(required, max(gaps))
    return tuple(centre + (index - mid) * spread_pitch for index in range(len(lead_ys)))


def _caption_column(terminals, captions, lead_ys, lead_end_x, cy, bounds):
    ordered = [
        (y, captions[terminal.terminal_id])
        for terminal, y in zip(terminals, lead_ys, strict=True)
        if terminal.terminal_id in captions
    ]
    if not ordered:
        return []
    ys = caption_centres(
        tuple(y for y, _ in ordered), tuple(text.height for _, text in ordered), cy
    )
    return [
        centred_prepared_text(
            text, point_t(lead_end_x + CAPTION_LEAD_GAP + text.width / 2.0, y)
        )
        for (_, text), y in zip(ordered, ys, strict=True)
    ]


def _captions_by_terminal(
    instance: resolved_package_instance_t, annotation: package_annotation_t
) -> dict[terminal_id_t, prepared_text_t]:
    ids = {item.terminal_id for item in instance.topology.terminals}
    captions = {
        item.terminal_id: item.prepared_text for item in annotation.terminal_captions
    }
    if set(captions).difference(ids):
        raise ValueError("terminal caption is not in package topology")
    return captions


def _body(shape: side_body_t, body: rect_t, colour: colour_t) -> primitive_t:
    if shape is side_body_t.ROUNDED_FACE:
        return rounded_rectangle_t(
            body, min(body.width, body.height) * 0.22, fill=fill_t(colour)
        )
    return filled_rect(body, colour)
