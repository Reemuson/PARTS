"""Drawing elements of a tube symbol, in unit space."""

from __future__ import annotations

from dataclasses import dataclass

point = tuple[float, float]

LEAD = 1.0


class symbol_unavailable_t(ValueError):
    """This pinout has no symbol; the reason is the message."""


@dataclass(frozen=True, slots=True)
class wire_t:
    points: tuple[point, ...]
    node: str | None = None  # electrode drawn by this wire, if it is one
    weight: float = LEAD
    resistive: bool = False  # heater body: conducts between two different nets


@dataclass(frozen=True, slots=True)
class dot_t:
    centre: point
    radius: float
    filled: bool


@dataclass(frozen=True, slots=True)
class glyph_t:
    text: str
    centre: point


@dataclass(frozen=True, slots=True)
class terminal_t:
    at: point
    side: str  # top, bottom, left or right
    pins: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class tube_symbol_t:
    half_width: float
    bottom: float
    top: float
    wires: tuple[wire_t, ...]
    dots: tuple[dot_t, ...]
    glyphs: tuple[glyph_t, ...]
    terminals: tuple[terminal_t, ...]
