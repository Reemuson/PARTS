"""Disc press-pack (DO-200 series) from the side: poles, flange and ceramic ring.

The wide flange is at the cathode end in the Vishay outlines 95246, 95247 and
95248. It is drawn at the top, so the terminal the job calls the cathode is on
top; without an assignment no terminal is captioned and none is implied. The
view fills its space: the three sizes are not drawn to one scale.
"""

from __future__ import annotations

from src.drawing.primitives import primitive_t, rectangle_t, rounded_rectangle_t
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.annotations import (
    append_terminal_captions,
    caption_row_height,
    package_plan,
)
from src.packages.helpers.placement import fit_physical_rect
from src.packages.models import press_pack_geometry_t, resolved_package_instance_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

_EDGE = stroke_t(colour_t(0.45, 0.45, 0.45), 0.5)
_CERAMIC = fill_t(colour_t(0.93, 0.90, 0.84))
# Illustrative: the welded metal ring just inside the ceramic.
_RING_BODY_FRACTION = 0.88
_FLANGE_HEIGHT_FRACTION = 0.06
_CERAMIC_GAP_HEIGHT_FRACTION = 0.06
# Thinner parts would vanish in print.
_MINIMUM_PART = 1.1
_MAXIMUM_RIB_RADIUS = 1.6


def compose_press_pack(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    geometry = instance.geometry
    if (
        not isinstance(geometry, press_pack_geometry_t)
        or not isinstance(appearance, body_lead_appearance_t)
        or not isinstance(visual_profile, package_visual_profile_t)
    ):
        raise TypeError("press-pack composer received incompatible physical inputs")
    ids = tuple(item.terminal_id for item in instance.topology.terminals)
    if len(ids) != 2:
        raise ValueError("press-pack composer requires two terminals")
    band = annotation.polarity_band
    if band is not None and band.terminal_id not in ids:
        raise ValueError("polarity band terminal is not in package topology")
    row = caption_row_height(annotation)
    fitted, scale = fit_physical_rect(
        rect_t(
            bounds.left, bounds.bottom + row, bounds.width, bounds.height - 2.0 * row
        ),
        float(geometry.flange_diameter_mm),
        float(geometry.height_mm),
        visual_profile,
    )
    cx = fitted.left + fitted.width / 2.0
    bottom, height = fitted.bottom, fitted.height
    metal = fill_t(appearance.lead_colour)
    step = max(float(geometry.pole_step_mm) * scale, _MINIMUM_PART)
    flange_height = max(height * _FLANGE_HEIGHT_FRACTION, _MINIMUM_PART)
    body_width = float(geometry.body_diameter_mm) * scale
    gap = height * _CERAMIC_GAP_HEIGHT_FRACTION

    def part(width: float, y: float, part_height: float) -> primitive_t:
        return rectangle_t(
            rect_t(cx - width / 2.0, y, width, part_height), stroke=_EDGE, fill=metal
        )

    primitives: list[primitive_t] = [
        part(float(geometry.pole_diameter_mm) * scale, bottom, height),
        part(body_width * _RING_BODY_FRACTION, bottom + step, height - 2.0 * step),
    ]
    low = bottom + step + gap
    pitch = (bottom + height - step - flange_height - gap - low) / geometry.rib_count
    if pitch <= 0.0:
        raise ValueError("press-pack bounds are too small")
    primitives.extend(
        rounded_rectangle_t(
            rect_t(cx - body_width / 2.0, low + index * pitch, body_width, pitch),
            min(pitch * 0.45, _MAXIMUM_RIB_RADIUS),
            stroke=_EDGE,
            fill=_CERAMIC,
        )
        for index in range(geometry.rib_count)
    )
    primitives.append(
        part(fitted.width, bottom + height - step - flange_height, flange_height)
    )
    top = point_t(cx, bottom + height + row / 2.0)
    base = point_t(cx, bottom - row / 2.0)
    cathode_first = band is None or band.terminal_id == ids[0]
    append_terminal_captions(
        primitives,
        instance,
        annotation,
        (top, base) if cathode_first else (base, top),
    )
    return package_plan(primitives, bounds)
