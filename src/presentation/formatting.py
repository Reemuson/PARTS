"""Generic text-formatting helpers shared by family presenters."""

from __future__ import annotations

from decimal import Decimal

from src.config.models import quantity_t
from src.presentation.models import format_quantity

MAX_SPECIFICATION_LINES = 6


def format_value(value: object) -> str:
    """Format a quantity, a two-quantity range as ``a–b``, or any other value."""
    if isinstance(value, quantity_t):
        return format_quantity(value)
    if (
        isinstance(value, tuple)
        and len(value) == 2
        and all(isinstance(item, quantity_t) for item in value)
    ):
        return f"{format_quantity(value[0])}–{format_quantity(value[1])}"
    return str(value)


def add_line(lines: list[str], caption: str, value: object | None) -> None:
    """Append ``caption = value`` when the value is present."""
    if value is not None:
        lines.append(f"{caption} = {format_value(value)}")


def checked_lines(lines: list[str]) -> tuple[str, ...]:
    """Return the lines, enforcing the visible six-line specification limit."""
    if len(lines) > MAX_SPECIFICATION_LINES:
        raise ValueError("visible specification policy exceeds six lines")
    return tuple(lines)


def format_mm(value: Decimal) -> str:
    """Format millimetres without trailing zeros."""
    rendered = format(value, "f")
    return rendered.rstrip("0").rstrip(".") if "." in rendered else rendered
