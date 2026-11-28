"""Underside composer for the JEDEC TO-205-AD and TO-206-AA metal cans."""

from __future__ import annotations

from math import cos, radians, sin

from src.drawing.primitives import (
    circle_t,
    close_path_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
    validate_primitive_bounds,
)
from src.drawing.styles import fill_t
from src.packages.annotations import (
    package_annotation_t,
    package_appearance_t,
    round_can_appearance_t,
)
from src.packages.helpers.metal_can import (
    CAPTION_GAP,
    CAN_FILL,
    CAN_RIM,
    CAN_RIM_STROKE,
    SMALL_CAN_SEAL,
    radial_caption,
    ringed_pin,
)
from src.packages.helpers.placement import fit_physical_rect
from src.packages.models import resolved_package_instance_t, round_can_geometry_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

# Legacy small-can seal ring: outer diameter 2 x the pin core.
_PIN_RING_SCALE = 2.0
# JEDEC TO-205-AD / TO-206-AA underside view (onsemi 206AA; TT Electronics
# 2N3053 p.3): leads on a 90-degree grid of the lead circle, pin 1 left,
# pin 2 above centre, pin 3 right; the index tab at lower-left (225 degrees).
# Conventional Cartesian angles, anticlockwise from +x.
_PIN_ANGLES_DEGREES = (180.0, 90.0, 0.0)
_TAB_ANGLE_DEGREES = 225.0
# The tab starts this fraction of its protrusion inside the can edge.
_TAB_TUCK = 0.6


def _index_tab(
    centre: point_t, radius: float, protrusion: float, width: float
) -> path_t:
    """Return the index tab as a rectangle on the 225-degree radius."""
    ux = cos(radians(_TAB_ANGLE_DEGREES))
    uy = sin(radians(_TAB_ANGLE_DEGREES))
    px, py = -uy, ux
    inner = radius - protrusion * _TAB_TUCK
    outer = radius + protrusion
    half = width / 2.0
    corners = (
        point_t(centre.x + ux * inner + px * half, centre.y + uy * inner + py * half),
        point_t(centre.x + ux * outer + px * half, centre.y + uy * outer + py * half),
        point_t(centre.x + ux * outer - px * half, centre.y + uy * outer - py * half),
        point_t(centre.x + ux * inner - px * half, centre.y + uy * inner - py * half),
    )
    return path_t(
        (
            move_to_t(corners[0]),
            *(line_to_t(item) for item in corners[1:]),
            close_path_t(),
        ),
        fill=fill_t(CAN_RIM),
    )


def compose_round_can_underside(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if not isinstance(instance.geometry, round_can_geometry_t):
        raise TypeError("round-can composer requires round-can geometry")
    if not isinstance(appearance, round_can_appearance_t):
        raise TypeError("round-can composer requires round-can appearance")
    if not isinstance(visual_profile, package_visual_profile_t):
        raise TypeError("round-can composer requires a package visual profile")
    geometry = instance.geometry
    if len(instance.topology.terminals) != len(_PIN_ANGLES_DEGREES):
        raise ValueError("round-can composer supports the three-lead outline")
    tab_mm = float(geometry.tab_height_mm)
    extent = float(geometry.body_diameter_mm) + 2.0 * tab_mm
    fitted, scale = fit_physical_rect(bounds, extent, extent, visual_profile)
    # Radial captions sit outside their pins; cap the scale so each caption
    # stays inside the bounds along its own axis: pins 1 and 3 need
    # horizontal room for their caption widths, pin 2 vertical room for its
    # caption height.
    caption_texts = {
        item.terminal_id: item.prepared_text for item in annotation.terminal_captions
    }
    reach_mm = (
        float(geometry.pin_ring_radius_mm)
        + float(geometry.pin_diameter_mm) * _PIN_RING_SCALE / 2.0
    )
    # Below the centre the can reaches its radius (the tab at 225 degrees
    # reaches less, about 0.707 of radius + protrusion plus half its width).
    below_mm = max(
        float(geometry.body_diameter_mm) / 2.0,
        0.7072 * (float(geometry.body_diameter_mm) / 2.0 + tab_mm)
        + 0.7072 * float(geometry.tab_width_mm) / 2.0,
    )
    top_caption = 0.0
    for terminal, angle in zip(
        instance.topology.terminals, _PIN_ANGLES_DEGREES, strict=True
    ):
        text = caption_texts.get(terminal.terminal_id)
        if text is None:
            continue
        if abs(cos(radians(angle))) > 0.5:
            # Side pins: caption width must fit in the horizontal half-width.
            room = bounds.width / 2.0 - 0.5 - CAPTION_GAP - text.width
            if room <= 0.0:
                raise ValueError("round-can captions do not fit the package bounds")
            scale = min(scale, room / reach_mm)
        else:
            top_caption = max(top_caption, CAPTION_GAP + text.height)
    # Vertically, anchor the can low: the top caption and the can bottom
    # share the full height instead of each taking half.
    vertical_room = bounds.height - 1.0 - top_caption
    if vertical_room <= 0.0:
        raise ValueError("round-can captions do not fit the package bounds")
    up_mm = max(reach_mm if top_caption else 0.0, float(geometry.body_diameter_mm) / 2)
    scale = min(scale, vertical_room / (up_mm + below_mm))
    body_radius = float(geometry.body_diameter_mm) * scale / 2.0
    up = max(reach_mm * scale + top_caption, body_radius)
    down = below_mm * scale
    centre = point_t(
        bounds.left + bounds.width / 2.0,
        bounds.bottom + (bounds.height - (up + down)) / 2.0 + down,
    )
    primitives: list[primitive_t] = [
        _index_tab(
            centre,
            body_radius,
            tab_mm * scale,
            float(geometry.tab_width_mm) * scale,
        ),
        circle_t(centre, body_radius, stroke=CAN_RIM_STROKE, fill=fill_t(CAN_FILL)),
    ]
    ring = float(geometry.pin_ring_radius_mm) * scale
    terminal_positions = tuple(
        point_t(
            centre.x + ring * cos(radians(angle)),
            centre.y + ring * sin(radians(angle)),
        )
        for angle in _PIN_ANGLES_DEGREES
    )
    terminal_radius = max(0.4, float(geometry.pin_diameter_mm) * scale / 2.0)
    for position in terminal_positions:
        # No typed case-connection data: every pin shows its glass seal.
        primitives.extend(
            ringed_pin(position, terminal_radius, _PIN_RING_SCALE, SMALL_CAN_SEAL)
        )
    captions = {
        caption.terminal_id: caption for caption in annotation.terminal_captions
    }
    if set(captions).difference(
        item.terminal_id for item in instance.topology.terminals
    ):
        raise ValueError("terminal caption is not in package topology")
    for terminal, position in zip(
        instance.topology.terminals, terminal_positions, strict=True
    ):
        caption = captions.get(terminal.terminal_id)
        if caption is not None:
            primitives.append(
                radial_caption(
                    caption.prepared_text,
                    centre,
                    position,
                    terminal_radius * _PIN_RING_SCALE,
                )
            )
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result
