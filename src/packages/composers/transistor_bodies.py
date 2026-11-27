"""Typed transistor body composers for shipped tabbed outlines."""

from src.drawing.primitives import circle_t
from src.drawing.styles import fill_t
from src.packages.annotations import body_lead_appearance_t, package_annotation_t
from src.packages.helpers.annotations import append_terminal_captions, package_plan
from src.packages.helpers.placement import filled_rect, fit_physical_rect
from src.packages.models import inline_geometry_t, large_tabbed_geometry_t, tabbed_inline_geometry_t, to204_geometry_t
from src.packages.visual_profiles import composer_visual_profile_t, package_visual_profile_t
from src.planning.geometry import point_t, rect_t


def compose_to204(instance, appearance, annotation, bounds, profile):
    if not isinstance(instance.geometry, to204_geometry_t):
        raise TypeError("TO-204 composer received incompatible geometry")
    g = instance.geometry
    fitted, _ = fit_physical_rect(bounds, float(g.body_tip_to_tip_mm), float(g.body_tip_to_tip_mm), profile)
    centre = point_t(fitted.left + fitted.width / 2, fitted.bottom + fitted.height / 2)
    radius = min(fitted.width, fitted.height) / 2
    primitives = [circle_t(centre, radius, fill=fill_t(appearance.body_colour))]
    positions = (point_t(centre.x - radius * .55, centre.y), point_t(centre.x + radius * .55, centre.y), point_t(centre.x, centre.y - radius * .55))
    return package_plan(primitives, bounds)


def compose_to225(instance, appearance, annotation, bounds, profile):
    if not isinstance(instance.geometry, inline_geometry_t):
        raise TypeError("TO-225 composer received incompatible geometry")
    return _inline(instance, appearance, annotation, bounds, profile)


def compose_to218(instance, appearance, annotation, bounds, profile):
    if not isinstance(instance.geometry, tabbed_inline_geometry_t):
        raise TypeError("TO-218 composer received incompatible geometry")
    g = instance.geometry
    fitted, scale = fit_physical_rect(bounds, float(g.body_width_mm + g.lead_length_mm), float(g.body_length_mm + g.tab_length_mm), profile)
    body_w = float(g.body_width_mm) * scale
    body = rect_t(fitted.left, fitted.bottom, body_w, float(g.body_length_mm) * scale)
    tab = rect_t(fitted.left, body.top, body_w, float(g.tab_length_mm) * scale)
    return _parts(instance, appearance, annotation, fitted, body, tab, float(g.lead_length_mm) * scale, float(g.lead_pitch_mm) * scale)


def compose_large_tabbed(instance, appearance, annotation, bounds, profile):
    if not isinstance(instance.geometry, large_tabbed_geometry_t):
        raise TypeError("large tabbed composer received incompatible geometry")
    g = instance.geometry
    fitted, scale = fit_physical_rect(bounds, float(g.body_width_mm + g.lead_length_mm), float(g.body_height_mm), profile)
    body_w = float(g.body_width_mm) * scale
    body = rect_t(fitted.left, fitted.bottom, body_w, fitted.height)
    tab = rect_t(fitted.left + body_w * .08, body.top - fitted.height * .12, body_w * .84, fitted.height * .12)
    return _parts(instance, appearance, annotation, fitted, body, tab, float(g.lead_length_mm) * scale, float(g.lead_pitch_mm) * scale)


def _inline(instance, appearance, annotation, bounds, profile):
    g = instance.geometry
    fitted, scale = fit_physical_rect(bounds, float(g.body_width_mm + g.lead_length_mm), float(g.body_height_mm), profile)
    body_w = float(g.body_width_mm) * scale
    body = rect_t(fitted.left, fitted.bottom, body_w, fitted.height)
    return _parts(instance, appearance, annotation, fitted, body, None, float(g.lead_length_mm) * scale, float(g.lead_pitch_mm) * scale)


def _parts(instance, appearance, annotation, fitted, body, tab, lead_h, pitch):
    cx = body.right
    lead_w = max(.8, pitch * .25)
    leads = tuple(rect_t(cx, fitted.bottom + fitted.height / 2 + (index - 1) * pitch - lead_w / 2, lead_h, lead_w) for index in range(3))
    primitives = [*(filled_rect(item, appearance.lead_colour) for item in leads), filled_rect(body, appearance.body_colour)]
    if tab is not None:
        primitives.append(filled_rect(tab, appearance.body_colour))
    # Terminal captions are intentionally omitted until the body-specific
    # caption clearances are defined for each outline family.
    return package_plan(primitives, fitted)
