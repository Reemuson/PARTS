"""Pure component-neutral axial cylindrical package composition."""

from __future__ import annotations

from decimal import Decimal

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
from src.packages.helpers.annotations import CAPTION_GAP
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
_GROOVE_WIDTH_BODY_FRACTION = 0.045
_GROOVE_INSET_BODY_FRACTION = 0.12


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
    if visual_profile.minimum_lead_extension_body_ratio is not None:
        extension_ratio = _fitting_extension(geometry, bounds, visual_profile)
        extension_ratio = _extension_for_captions(
            geometry, annotation, bounds, visual_profile, extension_ratio
        )
    total_length = geometry.body_length_mm * (1 + 2 * extension_ratio)
    fitted, scale = fit_physical_rect(
        bounds,
        float(total_length),
        float(geometry.body_diameter_mm),
        visual_profile.physical_fit,
    )
    lead_width_ratio = float(visual_profile.lead_width_body_ratio)
    lead_mm = geometry.lead_diameter_mm
    if lead_mm is not None:
        lead_width_ratio = float(lead_mm / geometry.body_diameter_mm)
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
    corner = min(
        body.height * float(visual_profile.corner_radius_diameter_ratio),
        body.width / 2.0,
        body.height / 2.0,
    )
    polarity: tuple[primitive_t, ...] = ()
    if annotation.polarity_band is not None:
        try:
            terminal_index = terminal_ids.index(annotation.polarity_band.terminal_id)
        except ValueError as error:
            raise ValueError(
                "polarity band terminal is not in package topology"
            ) from error
        band_width = body.width * _BAND_WIDTH_BODY_FRACTION
        inset = body.width * float(visual_profile.band_inset_body_ratio)
        band_left = (
            body.left + inset
            if terminal_index == 0
            else body.right - band_width - inset
        )
        polarity = (
            filled_rect(
                rect_t(band_left, body.bottom, band_width, body.height),
                resolve_cylindrical_polarity_band_colour(
                    appearance.body_colour,
                    appearance.lead_colour,
                    annotation.polarity_band.colour,
                    appearance.material,
                ),
            ),
        )
    if appearance.groove_terminal is not None:
        polarity += _groove(body, terminal_ids.index(appearance.groove_terminal))
    if appearance.body_outline is None:
        surface = (
            gradient,
            *compose_body_bands(annotation.body_bands, body, outline=_BAND_OUTLINE),
        )
        if corner:
            # Rounded ends clip the polarity band with the body.
            primitives.append(
                clip_group_t(
                    rounded_rectangle_clip_t(body, corner), (*surface, *polarity)
                )
            )
        else:
            primitives.extend((*surface, *polarity))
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
                *polarity,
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
                    _caption_centre_y(
                        caption.prepared_text, bounds, lead_y + lead_width / 2.0
                    ),
                ),
            )
        )
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result


def _fitting_extension(
    geometry: axial_cylindrical_geometry_t,
    bounds: rect_t,
    profile: axial_visual_profile_t,
) -> Decimal:
    """Shorten the displayed leads first, so the body keeps nominal scale."""
    minimum = profile.minimum_lead_extension_body_ratio
    assert minimum is not None
    fit = profile.physical_fit
    scale = min(
        float(fit.nominal_points_per_mm) * float(fit.maximum_fit_scale),
        (bounds.height - 2.0) / float(geometry.body_diameter_mm),
    )
    # Fit padding each side: one point, or half the lead stroke, whose bounds
    # reach that far beyond the tips.
    lead_mm = geometry.lead_diameter_mm
    padding = 1.0 if lead_mm is None else max(1.0, float(lead_mm) * scale / 2.0)
    spare = (bounds.width - 2.0 * padding) / (float(geometry.body_length_mm) * scale)
    ratio = Decimal(str(round((spare - 1.0) / 2.0, 6)))
    return max(minimum, min(profile.lead_extension_body_ratio, ratio))


def _groove(body: rect_t, terminal_index: int) -> tuple[primitive_t, ...]:
    """The rolled seam near one end of a sleeved can: shadow and highlight."""
    width = max(0.5, body.width * _GROOVE_WIDTH_BODY_FRACTION)
    inset = body.width * _GROOVE_INSET_BODY_FRACTION
    left = body.left + inset if terminal_index == 0 else body.right - inset - 2 * width
    return (
        filled_rect(
            rect_t(left, body.bottom, width, body.height), colour_t(0, 0, 0, 0.55)
        ),
        filled_rect(
            rect_t(left + width, body.bottom, width, body.height),
            colour_t(1, 1, 1, 0.45),
        ),
    )


def _extension_for_captions(
    geometry: axial_cylindrical_geometry_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    profile: axial_visual_profile_t,
    ratio: Decimal,
) -> Decimal:
    """Lengthen the leads for a caption wider than they are, such as CASE.

    The body then gives up scale, because a caption must stay on its own side.
    """
    widest = max(
        (item.prepared_text.width for item in annotation.terminal_captions),
        default=0.0,
    )
    fit = profile.physical_fit
    full = float(fit.nominal_points_per_mm) * float(fit.maximum_fit_scale)
    # One point each side, or half the lead stroke if that is more.
    lead_mm = float(geometry.lead_diameter_mm or 0)
    available = bounds.width - 2.0 * max(1.0, lead_mm * full / 2.0)
    if available <= 2.0 * widest:
        raise ValueError("terminal captions are too wide for the package region")
    length = float(geometry.body_length_mm)
    scale = min(
        full,
        available / (length * float(1 + 2 * ratio)),
        (bounds.height - 2.0) / float(geometry.body_diameter_mm),
    )
    if length * float(ratio) * scale >= widest:
        return ratio
    body = min(length * scale, available - 2.0 * widest)
    # Rounded up, so the lead never ends a fraction short of its caption.
    return Decimal(str(round(widest / body + 1e-4, 6)))


def _caption_centre_y(
    prepared_text: prepared_text_t,
    bounds: rect_t,
    lead_top: float,
) -> float:
    """Place a caption one gap above its lead, inside the bounds."""
    if prepared_text.height > bounds.height:
        raise ValueError("terminal caption height exceeds package bounds")
    desired_centre = lead_top + CAPTION_GAP + prepared_text.height / 2.0
    return min(desired_centre, bounds.top - prepared_text.height / 2.0)
