"""Read a finished tube symbol back into nets and compare it with the pinout.

The check uses only the drawn lines, so a routing gap cannot print a symbol that
connects too much or too little. Lines join where an end of one lies on the
other. Lines that only cross do not. A heater or filament joins nothing: a line
that meets it must do so at an end or at the tap.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
from math import hypot
from typing import Hashable, Iterator

from src.families.vacuum_tube.models import tube_topology_t
from src.families.vacuum_tube.symbol_models import (
    point,
    symbol_unavailable_t,
    tube_symbol_t,
    wire_t,
)

CONTACT = 1e-6
# Lines of different nets closer than this could print as one line.
CLEARANCE = 0.06
# Drawn as separate strokes that are one electrode.
_BROKEN = ("g", "s", "bp")

segment_t = tuple[int, point, point]  # wire index, ends
net_names_t = tuple[frozenset[str], frozenset[tuple[str, int]]]  # pins, node counts


class _groups_t:
    """Disjoint sets of hashable items."""

    def __init__(self) -> None:
        self.parent: dict[Hashable, Hashable] = {}

    def root(self, item: Hashable) -> Hashable:
        self.parent.setdefault(item, item)
        while self.parent[item] != item:
            item = self.parent[item]
        return item

    def join(self, first: Hashable, second: Hashable) -> None:
        self.parent[self.root(first)] = self.root(second)


def check_symbol(symbol: tube_symbol_t, topology: tube_topology_t) -> None:
    """Raise ``symbol_unavailable_t`` unless the drawing shows every net exactly."""
    wanted = _pinout_nets(topology)
    drawn = _drawn_nets(symbol, topology)
    if drawn == wanted:
        return
    pins = sorted({pin for net, _ in (wanted - drawn) for pin in net})
    raise symbol_unavailable_t(
        f"no symbol route for the connections of pin {', '.join(pins)}"
    )


def _pinout_nets(topology: tube_topology_t) -> Counter[net_names_t]:
    nets: list[tuple[set[str], Counter[str]]] = []
    jumper: tuple[set[str], Counter[str]] = (set(), Counter())
    for net in topology.nets:
        names = Counter(_end_name(node) for node in net.nodes)
        if "jumper" in names:  # the link joins its own two pins
            jumper[0].update(net.pins)
            jumper[1]["jumper"] = 1
        else:
            nets.append((set(net.pins), names))
    if jumper[0]:
        nets.append(jumper)
    return _frozen(nets)


def _end_name(node: str) -> str:
    """``h#1`` and ``h#2`` are alike in a drawing; other names stay whole."""
    name = node.split("#")[0]
    return name if name in {"h", "f", "jumper"} else node


def _frozen(nets: list[tuple[set[str], Counter[str]]]) -> Counter[net_names_t]:
    return Counter((frozenset(pins), frozenset(c.items())) for pins, c in nets)


def _drawn_nets(
    symbol: tube_symbol_t, topology: tube_topology_t
) -> Counter[net_names_t]:
    groups = _groups_t()
    lines = [
        (index, start, end)
        for index, wire in enumerate(symbol.wires)
        if not wire.resistive
        for start, end in zip(wire.points, wire.points[1:])
    ]
    for index, wire in enumerate(symbol.wires):
        if wire.resistive:
            continue
        groups.root(index)
        if wire.node and wire.node.split("@")[0].rstrip("12345'") in _BROKEN:
            groups.join(index, ("broken", wire.node))
    for first, second in combinations(lines, 2):
        if first[0] != second[0] and _gap(first[1:], second[1:]) < CONTACT:
            groups.join(first[0], second[0])
    pins: defaultdict[Hashable, set[str]] = defaultdict(set)
    nodes: defaultdict[Hashable, set[tuple[str, Hashable]]] = defaultdict(set)
    for terminal in symbol.terminals:
        for index, start, end in lines:
            if _distance(terminal.at, start, end) < CONTACT:
                pins[groups.root(index)].update(terminal.pins)
    heater = "h" if topology.has("h#1") else "f"
    for wire in symbol.wires:
        if wire.resistive:
            for index, place in _heater_contacts(wire, lines):
                is_end = place in (0, len(wire.points) - 1)
                name = heater if is_end else f"{heater}ct"
                nodes[groups.root(index)].add((name, place))
    for index, wire in enumerate(symbol.wires):
        if wire.node and not wire.resistive:
            nodes[groups.root(index)].add((wire.node, None))
    _check_clearance(lines, groups)
    roots = {groups.root(index) for index, _, _ in lines}
    return _frozen(
        [(pins[root], Counter(name for name, _ in nodes[root])) for root in roots]
    )


def _heater_contacts(wire: wire_t, lines: list[segment_t]) -> Iterator[tuple[int, int]]:
    """Yield each line that meets a heater, with the heater point it meets."""
    parts = list(zip(wire.points, wire.points[1:]))
    for index, start, end in lines:
        places = [
            place
            for place, at in enumerate(wire.points)
            if _distance(at, start, end) < CONTACT
        ]
        yield from ((index, place) for place in places)
        if not places and any(
            _distance(at, *part) < CLEARANCE for part in parts for at in (start, end)
        ):
            raise symbol_unavailable_t("no symbol route clear of the heater")


def _check_clearance(lines: list[segment_t], groups: _groups_t) -> None:
    for first, second in combinations(lines, 2):
        if groups.root(first[0]) != groups.root(second[0]) and (
            _gap(first[1:], second[1:]) < CLEARANCE
        ):
            raise symbol_unavailable_t(
                "no symbol route that keeps separate connections apart"
            )


def _gap(first: tuple[point, point], second: tuple[point, point]) -> float:
    """Least distance from an end of either line to the other line."""
    return min(
        *(_distance(at, *second) for at in first),
        *(_distance(at, *first) for at in second),
    )


def _distance(at: point, start: point, end: point) -> float:
    across, up = end[0] - start[0], end[1] - start[1]
    length = across * across + up * up
    along = 0.0
    if length > 0.0:
        along = ((at[0] - start[0]) * across + (at[1] - start[1]) * up) / length
        along = min(1.0, max(0.0, along))
    return hypot(at[0] - start[0] - along * across, at[1] - start[1] - along * up)
