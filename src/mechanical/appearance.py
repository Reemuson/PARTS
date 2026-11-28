"""Mechanical material and finish appearance (docs/mechanical-fasteners.md §7).

Material and finish are independent properties. An opaque finish (black
oxide, zinc) determines appearance; otherwise the base material shows. An
unknown finish on steel is drawn neutral: finish is never inferred (D8).
Colour reinforces identification; printed text remains authoritative.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.drawing.styles import colour_t


class material_t(Enum):
    STEEL = "steel"
    ALLOY_STEEL = "alloy_steel"
    STAINLESS_A2 = "stainless_a2"
    STAINLESS_A4 = "stainless_a4"
    BRASS = "brass"
    NYLON = "nylon"


class finish_t(Enum):
    PLAIN = "plain"
    BLACK_OXIDE = "black_oxide"
    ZINC_CLEAR = "zinc_clear"
    ZINC_YELLOW = "zinc_yellow"


@dataclass(frozen=True, slots=True)
class appearance_t:
    body: colour_t
    thread: colour_t
    edge: colour_t
    recess: colour_t


def _profile(body: tuple[float, float, float], edge: float) -> appearance_t:
    r, g, b = body
    thread = colour_t(r * 0.88, g * 0.88, b * 0.88)
    return appearance_t(
        colour_t(r, g, b), thread, colour_t(edge, edge, edge), colour_t(0.1, 0.1, 0.1)
    )


BLACK_OXIDE = _profile((0.24, 0.24, 0.26), 0.05)
ZINC_CLEAR = _profile((0.80, 0.83, 0.87), 0.30)
ZINC_YELLOW = _profile((0.87, 0.79, 0.47), 0.32)
STAINLESS = _profile((0.80, 0.80, 0.79), 0.30)
PLAIN_STEEL = _profile((0.62, 0.63, 0.64), 0.25)
BRASS = _profile((0.82, 0.67, 0.33), 0.32)
NYLON = _profile((0.94, 0.93, 0.88), 0.40)
UNSPECIFIED = _profile((0.72, 0.72, 0.72), 0.30)
# Non-metallic locking insert: left unfilled (paper white) inside its outline,
# so it reads as a distinct element without claiming a colour for stock whose
# insert colour is unknown.
INSERT_UNSPECIFIED = colour_t(1.0, 1.0, 1.0)
# A washer's clear open bore shows the paper through it.
OPEN_BORE = colour_t(1.0, 1.0, 1.0)

_FINISHES = {
    finish_t.BLACK_OXIDE: BLACK_OXIDE,
    finish_t.ZINC_CLEAR: ZINC_CLEAR,
    finish_t.ZINC_YELLOW: ZINC_YELLOW,
}
_MATERIALS = {
    material_t.STAINLESS_A2: STAINLESS,
    material_t.STAINLESS_A4: STAINLESS,
    material_t.BRASS: BRASS,
    material_t.NYLON: NYLON,
}


def appearance_for(
    material: material_t | None, finish: finish_t | None
) -> appearance_t:
    if finish in _FINISHES:
        return _FINISHES[finish]
    if material in _MATERIALS:
        return _MATERIALS[material]
    if finish is finish_t.PLAIN and material in {
        material_t.STEEL,
        material_t.ALLOY_STEEL,
    }:
        return PLAIN_STEEL
    return UNSPECIFIED
