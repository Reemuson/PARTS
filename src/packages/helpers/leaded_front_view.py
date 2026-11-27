"""Front-view construction for vertically leaded through-hole packages.

Shared by TO-92 and the tabbed inline transistor outlines (TO-126/TO-225,
TO-218, TO-247, TO-264). TO-220 keeps its own composer.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.drawing.primitives import circle_t, primitive_t, rounded_rectangle_t
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import body_lead_appearance_t, package_annotation_t
from src.packages.helpers.annotations import (
    append_lead_caption_row,
    caption_row_height,
    package_plan,
)
from src.packages.helpers.placement import filled_rect, fit_physical_rect
from src.packages.models import resolved_package_instance_t
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

HOLE_FILL = colour_t(1.0, 1.0, 1.0)
TAB_COLOUR = colour_t(0.72, 0.72, 0.72)
_OUTLINE = stroke_t(colour_t(0.25, 0.25, 0.25), 0.3)
_LEAD_WIDTH_PITCH_FRACTION = 0.3
_MINIMUM_LEAD_WIDTH = 0.6


@dataclass(frozen=True, slots=True)
class front_view_t:
    """Physical dimensions of one front view, in millimetres.

    ``top_height_mm`` is an exposed metal tab above the moulded body; zero
    means the hole, if any, is moulded into the body. ``lead_length_mm`` is
    the drawn length, which callers may shorten from the physical length as
    a visual-profile choice.
    """

    body_width_mm: float
    body_height_mm: float
    top_height_mm: float
    lead_length_mm: float
    lead_pitch_mm: float
    hole_diameter_mm: float | None
    rounded_top: bool = False


def compose_leaded_front_view(
    instance: resolved_package_instance_t,
    appearance: body_lead_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    profile: package_visual_profile_t,
    view: front_view_t,
) -> package_primitive_plan_t:
    terminals = instance.topology.terminals
    caption_height = caption_row_height(annotation)
    package_bounds = rect_t(
        bounds.left,
        bounds.bottom + caption_height,
        bounds.width,
        bounds.height - caption_height,
    )
    span = view.lead_pitch_mm * (len(terminals) - 1)
    fitted, scale = fit_physical_rect(
        package_bounds,
        max(view.body_width_mm, span + view.lead_pitch_mm),
        view.top_height_mm + view.body_height_mm + view.lead_length_mm,
        profile,
    )
    cx = fitted.left + fitted.width / 2.0
    lead_height = view.lead_length_mm * scale
    body_width = view.body_width_mm * scale
    body = rect_t(
        cx - body_width / 2.0,
        fitted.bottom + lead_height,
        body_width,
        view.body_height_mm * scale,
    )
    pitch = view.lead_pitch_mm * scale
    lead_width = min(
        max(_MINIMUM_LEAD_WIDTH, pitch * _LEAD_WIDTH_PITCH_FRACTION), pitch * 0.6
    )
    first = cx - pitch * (len(terminals) - 1) / 2.0
    leads = tuple(
        rect_t(
            first + index * pitch - lead_width / 2.0,
            fitted.bottom,
            lead_width,
            lead_height,
        )
        for index in range(len(terminals))
    )
    primitives: list[primitive_t] = [
        *(filled_rect(item, appearance.lead_colour) for item in leads)
    ]
    hole_centre_y = body.top - (view.hole_diameter_mm or 0.0) * scale * 1.1
    if view.top_height_mm > 0.0:
        tab = rect_t(
            body.left + body.width * 0.05,
            body.top,
            body.width * 0.9,
            view.top_height_mm * scale,
        )
        primitives.append(filled_rect(tab, TAB_COLOUR))
        hole_centre_y = tab.bottom + tab.height / 2.0
    radius = min(body.width * 0.25, body.height * 0.35) if view.rounded_top else 0.0
    primitives.append(
        rounded_rectangle_t(
            body, radius, stroke=_OUTLINE, fill=fill_t(appearance.body_colour)
        )
        if radius
        else filled_rect(body, appearance.body_colour)
    )
    if view.hole_diameter_mm:
        primitives.append(
            circle_t(
                point_t(cx, hole_centre_y),
                view.hole_diameter_mm * scale / 2.0,
                stroke=_OUTLINE,
                fill=fill_t(HOLE_FILL),
            )
        )
    append_lead_caption_row(
        primitives,
        instance,
        annotation,
        tuple(point_t(item.left + item.width / 2.0, item.bottom) for item in leads),
        bounds,
    )
    return package_plan(primitives, bounds)
