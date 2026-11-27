"""Generic round-lens through-hole package composition."""

from src.drawing.primitives import circle_t, primitive_t
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import (
    package_annotation_t,
    package_appearance_t,
    round_lens_appearance_t,
)
from src.packages.helpers.annotations import append_terminal_captions, package_plan
from src.packages.helpers.placement import filled_rect, fit_physical_rect
from src.packages.models import led_round_geometry_t, resolved_package_instance_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t


# A thin rim keeps pale and water-clear lenses visible on white stock.
_LENS_OUTLINE = stroke_t(colour_t(0.35, 0.35, 0.35), 0.3)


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
    fitted, scale = fit_physical_rect(
        bounds,
        float(geometry.body_diameter_mm),
        float(geometry.body_diameter_mm + geometry.lead_length_mm),
        visual_profile,
    )
    radius = float(geometry.body_diameter_mm) * scale / 2
    cx = fitted.left + fitted.width / 2
    body_cy = fitted.top - radius
    lead_width = max(0.6, float(geometry.lead_width_mm) * scale)
    pitch = float(geometry.lead_pitch_mm) * scale
    primitives: list[primitive_t] = [
        filled_rect(
            rect_t(
                cx - pitch / 2 - lead_width / 2,
                fitted.bottom,
                lead_width,
                body_cy - radius - fitted.bottom,
            ),
            appearance.lead_colour,
        ),
        filled_rect(
            rect_t(
                cx + pitch / 2 - lead_width / 2,
                fitted.bottom,
                lead_width,
                body_cy - radius - fitted.bottom,
            ),
            appearance.lead_colour,
        ),
        circle_t(
            point_t(cx, body_cy),
            radius,
            stroke=_LENS_OUTLINE,
            fill=fill_t(appearance.lens_colour),
        ),
    ]
    append_terminal_captions(
        primitives,
        instance,
        annotation,
        (
            point_t(cx - pitch / 2, fitted.bottom + lead_width),
            point_t(cx + pitch / 2, fitted.bottom + lead_width),
        ),
    )
    return package_plan(primitives, bounds)
