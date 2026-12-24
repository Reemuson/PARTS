"""Generic TO-220 physical package composition (horizontal side view)."""

from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.leaded_side_view import (
    compose_leaded_side_view,
    side_lead,
    side_view_t,
)
from src.packages.models import resolved_package_instance_t, to220_geometry_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import rect_t
from src.planning.models import package_primitive_plan_t

# Lead slots on the 2.54 mm grid: TO-220AB uses all three, TO-220AC the outer
# two, as drawn in the TO-220AC reference.
_LEAD_POSITIONS = {3: (0, 1, 2), 2: (0, 2)}
# Shortest drawn lead, as a fraction of the body, when captions need room.
_MINIMUM_LEAD_BODY_RATIO = 0.45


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
    body_length = float(g.body_length_mm)
    return compose_leaded_side_view(
        instance,
        appearance,
        annotation,
        bounds,
        visual_profile,
        side_view_t(
            float(g.body_width_mm),
            body_length,
            float(g.tab_length_mm),
            # Visual profile: leads no longer than the body.
            min(float(g.lead_length_mm), body_length),
            float(g.lead_pitch_mm),
            None if g.hole_diameter_mm is None else float(g.hole_diameter_mm),
            # onsemi 221A and 221B: tab and body share width D.
            tab_width_mm=float(g.body_width_mm),
            lead_slots=positions,
            hole_offset_mm=None
            if g.hole_offset_mm is None
            else float(g.hole_offset_mm),
            lead=side_lead(g.lead_form),
            minimum_lead_length_mm=body_length * _MINIMUM_LEAD_BODY_RATIO,
        ),
    )
