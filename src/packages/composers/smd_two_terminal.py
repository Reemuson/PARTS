"""Pure shared two-terminal chip-package composition."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

from src.drawing.primitives import (
    circle_t,
    close_path_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
    rectangle_t,
    rounded_rectangle_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import (
    package_annotation_t,
    package_appearance_t,
    body_termination_appearance_t,
    smd_finish_t,
)
from src.packages.helpers.annotations import CAPTION_GAP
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


_MARKING_WIDTH_FRACTION = 0.85
_MARKING_HEIGHT_FRACTION = 0.8
_BAND_WIDTH_FRACTION = 0.15
_OUTLINE_WIDTH = 0.3
_COMPRESSION_KNEE_FRACTION = 0.8
_BEVEL_HEIGHT_FRACTION = 0.16
_FOLD_WIDTH_PAD_FRACTION = 0.3
_FOLD = colour_t(0.58, 0.58, 0.58)
_CERAMIC_EDGE = colour_t(0.80, 0.79, 0.76)
_CERAMIC_MARGIN_HEIGHT_FRACTION = 0.07
_LED_FINISHES = frozenset(
    {smd_finish_t.LED_CHIP, smd_finish_t.LED_ROUND_CAVITY, smd_finish_t.LED_WINDOW}
)
# Lens width and height as fractions of the body. The round cavity is 2.4 mm in a
# 2.8 mm body (Kingbright AA3528); the others are read from outline figures.
_LED_CHIP_LENS = (0.74, 0.84)
_LED_CAVITY_HEIGHT_FRACTION = 2.4 / 2.8
_LED_WINDOW = (0.84, 0.86)
_LED_LENS_EDGE = stroke_t(colour_t(0.45, 0.45, 0.45), _OUTLINE_WIDTH)
_LED_CORNER_HEIGHT_FRACTION = 0.25
_TERMINATION_EDGE = stroke_t(colour_t(0.45, 0.45, 0.45), _OUTLINE_WIDTH)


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
    side = side + CAPTION_GAP if side else 0.0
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
        _ordered_profile(visual_profile, float(total_length), package_bounds.width),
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
    band_index = None
    if annotation.polarity_band is not None:
        ids = tuple(item.terminal_id for item in instance.topology.terminals)
        if annotation.polarity_band.terminal_id not in ids:
            raise ValueError("polarity band terminal is not in package topology")
        band_index = ids.index(annotation.polarity_band.terminal_id)
    inset = 0.0
    if appearance.finish is smd_finish_t.TANTALUM and band_index is not None:
        primitives[2] = _bevelled(body, appearance.body_colour, band_index)
        # The band sits inboard of the bevel.
        inset = body.height * _BEVEL_HEIGHT_FRACTION
    if appearance.finish in _LED_FINISHES:
        primitives.extend(_led_details(appearance, body, band_index, annotation))
    elif annotation.polarity_band is not None:
        # Legacy cathode stripe: inside the body at the marked end.
        band_width = body.width * _BAND_WIDTH_FRACTION
        band_left = (
            body.left + inset if band_index == 0 else body.right - band_width - inset
        )
        primitives.append(
            filled_rect(
                rect_t(band_left, body.bottom, band_width, body.height),
                annotation.polarity_band.colour,
            )
        )
    primitives.extend(_finish_details(appearance.finish, body, left_pad, right_pad))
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
            left_pad.left - CAPTION_GAP - half
            if ids.index(caption.terminal_id) == 0
            else right_pad.right + CAPTION_GAP + half
        )
        primitives.append(
            centred_prepared_text(caption.prepared_text, point_t(x, centre_y))
        )
    result = package_primitive_plan_t(tuple(primitives))
    validate_primitive_bounds(result.primitives, bounds)
    return result


def _ordered_profile(
    profile: package_visual_profile_t, length_mm: float, width: float
) -> package_visual_profile_t:
    """Limit the scale of long outlines so drawn length still orders them.

    Without this, every outline too long for the region is clamped to the same
    width. It applies when the profile names the longest outline it must show:
    outlines up to the knee keep the profile scale, longer ones share the rest
    of the width and the longest fills it.
    """
    if profile.longest_outline_mm is None:
        return profile
    nominal = float(profile.nominal_points_per_mm)
    full = nominal * float(profile.maximum_fit_scale)
    available = width - 2.0
    longest = full * float(profile.longest_outline_mm)
    knee = available * _COMPRESSION_KNEE_FRACTION
    natural = full * length_mm
    if longest <= available or natural <= knee:
        return profile
    drawn = knee + (available - knee) * (natural - knee) / (longest - knee)
    return replace(
        profile,
        maximum_fit_scale=Decimal(str(round(drawn / length_mm / nominal, 6))),
    )


def _bevelled(body: rect_t, colour: colour_t, index: int) -> path_t:
    """Tantalum moulding with the positive-end bevel (KEMET T491 drawing)."""
    cut = body.height * _BEVEL_HEIGHT_FRACTION
    end, inward = (body.left, cut) if index == 0 else (body.right, -cut)
    other = body.right if index == 0 else body.left
    corners = (
        point_t(other, body.bottom),
        point_t(end + inward, body.bottom),
        point_t(end, body.bottom + cut),
        point_t(end, body.top - cut),
        point_t(end + inward, body.top),
        point_t(other, body.top),
    )
    return path_t(
        (
            move_to_t(corners[0]),
            *(line_to_t(item) for item in corners[1:]),
            close_path_t(),
        ),
        fill=fill_t(colour),
    )


def _led_details(
    appearance: body_termination_appearance_t,
    body: rect_t,
    band_index: int | None,
    annotation: package_annotation_t,
) -> list[primitive_t]:
    """Lens or reflector window, with a mark at the cathode when it is known."""
    if appearance.lens_colour is None:
        raise ValueError("LED finish requires a lens colour")
    lens = fill_t(appearance.lens_colour)
    cx, cy = body.left + body.width / 2.0, body.bottom + body.height / 2.0
    result: list[primitive_t] = []
    band = annotation.polarity_band
    if appearance.finish is smd_finish_t.LED_CHIP:
        width, height = (
            body.width * _LED_CHIP_LENS[0],
            body.height * _LED_CHIP_LENS[1],
        )
        if band is not None:
            # In the substrate margin between the lens and the cathode end.
            margin = (body.width - width) / 2.0
            left = body.left if band_index == 0 else body.right - margin
            result.append(
                filled_rect(rect_t(left, body.bottom, margin, body.height), band.colour)
            )
        result.append(
            rounded_rectangle_t(
                rect_t(cx - width / 2.0, cy - height / 2.0, width, height),
                height * 0.12,
                stroke=_LED_LENS_EDGE,
                fill=lens,
            )
        )
        return result
    if appearance.finish is smd_finish_t.LED_ROUND_CAVITY:
        radius = body.height * _LED_CAVITY_HEIGHT_FRACTION / 2.0
        result.append(
            circle_t(point_t(cx, cy), radius, stroke=_LED_LENS_EDGE, fill=lens)
        )
    else:
        width, height = body.width * _LED_WINDOW[0], body.height * _LED_WINDOW[1]
        result.append(
            rounded_rectangle_t(
                rect_t(cx - width / 2.0, cy - height / 2.0, width, height),
                height * 0.1,
                stroke=_LED_LENS_EDGE,
                fill=lens,
            )
        )
    if band is not None:
        cut = body.height * _LED_CORNER_HEIGHT_FRACTION
        x, inward = (body.left, cut) if band_index == 0 else (body.right, -cut)
        result.append(
            path_t(
                (
                    move_to_t(point_t(x, body.bottom)),
                    line_to_t(point_t(x + inward, body.bottom)),
                    line_to_t(point_t(x, body.bottom + cut)),
                    close_path_t(),
                ),
                fill=fill_t(band.colour),
            )
        )
    return result


def _finish_details(
    finish: smd_finish_t, body: rect_t, left_pad: rect_t, right_pad: rect_t
) -> list[primitive_t]:
    result: list[primitive_t] = []
    if finish in {smd_finish_t.MOULDED, smd_finish_t.TANTALUM}:
        # Terminals folded over the ends of the moulding.
        width = left_pad.width * _FOLD_WIDTH_PAD_FRACTION
        result.extend(
            filled_rect(rect_t(x, left_pad.bottom, width, left_pad.height), _FOLD)
            for x in (left_pad.left, right_pad.right - width)
        )
    if finish is smd_finish_t.CHIP_RESISTOR:
        margin = body.height * _CERAMIC_MARGIN_HEIGHT_FRACTION
        result.extend(
            filled_rect(rect_t(body.left, y, body.width, margin), _CERAMIC_EDGE)
            for y in (body.bottom, body.top - margin)
        )
    if finish in {smd_finish_t.CHIP_RESISTOR, smd_finish_t.CERAMIC_CHIP}:
        half = _OUTLINE_WIDTH / 2.0
        result.extend(
            rectangle_t(
                rect_t(
                    pad.left + half,
                    pad.bottom + half,
                    max(0.0, pad.width - 2 * half),
                    max(0.0, pad.height - 2 * half),
                ),
                stroke=_TERMINATION_EDGE,
            )
            for pad in (left_pad, right_pad)
        )
    return result


def _body(body: rect_t, appearance: body_termination_appearance_t) -> primitive_t:
    if appearance.body_outline is None:
        return filled_rect(body, appearance.body_colour)
    return rectangle_t(
        body,
        stroke=stroke_t(appearance.body_outline, _OUTLINE_WIDTH),
        fill=fill_t(appearance.body_colour),
    )
