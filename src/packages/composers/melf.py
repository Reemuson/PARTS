"""Pure component-neutral MELF package composition."""

from __future__ import annotations

from src.drawing.primitives import primitive_t
from src.drawing.styles import colour_t, stroke_t
from src.packages.annotations import (
    cylindrical_appearance_t,
    package_annotation_t,
    package_appearance_t,
    prepared_text_t,
)
from src.packages.helpers.annotations import package_plan
from src.packages.helpers.body_bands import compose_body_bands
from src.packages.helpers.cylindrical_body import (
    compose_cylindrical_body_gradient,
    resolve_cylindrical_polarity_band_colour,
)
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    fit_physical_rect,
)
from src.packages.models import (
    axial_cylindrical_geometry_t,
    package_material_t,
    resolved_package_instance_t,
)
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t

_BAND_OUTLINE = stroke_t(colour_t(0.2, 0.2, 0.2, 0.5), 0.3)
_END_CAP_WIDTH_DIAMETER_RATIO = 0.55
_END_CAP_HEIGHT_DIAMETER_RATIO = 1.15
_END_CAP_OVERLAP_BODY_RATIO = 0.02
_MINIMUM_END_CAP_OVERLAP = 0.40
_BAND_WIDTH_BODY_RATIO = 0.16
_CAPTION_GAP_END_CAP_RATIO = 0.60
_CAPTION_BASELINE_FONT_FRACTION = 0.35


