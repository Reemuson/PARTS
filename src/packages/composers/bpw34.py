"""Front-view outline for the Vishay BPW34 flat photodiode package."""

from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.leaded_front_view import (
    body_shape_t,
    compose_leaded_front_view,
    front_view_t,
)
from src.packages.models import inline_geometry_t, resolved_package_instance_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import rect_t
from src.planning.models import package_primitive_plan_t


def compose_bpw34(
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
        raise TypeError("BPW34 composer received incompatible physical inputs")
    if len(instance.topology.terminals) != 2:
        raise ValueError("BPW34 package requires two terminals")
    geometry = instance.geometry
    return compose_leaded_front_view(
        instance,
        appearance,
        annotation,
        bounds,
        visual_profile,
        front_view_t(
            float(geometry.body_width_mm),
            float(geometry.body_height_mm),
            0.0,
            float(geometry.lead_length_mm),
            float(geometry.lead_pitch_mm),
            None,
            shape=body_shape_t.BOX,
        ),
    )
