"""TO-92 inline moulded package composition."""

from src.drawing.primitives import primitive_t
from src.packages.annotations import body_lead_appearance_t, package_annotation_t
from src.packages.helpers.annotations import append_terminal_captions, package_plan
from src.packages.helpers.placement import filled_rect, fit_physical_rect
from src.packages.models import inline_geometry_t, resolved_package_instance_t
from src.packages.visual_profiles import composer_visual_profile_t, package_visual_profile_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t


def compose_to92(instance: resolved_package_instance_t, appearance: body_lead_appearance_t, annotation: package_annotation_t, bounds: rect_t, visual_profile: composer_visual_profile_t) -> package_primitive_plan_t:
    if not isinstance(instance.geometry, inline_geometry_t) or not isinstance(appearance, body_lead_appearance_t) or not isinstance(visual_profile, package_visual_profile_t):
        raise TypeError("TO-92 composer received incompatible physical inputs")
    g = instance.geometry
    fitted, scale = fit_physical_rect(bounds, float(g.body_width_mm + g.lead_length_mm), float(g.body_height_mm), visual_profile)
    body_w = float(g.body_width_mm) * scale
    body = rect_t(fitted.left, fitted.bottom, body_w, fitted.height)
    pitch = float(g.lead_pitch_mm) * scale
    lead_w = max(0.8, pitch * 0.28)
    cx = fitted.left + fitted.width / 2
    lead_len = float(g.lead_length_mm) * scale
    lead_start = body.right
    leads = tuple(rect_t(lead_start, fitted.bottom + fitted.height / 2 + (index - 1) * pitch - lead_w / 2, lead_len, lead_w) for index in range(3))
    primitives: list[primitive_t] = [*(filled_rect(lead, appearance.lead_colour) for lead in leads), filled_rect(body, appearance.body_colour)]
    return package_plan(primitives, bounds)
