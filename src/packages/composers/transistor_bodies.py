"""Typed transistor body composers for shipped tabbed and TO-204 outlines."""

from __future__ import annotations

from decimal import Decimal
from math import cos, radians, sin
from typing import TypeVar

from src.drawing.primitives import circle_t, primitive_t
from src.drawing.styles import fill_t
from src.packages.annotations import (
    body_lead_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.annotations import package_plan
from src.packages.helpers.leaded_side_view import (
    compose_leaded_side_view,
    edge_recess_t,
    hole_lobes_t,
    recess_shape_t,
    side_lead,
    side_lead_t,
    side_view_t,
)
from src.packages.helpers.metal_can import (
    CAN_RIM_STROKE,
    HOLE_FILL,
    TO204_SEAL,
    radial_caption,
    ringed_pin,
    to3_outline,
)
from src.packages.helpers.placement import centred_prepared_text, fit_physical_rect
from src.packages.models import (
    inline_geometry_t,
    large_tabbed_geometry_t,
    resolved_package_instance_t,
    tabbed_inline_geometry_t,
    to204_geometry_t,
    to243_geometry_t,
)
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    enlarged_package_profile,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

# JEDEC TO-204AA: the two pins are 10.92 mm apart.
_TO204_PIN_SPACING_MM = 10.92
# Legacy seal ring: outer diameter 3 x the pin core.
_PIN_RING_SCALE = 3.0
# Legacy 9aa1b63 TO-225 moulding: three lugs round the hole. onsemi 77-09
# note 3 makes their number and shape optional, so other makers differ.
_TO225_LOBES = hole_lobes_t(count=3, radius_ratio=0.65, offset_ratio=1.05)
# Drawn lead length as a fraction of the body height. The large outlines
# trade lead length for body size so their edge features stay legible and
# TO-264 stays larger than TO-247, and TO-247 than TO-220.
_TO247_LEAD_BODY_RATIO = 0.55
_TO264_LEAD_BODY_RATIO = 0.4
# Shortest drawn lead, as a fraction of the body, when captions need room.
_MINIMUM_LEAD_BODY_RATIO = 0.45
# SOT-89 moulded bevel and tab chamfer (Vishay 72710 form; sizes
# illustrative) and its small-package enlargement.
_TO243_BORDER_MM = 0.2
_TO243_TAB_CHAMFER_MM = 0.35
_TO243_ENLARGEMENT = Decimal("1.3")


_G = TypeVar("_G")


def _inputs(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    profile: composer_visual_profile_t,
    geometry_type: type[_G],
    name: str,
) -> tuple[_G, body_lead_appearance_t, package_visual_profile_t]:
    """Narrow the composer inputs or raise for an incompatible combination."""
    geometry = instance.geometry
    if (
        not isinstance(geometry, geometry_type)
        or not isinstance(appearance, body_lead_appearance_t)
        or not isinstance(profile, package_visual_profile_t)
    ):
        raise TypeError(f"{name} composer received incompatible physical inputs")
    return geometry, appearance, profile


def _mm(value) -> float | None:
    return None if value is None else float(value)


def _visual_lead(physical: float, body_height: float) -> float:
    """Visual profile: draw leads no longer than the body is tall."""
    return min(physical, body_height)


def compose_to225(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-126/TO-225: moulded body with a moulded-in mounting hole."""
    g, body_appearance, body_profile = _inputs(
        instance, appearance, visual_profile, inline_geometry_t, "TO-225"
    )
    height = float(g.body_height_mm)
    return compose_leaded_side_view(
        instance,
        body_appearance,
        annotation,
        bounds,
        body_profile,
        side_view_t(
            float(g.body_width_mm),
            height,
            0.0,
            _visual_lead(float(g.lead_length_mm), height),
            float(g.lead_pitch_mm),
            None if g.hole_diameter_mm is None else float(g.hole_diameter_mm),
            hole_offset_mm=_mm(g.hole_offset_mm),
            hole_lobes=_TO225_LOBES,
            lead=side_lead(g.lead_form),
            minimum_lead_length_mm=height * _MINIMUM_LEAD_BODY_RATIO,
        ),
    )


def compose_to218(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-218: moulded body below an exposed metal tab with a hole."""
    g, body_appearance, body_profile = _inputs(
        instance, appearance, visual_profile, tabbed_inline_geometry_t, "TO-218"
    )
    height = float(g.body_length_mm)
    return compose_leaded_side_view(
        instance,
        body_appearance,
        annotation,
        bounds,
        body_profile,
        side_view_t(
            float(g.body_width_mm),
            height,
            float(g.tab_length_mm),
            _visual_lead(float(g.lead_length_mm), height),
            float(g.lead_pitch_mm),
            float(g.hole_diameter_mm),
            hole_offset_mm=_mm(g.hole_offset_mm),
            tab_chamfer_mm=_mm(g.tab_chamfer_mm),
            recesses=(
                edge_recess_t(
                    recess_shape_t.SCALLOP,
                    float(g.scallop_offset_mm),
                    float(g.scallop_diameter_mm),
                    float(g.scallop_diameter_mm) / 2.0,
                ),
            ),
            lead=side_lead(g.lead_form),
            minimum_lead_length_mm=height * _MINIMUM_LEAD_BODY_RATIO,
        ),
    )


def compose_to247(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-247: fully moulded body with a hole and side recesses."""
    return _compose_large_tabbed(
        instance,
        appearance,
        annotation,
        bounds,
        visual_profile,
        _TO247_LEAD_BODY_RATIO,
    )


def compose_to264(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-264: the larger moulded body with large and small edge divots."""
    return _compose_large_tabbed(
        instance,
        appearance,
        annotation,
        bounds,
        visual_profile,
        _TO264_LEAD_BODY_RATIO,
    )


def _compose_large_tabbed(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
    lead_body_ratio: float,
) -> package_primitive_plan_t:
    g, body_appearance, body_profile = _inputs(
        instance, appearance, visual_profile, large_tabbed_geometry_t, "large tabbed"
    )
    height = float(g.body_height_mm)
    recesses = tuple(
        edge_recess_t(
            recess_shape_t.DIVOT,
            float(item.station_mm),
            float(item.width_mm),
            float(item.depth_mm),
        )
        for item in g.edge_divots
    )
    if g.edge_notches:
        recesses += (
            edge_recess_t(
                recess_shape_t.NOTCH,
                float(g.scallop_offset_mm),
                float(g.scallop_width_mm),
                float(g.scallop_height_mm),
            ),
        )
    return compose_leaded_side_view(
        instance,
        body_appearance,
        annotation,
        bounds,
        body_profile,
        side_view_t(
            float(g.body_width_mm),
            height,
            0.0,
            min(float(g.lead_length_mm), height * lead_body_ratio),
            float(g.lead_pitch_mm),
            float(g.hole_diameter_mm),
            hole_offset_mm=float(g.scallop_offset_mm),
            recesses=recesses,
            lead=side_lead(g.lead_form),
            minimum_lead_length_mm=height * _MINIMUM_LEAD_BODY_RATIO,
        ),
    )


def compose_to243(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-243 (SOT-89) top view: body, three leads, heat-transfer tab.

    The tab is drawn on the side opposite the leads; it is electrically the
    middle terminal (topology terminal 2), so it carries no separate caption.
    """
    g, body_appearance, body_profile = _inputs(
        instance, appearance, visual_profile, to243_geometry_t, "TO-243"
    )
    return compose_leaded_side_view(
        instance,
        body_appearance,
        annotation,
        bounds,
        enlarged_package_profile(body_profile, _TO243_ENLARGEMENT),
        side_view_t(
            float(g.body_width_mm),
            float(g.body_height_mm),
            float(g.heat_transfer_length_mm),
            float(g.lead_length_mm),
            float(g.lead_pitch_mm),
            None,
            tab_width_mm=float(g.heat_transfer_width_mm),
            tab_chamfer_mm=_TO243_TAB_CHAMFER_MM,
            lead=side_lead_t(float(g.lead_width_mm)),
            centre_lead=None
            if g.centre_lead_width_mm is None
            else side_lead_t(float(g.centre_lead_width_mm)),
            border_mm=_TO243_BORDER_MM,
        ),
    )


def compose_to204(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    """TO-204 (TO-3) underside: legacy flange outline, two mounting holes and
    two glass-sealed pins with radial captions.

    Pins ``1`` and ``2`` are drawn at +65 and -65 degrees (the approved
    underside geometry); the terminal whose conductive group is ``case`` is
    the can. What each terminal connects to comes from the part's pinout data.
    """
    g, body_appearance, body_profile = _inputs(
        instance, appearance, visual_profile, to204_geometry_t, "TO-204"
    )
    terminals = instance.topology.terminals
    case = tuple(item for item in terminals if item.conductive_group == "case")
    numbered = tuple(item for item in terminals if item.conductive_group != "case")
    if len(case) != 1 or len(numbered) != 2:
        raise ValueError("TO-204 composer requires two pins plus the case")
    fitted, scale = fit_physical_rect(
        bounds,
        float(g.body_tip_to_tip_mm),
        float(g.body_flat_to_flat_mm),
        body_profile,
    )
    centre = point_t(fitted.left + fitted.width / 2, fitted.bottom + fitted.height / 2)
    primitives: list[primitive_t] = [
        to3_outline(
            centre,
            float(g.body_tip_to_tip_mm) * scale / 2.0,
            float(g.body_centre_arc_radius_mm) * scale,
            float(g.body_corner_radius_mm) * scale,
        )
    ]
    hole_radius = float(g.mount_hole_diameter_mm) * scale / 2.0
    half_pitch = float(g.mount_hole_pitch_mm) * scale / 2.0
    for side in (-1.0, 1.0):
        primitives.append(
            circle_t(
                point_t(centre.x + side * half_pitch, centre.y),
                hole_radius,
                stroke=CAN_RIM_STROKE,
                fill=fill_t(HOLE_FILL),
            )
        )
    ring = _TO204_PIN_SPACING_MM / 2.0 / sin(radians(65.0)) * scale
    pin_radius = max(0.4, float(g.lead_diameter_mm) * scale / 2.0)
    pins = tuple(
        point_t(
            centre.x + ring * cos(radians(float(angle))),
            centre.y + ring * sin(radians(float(angle))),
        )
        for angle in (g.pin_arc_start_degrees, g.pin_arc_stop_degrees)
    )
    for pin in pins:
        primitives.extend(ringed_pin(pin, pin_radius, _PIN_RING_SCALE, TO204_SEAL))
    captions = {
        item.terminal_id: item.prepared_text for item in annotation.terminal_captions
    }
    if set(captions).difference(item.terminal_id for item in terminals):
        raise ValueError("terminal caption is not in package topology")
    case_text = captions.get(case[0].terminal_id)
    if case_text is not None:
        # The case terminal is the can itself: caption on the flange, between
        # the pins and the left mounting hole.
        primitives.append(
            centred_prepared_text(
                case_text, point_t(centre.x - half_pitch / 2.0, centre.y)
            )
        )
    for terminal, pin in zip(numbered, pins, strict=True):
        text = captions.get(terminal.terminal_id)
        if text is not None:
            primitives.append(
                radial_caption(text, centre, pin, pin_radius * _PIN_RING_SCALE)
            )
    return package_plan(primitives, bounds)
