"""Pure construction of fully prepared bands across a package body."""

from __future__ import annotations

from src.drawing.primitives import primitive_t, rectangle_t
from src.drawing.styles import fill_t, stroke_t
from src.packages.annotations import body_band_t
from src.planning.geometry import rect_t


def compose_body_bands(
    bands: tuple[body_band_t, ...],
    body: rect_t,
    *,
    outline: stroke_t | None = None,
) -> tuple[primitive_t, ...]:
    """Compose ordered prepared bands within a resolved body rectangle."""
    primitives: list[primitive_t] = []
    for band in bands:
        width = body.width * band.width_fraction
        bounds = rect_t(
            body.left + body.width * band.centre_fraction - width / 2.0,
            body.bottom,
            width,
            body.height,
        )
        if band.highlight_rows:
            row_height = bounds.height / len(band.highlight_rows)
            for index, colour in enumerate(band.highlight_rows):
                primitives.append(
                    rectangle_t(
                        rect_t(
                            bounds.left,
                            bounds.bottom + index * row_height,
                            bounds.width,
                            row_height,
                        ),
                        fill=fill_t(colour),
                    )
                )
        else:
            primitives.append(rectangle_t(bounds, fill=fill_t(band.colour)))
        if outline is not None:
            inset = outline.width / 2.0
            if bounds.width <= 2.0 * inset or bounds.height <= 2.0 * inset:
                raise ValueError("body band is too small for its outline")
            primitives.append(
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
    return tuple(primitives)
