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

from math import cos, pi, sin

from src.drawing.primitives import (
    circle_t,
    close_path_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
    rounded_rectangle_t,
)
from src.packages.materials import HOLE, MOULD_RECESS, TAB_METAL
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
from src.packages.models import (
    lead_form_t,
    resolved_package_instance_t,
    terminal_id_t,
)
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

# Legacy material palette (docs/visual-design.md §6).
TAB_COLOUR = TAB_METAL
HOLE_FILL = HOLE
HOLE_OUTLINE = stroke_t(colour_t(0.55, 0.55, 0.55), 0.3)

CAPTION_LEAD_GAP = 0.8
CAPTION_MIN_GAP = 0.5
_LEAD_WIDTH_PITCH_FRACTION = 0.3
_MINIMUM_LEAD_WIDTH = 0.6
_MAXIMUM_SHOULDER_PITCH_FRACTION = 0.75
_HOLE_BOSS_SCALE = 1.5
_ARC_STEPS = 12


class side_body_t(Enum):
    MOULDED = "moulded"
    ROUNDED_FACE = "rounded_face"


class recess_shape_t(Enum):
    NOTCH = "notch"
    SCALLOP = "scallop"


@dataclass(frozen=True, slots=True)
class edge_recess_t:
    """A moulding recess on both long body edges at one station.

    ``station_mm`` is measured along the leads from the body's top (the edge
    opposite the leads); ``width_mm`` along the edge; ``depth_mm`` inward.
    """

    shape: recess_shape_t
    station_mm: float
    width_mm: float
    depth_mm: float


@dataclass(frozen=True, slots=True)
class side_lead_t:
    """Lead outline in millimetres: tip width and optional shoulder."""

    tip_width_mm: float
    shoulder_width_mm: float | None = None
    shoulder_length_mm: float | None = None


