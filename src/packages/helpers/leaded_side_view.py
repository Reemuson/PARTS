"""Horizontal construction for inline leaded semiconductor packages.

Legacy PARTS drew TO-92, TO-126/225, TO-220, TO-218, TO-247, TO-264 and
TO-243 horizontally: optional tab on the left, body, then the leads running
right with each pin caption at its lead end (docs/visual-design.md §6).

Viewing orientation: the standard front view (marked face towards the viewer,
leads down) rotated 90 degrees anticlockwise. Geometry and terminals rotate
together, so front-view terminal order left-to-right becomes bottom-to-top:
topology terminal 1 is the lowest lead. Rotation never reorders pins.

The drawing is never turned for a label: its body is always left.

Captions: one column beyond the lead ends, each centred on its lead. When
the drawn pitch would be too small for that, the leads are shortened (down to
the composer's minimum) so the whole drawing can be larger. Only if that is
still not enough do the captions fan symmetrically about the centre line, so
an odd centre caption stays on the centre lead. No leaders.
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
)
from src.packages.materials import EDGE_BEVEL, HOLE, MOULD_RECESS, TAB_METAL
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    prepared_text_t,
)
from src.packages.helpers.annotations import CAPTION_GAP, package_plan
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
    moulded_face,
)
from src.packages.orientation import view_turn_t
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

CAPTION_LEAD_GAP = CAPTION_GAP
CAPTION_MIN_GAP = 0.65
_LEAD_WIDTH_PITCH_FRACTION = 0.3
_MINIMUM_LEAD_WIDTH = 0.6
_MAXIMUM_SHOULDER_PITCH_FRACTION = 0.75
_ARC_STEPS = 12


class recess_shape_t(Enum):
    NOTCH = "notch"
    SCALLOP = "scallop"
    # Straight walls ending in a half round: a moulded divot.
    DIVOT = "divot"


@dataclass(frozen=True, slots=True)
class face_bevel_t:
    """The moulded edge of a flat face, as fractions of the across-lead width.

    ``band_ratio`` is the tone band along each long edge; ``chamfer_ratio``
    cuts the two corners opposite the leads.
    """

    band_ratio: float
    chamfer_ratio: float
    tone: colour_t = EDGE_BEVEL


@dataclass(frozen=True, slots=True)
class hole_lobes_t:
    """Lugs moulded round a through hole, as multiples of the hole radius."""

    count: int
    radius_ratio: float
    offset_ratio: float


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
    places one lead per terminal on consecutive slots. A hole sits
    ``hole_offset_mm`` from the top edge of the tab or untabbed body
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
    hole_offset_mm: float | None = None
    hole_lobes: hole_lobes_t | None = None
    tab_chamfer_mm: float | None = None
    recesses: tuple[edge_recess_t, ...] = ()
    lead: side_lead_t | None = None
    # Overrides ``lead`` for the middle terminal of an odd lead count.
    centre_lead: side_lead_t | None = None
    face_bevel: face_bevel_t | None = None
    # Width of a bevelled border round all four sides of the face.
    border_mm: float = 0.0
    # Shortest lead the drawing may use to keep captions on their leads;
    # ``None`` never shortens.
    minimum_lead_length_mm: float | None = None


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
    drawing_bounds = rect_t(
        bounds.left, bounds.bottom, bounds.width - column, bounds.height
    )
    lead_length = _drawn_lead_length(
        view, profile, drawing_bounds, across, terminals, slots, captions
    )
    along = view.tab_length_mm + view.body_length_mm + lead_length
    fitted, scale = fit_physical_rect(drawing_bounds, along, across, profile)
    cy = fitted.bottom + fitted.height / 2.0

    tab_w = view.tab_length_mm * scale
    body_w = view.body_length_mm * scale
    body_h = view.body_width_mm * scale
    tab_h = (view.tab_width_mm or view.body_width_mm * 0.9) * scale
    tab = rect_t(fitted.left, cy - tab_h / 2.0, tab_w, tab_h) if tab_w > 0.0 else None
    body = rect_t(fitted.left + tab_w, cy - body_h / 2.0, body_w, body_h)
    pitch = view.lead_pitch_mm * scale
    centre_slot = (min(slots) + max(slots)) / 2.0
    lead_ys = tuple(cy + (slot - centre_slot) * pitch for slot in slots)

    primitives: list[primitive_t] = []
    for index, y in enumerate(lead_ys):
        lead = view.lead
        if view.centre_lead is not None and 2 * index == len(lead_ys) - 1:
            lead = view.centre_lead
        primitives.extend(
            _lead(lead, scale, pitch, body.right, fitted.right, y, appearance)
        )
    if tab is not None:
        primitives.append(_tab(tab, (view.tab_chamfer_mm or 0.0) * scale))
    primitives.extend(_body(view, body, scale, appearance.body_colour))
    for recess in view.recesses:
        primitives.extend(_recesses(recess, body, scale))
    if view.hole_diameter_mm:
        host = tab if tab is not None else body
        radius = view.hole_diameter_mm * scale / 2.0
        hole_x = (
            host.left + host.width / 2.0
            if view.hole_offset_mm is None
            else host.left + view.hole_offset_mm * scale
        )
        if view.hole_lobes is not None:
            primitives.extend(_lobes(view.hole_lobes, point_t(hole_x, cy), radius))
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
    if annotation.view_turn is not view_turn_t.NONE:
        raise ValueError("a horizontal outline does not turn: its body is left")
    return package_plan(primitives, bounds)


def _drawn_lead_length(
    view: side_view_t,
    profile: package_visual_profile_t,
    drawing_bounds: rect_t,
    across: float,
    terminals,
    slots: tuple[int, ...],
    captions: dict[terminal_id_t, prepared_text_t],
) -> float:
    """Shorten the leads, never the body, until each caption fits its lead."""
    used = sorted(
        slot
        for terminal, slot in zip(terminals, slots, strict=True)
        if terminal.terminal_id in captions
    )
    if view.minimum_lead_length_mm is None or len(used) < 2:
        return view.lead_length_mm
    pitch = view.lead_pitch_mm * min(b - a for a, b in zip(used, used[1:]))
    height = max(item.height for item in captions.values())
    # The fit keeps one point of padding on each side.
    target = min(
        (height + CAPTION_MIN_GAP) / pitch,
        float(profile.nominal_points_per_mm * profile.maximum_fit_scale),
        (drawing_bounds.height - 2.0) / across,
    )
    room = (drawing_bounds.width - 2.0) / target
    shortened = room - view.tab_length_mm - view.body_length_mm
    return max(view.minimum_lead_length_mm, min(view.lead_length_mm, shortened))


def _lead(
    lead: side_lead_t | None,
    scale: float,
    pitch: float,
    left: float,
    right: float,
    y: float,
    appearance: body_lead_appearance_t,
) -> list[primitive_t]:
    """A lead as a wider shoulder at the body and a narrower tip."""
    if lead is None:
        width = min(
            max(_MINIMUM_LEAD_WIDTH, pitch * _LEAD_WIDTH_PITCH_FRACTION), pitch * 0.6
        )
        shoulder_width, shoulder_length = width, 0.0
    else:
        width = max(_MINIMUM_LEAD_WIDTH, lead.tip_width_mm * scale)
        shoulder_width = max(width, (lead.shoulder_width_mm or 0.0) * scale)
        shoulder_length = (lead.shoulder_length_mm or 0.0) * scale
    # Never let neighbouring shoulders touch.
    shoulder_width = min(shoulder_width, pitch * _MAXIMUM_SHOULDER_PITCH_FRACTION)
    width = min(width, shoulder_width)
    shoulder_length = min(shoulder_length, (right - left) * 0.4)
    result: list[primitive_t] = []
    if shoulder_length > 0.0:
        result.append(
            filled_rect(
                rect_t(left, y - shoulder_width / 2.0, shoulder_length, shoulder_width),
                appearance.lead_colour,
            )
        )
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
        if recess.shape is recess_shape_t.DIVOT:
            result.append(_divot(x, edge, inward, half, depth))
            continue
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


def _divot(
    x: float, edge: float, inward: float, half: float, depth: float
) -> primitive_t:
    """A U-shaped divot open to one body edge."""
    end = min(half, depth)
    floor = edge + inward * (depth - end)
    points = [point_t(x + half, edge)]
    points.extend(
        point_t(
            x + half * cos(pi * step / _ARC_STEPS),
            floor + inward * end * sin(pi * step / _ARC_STEPS),
        )
        for step in range(_ARC_STEPS + 1)
    )
    points.append(point_t(x - half, edge))
    return _polygon(points, MOULD_RECESS)


def _polygon(points, colour: colour_t) -> path_t:
    return path_t(
        (
            move_to_t(points[0]),
            *(line_to_t(item) for item in points[1:]),
            close_path_t(),
        ),
        fill=fill_t(colour),
    )


def _lobes(lobes: hole_lobes_t, centre: point_t, radius: float) -> list[primitive_t]:
    """Lugs round the hole, the first pointing towards the leads."""
    return [
        circle_t(
            point_t(
                centre.x
                + radius * lobes.offset_ratio * cos(2.0 * pi * step / lobes.count),
                centre.y
                + radius * lobes.offset_ratio * sin(2.0 * pi * step / lobes.count),
            ),
            radius * lobes.radius_ratio,
            fill=fill_t(MOULD_RECESS),
        )
        for step in range(lobes.count)
    ]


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


def _body(
    view: side_view_t, body: rect_t, scale: float, colour: colour_t
) -> list[primitive_t]:
    if view.border_mm > 0.0:
        return moulded_face(body, view.border_mm * scale, colour)
    if view.face_bevel is None:
        return [filled_rect(body, colour)]
    return _bevelled_face(view.face_bevel, body, colour)


def _bevelled_face(
    bevel: face_bevel_t, body: rect_t, colour: colour_t
) -> list[primitive_t]:
    """A plain flat face with a narrow tone band along each long edge."""
    chamfer = body.height * bevel.chamfer_ratio
    band = body.height * bevel.band_ratio
    x0, right, bottom, top = body.left, body.right, body.bottom, body.top
    outline = (
        point_t(x0, bottom + chamfer),
        point_t(x0 + chamfer, bottom),
        point_t(right, bottom),
        point_t(right, top),
        point_t(x0 + chamfer, top),
        point_t(x0, top - chamfer),
    )
    upper = (
        point_t(x0 + chamfer, top),
        point_t(right, top),
        point_t(right, top - band),
        point_t(x0 + chamfer, top - band),
    )
    lower = tuple(point_t(p.x, bottom + top - p.y) for p in upper)
    return [
        _polygon(outline, colour),
        _polygon(upper, bevel.tone),
        _polygon(lower, bevel.tone),
    ]


def side_lead(form: lead_form_t | None) -> side_lead_t | None:
    """Convert a catalogue lead form into side-view millimetres."""
    if form is None:
        return None
    return side_lead_t(
        float(form.tip_width_mm),
        None if form.shoulder_width_mm is None else float(form.shoulder_width_mm),
        None if form.shoulder_length_mm is None else float(form.shoulder_length_mm),
    )
