"""Shared immutable component-semantic value records."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class quantity_t:
    magnitude: Decimal
    unit: str


# One decoded specification value: a quantity, a selector string, a count, or
# an inclusive (minimum, maximum) quantity range such as a breakdown voltage.
spec_value_t = quantity_t | str | int | tuple[quantity_t, quantity_t]
