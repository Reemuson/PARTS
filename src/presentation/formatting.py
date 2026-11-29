"""Generic text-formatting helpers shared by family presenters."""

from __future__ import annotations

from decimal import Decimal

from src.families.models import quantity_t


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


def format_decimal(value: Decimal) -> str:
    """Format a decimal without trailing fractional zeros."""
    rendered = format(value, "f")
    return rendered.rstrip("0").rstrip(".") if "." in rendered else rendered


# Units written without a separating space (SI Brochure 5.4.3: plane angle in
# degrees, minutes and seconds). Every other unit, including %, keeps a space.
_UNSPACED_UNITS = frozenset({"°", "′", "″"})


def format_quantity(value: quantity_t) -> str:
    """Return the visible text for one decoded quantity."""
    magnitude = format(value.magnitude, "f")
    unit = value.unit
    separator = "" if unit in _UNSPACED_UNITS else " "
    return f"{magnitude}{separator}{unit}"