@dataclass(frozen=True, slots=True)
class side_view_t:
    """Physical dimensions in millimetres, named in front-view terms.

    ``body_width_mm`` runs across the leads (vertical once rotated);
    ``body_length_mm`` and ``tab_length_mm`` run along them (horizontal).
    ``lead_slots`` are 0-based positions on the lead-pitch grid; ``None``
    places one lead per terminal on consecutive slots. ``stub_slots`` are cut
    leads (shoulder only, no terminal). A hole is drawn on the tab, or on the
    body when there is no tab, ``hole_offset_mm`` from that host's top edge
    (``None`` centres it).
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
    hole_offset_mm: float | None = None
    hole_boss: bool = False
    tab_chamfer_mm: float | None = None
    recess: edge_recess_t | None = None
    lead: side_lead_t | None = None
    stub_slots: tuple[int, ...] = ()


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

    all_slots = (*slots, *view.stub_slots)
    slot_span = max(all_slots) - min(all_slots)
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
    pitch = view.lead_pitch_mm * scale
    centre_slot = (min(all_slots) + max(all_slots)) / 2.0
    lead_ys = tuple(cy + (slot - centre_slot) * pitch for slot in slots)
    stub_ys = tuple(cy + (slot - centre_slot) * pitch for slot in view.stub_slots)

    primitives: list[primitive_t] = []
    for y in lead_ys:
        primitives.extend(
            _lead(view, scale, pitch, body.right, fitted.right, y, appearance)
        )
    for y in stub_ys:
        primitives.extend(
            _lead(
                view, scale, pitch, body.right, fitted.right, y, appearance, stub=True
            )
        )
    if tab is not None:
        primitives.append(_tab(tab, (view.tab_chamfer_mm or 0.0) * scale))
    primitives.append(_body(view.body, body, appearance.body_colour))
    if view.recess is not None:
        primitives.extend(_recesses(view.recess, body, scale))
    if view.hole_diameter_mm:
        host = tab if tab is not None else body
        radius = view.hole_diameter_mm * scale / 2.0
        hole_x = (
            host.left + host.width / 2.0
            if view.hole_offset_mm is None
            else host.left + view.hole_offset_mm * scale
        )
        if view.hole_boss:
            primitives.append(
                circle_t(
                    point_t(hole_x, cy),
                    radius * _HOLE_BOSS_SCALE,
                    fill=fill_t(MOULD_RECESS),
                )
            )
        primitives.append(
            circle_t(
                point_t(hole_x, cy),
                radius,
                stroke=HOLE_OUTLINE,
                fill=fill_t(HOLE_FILL),
            )
        )
    primitives.extend(
        _caption_column(terminals, captions, lead_ys, fitted.right, cy, bounds)
    )
    return package_plan(primitives, bounds)


def _lead(
    view: side_view_t,
    scale: float,
    pitch: float,
    left: float,
    right: float,
    y: float,
    appearance: body_lead_appearance_t,
    *,
    stub: bool = False,
) -> list[primitive_t]:
    """A lead as a wider shoulder at the body and a narrower tip."""
    if view.lead is None:
        width = min(
            max(_MINIMUM_LEAD_WIDTH, pitch * _LEAD_WIDTH_PITCH_FRACTION), pitch * 0.6
        )
        shoulder_width, shoulder_length = width, 0.0
    else:
        width = max(_MINIMUM_LEAD_WIDTH, view.lead.tip_width_mm * scale)
        shoulder_width = max(width, (view.lead.shoulder_width_mm or 0.0) * scale)
        shoulder_length = (view.lead.shoulder_length_mm or 0.0) * scale
    # Never let neighbouring shoulders touch.
    shoulder_width = min(shoulder_width, pitch * _MAXIMUM_SHOULDER_PITCH_FRACTION)
    width = min(width, shoulder_width)
    shoulder_length = min(shoulder_length, (right - left) * 0.5)
    result: list[primitive_t] = []
    if shoulder_length > 0.0:
        result.append(
            filled_rect(
                rect_t(left, y - shoulder_width / 2.0, shoulder_length, shoulder_width),
                appearance.lead_colour,
            )
        )
    if stub:
        if shoulder_length <= 0.0:
            result.append(
                filled_rect(
                    rect_t(left, y - width / 2.0, (right - left) * 0.2, width),
                    appearance.lead_colour,
                )
            )
        return result
    result.append(
        filled_rect(
            rect_t(
                left + shoulder_length,
                y - width / 2.0,
                right - left - shoulder_length,
                width,
            ),
            appearance.lead_colour,
        )
    )
    return result


def _tab(tab: rect_t, chamfer: float) -> primitive_t:
    """Exposed metal tab; optional chamfers on its outer (left) corners."""
    if chamfer <= 0.0:
        return filled_rect(tab, TAB_COLOUR)
    c = min(chamfer, tab.width * 0.45, tab.height * 0.45)
    corners = (
        point_t(tab.left + c, tab.bottom),
        point_t(tab.right, tab.bottom),
        point_t(tab.right, tab.top),
        point_t(tab.left + c, tab.top),
        point_t(tab.left, tab.top - c),
        point_t(tab.left, tab.bottom + c),
    )
    return path_t(
        (
            move_to_t(corners[0]),
            *(line_to_t(item) for item in corners[1:]),
            close_path_t(),
        ),
        fill=fill_t(TAB_COLOUR),
    )


def _recesses(recess: edge_recess_t, body: rect_t, scale: float) -> list[primitive_t]:
    """Shadowed recesses on both long body edges at one station."""
    x = body.left + recess.station_mm * scale
    half = recess.width_mm * scale / 2.0
    depth = min(recess.depth_mm * scale, body.height * 0.3)
    result: list[primitive_t] = []
    for edge, inward in ((body.top, -1.0), (body.bottom, 1.0)):
        if recess.shape is recess_shape_t.NOTCH:
            bottom = edge if inward > 0 else edge - depth
            result.append(
                filled_rect(rect_t(x - half, bottom, 2.0 * half, depth), MOULD_RECESS)
            )
            continue
        points = [
            point_t(
                x + half * cos(pi * step / _ARC_STEPS),
                edge + inward * depth * sin(pi * step / _ARC_STEPS),
            )
            for step in range(_ARC_STEPS + 1)
        ]
        result.append(
            path_t(
                (
                    move_to_t(points[0]),
                    *(line_to_t(item) for item in points[1:]),
                    close_path_t(),
                ),
                fill=fill_t(MOULD_RECESS),
            )
        )
    return result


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


def side_lead(form: lead_form_t | None) -> side_lead_t | None:
    """Convert a catalogue lead form into side-view millimetres."""
    if form is None:
        return None
    return side_lead_t(
        float(form.tip_width_mm),
        None if form.shoulder_width_mm is None else float(form.shoulder_width_mm),
        None if form.shoulder_length_mm is None else float(form.shoulder_length_mm),
    )
