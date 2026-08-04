"""Immutable primitive styles."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from math import isfinite


@dataclass(frozen=True, slots=True)
class colour_t:
    red: float
    green: float
    blue: float
    alpha: float = 1.0

    def __post_init__(self) -> None:
        for name, value in (
            ("red", self.red),
            ("green", self.green),
            ("blue", self.blue),
            ("alpha", self.alpha),
        ):
            if not isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between zero and one")


class line_cap_t(IntEnum):
    BUTT = 0
    ROUND = 1
    SQUARE = 2


class line_join_t(IntEnum):
    MITRE = 0
    ROUND = 1
    BEVEL = 2


@dataclass(frozen=True, slots=True)
class stroke_t:
    colour: colour_t
    width: float = 1.0
    line_cap: line_cap_t = line_cap_t.BUTT
    line_join: line_join_t = line_join_t.MITRE

    def __post_init__(self) -> None:
        if not isfinite(self.width) or self.width <= 0.0:
            raise ValueError("stroke width must be finite and positive")


@dataclass(frozen=True, slots=True)
class fill_t:
    colour: colour_t


@dataclass(frozen=True, slots=True)
class text_style_t:
    font_name: str
    font_size: float
    fill: fill_t

    def __post_init__(self) -> None:
        if not self.font_name.strip():
            raise ValueError("font name must contain text")
        if not isfinite(self.font_size) or self.font_size <= 0.0:
            raise ValueError("font size must be finite and positive")
