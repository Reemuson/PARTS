"""Through-hole LED lamp: legacy side view (docs/visual-design.md §6).

Lens body with a domed or flat emitting end on the left, leads running right.
When the verified pinout names an anode (``A``) and cathode (``K``), the anode
lead is drawn longer, a flange that has a cathode flat shows it, and the
internal anode post and cathode anvil are shown; without that data the lens
and leadframe are symmetric. A diffused lens softens the metal beneath its
tint; a water-clear lens exposes more of the leadframe.

Viewing orientation: side view, dome left, leads right; terminal order runs
bottom-to-top like the other horizontal leaded packages.
"""

from dataclasses import replace
from math import cos, pi, sin

from src.drawing.primitives import (
    circle_t,
    close_path_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
)
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import (
    package_annotation_t,
    package_appearance_t,
    round_lens_appearance_t,
)
from src.packages.helpers.annotations import package_plan
from src.packages.helpers.leaded_side_view import CAPTION_LEAD_GAP, caption_centres
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
)
from src.packages.models import led_round_geometry_t, resolved_package_instance_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

# A thin rim keeps pale and water-clear lenses visible on white stock.
_LENS_OUTLINE = stroke_t(colour_t(0.35, 0.35, 0.35), 0.3)
# Dark enough to show through a tinted lens at print size.
_ANVIL = colour_t(0.28, 0.28, 0.28)
_POST = colour_t(0.42, 0.42, 0.42)
_HIGHLIGHT = colour_t(1.0, 1.0, 1.0, 0.55)
# Shorten displayed leads to give the lens more of the illustration width:
# a fraction of the body, within limits, so that a small lamp keeps visible
# leads and a large one keeps its scale.
_LEAD_BODY_RATIO = 0.6
_MINIMUM_SHOWN_LEAD_MM = 3.5
_MAXIMUM_SHOWN_LEAD_MM = 5.16
# Lamps of 5 mm and less are drawn no longer than the 5 mm dome, so that they
# share its scale where width limits the drawing.
_SMALL_LAMP_LENGTH_MM = 13.76
_SMALL_LAMP_DIAMETER_MM = 5.0
_TINY_LAMP_DIAMETER_MM = 3.0
# A 5 mm lamp is drawn at most this much above the scale of the large lamps,
# so that the 8 mm one is still longer than it where the region is small.
_SMALL_TO_LARGE_SCALE = 1.16
# Larger lamps give up lead length first, and are all fitted as the largest,
# 10 mm, would be, so that 8 and 10 mm keep their true ratio.
_LARGE_LAMP_LEAD_MM = 2.0
_LARGE_LAMP_LENGTH_MM = 13.5 + _LARGE_LAMP_LEAD_MM
_LARGE_LAMP_FLANGE_MM = 11.0
# Where the internal metal starts in a flat-ended lens, along its length.
_FLAT_END_INTERNAL_FRACTION = 0.3
_CATHODE_LEAD_FRACTION = 0.75
_GLOW_LAYERS = 6
_ARC_STEPS = 16


