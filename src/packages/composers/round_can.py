"""Pure shared underside composer for the compatible TO-205 and TO-206 cans."""

from __future__ import annotations

from src.drawing.primitives import circle_t, primitive_t, validate_primitive_bounds
from src.drawing.styles import fill_t
from src.packages.annotations import (
    package_annotation_t,
    package_appearance_t,
    round_can_appearance_t,
)
from src.packages.helpers.metal_can import (
    CAN_FILL,
    CAN_RIM,
    CAN_RIM_STROKE,
    SMALL_CAN_SEAL,
    radial_caption,
    ringed_pin,
)
from src.packages.helpers.placement import (
    circular_positions,
    filled_rect,
    fit_physical_rect,
)
from src.packages.models import resolved_package_instance_t, round_can_geometry_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

# Legacy small-can seal ring: outer diameter 2 x the pin core.
_PIN_RING_SCALE = 2.0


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
    count = len(instance.topology.terminals)
    fitted, scale = fit_physical_rect(
        bounds,
        float(geometry.body_diameter_mm + geometry.tab_height_mm),
        float(geometry.body_diameter_mm),
        visual_profile,
    )
    body_diameter = float(geometry.body_diameter_mm) * scale
    body_radius = body_diameter / 2.0
    centre = point_t(fitted.left + body_radius, fitted.bottom + fitted.height / 2.0)
    tab_width = float(geometry.tab_height_mm) * scale
    tab_height = float(geometry.tab_width_mm) * scale
    primitives: list[primitive_t] = [
        filled_rect(
            rect_t(
                centre.x + body_radius - tab_width * 0.15,
                centre.y - tab_height / 2.0,
                tab_width,
                tab_height,
            ),
            CAN_RIM,
        ),
        circle_t(centre, body_radius, stroke=CAN_RIM_STROKE, fill=fill_t(CAN_FILL)),
    ]
    terminal_positions = circular_positions(
        centre, float(geometry.pin_ring_radius_mm) * scale, count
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
