"""Generic TO-220 physical package composition."""

from src.drawing.primitives import primitive_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.annotations import append_terminal_captions, package_plan
from src.packages.helpers.placement import filled_rect, fit_physical_rect
from src.packages.models import resolved_package_instance_t, to220_geometry_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t


def compose_to220(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if (
        not isinstance(instance.geometry, to220_geometry_t)
        or not isinstance(appearance, body_lead_appearance_t)
        or not isinstance(visual_profile, package_visual_profile_t)
    ):
        raise TypeError("TO-220 composer received incompatible physical inputs")
    g = instance.geometry
    total = float(g.tab_length_mm + g.body_length_mm + g.lead_length_mm)
    fitted, scale = fit_physical_rect(
        bounds, float(g.body_width_mm), total, visual_profile
    )
    body_h, tab_h, lead_h = (
        float(g.body_length_mm) * scale,
        float(g.tab_length_mm) * scale,
        float(g.lead_length_mm) * scale,
    )
    body = rect_t(fitted.left, fitted.bottom + lead_h, fitted.width, body_h)
    tab = rect_t(
        fitted.left + fitted.width * 0.12, body.top, fitted.width * 0.76, tab_h
    )
    pitch, cx = float(g.lead_pitch_mm) * scale, fitted.left + fitted.width / 2
    lead_width = max(0.8, pitch * 0.25)
    leads = tuple(
        rect_t(
            cx + (index - 1) * pitch - lead_width / 2, fitted.bottom, lead_width, lead_h
        )
        for index in range(3)
    )
    primitives: list[primitive_t] = [
        *(filled_rect(item, appearance.lead_colour) for item in leads),
        filled_rect(body, appearance.body_colour),
        filled_rect(tab, appearance.body_colour),
    ]
    append_terminal_captions(
        primitives,
        instance,
        annotation,
        tuple(
            point_t(item.left + item.width / 2, item.bottom + item.height * 0.3)
            for item in leads
        ),
    )
    return package_plan(primitives, bounds)
