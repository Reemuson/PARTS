"""Font measurement boundary used by preflight without drawing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from reportlab.pdfbase import pdfmetrics


class font_metrics_t(Protocol):
    def text_width(
        self,
        text: str,
        font_name: str,
        font_size: float,
    ) -> float: ...

    def ascent_descent(
        self,
        font_name: str,
        font_size: float,
    ) -> tuple[float, float]: ...

    def cap_height(
        self,
        font_name: str,
        font_size: float,
    ) -> float: ...

    def has_glyph(
        self,
        character: str,
        font_name: str,
    ) -> bool: ...


@dataclass(frozen=True, slots=True)
class reportlab_font_metrics_t:
    """Read-only ReportLab font metric adapter."""

    def text_width(
        self,
        text: str,
        font_name: str,
        font_size: float,
    ) -> float:
        return float(
            pdfmetrics.stringWidth(
                text,
                font_name,
                font_size,
            )
        )

    def ascent_descent(
        self,
        font_name: str,
        font_size: float,
    ) -> tuple[float, float]:
        ascent, descent = pdfmetrics.getAscentDescent(
            font_name,
            font_size,
        )
        return float(ascent), float(descent)

    def cap_height(
        self,
        font_name: str,
        font_size: float,
    ) -> float:
        face = pdfmetrics.getFont(font_name).face
        return float(face.capHeight) * font_size / 1000.0

    def has_glyph(
        self,
        character: str,
        font_name: str,
    ) -> bool:
        if len(character) != 1:
            raise ValueError("glyph lookup needs exactly one character")

        face = pdfmetrics.getFont(font_name).face
        return ord(character) in face.charToGlyph


def fit_font_size(
    metrics: font_metrics_t,
    text: str,
    font_name: str,
    maximum_width: float,
    initial_size: float,
    minimum_size: float,
    step: float = 0.5,
) -> float:
    if maximum_width <= 0.0:
        raise ValueError("maximum width must be positive")
    if not 0.0 < minimum_size <= initial_size:
        raise ValueError("font size range is invalid")
    if step <= 0.0:
        raise ValueError("font size step must be positive")
    size = initial_size
    while size >= minimum_size:
        if metrics.text_width(text, font_name, size) <= maximum_width:
            return size
        size -= step
    raise ValueError("required text does not fit")
