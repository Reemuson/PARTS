"""Specification lines built from the field contract, for every presenter."""

from __future__ import annotations

from types import MappingProxyType
from typing import Callable, Mapping

from src.families.contract import drop_order, subtype_contract
from src.families.contract_types import field_shows_t
from src.families.models import spec_value_t
from src.presentation.formatting import format_value
from src.presentation.models import select_lines, selected_lines_t, spec_line_t

rating_values_t = Mapping[str, spec_value_t]
line_formatter_t = Callable[[rating_values_t], str | None]
"""Returns the text of one line, or ``None`` when the label omits that line."""


def rating_lines(
    kind: str,
    subtype: str,
    values: rating_values_t,
    formatters: Mapping[str, line_formatter_t] = MappingProxyType({}),
) -> tuple[spec_line_t, ...]:
    """Every captioned rating the label states, in contract order.

    A line belongs to its captioned field and carries the fields that join it.
    ``formatters`` replaces the default ``caption = value`` for named fields.
    """
    contract = subtype_contract(kind, subtype)
    if contract is None:
        raise ValueError(f"no field contract for {kind}/{subtype}")
    lines: list[spec_line_t] = []
    for name, use in contract.fields.items():
        if (
            use.shows is not field_shows_t.TEXT
            or use.caption is None
            or name not in values
            or any(partner not in values for partner in use.with_fields)
            or (use.unless is not None and values.get(use.unless[0]) == use.unless[1])
        ):
            continue
        formatter = formatters.get(name)
        text = (
            f"{use.caption} = {format_value(values[name])}"
            if formatter is None
            else formatter(values)
        )
        if text is None:
            continue
        joined = (
            other
            for other, other_use in contract.fields.items()
            if other_use.joins == name and other in values
        )
        lines.append(spec_line_t(text, (name, *joined)))
    return tuple(lines)


def selected_rating_lines(
    kind: str,
    subtype: str,
    values: rating_values_t,
    formatters: Mapping[str, line_formatter_t] = MappingProxyType({}),
) -> selected_lines_t:
    """The rating lines within the line limit, and the fields left off."""
    return select_lines(
        rating_lines(kind, subtype, values, formatters), drop_order(kind, subtype)
    )
