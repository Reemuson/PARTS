"""Shared legacy colour treatment for cylindrical diode bodies."""

from __future__ import annotations

from src.drawing.primitives import gradient_stop_t, linear_gradient_t
from src.drawing.styles import colour_t
from src.planning.geometry import point_t, rect_t


BLACK = colour_t(0.0, 0.0, 0.0)

_EPOXY_PALETTE = (
    colour_t(0.45, 0.45, 0.45),
    colour_t(0.30, 0.30, 0.30),
    colour_t(0.06, 0.06, 0.06),
)
_GLASS_PALETTE = (
    colour_t(0.90, 0.40, 0.10),
    colour_t(0.78, 0.32, 0.06),
    colour_t(0.40, 0.16, 0.03),
)
_METALLIC_PALETTE = (
    colour_t(0.90, 0.90, 0.92),
    colour_t(0.70, 0.70, 0.72),
    colour_t(0.35, 0.35, 0.38),
)
_BLUE_PALETTE = (
    colour_t(0.20, 0.65, 1.00),
    colour_t(0.00, 0.50, 0.78),
    colour_t(0.00, 0.25, 0.45),
)

_COLOUR_EQUALITY_TOLERANCE = 0.05
_NATURAL_BODY_THRESHOLD = 0.90
_METALLIC_BODY_THRESHOLD = 0.55
_BLUE_DOMINANCE = 0.15


def legacy_diode_body_gradient(
    bounds: rect_t,
    body_colour: colour_t,
) -> linear_gradient_t:
    """Construct the old top, middle and bottom cylindrical shading."""
    top, middle, bottom = _legacy_palette(body_colour)
    centre_x = bounds.left + bounds.width / 2.0
    return linear_gradient_t(
        bounds,
        point_t(centre_x, bounds.top),
        point_t(centre_x, bounds.bottom),
        (
            gradient_stop_t(0.0, top),
            gradient_stop_t(0.5, middle),
            gradient_stop_t(1.0, bottom),
        ),
    )


def legacy_diode_band_colour(
    body_colour: colour_t,
    lead_colour: colour_t,
    requested_colour: colour_t,
) -> colour_t:
    """Resolve the material-dependent polarity-band colour used previously."""
    palette = _legacy_palette(body_colour)
    if palette == _EPOXY_PALETTE:
        return lead_colour
    if palette in (_GLASS_PALETTE, _METALLIC_PALETTE, _BLUE_PALETTE):
        return BLACK
    return requested_colour


def _legacy_palette(
    body_colour: colour_t,
) -> tuple[colour_t, colour_t, colour_t]:
    """Map a resolved body colour to a legacy palette when one is recognisable."""
    red = body_colour.red
    green = body_colour.green
    blue = body_colour.blue
    lightness = (max(red, green, blue) + min(red, green, blue)) / 2.0
    channel_spread = max(red, green, blue) - min(red, green, blue)

    if blue - max(red, green) >= _BLUE_DOMINANCE:
        return _BLUE_PALETTE
    if channel_spread <= _COLOUR_EQUALITY_TOLERANCE:
        if lightness >= _NATURAL_BODY_THRESHOLD:
            return _GLASS_PALETTE
        if lightness >= _METALLIC_BODY_THRESHOLD:
            return _METALLIC_PALETTE
        return _EPOXY_PALETTE
    if red > green > blue:
        return _GLASS_PALETTE
    return _derived_palette(body_colour)


def _derived_palette(
    body_colour: colour_t,
) -> tuple[colour_t, colour_t, colour_t]:
    """Shade an uncommon colour without replacing its resolved hue."""
    return (
        _transform_colour(body_colour, scale=0.75, offset=0.25),
        body_colour,
        _transform_colour(body_colour, scale=0.45, offset=0.02),
    )


def _transform_colour(
    colour: colour_t,
    *,
    scale: float,
    offset: float,
) -> colour_t:
    """Apply a bounded affine colour transform while preserving alpha."""
    return colour_t(
        min(1.0, colour.red * scale + offset),
        min(1.0, colour.green * scale + offset),
        min(1.0, colour.blue * scale + offset),
        colour.alpha,
    )