def compose_led_round(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if (
        not isinstance(instance.geometry, led_round_geometry_t)
        or not isinstance(appearance, round_lens_appearance_t)
        or not isinstance(visual_profile, package_visual_profile_t)
    ):
        raise TypeError("round-lens composer received incompatible physical inputs")
    geometry = instance.geometry
    terminals = instance.topology.terminals
    captions = {
        item.terminal_id: item.prepared_text for item in annotation.terminal_captions
    }
    if set(captions).difference(item.terminal_id for item in terminals):
        raise ValueError("terminal caption is not in package topology")
    column = max((item.width for item in captions.values()), default=0.0)
    column += CAPTION_LEAD_GAP if captions else 0.0

    diameter = float(geometry.body_diameter_mm)
    body_length = float(geometry.body_height_mm)
    flange_diameter = float(geometry.flange_diameter_mm)
    large = diameter > _SMALL_LAMP_DIAMETER_MM
    longest = (
        _LARGE_LAMP_LEAD_MM
        if large
        else max(
            _MINIMUM_SHOWN_LEAD_MM,
            min(
                body_length * _LEAD_BODY_RATIO,
                _MAXIMUM_SHOWN_LEAD_MM,
                _SMALL_LAMP_LENGTH_MM - body_length,
            ),
        )
    )
    lead_length = min(float(geometry.lead_length_mm), longest)
    drawing = rect_t(bounds.left, bounds.bottom, bounds.width - column, bounds.height)
    length, height = body_length + lead_length, flange_diameter
    _, large_scale = fit_physical_rect(
        drawing, _LARGE_LAMP_LENGTH_MM, _LARGE_LAMP_FLANGE_MM, visual_profile
    )
    envelope, scale = fit_physical_rect(
        drawing,
        max(length, _LARGE_LAMP_LENGTH_MM) if large else length,
        max(height, _LARGE_LAMP_FLANGE_MM) if large else height,
        visual_profile,
    )
    if not large and diameter > _TINY_LAMP_DIAMETER_MM:
        scale = min(scale, large_scale * _SMALL_TO_LARGE_SCALE)
    fitted = rect_t(
        envelope.left + (envelope.width - length * scale) / 2.0,
        envelope.bottom + (envelope.height - height * scale) / 2.0,
        length * scale,
        height * scale,
    )
    cy = fitted.bottom + fitted.height / 2.0
    radius = diameter * scale / 2.0
    end_depth = (
        radius if geometry.domed else body_length * scale * _FLAT_END_INTERNAL_FRACTION
    )
    # The straight part behind the domed or flat end.
    body = rect_t(
        fitted.left + end_depth,
        cy - radius,
        body_length * scale - end_depth,
        2 * radius,
    )
    pitch = float(geometry.lead_pitch_mm) * scale
    lead_width = max(0.6, float(geometry.lead_width_mm) * scale)
    full = lead_length * scale

    # Terminal 1 lowest, as for the other horizontal leaded packages.
    lead_ys = (cy - pitch / 2.0, cy + pitch / 2.0)
    # The band names the cathode, whatever the terminal is called on the label.
    known = annotation.polarity_band is not None
    roles = tuple(
        "K"
        if annotation.polarity_band is not None
        and item.terminal_id == annotation.polarity_band.terminal_id
        else "A"
        for item in terminals
    )
    primitives: list[primitive_t] = []
    for role, y in zip(roles, lead_ys, strict=True):
        length = full * (_CATHODE_LEAD_FRACTION if known and role == "K" else 1.0)
        primitives.append(
            filled_rect(
                rect_t(body.right, y - lead_width / 2.0, length, lead_width),
                appearance.lead_colour,
            )
        )
    if known:
        for role, y in zip(roles, lead_ys, strict=True):
            primitives.extend(_internal(role, body, y, cy, lead_width))
    else:
        shank_length = body.width * 0.56
        primitives.extend(
            filled_rect(
                rect_t(
                    body.right - shank_length,
                    y - lead_width / 2.0,
                    shank_length,
                    lead_width,
                ),
                _POST,
            )
            for y in lead_ys
        )
    lens_colour = replace(
        appearance.lens_colour,
        alpha=0.35 if appearance.water_clear else 0.78,
    )
    # The flange is cut flush on the cathode side, when that side is known.
    flat_side = None
    if known and geometry.cathode_flat:
        flat_side = -1.0 if lead_ys[roles.index("K")] < cy else 1.0
    primitives.append(
        _lens(
            body,
            radius,
            cy,
            lens_colour,
            flat_side,
            half_flange=flange_diameter * scale / 2.0,
            flange_depth=float(geometry.flange_depth_mm) * scale,
            end_left=fitted.left,
            domed=geometry.domed,
        )
    )
    if not appearance.water_clear:
        primitives.append(
            circle_t(
                point_t(
                    fitted.left + radius * (0.65 if geometry.domed else 0.3),
                    cy + radius * 0.45,
                ),
                radius * 0.17,
                fill=fill_t(_HIGHLIGHT),
            )
        )
    if appearance.emission_colour is not None:
        primitives.extend(
            _glow(point_t(fitted.left + radius, cy), radius, appearance.emission_colour)
        )
    ordered = [
        (y, captions[item.terminal_id])
        for item, y in zip(terminals, lead_ys, strict=True)
        if item.terminal_id in captions
    ]
    if ordered:
        ys = caption_centres(
            tuple(y for y, _ in ordered), tuple(t.height for _, t in ordered), cy
        )
        primitives.extend(
            centred_prepared_text(
                text,
                point_t(body.right + full + CAPTION_LEAD_GAP + text.width / 2.0, y),
            )
            for (_, text), y in zip(ordered, ys, strict=True)
        )
    return package_plan(primitives, bounds)


def _lens(
    body: rect_t,
    radius: float,
    cy: float,
    colour: colour_t,
    flat_side: float | None,
    *,
    half_flange: float,
    flange_depth: float,
    end_left: float,
    domed: bool,
) -> path_t:
    """Domed or flat-ended lens with its moulded flange at the lead end.

    ``flat_side`` is +1 (above) or -1 (below) for the flange flat.
    """
    shoulder_x = body.right - flange_depth
    upper = radius if flat_side == 1.0 else half_flange
    lower = radius if flat_side == -1.0 else half_flange
    points = [
        point_t(body.right, cy + upper),
        point_t(shoulder_x, cy + upper),
        point_t(shoulder_x, body.top),
        point_t(body.left if domed else end_left, body.top),
    ]
    if domed:
        points.extend(
            point_t(
                body.left - radius * sin(pi * step / _ARC_STEPS),
                cy + radius * cos(pi * step / _ARC_STEPS),
            )
            for step in range(1, _ARC_STEPS)
        )
    points.extend(
        (
            point_t(body.left if domed else end_left, body.bottom),
            point_t(shoulder_x, body.bottom),
            point_t(shoulder_x, cy - lower),
            point_t(body.right, cy - lower),
        )
    )
    return path_t(
        (
            move_to_t(points[0]),
            *(line_to_t(item) for item in points[1:]),
            close_path_t(),
        ),
        stroke=_LENS_OUTLINE,
        fill=fill_t(colour),
    )


def _internal(
    role: str | None, body: rect_t, y: float, centre_y: float, lead_width: float
) -> list[primitive_t]:
    """Legacy internal metal: cathode anvil (with its flag) and anode post."""
    left = body.left + body.width * 0.08
    width = body.right - left
    if role == "K":
        height = lead_width * 2.0
        inward = 1.0 if y < centre_y else -1.0
        outer_edge = y - inward * height * 0.25
        inner_edge = outer_edge + inward * height
        anvil = rect_t(left, min(outer_edge, inner_edge), width, height)
        return [
            filled_rect(anvil, _ANVIL),
            path_t(
                (
                    move_to_t(point_t(left, inner_edge)),
                    line_to_t(point_t(left, inner_edge + inward * height * 0.8)),
                    line_to_t(point_t(body.right, inner_edge)),
                    close_path_t(),
                ),
                fill=fill_t(_ANVIL),
            ),
        ]
    if role == "A":
        height = lead_width * 1.2
        inward = 1.0 if y < centre_y else -1.0
        inner_edge = y + inward * height / 2.0
        return [
            filled_rect(rect_t(left, y - height / 2.0, width, height), _POST),
            path_t(
                (
                    move_to_t(point_t(body.right, inner_edge)),
                    line_to_t(point_t(body.right, inner_edge + inward * height / 2)),
                    line_to_t(point_t(left + width / 2, inner_edge)),
                    close_path_t(),
                ),
                fill=fill_t(_POST),
            ),
        ]
    return []


def _glow(centre: point_t, radius: float, colour: colour_t) -> list[primitive_t]:
    """Water-clear lens: soft concentric emission glow in the dome."""
    result: list[primitive_t] = []
    for layer in range(_GLOW_LAYERS, 0, -1):
        fraction = layer / _GLOW_LAYERS
        alpha = 0.75 * (1.0 - fraction * 0.6)
        result.append(
            circle_t(
                centre,
                radius * 0.95 * fraction,
                fill=fill_t(colour_t(colour.red, colour.green, colour.blue, alpha)),
            )
        )
    return result
