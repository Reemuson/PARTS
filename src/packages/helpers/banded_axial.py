"""Component-neutral construction helper for a banded axial body."""

from __future__ import annotations

from dataclasses import dataclass

from src.drawing.primitives import (
    clip_group_t,
    gradient_stop_t,
    line_t,
    linear_gradient_t,
    primitive_t,
    rectangle_t,
    rounded_rectangle_clip_t,
    rounded_rectangle_t,
)
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.planning.geometry import point_t, rect_t

_BODY_WIDTH_FRACTION = 0.64
_BODY_HEIGHT_FRACTION = 2.0 / 3.0
_DEFAULT_BODY_ASPECT_RATIO = 3.0


@dataclass(frozen=True, slots=True)
class axial_band_appearance_t:
    """One physical band, optionally rendered with highlight rows."""

    colour: colour_t
    highlight_rows: tuple[colour_t, ...] = ()


@dataclass(frozen=True, slots=True)
class banded_axial_appearance_t:
    """Resolved physical appearance for one axial package illustration."""

    body_top: colour_t
    body_bottom: colour_t
    lead_stroke: stroke_t
    body_outline: stroke_t
    band_outline: stroke_t
    bands: tuple[axial_band_appearance_t, ...]
    band_positions: tuple[float, ...]

    def __post_init__(self) -> None:
        if len(self.bands) != len(self.band_positions):
            raise ValueError("axial bands and positions must have equal lengths")
        if not self.bands:
            raise ValueError("banded axial appearance requires at least one band")
        if any(position <= 0.0 or position >= 1.0 for position in self.band_positions):
            raise ValueError("axial band positions must lie inside the body")


def compose_banded_axial_body(
    appearance: banded_axial_appearance_t,
    bounds: rect_t,
    *,
    body_aspect_ratio: float = _DEFAULT_BODY_ASPECT_RATIO,
    leads: bool = True,
    body_width_fraction: float | None = None,
) -> tuple[primitive_t, ...]:
    """Compose one axial body inside immutable device-space bounds.

    ``leads=False`` draws the lead-less identification body used by the
    legacy generic resistor layout.
    """
    if body_aspect_ratio <= 0.0:
        raise ValueError("body aspect ratio must be positive")

    centre_y = bounds.bottom + bounds.height / 2.0
    body = _fit_centred_body(
        bounds,
        aspect_ratio=body_aspect_ratio,
        maximum_width=bounds.width
        * (
            _BODY_WIDTH_FRACTION if body_width_fraction is None else body_width_fraction
        ),
        maximum_height=bounds.height * _BODY_HEIGHT_FRACTION,
    )

    body_radius = body.height / 4.0
    band_width = body.width * 0.07

    body_layers: list[primitive_t] = [
        linear_gradient_t(
            body,
            point_t(body.left + body.width / 2.0, body.top),
            point_t(body.left + body.width / 2.0, body.bottom),
            (
                gradient_stop_t(0.0, appearance.body_top),
                gradient_stop_t(1.0, appearance.body_bottom),
            ),
        )
    ]

    for position, band in zip(
        appearance.band_positions,
        appearance.bands,
        strict=True,
    ):
        body_layers.extend(
            _compose_band(
                band,
                rect_t(
                    body.left + body.width * position - band_width / 2.0,
                    body.bottom,
                    band_width,
                    body.height,
                ),
                appearance.band_outline,
            )
        )

    outline_inset = appearance.body_outline.width / 2.0
    outline_body = _inset_rect(body, outline_inset)
    outline_radius = max(0.0, body_radius - outline_inset)

    lead: tuple[primitive_t, ...] = (
        (
            line_t(
                point_t(bounds.left, centre_y),
                point_t(bounds.right, centre_y),
                appearance.lead_stroke,
            ),
        )
        if leads
        else ()
    )
    return (
        *lead,
        clip_group_t(
            rounded_rectangle_clip_t(body, body_radius),
            tuple(body_layers),
        ),
        rounded_rectangle_t(
            outline_body,
            outline_radius,
            stroke=appearance.body_outline,
        ),
    )


def _compose_band(
    appearance: axial_band_appearance_t,
    bounds: rect_t,
    outline: stroke_t,
) -> list[primitive_t]:
    if appearance.highlight_rows:
        row_height = bounds.height / len(appearance.highlight_rows)
        result: list[primitive_t] = [
            rectangle_t(
                rect_t(
                    bounds.left,
                    bounds.bottom + index * row_height,
                    bounds.width,
                    row_height,
                ),
                fill=fill_t(colour),
            )
            for index, colour in enumerate(appearance.highlight_rows)
        ]
    else:
        result = [rectangle_t(bounds, fill=fill_t(appearance.colour))]

    inset = outline.width / 2.0
    result.append(
        rectangle_t(
            rect_t(
                bounds.left + inset,
                bounds.bottom + inset,
                bounds.width - 2.0 * inset,
                bounds.height - 2.0 * inset,
            ),
            stroke=outline,
        )
    )
    return result


def _fit_centred_body(
    bounds: rect_t,
    *,
    aspect_ratio: float,
    maximum_width: float,
    maximum_height: float,
) -> rect_t:
    """Fit a centred rectangle with width-to-height aspect ratio."""
    body_width = min(maximum_width, maximum_height * aspect_ratio)
    body_height = body_width / aspect_ratio

    return rect_t(
        bounds.left + (bounds.width - body_width) / 2.0,
        bounds.bottom + (bounds.height - body_height) / 2.0,
        body_width,
        body_height,
    )


def _inset_rect(bounds: rect_t, inset: float) -> rect_t:
    """Inset a rectangle while rejecting a collapsed result."""
    width = bounds.width - 2.0 * inset
    height = bounds.height - 2.0 * inset

    if width <= 0.0 or height <= 0.0:
        raise ValueError("stroke inset collapses axial body bounds")

    return rect_t(
        bounds.left + inset,
        bounds.bottom + inset,
        width,
        height,
    )
