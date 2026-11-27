"""Generic TO-220 physical package composition."""

from src.drawing.primitives import primitive_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.annotations import (
    append_lead_caption_row,
    caption_row_height,
    package_plan,
)
from src.packages.helpers.placement import filled_rect, fit_physical_rect
from src.packages.models import resolved_package_instance_t, to220_geometry_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t


# Lead slots on the 2.54 mm grid: TO-220AB uses all three, TO-220AC the outer two.
_LEAD_POSITIONS = {3: (0, 1, 2), 2: (0, 2)}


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
    positions = _LEAD_POSITIONS.get(len(instance.topology.terminals))
    if positions is None:
        raise ValueError("TO-220 composer supports two or three leads")
    caption_height = caption_row_height(annotation)
    package_bounds = rect_t(
        bounds.left,
        bounds.bottom + caption_height,
        bounds.width,
        bounds.height - caption_height,
    )
    total = float(g.tab_length_mm + g.body_length_mm + g.lead_length_mm)
    fitted, scale = fit_physical_rect(
        package_bounds, float(g.body_width_mm), total, visual_profile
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
        for index in positions
    )
    primitives: list[primitive_t] = [
        *(filled_rect(item, appearance.lead_colour) for item in leads),
        filled_rect(body, appearance.body_colour),
        filled_rect(tab, appearance.body_colour),
    ]
    append_lead_caption_row(
        primitives,
        instance,
        annotation,
        tuple(point_t(item.left + item.width / 2, item.bottom) for item in leads),
        bounds,
    )
    return package_plan(primitives, bounds)
