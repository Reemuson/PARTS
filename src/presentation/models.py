"""Immutable final semantic content returned by family presenters."""

from __future__ import annotations

from dataclasses import dataclass

from src.symbols.models import symbol_result_t
from src.packages.models import resolved_package_instance_t, text_only_package_t


@dataclass(frozen=True, slots=True)
class label_content_t:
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

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("presented title must contain text")
        if any(not line.strip() for line in self.specification_lines):
            raise ValueError("specification lines cannot be blank")
        if len(self.specification_lines) > 6:
            raise ValueError("visible specification policy exceeds six lines")


def printable_package_designation(label: object) -> str | None:
    """Return the designation from a drawable or explicit text-only record."""
    instance = getattr(label, "package_instance", None)
    if isinstance(instance, resolved_package_instance_t):
        return instance.definition.printable_designation.value
    if isinstance(instance, text_only_package_t):
        return instance.printable_designation.value
    return None


def drawable_package_instance(label: object) -> resolved_package_instance_t | None:
    """Return a package definition that has a physical composer."""
    instance = getattr(label, "package_instance", None)
    return instance if isinstance(instance, resolved_package_instance_t) else None


# Units written without a separating space (SI Brochure 5.4.3: plane angle in
# degrees, minutes and seconds). Every other unit, including %, keeps a space.
_UNSPACED_UNITS = frozenset({"°", "′", "″"})


def format_quantity(value: object) -> str:
    """Return the visible text for one decoded quantity."""
    magnitude = format(getattr(value, "magnitude"), "f")
    unit = getattr(value, "unit")
    separator = "" if unit in _UNSPACED_UNITS else " "
    return f"{magnitude}{separator}{unit}"
