"""Front-view construction for vertically leaded through-hole packages.

Shared by TO-92 and the tabbed inline transistor outlines (TO-126/TO-225,
TO-218, TO-247, TO-264). TO-220 keeps its own composer.
"""

from __future__ import annotations

from dataclasses import dataclass

from enum import Enum

from src.packages.materials import TAB_METAL
from src.drawing.primitives import (
    circle_t,
    ellipse_t,
    primitive_t,
    rectangle_t,
    rounded_rectangle_t,
)
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import body_lead_appearance_t, package_annotation_t
from src.packages.helpers.annotations import (
    append_lead_caption_row,
    caption_row_height,
    package_plan,
)
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
    scaled_to_fit,
)
from src.packages.models import resolved_package_instance_t
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

HOLE_FILL = colour_t(1.0, 1.0, 1.0)
TAB_COLOUR = TAB_METAL
_OUTLINE = stroke_t(colour_t(0.25, 0.25, 0.25), 0.3)
_LEAD_WIDTH_PITCH_FRACTION = 0.3
_MINIMUM_LEAD_WIDTH = 0.6


class body_shape_t(Enum):
    """Front-view outline of the body.

    RECTANGLE: moulded transistor body. BOX: square-cornered film body.
    ROUNDED_TOP: TO-92 face. CAN: cylinder seen from the side, slightly
    rounded. DISC: round ceramic disc. BEAD: dipped bead with fully rounded
    ends.
    """

    RECTANGLE = "rectangle"
    BOX = "box"
    ROUNDED_TOP = "rounded_top"
    CAN = "can"
    DISC = "disc"
    BEAD = "bead"


_ROUND_SHAPES = frozenset({body_shape_t.DISC, body_shape_t.BEAD})
_POLARITY_STRIPE_FRACTION = 0.22
_MARKING_WIDTH_FRACTION = 0.8
_MARKING_HEIGHT_FRACTION = 0.5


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
    shape: body_shape_t = body_shape_t.RECTANGLE
    # Exposed tab width; ``None`` draws the tab at 90 % of the body width.
    tab_width_mm: float | None = None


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
    # Leads of round bodies run up behind the body so they meet its curve.
    lead_top = (
        body.bottom + body.height / 2.0 if view.shape in _ROUND_SHAPES else body.bottom
    )
    leads = tuple(
        rect_t(
            first + index * pitch - lead_width / 2.0,
            fitted.bottom,
            lead_width,
            lead_top - fitted.bottom,
        )
        for index in range(len(terminals))
    )
    primitives: list[primitive_t] = [
        *(filled_rect(item, appearance.lead_colour) for item in leads)
    ]
    hole_centre_y = body.top - (view.hole_diameter_mm or 0.0) * scale * 1.1
    if view.top_height_mm > 0.0:
        tab_width = (
            body.width * 0.9 if view.tab_width_mm is None else view.tab_width_mm * scale
        )
        tab = rect_t(
            cx - tab_width / 2.0,
            body.top,
            tab_width,
            view.top_height_mm * scale,
        )
        primitives.append(filled_rect(tab, TAB_COLOUR))
        hole_centre_y = tab.bottom + tab.height / 2.0
    primitives.append(_body(view.shape, body, appearance))
    marking_left, marking_right = body.left, body.right
    if annotation.polarity_band is not None:
        stripe = _polarity_stripe(instance, annotation, body, view.shape)
        primitives.append(stripe)
        if stripe.bounds.right <= cx:
            marking_left = stripe.bounds.right
        else:
            marking_right = stripe.bounds.left
    if annotation.body_marking is not None:
        marking = scaled_to_fit(
            annotation.body_marking,
            (marking_right - marking_left) * _MARKING_WIDTH_FRACTION,
            body.height * _MARKING_HEIGHT_FRACTION,
        )
        primitives.append(
            centred_prepared_text(
                marking,
                point_t(
                    (marking_left + marking_right) / 2, body.bottom + body.height / 2
                ),
            )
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


def _body(
    shape: body_shape_t, body: rect_t, appearance: body_lead_appearance_t
) -> primitive_t:
    fill = fill_t(appearance.body_colour)
    if shape is body_shape_t.RECTANGLE:
        return filled_rect(body, appearance.body_colour)
    if shape is body_shape_t.DISC:
        return ellipse_t(body, stroke=_OUTLINE, fill=fill)
    radius = {
        body_shape_t.ROUNDED_TOP: min(body.width * 0.25, body.height * 0.35),
        body_shape_t.BOX: min(body.width, body.height) * 0.025,
        body_shape_t.CAN: min(body.width, body.height) * 0.12,
        body_shape_t.BEAD: min(body.width, body.height) * 0.48,
    }[shape]
    return rounded_rectangle_t(body, radius, stroke=_OUTLINE, fill=fill)


def _polarity_stripe(
    instance: resolved_package_instance_t,
    annotation: package_annotation_t,
    body: rect_t,
    shape: body_shape_t,
) -> rectangle_t:
    """A vertical stripe on the body side nearest the marked terminal."""
    band = annotation.polarity_band
    assert band is not None
    if shape not in {body_shape_t.CAN, body_shape_t.RECTANGLE, body_shape_t.BOX}:
        raise ValueError("polarity stripe needs a can or box body")
    ids = tuple(item.terminal_id for item in instance.topology.terminals)
    if band.terminal_id not in ids:
        raise ValueError("polarity band terminal is not in package topology")
    width = body.width * _POLARITY_STRIPE_FRACTION
    on_left = ids.index(band.terminal_id) < len(ids) / 2.0
    left = body.left + width * 0.35 if on_left else body.right - width * 1.35
    return filled_rect(rect_t(left, body.bottom, width, body.height), band.colour)
