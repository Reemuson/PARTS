"""Typed transistor body composers for shipped tabbed and TO-204 outlines."""

from __future__ import annotations

from math import cos, radians, sin

from src.drawing.primitives import circle_t, ellipse_t, primitive_t
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.annotations import package_plan
from src.packages.helpers.leaded_front_view import (
    compose_leaded_front_view,
    front_view_t,
)
from src.packages.helpers.placement import centred_prepared_text, fit_physical_rect
from src.packages.models import (
    inline_geometry_t,
    large_tabbed_geometry_t,
    resolved_package_instance_t,
    tabbed_inline_geometry_t,
    to204_geometry_t,
)
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

# JEDEC TO-204AA: the two pins are 10.92 mm apart.
_TO204_PIN_SPACING_MM = 10.92
_OUTLINE = stroke_t(colour_t(0.25, 0.25, 0.25), 0.4)
_HOLE = colour_t(1.0, 1.0, 1.0)
_PIN = colour_t(0.35, 0.35, 0.35)


def _check(instance, appearance, profile, geometry_type, name: str) -> None:
    if (
        not isinstance(instance.geometry, geometry_type)
        or not isinstance(appearance, body_lead_appearance_t)
        or not isinstance(profile, package_visual_profile_t)
    ):
        raise TypeError(f"{name} composer received incompatible physical inputs")


def _visual_lead(physical: float, body_height: float) -> float:
    """Visual profile: draw leads no longer than the body is tall."""
    return min(physical, body_height)


def compose_to225(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-126/TO-225: moulded body with a moulded-in mounting hole."""
    _check(instance, appearance, profile, inline_geometry_t, "TO-225")
    g = instance.geometry
    height = float(g.body_height_mm)
    return compose_leaded_front_view(
        instance,
        appearance,
        annotation,
        bounds,
        profile,
        front_view_t(
            float(g.body_width_mm),
            height,
            0.0,
            _visual_lead(float(g.lead_length_mm), height),
            float(g.lead_pitch_mm),
            None if g.hole_diameter_mm is None else float(g.hole_diameter_mm),
        ),
    )


def compose_to218(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-218: moulded body below an exposed metal tab with a hole."""
    _check(instance, appearance, profile, tabbed_inline_geometry_t, "TO-218")
    g = instance.geometry
    height = float(g.body_length_mm)
    return compose_leaded_front_view(
        instance,
        appearance,
        annotation,
        bounds,
        profile,
        front_view_t(
            float(g.body_width_mm),
            height,
            float(g.tab_length_mm),
            _visual_lead(float(g.lead_length_mm), height),
            float(g.lead_pitch_mm),
            float(g.hole_diameter_mm),
        ),
    )


def compose_large_tabbed(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-247/TO-264: fully moulded body with a moulded-in hole."""
    _check(instance, appearance, profile, large_tabbed_geometry_t, "large tabbed")
    g = instance.geometry
    height = float(g.body_height_mm)
    return compose_leaded_front_view(
        instance,
        appearance,
        annotation,
        bounds,
        profile,
        front_view_t(
            float(g.body_width_mm),
            height,
            0.0,
            _visual_lead(float(g.lead_length_mm), height),
            float(g.lead_pitch_mm),
            float(g.hole_diameter_mm),
        ),
    )


def compose_to204(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-204 (TO-3) underside: metal can, two mounting holes, two pins.

    Topology terminal 1 is the case; terminals 2 and 3 are the pins at
    +65 and -65 degrees, matching the established legacy drawing. The case
    caption sits on the body between the left hole and the pins.
    """
    _check(instance, appearance, profile, to204_geometry_t, "TO-204")
    g = instance.geometry
    terminals = instance.topology.terminals
    if len(terminals) != 3:
        raise ValueError("TO-204 composer requires case plus two pins")
    fitted, scale = fit_physical_rect(
        bounds,
        float(g.body_tip_to_tip_mm),
        float(g.body_flat_to_flat_mm),
        profile,
    )
    centre = point_t(fitted.left + fitted.width / 2, fitted.bottom + fitted.height / 2)
    primitives: list[primitive_t] = [
        ellipse_t(fitted, stroke=_OUTLINE, fill=fill_t(appearance.body_colour))
    ]
    hole_radius = float(g.mount_hole_diameter_mm) * scale / 2.0
    half_pitch = float(g.mount_hole_pitch_mm) * scale / 2.0
    for side in (-1.0, 1.0):
        primitives.append(
            circle_t(
                point_t(centre.x + side * half_pitch, centre.y),
                hole_radius,
                stroke=_OUTLINE,
                fill=fill_t(_HOLE),
            )
        )
    ring = _TO204_PIN_SPACING_MM / 2.0 / sin(radians(65.0)) * scale
    pin_radius = max(0.5, float(g.lead_diameter_mm) * scale / 2.0)
    pins = tuple(
        point_t(
            centre.x + ring * cos(radians(float(angle))),
            centre.y + ring * sin(radians(float(angle))),
        )
        for angle in (g.pin_arc_start_degrees, g.pin_arc_stop_degrees)
    )
    for pin in pins:
        primitives.append(circle_t(pin, pin_radius, fill=fill_t(_PIN)))
    captions = {
        item.terminal_id: item.prepared_text for item in annotation.terminal_captions
    }
    if set(captions).difference(item.terminal_id for item in terminals):
        raise ValueError("terminal caption is not in package topology")
    case_text = captions.get(terminals[0].terminal_id)
    if case_text is not None:
        primitives.append(
            centred_prepared_text(case_text, point_t(centre.x - ring, centre.y))
        )
    for terminal, pin in zip(terminals[1:], pins, strict=True):
        text = captions.get(terminal.terminal_id)
        if text is not None:
            primitives.append(
                centred_prepared_text(
                    text,
                    point_t(pin.x + pin_radius + 0.6 + text.width / 2.0, pin.y),
                )
            )
    return package_plan(primitives, bounds)
