"""Shared immutable component-semantic value records."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class quantity_t:
    magnitude: Decimal
    unit: str
