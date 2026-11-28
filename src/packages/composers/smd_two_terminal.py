"""Pure shared two-terminal chip-package composition."""

from __future__ import annotations

from src.drawing.primitives import (
    primitive_t,
    rectangle_t,
    validate_primitive_bounds,
)
from src.drawing.styles import fill_t, stroke_t
from src.packages.annotations import (
    package_annotation_t,
    package_appearance_t,
    body_termination_appearance_t,
)
from src.packages.helpers.placement import (
    centred_prepared_text,
    filled_rect,
    scaled_to_fit,
    fit_physical_rect,
)
from src.packages.models import resolved_package_instance_t, two_terminal_smd_geometry_t
from src.packages.visual_profiles import (
    composer_visual_profile_t,
    package_visual_profile_t,
)
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t


_CAPTION_GAP = 1.0
_MARKING_WIDTH_FRACTION = 0.85
_MARKING_HEIGHT_FRACTION = 0.8
_BAND_WIDTH_FRACTION = 0.15
_OUTLINE_WIDTH = 0.3


def compose_two_terminal_smd(
    instance: resolved_package_instance_t,
    appearance: package_appearance_t,
    annotation: package_annotation_t,
    bounds: rect_t,
    visual_profile: composer_visual_profile_t,
) -> package_primitive_plan_t:
    if not isinstance(instance.geometry, two_terminal_smd_geometry_t):
        raise TypeError("chip composer requires two-terminal SMD geometry")
    if not isinstance(appearance, body_termination_appearance_t):
        raise TypeError("chip composer requires a typed SMD appearance")
    if not isinstance(visual_profile, package_visual_profile_t):
        raise TypeError("chip composer requires a package visual profile")
    if len(instance.topology.terminals) != 2:
        raise ValueError("chip composer requires explicit two-terminal topology")
    geometry = instance.geometry
    # Captions sit outside the pads so they never cover the body or band.
    side = max(
        (item.prepared_text.width for item in annotation.terminal_captions),
        default=0.0,
    )
    side = side + _CAPTION_GAP if side else 0.0
    if bounds.width <= 2.0 * side:
        raise ValueError("chip captions leave no room for the package")
    package_bounds = rect_t(
        bounds.left + side, bounds.bottom, bounds.width - 2.0 * side, bounds.height
    )
    total_length = geometry.body_length_mm + 2 * geometry.pad_width_mm
    fitted, scale = fit_physical_rect(
        package_bounds,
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
        _body(body, appearance),
    ]
    if annotation.polarity_band is not None:
        ids = tuple(item.terminal_id for item in instance.topology.terminals)
        if annotation.polarity_band.terminal_id not in ids:
            raise ValueError("polarity band terminal is not in package topology")
        # Legacy cathode stripe: inside the body, flush with the marked end.
        index = ids.index(annotation.polarity_band.terminal_id)
        band_width = body.width * _BAND_WIDTH_FRACTION
        band_left = body.left if index == 0 else body.right - band_width
        primitives.append(
            filled_rect(
                rect_t(band_left, body.bottom, band_width, body.height),
                annotation.polarity_band.colour,
            )
        )
    if annotation.body_marking is not None:
        marking = scaled_to_fit(
            annotation.body_marking,
            body.width * _MARKING_WIDTH_FRACTION,
            body.height * _MARKING_HEIGHT_FRACTION,
        )
        primitives.append(
            centred_prepared_text(
                marking, point_t(body.left + body.width / 2.0, centre_y)
            )
        )
    for caption in annotation.terminal_captions:
        ids = tuple(item.terminal_id for item in instance.topology.terminals)
        if caption.terminal_id not in ids:
            raise ValueError("terminal caption is not in package topology")
        half = caption.prepared_text.width / 2.0
        x = (
            left_pad.left - _CAPTION_GAP - half
            if ids.index(caption.terminal_id) == 0
            else right_pad.right + _CAPTION_GAP + half
        )
        primitives.append(
            centred_prepared_text(caption.prepared_text, point_t(x, centre_y))
        )
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result


def _body(body: rect_t, appearance: body_termination_appearance_t) -> primitive_t:
    if appearance.body_outline is None:
        return filled_rect(body, appearance.body_colour)
    return rectangle_t(
        body,
        stroke=stroke_t(appearance.body_outline, _OUTLINE_WIDTH),
        fill=fill_t(appearance.body_colour),
    )
