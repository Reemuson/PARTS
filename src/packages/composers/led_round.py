"""Round-lens through-hole LED: legacy side view (docs/visual-design.md §6).

Lens body with a domed emitting end on the left, leads running right. When
the verified pinout names an anode (``A``) and cathode (``K``), the anode
lead is drawn longer and the internal anode post and cathode anvil are shown;
without that data the leadframe is symmetric. A diffused lens softens the
metal beneath its tint; a water-clear lens exposes more of the leadframe.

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
_ANVIL = colour_t(0.45, 0.45, 0.45)
_POST = colour_t(0.60, 0.60, 0.60)
# Shorten displayed leads to give the lens more of the illustration width.
_LEAD_BODY_RATIO = 1.0
_FLANGE_DIAMETER_RATIO = 1.18
_FLANGE_DEPTH_RATIO = 0.18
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
    lead_length = min(float(geometry.lead_length_mm), body_length * _LEAD_BODY_RATIO)
    fitted, scale = fit_physical_rect(
        rect_t(bounds.left, bounds.bottom, bounds.width - column, bounds.height),
        body_length + lead_length,
        diameter * _FLANGE_DIAMETER_RATIO,
        visual_profile,
    )
    cy = fitted.bottom + fitted.height / 2.0
    radius = diameter * scale / 2.0
    body = rect_t(
        fitted.left + radius, cy - radius, body_length * scale - radius, 2 * radius
    )
    pitch = float(geometry.lead_pitch_mm) * scale
    lead_width = max(0.6, float(geometry.lead_width_mm) * scale)
    full = lead_length * scale

    # Terminal 1 lowest, as for the other horizontal leaded packages.
    lead_ys = (cy - pitch / 2.0, cy + pitch / 2.0)
    functions = {
        item.terminal_id: captions[item.terminal_id].text
        for item in terminals
        if item.terminal_id in captions
    }
    roles = tuple(functions.get(item.terminal_id) for item in terminals)
    known = set(roles) == {"A", "K"}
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
        alpha=0.45 if appearance.water_clear else 0.90,
    )
    primitives.append(_lens(body, radius, cy, lens_colour))
    if appearance.emission_colour is not None:
        primitives.extend(
            _glow(point_t(body.left, cy), radius, appearance.emission_colour)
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


def _lens(body: rect_t, radius: float, cy: float, colour: colour_t) -> path_t:
    """Domed lens and widened moulded flange at the lead end."""
    shoulder_x = body.right - body.height * _FLANGE_DEPTH_RATIO
    half_flange = radius * _FLANGE_DIAMETER_RATIO
    points = [
        point_t(body.right, cy + half_flange),
        point_t(shoulder_x, cy + half_flange),
        point_t(shoulder_x, body.top),
        point_t(body.left, body.top),
    ]
    points.extend(
        point_t(
            body.left - radius * sin(pi * step / _ARC_STEPS),
            cy + radius * cos(pi * step / _ARC_STEPS),
        )
        for step in range(1, _ARC_STEPS)
    )
    points.extend(
        (
            point_t(body.left, body.bottom),
            point_t(shoulder_x, body.bottom),
            point_t(shoulder_x, cy - half_flange),
            point_t(body.right, cy - half_flange),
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
        alpha = 0.5 * (1.0 - fraction * 0.65)
        result.append(
            circle_t(
                centre,
                radius * 0.8 * fraction,
                fill=fill_t(colour_t(colour.red, colour.green, colour.blue, alpha)),
            )
        )
    return result
