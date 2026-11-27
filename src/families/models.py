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


@dataclass(frozen=True, slots=True)
class unmarked_marking_t:
    """The physical part carries no value marking."""


@dataclass(frozen=True, slots=True)
class printed_text_marking_t:
    """Text actually printed on one physical part, shown exactly as given."""

    text: str

    def __post_init__(self) -> None:
        if not self.text.strip():
            raise ValueError("printed marking must contain text")
