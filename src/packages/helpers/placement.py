"""Narrow deterministic placement helpers shared by proven package composers."""

from __future__ import annotations

from dataclasses import replace
from math import cos, pi, sin

from src.drawing.primitives import primitive_t, rectangle_t, text_run_t
from src.drawing.styles import colour_t, fill_t
from src.packages.annotations import prepared_text_t
from src.packages.materials import bevel_colour
from src.packages.visual_profiles import package_visual_profile_t
from src.planning.geometry import point_t, rect_t


def fit_physical_rect(
    bounds: rect_t,
    physical_width_mm: float,
    physical_height_mm: float,
    profile: package_visual_profile_t,
    *,
    padding: float = 1.0,
) -> tuple[rect_t, float]:
    """Uniformly fit one positive physical rectangle and centre it in bounds."""
    if physical_width_mm <= 0.0 or physical_height_mm <= 0.0:
        raise ValueError("physical dimensions must be positive")
    available_width = bounds.width - 2.0 * padding
    available_height = bounds.height - 2.0 * padding
    if available_width <= 0.0 or available_height <= 0.0:
        raise ValueError("bounds are too small for package padding")
    nominal = float(profile.nominal_points_per_mm)
    scale = min(
        nominal * float(profile.maximum_fit_scale),
        available_width / physical_width_mm,
        available_height / physical_height_mm,
    )
    width = physical_width_mm * scale
    height = physical_height_mm * scale
    return (
        rect_t(
            bounds.left + (bounds.width - width) / 2.0,
            bounds.bottom + (bounds.height - height) / 2.0,
            width,
            height,
        ),
        scale,
    )


def filled_rect(bounds: rect_t, colour: colour_t) -> rectangle_t:
    """Construct one immutable solid rectangle."""
    return rectangle_t(bounds, fill=fill_t(colour))


def moulded_face(bounds: rect_t, border: float, colour: colour_t) -> list[primitive_t]:
    """A moulded SMD body: a lighter bevelled border round a darker top face."""
    border = min(border, bounds.width / 4.0, bounds.height / 4.0)
    return [
        filled_rect(bounds, bevel_colour(colour)),
        filled_rect(
            rect_t(
                bounds.left + border,
                bounds.bottom + border,
                bounds.width - 2.0 * border,
                bounds.height - 2.0 * border,
            ),
            colour,
        ),
    ]


def scaled_to_fit(
    text: prepared_text_t, max_width: float, max_height: float
) -> prepared_text_t:
    """Shrink prepared text uniformly so it fits; never enlarge it.

    Width, height and baseline scale linearly with font size, so this needs
    no font measurement.
    """
    factor = min(1.0, max_width / text.width, max_height / text.height)
    if factor >= 1.0:
        return text
    return replace(
        text,
        width=text.width * factor,
        height=text.height * factor,
        baseline_from_bottom=text.baseline_from_bottom * factor,
        style=replace(text.style, font_size=text.style.font_size * factor),
    )


def centred_prepared_text(
    text: prepared_text_t,
    centre: point_t,
) -> text_run_t:
    """Centre prepared text while retaining its measured font baseline."""
    bounds = rect_t(
        centre.x - text.width / 2.0,
        centre.y - text.height / 2.0,
        text.width,
        text.height,
    )

    baseline_y = bounds.bottom + text.baseline_from_bottom

    return text_run_t(
        text.text,
        point_t(
            bounds.left,
            baseline_y,
        ),
        bounds,
        text.style,
    )


def circular_positions(
    centre: point_t, radius: float, count: int, *, start_degrees: float = -90.0
) -> tuple[point_t, ...]:
    """Return deterministic equally spaced terminal centres on one circle."""
    if radius <= 0.0 or count <= 0:
        raise ValueError("terminal circle radius and count must be positive")
    return tuple(
        point_t(
            centre.x
            + radius * cos((start_degrees + 360.0 * index / count) * pi / 180.0),
            centre.y
            + radius * sin((start_degrees + 360.0 * index / count) * pi / 180.0),
        )
        for index in range(count)
    )
