"""Pure axial cylindrical package composition."""

from __future__ import annotations

from src.drawing.primitives import (
    primitive_t,
    rounded_rectangle_t,
    validate_primitive_bounds,
)
from src.drawing.styles import fill_t
from src.packages.annotations import (
    axial_appearance_t,
    package_annotation_t,
    package_appearance_t,
)
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
)
from src.packages.models import (
    axial_cylindrical_geometry_t,
    resolved_package_instance_t,
)
from src.packages.visual_profiles import (
    axial_visual_profile_t,
    composer_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t


def compose_axial_cylindrical(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if not isinstance(instance.geometry, axial_cylindrical_geometry_t):
        raise TypeError("axial composer requires axial cylindrical geometry")
    if not isinstance(appearance, axial_appearance_t):
        raise TypeError("axial composer requires axial appearance")
    if not isinstance(visual_profile, axial_visual_profile_t):
        raise TypeError("axial composer requires an axial visual profile")
    if len(instance.topology.terminals) != 2:
        raise ValueError("axial composer requires explicit two-terminal topology")
    geometry = instance.geometry
    extension_ratio = visual_profile.lead_extension_body_ratio
    width_ratio = visual_profile.lead_width_body_ratio
    total_length = geometry.body_length_mm * (1 + 2 * extension_ratio)
    fitted, scale = fit_physical_rect(
        bounds,
        float(total_length),
        float(geometry.body_diameter_mm),
        visual_profile.physical_fit,
    )
    body_width = float(geometry.body_length_mm) * scale
    body_height = fitted.height
    lead_length = float(geometry.body_length_mm * extension_ratio) * scale
    lead_height = max(0.6, body_height * float(width_ratio))
    body = rect_t(fitted.left + lead_length, fitted.bottom, body_width, body_height)
    lead_y = fitted.bottom + (body_height - lead_height) / 2.0
    primitives: list[primitive_t] = [
        filled_rect(
            rect_t(fitted.left, lead_y, lead_length, lead_height),
            appearance.lead_colour,
        ),
        filled_rect(
            rect_t(body.right, lead_y, lead_length, lead_height), appearance.lead_colour
        ),
        rounded_rectangle_t(
            body,
            min(body.height * 0.35, body.width * 0.2),
            fill=fill_t(appearance.body_colour),
        ),
    ]
    if annotation.polarity_band is not None:
        terminal_ids = tuple(item.terminal_id for item in instance.topology.terminals)
        try:
            terminal_index = terminal_ids.index(annotation.polarity_band.terminal_id)
        except ValueError as error:
            raise ValueError(
                "polarity band terminal is not in package topology"
            ) from error
        band_width = max(body.width * 0.10, 0.6)
        band_left = body.left + body.width * (0.12 if terminal_index == 0 else 0.78)
        primitives.append(
            filled_rect(
                rect_t(band_left, body.bottom, band_width, body.height),
                annotation.polarity_band.colour,
            )
        )
    if annotation.body_marking is not None:
        primitives.append(
            centred_prepared_text(
                annotation.body_marking,
                point_t(body.left + body.width / 2.0, body.bottom + body.height / 2.0),
            )
        )
    for index, caption in enumerate(annotation.terminal_captions):
        ids = tuple(item.terminal_id for item in instance.topology.terminals)
        if caption.terminal_id not in ids:
            raise ValueError("terminal caption is not in package topology")
        terminal_index = ids.index(caption.terminal_id)
        centre_x = (
            fitted.left + lead_length * 0.5
            if terminal_index == 0
            else body.right + lead_length * 0.5
        )
        primitives.append(
            centred_prepared_text(
                caption.prepared_text,
                point_t(centre_x, fitted.bottom + fitted.height * 0.5),
            )
        )
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result
