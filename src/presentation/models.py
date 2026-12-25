"""Immutable final semantic content returned by family presenters."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable, TypeVar

from src.symbols.models import symbol_result_t
from src.packages.models import resolved_package_instance_t, text_only_package_t


@dataclass(frozen=True, slots=True)
class spec_line_t:
    """One specification line and the specification fields printed on it."""

    text: str
    fields: tuple[str, ...] = ()


MAXIMUM_SPECIFICATION_LINES = 6
_item_t = TypeVar("_item_t")


@dataclass(frozen=True, slots=True)
class label_content_t:
    """What one label shows.

    ``line_fields`` names the specification fields on each line, and
    ``drop_order`` the fields whose lines may be left off when there is no
    room, least important first. A line whose field is not listed is required.
    ``omitted_fields`` are fields already left off, for the planner to report.
    """

    title: str
    component_classification: str | None
    badges: tuple[str, ...]
    printable_package_designation: str | None
    specification_lines: tuple[str, ...]
    symbol: symbol_result_t | None
    package_instance: resolved_package_instance_t | None
    # Optional identity-row text replacing the package designation, for a
    # family whose established layout shows classification there instead.
    secondary_text: str | None = None
    # The name the job used for the package. It follows the secondary text in
    # parentheses only where that costs no other text any size.
    package_alias: str | None = None
    line_fields: tuple[tuple[str, ...], ...] = ()
    drop_order: tuple[str, ...] = ()
    omitted_fields: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("presented title must contain text")
        if any(not line.strip() for line in self.specification_lines):
            raise ValueError("specification lines cannot be blank")
        if len(self.specification_lines) > MAXIMUM_SPECIFICATION_LINES:
            raise ValueError("visible specification policy exceeds six lines")
        if self.line_fields and len(self.line_fields) != len(self.specification_lines):
            raise ValueError("line fields must match the specification lines")

    def is_optional(self, line: int) -> bool:
        """Whether one specification line may be left off."""
        fields = self.line_fields[line] if self.line_fields else ()
        return bool(fields) and fields[0] in self.drop_order

    def without_line(self, line: int | None = None) -> label_content_t | None:
        """Leave off one optional line, by default the least important one.

        Returns ``None`` when the line is required or none is optional.
        """
        if line is None:
            line = _least_important(self.line_fields, self.drop_order)
        if line is None or not self.is_optional(line):
            return None
        return replace(
            self,
            specification_lines=_without(self.specification_lines, line),
            line_fields=_without(self.line_fields, line),
            omitted_fields=(*self.omitted_fields, *self.line_fields[line]),
        )


@dataclass(frozen=True, slots=True)
class selected_lines_t:
    """The lines a label shows, and the fields left off to respect the limit."""

    lines: tuple[spec_line_t, ...]
    omitted_fields: tuple[str, ...] = ()


def select_lines(
    lines: Iterable[spec_line_t], drop_order: tuple[str, ...]
) -> selected_lines_t:
    """Drop the least important optional lines until the line limit is met.

    Required lines are never dropped, so a label with too many of them still
    exceeds the limit and is rejected by ``label_content_t``.
    """
    kept = tuple(lines)
    omitted: tuple[str, ...] = ()
    while len(kept) > MAXIMUM_SPECIFICATION_LINES:
        index = _least_important(tuple(line.fields for line in kept), drop_order)
        if index is None:
            break
        omitted += kept[index].fields
        kept = _without(kept, index)
    return selected_lines_t(kept, omitted)


def _least_important(
    line_fields: tuple[tuple[str, ...], ...], drop_order: tuple[str, ...]
) -> int | None:
    leaders = [fields[0] if fields else None for fields in line_fields]
    return next((leaders.index(name) for name in drop_order if name in leaders), None)


def _without(items: tuple[_item_t, ...], index: int) -> tuple[_item_t, ...]:
    return items[:index] + items[index + 1 :]


def printable_package_designation(label: object) -> str | None:
    """Return the designation from a drawable or explicit text-only record."""
    instance = getattr(label, "package_instance", None)
    if isinstance(instance, resolved_package_instance_t):
        return instance.definition.printable_designation.value
    if isinstance(instance, text_only_package_t):
        return instance.printable_designation.value
    return None


def supplied_package_alias(label: object) -> str | None:
    """The alias a job used for its package, unless the designation holds it."""
    instance = getattr(label, "package_instance", None)
    if not isinstance(instance, resolved_package_instance_t):
        return None
    alias = instance.supplied_alias
    designation = instance.definition.printable_designation.value
    return None if alias is None or alias in designation else alias


def drawable_package_instance(label: object) -> resolved_package_instance_t | None:
    """Return a package definition that has a physical composer."""
    instance = getattr(label, "package_instance", None)
    return instance if isinstance(instance, resolved_package_instance_t) else None
