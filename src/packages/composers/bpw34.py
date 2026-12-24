"""Top view of the flat BPW34 photodiode (Vishay 81521 Rev. 2.1 drawing).

A clear, near-square body showing the sensitive die, with a lead leaving each
of two opposite faces. The moulded cathode mark beside the cathode lead is
drawn only when a polarity assignment is prepared.

Viewing orientation: from the sensitive face; terminal 1 leaves to the left.
The mark keeps its place under rotation: above a left-hand cathode, below a
right-hand one.
"""

from src.drawing.primitives import primitive_t, rectangle_t, rounded_rectangle_t
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.annotations import (
    CAPTION_GAP,
    append_terminal_captions,
    package_plan,
)
from src.packages.helpers.placement import filled_rect, fit_physical_rect
from src.packages.models import (
    resolved_package_instance_t,
    top_view_photodiode_geometry_t,
)
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

_BODY_EDGE = stroke_t(colour_t(0.30, 0.34, 0.38), 0.35)
_DIE_EDGE = stroke_t(colour_t(0.75, 0.66, 0.35), 0.35)
_DIE = colour_t(0.16, 0.17, 0.24)
_CORNER_BODY_FRACTION = 0.05
# Illustrative: the mark is enlarged enough to survive printing.
_MARK_OUT_MM = 0.5
_MARK_ALONG_MM = 0.75
_MARK_GAP_MM = 0.15


def compose_bpw34(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    geometry = instance.geometry
    if (
        not isinstance(geometry, top_view_photodiode_geometry_t)
        or not isinstance(appearance, body_lead_appearance_t)
        or not isinstance(visual_profile, package_visual_profile_t)
    ):
        raise TypeError("BPW34 composer received incompatible physical inputs")
    ids = tuple(item.terminal_id for item in instance.topology.terminals)
    if len(ids) != 2:
        raise ValueError("BPW34 package requires two terminals")
    side = max(
        (item.prepared_text.width for item in annotation.terminal_captions),
        default=0.0,
    )
    side = side + CAPTION_GAP if side else 0.0
    length = float(geometry.body_length_mm)
    lead_length = float(geometry.lead_length_mm)
    fitted, scale = fit_physical_rect(
        rect_t(
            bounds.left + side,
            bounds.bottom,
            bounds.width - 2.0 * side,
            bounds.height,
        ),
        length + 2.0 * lead_length,
        float(geometry.body_depth_mm),
        visual_profile,
    )
    cx = fitted.left + fitted.width / 2.0
    cy = fitted.bottom + fitted.height / 2.0
    body = rect_t(
        fitted.left + lead_length * scale,
        fitted.bottom,
        length * scale,
        fitted.height,
    )
    lead_width = float(geometry.lead_width_mm) * scale
    die = float(geometry.die_size_mm) * scale
    primitives: list[primitive_t] = [
        filled_rect(
            rect_t(x, cy - lead_width / 2.0, lead_length * scale, lead_width),
            appearance.lead_colour,
        )
        for x in (fitted.left, body.right)
    ]
    primitives.extend(
        (
            rounded_rectangle_t(
                body,
                body.height * _CORNER_BODY_FRACTION,
                stroke=_BODY_EDGE,
                fill=fill_t(appearance.body_colour),
            ),
            rectangle_t(
                rect_t(cx - die / 2.0, cy - die / 2.0, die, die),
                stroke=_DIE_EDGE,
                fill=fill_t(_DIE),
            ),
        )
    )
    band = annotation.polarity_band
    if band is not None:
        if band.terminal_id not in ids:
            raise ValueError("polarity band terminal is not in package topology")
        left = ids.index(band.terminal_id) == 0
        out = _MARK_OUT_MM * scale
        along = _MARK_ALONG_MM * scale
        offset = lead_width / 2.0 + _MARK_GAP_MM * scale
        primitives.append(
            filled_rect(
                rect_t(
                    body.left - out if left else body.right,
                    cy + offset if left else cy - offset - along,
                    out,
                    along,
                ),
                band.colour,
            )
        )
    widths = {
        item.terminal_id: item.prepared_text.width
        for item in annotation.terminal_captions
    }
    append_terminal_captions(
        primitives,
        instance,
        annotation,
        (
            point_t(fitted.left - CAPTION_GAP - widths.get(ids[0], 0.0) / 2.0, cy),
            point_t(fitted.right + CAPTION_GAP + widths.get(ids[1], 0.0) / 2.0, cy),
        ),
    )
    return package_plan(primitives, bounds)
