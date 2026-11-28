"""Shared material treatment for cylindrical electronic-package bodies."""

from __future__ import annotations

from math import pi, sin

from src.drawing.primitives import (
    gradient_stop_t,
    linear_gradient_t,
    primitive_t,
    rectangle_t,
)
from src.drawing.styles import colour_t, fill_t
from src.packages.models import package_material_t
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

_BLUE_DOMINANCE = 0.15

_HIGHLIGHT_SLICE_COUNT = 5
_HIGHLIGHT_MAXIMUM_ALPHA = 1.0
_HIGHLIGHT_RED = 1.0
_HIGHLIGHT_GREEN = 1.0
_HIGHLIGHT_BLUE = 1.0


def compose_cylindrical_body_gradient(
    bounds: rect_t,
    body_colour: colour_t,
    material: package_material_t,
    *,
    palette: tuple[colour_t, colour_t, colour_t] | None = None,
) -> linear_gradient_t:
    """Construct the established three-stop cylindrical body shading."""
    top, middle, bottom = palette or _resolve_palette(body_colour, material)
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


def compose_cylindrical_highlight(
    bounds: rect_t,
) -> tuple[primitive_t, ...]:
    """Overlay a symmetric white highlight using real per-strip alpha.

    ReportLab's axial PDF shading ignores colour alpha, so a small fixed
    number of translucent strips is used instead. The sine-squared profile
    reaches zero at both edges and its maximum at the cylinder centre.
    """
    slice_height = bounds.height / _HIGHLIGHT_SLICE_COUNT
    primitives: list[primitive_t] = []

    for index in range(_HIGHLIGHT_SLICE_COUNT):
        centre_fraction = (index + 0.5) / _HIGHLIGHT_SLICE_COUNT
        profile = sin(pi * centre_fraction) ** 2
        alpha = _HIGHLIGHT_MAXIMUM_ALPHA * profile
        slice_bottom = bounds.bottom + index * slice_height
        height = (
            bounds.top - slice_bottom
            if index == _HIGHLIGHT_SLICE_COUNT - 1
            else slice_height
        )
        primitives.append(
            rectangle_t(
                rect_t(bounds.left, slice_bottom, bounds.width, height),
                fill=fill_t(
                    colour_t(
                        _HIGHLIGHT_RED,
                        _HIGHLIGHT_GREEN,
                        _HIGHLIGHT_BLUE,
                        alpha,
                    )
                ),
            )
        )

    return tuple(primitives)


def resolve_cylindrical_polarity_band_colour(
    body_colour: colour_t,
    termination_colour: colour_t,
    requested_colour: colour_t,
    material: package_material_t,
) -> colour_t:
    """Apply the established material-specific polarity-band treatment."""
    palette = _resolve_palette(body_colour, material)
    if palette == _EPOXY_PALETTE:
        return termination_colour
    if palette in (_GLASS_PALETTE, _METALLIC_PALETTE):
        return BLACK
    if palette == _BLUE_PALETTE:
        return requested_colour
    return requested_colour


def _resolve_palette(
    body_colour: colour_t,
    material: package_material_t,
) -> tuple[colour_t, colour_t, colour_t]:
    """Resolve an explicit material palette or derive one from a custom hue."""
    red = body_colour.red
    green = body_colour.green
    blue = body_colour.blue

    if material in (package_material_t.EPOXY, package_material_t.MOULDED):
        return _EPOXY_PALETTE
    if material is package_material_t.GLASS:
        return _GLASS_PALETTE
    if material is package_material_t.METAL:
        return _METALLIC_PALETTE
    if blue - max(red, green) >= _BLUE_DOMINANCE:
        return _BLUE_PALETTE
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