def compose_melf(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if not isinstance(instance.geometry, axial_cylindrical_geometry_t):
        raise TypeError("MELF composer requires axial cylindrical geometry")
    if not isinstance(appearance, cylindrical_appearance_t):
        raise TypeError("MELF composer requires a cylindrical appearance")
    if not isinstance(visual_profile, package_visual_profile_t):
        raise TypeError("MELF composer requires a package visual profile")
    if len(instance.topology.terminals) != 2:
        raise ValueError("MELF composer requires explicit two-terminal topology")

    geometry = instance.geometry
    body_length_mm = float(geometry.body_length_mm)
    body_diameter_mm = float(geometry.body_diameter_mm)
    fitted, scale = fit_physical_rect(
        bounds,
        body_length_mm * (1.0 + 2.0 * _END_CAP_OVERLAP_BODY_RATIO),
        body_diameter_mm * _END_CAP_HEIGHT_DIAMETER_RATIO,
        visual_profile,
    )

    centre_x = fitted.left + fitted.width / 2.0
    centre_y = fitted.bottom + fitted.height / 2.0
    body_width = body_length_mm * scale
    body_height = body_diameter_mm * scale
    body = rect_t(
        centre_x - body_width / 2.0,
        centre_y - body_height / 2.0,
        body_width,
        body_height,
    )
    end_cap_width = min(
        body_diameter_mm * _END_CAP_WIDTH_DIAMETER_RATIO * scale,
        body.width / 2.0,
    )
    end_cap_height = body_diameter_mm * _END_CAP_HEIGHT_DIAMETER_RATIO * scale
    end_cap_overlap = max(
        body.width * _END_CAP_OVERLAP_BODY_RATIO,
        _MINIMUM_END_CAP_OVERLAP,
    )
    left_end_cap = rect_t(
        body.left - end_cap_overlap,
        centre_y - end_cap_height / 2.0,
        end_cap_width + end_cap_overlap,
        end_cap_height,
    )
    right_end_cap = rect_t(
        body.right - end_cap_width,
        centre_y - end_cap_height / 2.0,
        end_cap_width + end_cap_overlap,
        end_cap_height,
    )
    visible_body = _visible_body_between_caps(
        body,
        left_end_cap,
        right_end_cap,
    )

    primitives: list[primitive_t] = [
        compose_cylindrical_body_gradient(
            body,
            appearance.body_colour,
            appearance.material,
        ),
    ]
    primitives.extend(
        compose_body_bands(
            annotation.body_bands,
            visible_body,
            outline=_BAND_OUTLINE,
        )
    )
    terminal_ids = tuple(item.terminal_id for item in instance.topology.terminals)
    if annotation.polarity_band is not None:
        try:
            band_terminal_index = terminal_ids.index(
                annotation.polarity_band.terminal_id
            )
        except ValueError as error:
            raise ValueError(
                "polarity band terminal is not in package topology"
            ) from error
        band_width = min(
            body.width * _BAND_WIDTH_BODY_RATIO,
            visible_body.width,
        )
        band_left = _band_left(
            visible_body,
            band_width,
            band_terminal_index,
        )
        primitives.append(
            filled_rect(
                rect_t(
                    band_left,
                    visible_body.bottom,
                    band_width,
                    visible_body.height,
                ),
                resolve_cylindrical_polarity_band_colour(
                    appearance.body_colour,
                    appearance.termination_colour,
                    annotation.polarity_band.colour,
                    appearance.material,
                ),
            )
        )
    if annotation.body_marking is not None:
        primitives.append(
            centred_prepared_text(
                annotation.body_marking,
                point_t(centre_x, centre_y),
            )
        )
    primitives.extend(
        (
            compose_cylindrical_body_gradient(
                left_end_cap,
                appearance.termination_colour,
                package_material_t.METAL,
            ),
            compose_cylindrical_body_gradient(
                right_end_cap,
                appearance.termination_colour,
                package_material_t.METAL,
            ),
        )
    )
    captions = {
        caption.terminal_id: caption for caption in annotation.terminal_captions
    }
    if set(captions).difference(terminal_ids):
        raise ValueError("terminal caption is not in package topology")
    for terminal_index, terminal_id in enumerate(terminal_ids):
        caption = captions.get(terminal_id)
        if caption is None:
            continue
        primitives.append(
            _caption_primitive(
                caption.prepared_text,
                terminal_index,
                left_end_cap,
                right_end_cap,
                end_cap_width,
                centre_y,
                bounds,
            )
        )
    return package_plan(primitives, bounds)


def _band_left(
    visible_body: rect_t,
    band_width: float,
    terminal_index: int,
) -> float:
    """Place the polarity band immediately inboard of the selected end cap."""
    if terminal_index == 0:
        return visible_body.left
    return visible_body.right - band_width


def _visible_body_between_caps(
    body: rect_t,
    left_end_cap: rect_t,
    right_end_cap: rect_t,
) -> rect_t:
    """Return the cylindrical body area exposed between the two end caps."""
    visible_left = max(body.left, left_end_cap.right)
    visible_right = min(body.right, right_end_cap.left)
    visible_width = visible_right - visible_left
    if visible_width <= 0.0:
        raise ValueError("MELF end caps leave no visible body area")
    return rect_t(
        visible_left,
        body.bottom,
        visible_width,
        body.height,
    )


def _caption_primitive(
    text: prepared_text_t,
    terminal_index: int,
    left_end_cap: rect_t,
    right_end_cap: rect_t,
    end_cap_width: float,
    centre_y: float,
    bounds: rect_t,
) -> primitive_t:
    """Place one prepared caption beside its end cap using the old offsets."""
    if text.width > bounds.width or text.height > bounds.height:
        raise ValueError("terminal caption exceeds package bounds")
    gap = end_cap_width * _CAPTION_GAP_END_CAP_RATIO
    if terminal_index == 0:
        desired_centre_x = left_end_cap.left - gap - text.width / 2.0
    else:
        desired_centre_x = right_end_cap.right + gap + text.width / 2.0
    centre_x = min(
        bounds.right - text.width / 2.0,
        max(bounds.left + text.width / 2.0, desired_centre_x),
    )
    desired_origin_y = centre_y - text.style.font_size * _CAPTION_BASELINE_FONT_FRACTION
    centre_text_y = min(
        bounds.top - text.height / 2.0,
        max(
            bounds.bottom + text.height / 2.0,
            desired_origin_y + text.height / 2.0,
        ),
    )
    return centred_prepared_text(text, point_t(centre_x, centre_text_y))
