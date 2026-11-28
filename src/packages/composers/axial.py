"""Pure component-neutral axial cylindrical package composition."""

from __future__ import annotations

from src.drawing.primitives import (
    clip_group_t,
    line_t,
    rounded_rectangle_clip_t,
    rounded_rectangle_t,
    primitive_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, stroke_t
from src.packages.annotations import (
    axial_appearance_t,
    package_annotation_t,
    package_appearance_t,
    prepared_text_t,
)
from src.packages.helpers.body_bands import compose_body_bands
from src.packages.helpers.cylindrical_body import (
    compose_cylindrical_body_gradient,
    resolve_cylindrical_polarity_band_colour,
)
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
    scaled_to_fit,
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


_MINIMUM_LEAD_WIDTH = 0.7
_BAND_OUTLINE = stroke_t(colour_t(0.2, 0.2, 0.2, 0.5), 0.3)

_BAND_WIDTH_BODY_FRACTION = 0.16
_CAPTION_BASELINE_FONT_FRACTION = 0.35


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
    total_length = geometry.body_length_mm * (1 + 2 * extension_ratio)
    fitted, scale = fit_physical_rect(
        bounds,
        float(total_length),
        float(geometry.body_diameter_mm),
        visual_profile.physical_fit,
    )
    lead_width_ratio = float(visual_profile.lead_width_body_ratio)
    lead_width = max(_MINIMUM_LEAD_WIDTH, fitted.height * lead_width_ratio)
    if fitted.width + lead_width > bounds.width:
        # Primitive bounds include the stroke at the tips, even with butt caps.
        fitted, scale = fit_physical_rect(
            bounds,
            float(total_length),
            float(geometry.body_diameter_mm),
            visual_profile.physical_fit,
            padding=lead_width / 2.0,
        )
        lead_width = max(_MINIMUM_LEAD_WIDTH, fitted.height * lead_width_ratio)
    body_width = float(geometry.body_length_mm) * scale
    body_height = fitted.height
    lead_length = float(geometry.body_length_mm * extension_ratio) * scale
    body = rect_t(fitted.left + lead_length, fitted.bottom, body_width, body_height)
    lead_y = fitted.bottom + body_height / 2.0
    primitives: list[primitive_t] = [
        # Tin-plated lead in the shared metallic material, at the profile's
        # physical lead-to-body ratio (black leads were a WP-04d defect).
        line_t(
            point_t(fitted.left, lead_y),
            point_t(fitted.right, lead_y),
            stroke_t(appearance.lead_colour, lead_width),
        ),
    ]
    terminal_ids = tuple(item.terminal_id for item in instance.topology.terminals)
    gradient = compose_cylindrical_body_gradient(
        body,
        appearance.body_colour,
        appearance.material,
        palette=appearance.body_palette,
    )
    if appearance.body_outline is None:
        primitives.append(gradient)
        primitives.extend(
            compose_body_bands(annotation.body_bands, body, outline=_BAND_OUTLINE)
        )
    else:
        radius = min(body.width, body.height) / 4.0
        outline_width = min(0.32, radius / 2.0)
        inset = outline_width / 2.0
        bands = compose_body_bands(
            annotation.body_bands,
            body,
            outline=stroke_t(_BAND_OUTLINE.colour, min(0.20, body.width * 0.02)),
        )
        primitives.extend(
            (
                clip_group_t(
                    rounded_rectangle_clip_t(body, radius), (gradient, *bands)
                ),
                rounded_rectangle_t(
                    rect_t(
                        body.left + inset,
                        body.bottom + inset,
                        body.width - outline_width,
                        body.height - outline_width,
                    ),
                    radius - inset,
                    stroke=stroke_t(appearance.body_outline, outline_width),
                ),
            )
        )
    if annotation.polarity_band is not None:
        try:
            terminal_index = terminal_ids.index(annotation.polarity_band.terminal_id)
        except ValueError as error:
            raise ValueError(
                "polarity band terminal is not in package topology"
            ) from error
        band_width = body.width * _BAND_WIDTH_BODY_FRACTION
        band_left = body.left if terminal_index == 0 else body.right - band_width
        primitives.append(
            filled_rect(
                rect_t(band_left, body.bottom, band_width, body.height),
                resolve_cylindrical_polarity_band_colour(
                    appearance.body_colour,
                    appearance.lead_colour,
                    annotation.polarity_band.colour,
                    appearance.material,
                ),
            )
        )
    if annotation.body_marking is not None:
        marking = scaled_to_fit(
            annotation.body_marking, body.width * 0.8, body.height * 0.8
        )
        primitives.append(
            centred_prepared_text(
                marking,
                point_t(body.left + body.width / 2.0, body.bottom + body.height / 2.0),
            )
        )
    ids = terminal_ids
    for caption in annotation.terminal_captions:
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
                point_t(
                    centre_x,
                    _caption_centre_y(caption.prepared_text, bounds, lead_y),
                ),
            )
        )
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result


def _caption_centre_y(
    prepared_text: prepared_text_t,
    bounds: rect_t,
    lead_y: float,
) -> float:
    """Place a prepared caption at the old above-lead baseline position."""
    if prepared_text.height > bounds.height:
        raise ValueError("terminal caption height exceeds package bounds")
    desired_baseline = (
        lead_y + prepared_text.style.font_size * _CAPTION_BASELINE_FONT_FRACTION
    )
    desired_centre = desired_baseline + prepared_text.height / 2.0
    return min(desired_centre, bounds.top - prepared_text.height / 2.0)
