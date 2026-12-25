"""Where a component's terminals are on a drawing of it, for any family.

Coordinates have their origin at the centre of the outline, with x to the right
and y up, as the component is seen from ``view``. One unit is half the longer
side of the outline. Terminals may lie outside the outline.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any


class view_t(Enum):
    TOP = "top"
    BOTTOM = "bottom"
    FRONT = "front"
    SIDE = "side"


class position_basis_t(Enum):
    """Whether terminal positions come from dimensions."""

    DIMENSIONED = "dimensioned"
    SCHEMATIC = "schematic"


class outline_t(Enum):
    CIRCLE = "circle"
    RECTANGLE = "rectangle"


class external_kind_t(Enum):
    TOP_CAP = "top_cap"


class mark_t(Enum):
    """The feature that shows which way the component is turned."""

    NONE = "none"
    GAP = "gap"
    SPIGOT = "spigot"
    DOT = "dot"
    NIB = "nib"


@dataclass(frozen=True, slots=True)
class map_outline_t:
    shape: outline_t
    width: float
    height: float


@dataclass(frozen=True, slots=True)
class map_mark_t:
    """``x, y`` is the gap, the dot, the rib of the spigot or the foot of the nib."""

    shape: mark_t
    x: float | None = None
    y: float | None = None


@dataclass(frozen=True, slots=True)
class map_terminal_t:
    id: str
    x: float
    y: float
    size: float = 1.0  # relative to an ordinary terminal of the component


@dataclass(frozen=True, slots=True)
class external_terminal_t:
    """A terminal outside the plane of the terminals, so with no position.

    ``requires`` is the id of a terminal that must be used with this one.
    """

    id: str
    kind: external_kind_t
    name: str
    requires: str | None = None


@dataclass(frozen=True, slots=True)
class terminal_map_t:
    """``unit`` and ``scale`` (units per coordinate unit) convert dimensioned
    terminal positions. The outline and the terminal sizes are for drawing only.
    """

    view: view_t
    positions: position_basis_t
    outline: map_outline_t
    mark: map_mark_t
    terminals: tuple[map_terminal_t, ...]
    unit: str | None = None
    scale: float | None = None
    external: tuple[external_terminal_t, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Fresh JSON-compatible data."""
        data = asdict(self)
        data["view"] = self.view.value
        data["positions"] = self.positions.value
        data["outline"]["shape"] = self.outline.shape.value
        data["mark"]["shape"] = self.mark.shape.value
        data["terminals"] = list(data["terminals"])
        data["external"] = [
            {**item, "kind": item["kind"].value} for item in data["external"]
        ]
        return data
