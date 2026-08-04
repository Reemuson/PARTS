"""Pure shared two-terminal chip-package composition."""

from __future__ import annotations

from src.drawing.primitives import primitive_t, validate_primitive_bounds
from src.packages.annotations import (
    package_annotation_t,
    package_appearance_t,
    smd_ceramic_capacitor_appearance_t,
    smd_diode_appearance_t,
    smd_resistor_appearance_t,
)
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
)
from src.packages.models import resolved_package_instance_t, two_terminal_smd_geometry_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t


SMD_APPEARANCES = (
    smd_resistor_appearance_t,
    smd_ceramic_capacitor_appearance_t,
    smd_diode_appearance_t,
)


def compose_two_terminal_smd(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if not isinstance(instance.geometry, two_terminal_smd_geometry_t):
        raise TypeError("chip composer requires two-terminal SMD geometry")
    if not isinstance(appearance, SMD_APPEARANCES):
        raise TypeError("chip composer requires a typed SMD appearance")
    if not isinstance(visual_profile, package_visual_profile_t):
        raise TypeError("chip composer requires a package visual profile")
    if len(instance.topology.terminals) != 2:
        raise ValueError("chip composer requires explicit two-terminal topology")
    geometry = instance.geometry
    total_length = geometry.body_length_mm + 2 * geometry.pad_width_mm
    fitted, scale = fit_physical_rect(
        bounds,
        float(total_length),
        float(max(geometry.body_width_mm, geometry.pad_height_mm)),
        visual_profile,
    )
    pad_width = float(geometry.pad_width_mm) * scale
    pad_height = float(geometry.pad_height_mm) * scale
    body_width = float(geometry.body_length_mm) * scale
    body_height = float(geometry.body_width_mm) * scale
    centre_y = fitted.bottom + fitted.height / 2.0
    body = rect_t(
        fitted.left + pad_width, centre_y - body_height / 2.0, body_width, body_height
    )
    left_pad = rect_t(fitted.left, centre_y - pad_height / 2.0, pad_width, pad_height)
    right_pad = rect_t(body.right, centre_y - pad_height / 2.0, pad_width, pad_height)
    primitives: list[primitive_t] = [
        filled_rect(left_pad, appearance.termination_colour),
        filled_rect(right_pad, appearance.termination_colour),
        filled_rect(body, appearance.body_colour),
    ]
    if annotation.polarity_band is not None:
        ids = tuple(item.terminal_id for item in instance.topology.terminals)
        if annotation.polarity_band.terminal_id not in ids:
            raise ValueError("polarity band terminal is not in package topology")
        index = ids.index(annotation.polarity_band.terminal_id)
        band_left = body.left + body.width * (0.08 if index == 0 else 0.82)
        primitives.append(
            filled_rect(
                rect_t(band_left, body.bottom, body.width * 0.10, body.height),
                annotation.polarity_band.colour,
            )
        )
    if annotation.body_marking is not None:
        primitives.append(
            centred_prepared_text(
                annotation.body_marking, point_t(body.left + body.width / 2.0, centre_y)
            )
        )
    for caption in annotation.terminal_captions:
        ids = tuple(item.terminal_id for item in instance.topology.terminals)
        if caption.terminal_id not in ids:
            raise ValueError("terminal caption is not in package topology")
        target = left_pad if ids.index(caption.terminal_id) == 0 else right_pad
        primitives.append(
            centred_prepared_text(
                caption.prepared_text,
                point_t(target.left + target.width / 2.0, centre_y),
            )
        )
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result
