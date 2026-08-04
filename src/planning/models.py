"""Immutable renderer-complete plan records."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, TypeAlias

from src.drawing.primitives import primitive_t, validate_primitive_bounds
from src.planning.geometry import rect_t


class primitive_plan_t(Protocol):
    primitives: tuple[primitive_t, ...]


@dataclass(frozen=True, slots=True)
class package_primitive_plan_t:
    primitives: tuple[primitive_t, ...]


@dataclass(frozen=True, slots=True)
class symbol_primitive_plan_t:
    primitives: tuple[primitive_t, ...]


@dataclass(frozen=True, slots=True)
class resistor_illustration_plan_t:
    primitives: tuple[primitive_t, ...]


illustration_plan_t: TypeAlias = (
    package_primitive_plan_t | symbol_primitive_plan_t | resistor_illustration_plan_t
)


@dataclass(frozen=True, slots=True)
class label_plan_t:
    cell: rect_t
    clip: rect_t
    primitives: tuple[primitive_t, ...] = ()
    illustrations: tuple[illustration_plan_t, ...] = ()

    def __post_init__(self) -> None:
        if not self.cell.contains(self.clip):
            raise ValueError("label clip must stay inside its cell")
        validate_primitive_bounds(self.primitives, self.clip)
        for illustration in self.illustrations:
            validate_primitive_bounds(illustration.primitives, self.clip)


@dataclass(frozen=True, slots=True)
class page_plan_t:
    width: float
    height: float
    labels: tuple[label_plan_t, ...]

    def __post_init__(self) -> None:
        page = rect_t(0.0, 0.0, self.width, self.height)
        for label in self.labels:
            if not page.contains(label.cell):
                raise ValueError("label cell must stay inside its page")


@dataclass(frozen=True, slots=True)
class job_plan_t:
    title: str
    pages: tuple[page_plan_t, ...]
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("job title must contain text")
        if not self.pages:
            raise ValueError("job plan must contain at least one page")
        if len(set(self.warnings)) != len(self.warnings):
            raise ValueError("job warnings must be unique")
