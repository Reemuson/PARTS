"""Typed boundary between component families and generic label planning."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import Protocol, runtime_checkable

from src.drawing.primitives import validate_primitive_bounds
from src.planning.geometry import rect_t
from src.planning.models import illustration_plan_t, label_plan_t
from src.planning.text_metrics import font_metrics_t
from src.presentation.models import label_content_t


class text_mode_t(Enum):
    """How preflight sets a label's text column (docs/visual-design.md §2).

    DETAILED: title, designation, divider and specification lines.
    VALUE: one large value centred in its column (legacy generic resistor).
    """

    DETAILED = "detailed"
    VALUE = "value"


@dataclass(frozen=True, slots=True)
class family_layout_t:
    """Text/illustration arrangement of one label.

    Columns (default): a left text column of ``text_width_fraction`` of the
    usable width and a right illustration column. Stacked (mechanical): set
    ``stacked_illustration_floor``; the text spans the full width (fraction
    1.0), top-aligned at the content height it needs, and the full-width
    illustration region takes the rest. The floor is the share of the cell
    height always kept for the illustration, so text is reduced rather than
    squeezing the drawing below it.
    """

    text_width_fraction: float
    text_mode: text_mode_t = text_mode_t.DETAILED
    stacked_illustration_floor: float | None = None

    def __post_init__(self) -> None:
        if self.stacked_illustration_floor is None:
            if not 0.0 < self.text_width_fraction < 1.0:
                raise ValueError(
                    "family text width fraction must be between zero and one"
                )
        else:
            if self.text_width_fraction != 1.0:
                raise ValueError("stacked text spans the full usable width")
            if not 0.0 < self.stacked_illustration_floor < 1.0:
                raise ValueError(
                    "stacked illustration floor must be between zero and one"
                )


# Legacy semiconductor and capacitor composition: 67 % text column; the
# illustration column holds the symbol in its top 60 % and the package in its
# bottom 32 % at 90 % width (docs/visual-design.md §2).
DETAILED_LAYOUT = family_layout_t(0.67)
SYMBOL_HEIGHT_FRACTION = 0.60
PACKAGE_HEIGHT_FRACTION = 0.32
PACKAGE_WIDTH_FRACTION = 0.90
PACKAGE_BOTTOM_FRACTION = 0.05


@dataclass(frozen=True, slots=True)
class illustration_split_t:
    symbol_height: float = SYMBOL_HEIGHT_FRACTION
    package_height: float = PACKAGE_HEIGHT_FRACTION
    package_width: float = PACKAGE_WIDTH_FRACTION


DEFAULT_SPLIT = illustration_split_t()
# Family-specific exception: compact round metal cans (TO-204/205/206) get a
# taller, full-width package region so pins and radial captions stay legible.
METAL_CAN_SPLIT = illustration_split_t(0.52, 0.42, 1.0)


def illustration_regions(
    bounds: rect_t, split: illustration_split_t = DEFAULT_SPLIT
) -> tuple[rect_t, rect_t]:
    """Return the (symbol, package) rectangles of an illustration column."""
    symbol_height = bounds.height * split.symbol_height
    symbol = rect_t(
        bounds.left, bounds.top - symbol_height, bounds.width, symbol_height
    )
    package_width = bounds.width * split.package_width
    package = rect_t(
        bounds.left + (bounds.width - package_width) / 2.0,
        bounds.bottom + bounds.height * PACKAGE_BOTTOM_FRACTION,
        package_width,
        bounds.height * split.package_height,
    )
    return symbol, package


def scale_strokes(
    plan: illustration_plan_t, factor: float, bounds: rect_t
) -> illustration_plan_t:
    """Scale every stroke width in a composed plan (approved layout scale).

    Geometry is already fitted to ``bounds``; only line weights follow the
    layout scale so symbols keep their legacy weight-to-size relationship.
    """
    if factor == 1.0:
        return plan
    primitives = tuple(_scaled(item, factor) for item in plan.primitives)
    validate_primitive_bounds(primitives, bounds)
    return replace(plan, primitives=primitives)


def _scaled(primitive, factor: float):
    stroke = getattr(primitive, "stroke", None)
    if stroke is None:
        return primitive
    return replace(primitive, stroke=replace(stroke, width=stroke.width * factor))


class family_handler_t(Protocol):
    family_id: str
    layout: family_layout_t
    # Whether the package drawing names every terminal of the pinout.
    captions_pins: bool

    def present(self, label: family_label_t) -> label_content_t: ...

    def layout_for(
        self, label: family_label_t, content: label_content_t
    ) -> family_layout_t: ...

    def compose_illustrations(
        self,
        label: family_label_t,
        bounds: rect_t,
        font_name: str,
        metrics: font_metrics_t,
        layout_scale: float = 1.0,
    ) -> tuple[illustration_plan_t, ...]: ...


@dataclass(frozen=True, slots=True)
class plan_finding_t:
    """One planning finding; ``field`` is a path below its label."""

    code: str
    severity: str
    field: str
    message: str


@dataclass(frozen=True, slots=True)
class planned_label_t:
    plan: label_plan_t
    reductions: tuple[str, ...] = ()
    findings: tuple[plan_finding_t, ...] = ()


class label_plan_error_t(ValueError):
    """A label that cannot be planned, with its diagnostic code and field."""

    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field


@runtime_checkable
class label_planner_t(Protocol):
    """Optional handler capability: plan the whole label, text included."""

    def plan_label(
        self,
        label: family_label_t,
        cell: rect_t,
        font_name: str,
        metrics: font_metrics_t,
        layout_scale: float,
    ) -> planned_label_t: ...


class family_label_t(Protocol):
    @property
    def kind(self) -> str: ...

    @property
    def subtype(self) -> str: ...
