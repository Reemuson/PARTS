"""Radial capacitor body composers: disc, bead, radial can and box.

All four are front views with leads leaving the base, built on the shared
leaded front-view construction. Component meaning (polarity, marking, colour)
arrives as typed appearance and annotation from the capacitor family.
"""

from __future__ import annotations

from typing import TypeVar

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
from src.packages.helpers.dipped_radial import (
    compose_dipped_radial,
    dipped_body_t,
)
from src.packages.models import (
    box_geometry_t,
    radial_bead_geometry_t,
    radial_can_geometry_t,
    radial_disc_geometry_t,
    resolved_package_instance_t,
)
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import rect_t
from src.planning.models import package_primitive_plan_t

_G = TypeVar("_G")
# Visual profile: radial leads are drawn at a fraction of the body height
# rather than their full (often 20 mm+) length.
_LEAD_BODY_FRACTION = 0.7
# A dipped bead's face is roughly as tall as it is wide.
_BEAD_FACE_ASPECT = 0.9


def _inputs(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    profile: composer_visual_profile_t,
    geometry_type: type[_G],
    name: str,
) -> tuple[_G, body_lead_appearance_t, package_visual_profile_t]:
    geometry = instance.geometry
    if (
        not isinstance(geometry, geometry_type)
        or not isinstance(appearance, body_lead_appearance_t)
        or not isinstance(profile, package_visual_profile_t)
    ):
        raise TypeError(f"{name} composer received incompatible physical inputs")
    if len(instance.topology.terminals) != 2:
        raise ValueError(f"{name} composer requires two terminals")
    return geometry, appearance, profile


def compose_capacitor_disc(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    g, body, profile = _inputs(
        instance, appearance, visual_profile, radial_disc_geometry_t, "disc"
    )
    diameter = float(g.body_diameter_mm)
    return compose_dipped_radial(
        instance,
        body,
        annotation,
        bounds,
        profile,
        body=dipped_body_t.DISC,
        body_width_mm=diameter,
        body_height_mm=diameter,
        lead_pitch_mm=float(g.lead_pitch_mm),
        lead_diameter_mm=float(g.lead_diameter_mm),
    )


def compose_capacitor_bead(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """Rectangular dipped monolithic THT ceramic: body length by body width
    (thickness direction seen edge-on as the face height), as legacy drew."""
    g, body, profile = _inputs(
        instance, appearance, visual_profile, radial_bead_geometry_t, "bead"
    )
    return compose_dipped_radial(
        instance,
        body,
        annotation,
        bounds,
        profile,
        body=dipped_body_t.BLOCK,
        body_width_mm=float(g.body_length_mm),
        body_height_mm=float(g.body_width_mm),
        lead_pitch_mm=float(g.lead_pitch_mm),
        lead_diameter_mm=float(g.lead_diameter_mm),
    )


def compose_capacitor_drop(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """Epoxy-dipped tantalum: largest diameter D and height H, as makers state."""
    g, body, profile = _inputs(
        instance, appearance, visual_profile, radial_can_geometry_t, "drop"
    )
    return compose_dipped_radial(
        instance,
        body,
        annotation,
        bounds,
        profile,
        body=dipped_body_t.DROP,
        body_width_mm=float(g.body_diameter_mm),
        body_height_mm=float(g.body_height_mm),
        lead_pitch_mm=float(g.lead_pitch_mm),
        lead_diameter_mm=float(g.lead_diameter_mm),
    )


def compose_radial_can(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    g, body, profile = _inputs(
        instance, appearance, visual_profile, radial_can_geometry_t, "radial can"
    )
    height = float(g.body_height_mm)
    return compose_leaded_front_view(
        instance,
        body,
        annotation,
        bounds,
        profile,
        front_view_t(
            float(g.body_diameter_mm),
            height,
            min(height, float(g.body_diameter_mm)) * _LEAD_BODY_FRACTION,
            float(g.lead_pitch_mm),
            shape=body_shape_t.CAN,
            lead_diameter_mm=float(g.lead_diameter_mm),
        ),
    )


def compose_box(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    g, body, profile = _inputs(
        instance, appearance, visual_profile, box_geometry_t, "box"
    )
    height = float(g.body_height_mm)
    return compose_leaded_front_view(
        instance,
        body,
        annotation,
        bounds,
        profile,
        front_view_t(
            float(g.body_length_mm),
            height,
            height * _LEAD_BODY_FRACTION,
            float(g.lead_pitch_mm),
            shape=body_shape_t.BOX,
            lead_diameter_mm=float(g.lead_diameter_mm),
        ),
    )
