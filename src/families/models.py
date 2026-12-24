"""Shared immutable component-semantic value records."""

from dataclasses import dataclass, field as dataclass_field
from decimal import Decimal
from types import MappingProxyType
from typing import Any, Mapping

from src.core.diagnostics import diagnostic_t
from src.packages.models import (
    resolved_package_instance_t,
    text_only_package_t,
    terminal_assignment_t,
)
from src.symbols.models import approved_no_symbol_t, symbol_result_t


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


@dataclass(frozen=True)
class label_base_t:
    kind: str
    subtype: str
    part_number: str | None = None
    package_instance: resolved_package_instance_t | text_only_package_t | None = None
    pinout: tuple[terminal_assignment_t, ...] = ()
    metadata: Mapping[str, Any] = dataclass_field(
        default_factory=lambda: MappingProxyType({})
    )
    symbol: symbol_result_t = approved_no_symbol_t("not resolved")
    # Contract findings that do not prevent the label from printing.
    findings: tuple[diagnostic_t, ...] = ()
