"""TO-92 inline moulded package composition (horizontal side view)."""

from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.leaded_side_view import (
    compose_leaded_side_view,
    side_body_t,
    side_lead,
    side_view_t,
)
from src.packages.models import inline_geometry_t, resolved_package_instance_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import rect_t
from src.planning.models import package_primitive_plan_t

# Visual profile: leads drawn at most twice the body length (legacy look),
# not their full physical length.
_LEAD_BODY_RATIO = 2.0


def compose_to92(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if (
        not isinstance(instance.geometry, inline_geometry_t)
        or not isinstance(appearance, body_lead_appearance_t)
        or not isinstance(visual_profile, package_visual_profile_t)
    ):
        raise TypeError("TO-92 composer received incompatible physical inputs")
    g = instance.geometry
    body_length = float(g.body_height_mm)
    return compose_leaded_side_view(
        instance,
        appearance,
        annotation,
        bounds,
        visual_profile,
        side_view_t(
            float(g.body_width_mm),
            body_length,
            0.0,
            min(float(g.lead_length_mm), body_length * _LEAD_BODY_RATIO),
            float(g.lead_pitch_mm),
            body=side_body_t.ROUNDED_FACE,
            lead=side_lead(g.lead_form),
        ),
    )
