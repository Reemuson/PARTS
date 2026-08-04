"""Immutable device-space geometry used by planning and replay."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


def _finite(value: float, name: str) -> None:
    if not isfinite(value):
        raise ValueError(f"{name} must be finite")


@dataclass(frozen=True, slots=True)
class point_t:
    x: float
    y: float

    def __post_init__(self) -> None:
        _finite(self.x, "x")
        _finite(self.y, "y")


@dataclass(frozen=True, slots=True)
class rect_t:
    left: float
    bottom: float
    width: float
    height: float

    def __post_init__(self) -> None:
        for name, value in (
            ("left", self.left),
            ("bottom", self.bottom),
            ("width", self.width),
            ("height", self.height),
        ):
            _finite(value, name)
        if self.width <= 0.0 or self.height <= 0.0:
            raise ValueError("rectangle dimensions must be positive")

    @property
    def right(self) -> float:
        return self.left + self.width

    @property
    def top(self) -> float:
        return self.bottom + self.height

    def contains(self, other: rect_t, *, tolerance: float = 1e-9) -> bool:
        return (
            other.left >= self.left - tolerance
            and other.bottom >= self.bottom - tolerance
            and other.right <= self.right + tolerance
            and other.top <= self.top + tolerance
        )


def enclosing_rect(points: tuple[point_t, ...]) -> rect_t:
    if not points:
        raise ValueError("at least one point is required")
    left = min(point.x for point in points)
    right = max(point.x for point in points)
    bottom = min(point.y for point in points)
    top = max(point.y for point in points)
    if left == right or bottom == top:
        raise ValueError("points must enclose a positive-area rectangle")
    return rect_t(left, bottom, right - left, top - bottom)


def expand_rect(bounds: rect_t, amount: float) -> rect_t:
    _finite(amount, "amount")
    if amount < 0.0:
        raise ValueError("expansion amount cannot be negative")
    return rect_t(
        bounds.left - amount,
        bounds.bottom - amount,
        bounds.width + 2.0 * amount,
        bounds.height + 2.0 * amount,
    )
