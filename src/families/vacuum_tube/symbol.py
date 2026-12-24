"""Schematic symbols routed from the pinout's electrical topology.

The symbol is drawn in unit space (one unit is about the radius of a single
tube's envelope). Every net of the pinout gets exactly one lead through the
envelope, except a base jumper, which has one per pin. Electrodes tied inside
the tube are joined inside the envelope. Lines that only cross are not
connected; lines that meet end-on or in a T are.

Routing covers the common tubes, not every pinout. ``check_symbol`` therefore
reads each finished drawing back into nets, and a drawing that does not connect
exactly what the pinout connects raises ``symbol_unavailable_t``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.families.vacuum_tube.models import section_t, tube_topology_t
from src.families.vacuum_tube.symbol_check import check_symbol
from src.families.vacuum_tube.symbol_models import (
    LEAD,
    dot_t,
    glyph_t,
    point,
    symbol_unavailable_t,
    terminal_t,
    tube_symbol_t,
    wire_t,
)

ELECTRODE = 1.8
FINE = 0.8

_CATHODE_Y = -0.45
_FIRST_GRID_Y = -0.17
GRID_PITCH = 0.25
_LOWEST_ANODE_Y = 0.5
# One envelope height for every tube; only a taller stack of grids exceeds it.
ENVELOPE_TOP = 1.05
ENVELOPE_BOTTOM = -1.05
# A numeric indicator's ten cathodes make it wide: it keeps a flatter envelope.
_NUMERIC_TOP = 0.65
_NUMERIC_BOTTOM = -0.8
_GRID_HALF = 0.42
_DIODE_HALF = 0.32
_TIE_PITCH = 0.15
_CATHODE_LEAD_INSET = 0.04
_HEATER_HALF = 0.2
_LEAD_CLEARANCE = 0.16
_LEAD_OVERHANG = 0.22


@dataclass
class _sketch_t:
    topology: tube_topology_t
    wires: list[wire_t] = field(default_factory=list)
    dots: list[dot_t] = field(default_factory=list)
    glyphs: list[glyph_t] = field(default_factory=list)
    exits: list[tuple[point, str, tuple[str, ...]]] = field(default_factory=list)

    def wire(
        self,
        *points: point,
        node: str | None = None,
        weight: float = LEAD,
        resistive: bool = False,
    ) -> None:
        self.wires.append(wire_t(points, node, weight, resistive))

    def exit(self, at: point, side: str, node: str, pins=None) -> None:
        """Take ``node``'s net out of the envelope from ``at``."""
        net = self.topology.net_of(node)
        assert net is not None
        self.exits.append((at, side, pins or net.pins))

    def finish(self, half_width: float, bottom: float, top: float) -> tube_symbol_t:
        """Extend every exit through the envelope."""
        terminals = []
        for (x, y), side, pins in self.exits:
            end = {
                "top": (x, top + _LEAD_OVERHANG),
                "bottom": (x, bottom - _LEAD_OVERHANG),
                "left": (-half_width - _LEAD_OVERHANG, y),
                "right": (half_width + _LEAD_OVERHANG, y),
            }[side]
            self.wire((x, y), end)
            terminals.append(terminal_t(end, side, pins))
        return tube_symbol_t(
            half_width,
            bottom,
            top,
            tuple(self.wires),
            tuple(self.dots),
            tuple(self.glyphs),
            tuple(terminals),
        )


def compose_tube_symbol(topology: tube_topology_t) -> tube_symbol_t:
    composer = {
        "tuning_indicator": _compose_indicator,
        "voltage_regulator": _compose_regulator,
        "voltage_reference": _compose_regulator,
        "numeric_indicator": _compose_numeric,
    }.get(topology.subtype, _compose_grid_valve)
    if topology.has("f#3"):
        raise symbol_unavailable_t(
            "no symbol for more than two separate f pins: the pinout does not say "
            "which are the same filament end"
        )
    if composer is not _compose_numeric and any(
        "#" in node and node.split("#")[0] not in {"h", "f", "jumper"}
        for net in topology.nets
        for node in net.nodes
    ):
        raise symbol_unavailable_t("no symbol for pins linked outside the tube")
    symbol = composer(topology)
    check_symbol(symbol, topology)
    return symbol


# ------------------------------------------------------------ grid tubes


@dataclass
class _column_t:
    """One section's place in the drawing."""

    section: section_t
    x: float = 0.0
    half: float = _GRID_HALF
    lead_side: int = -1
    alternate: bool = False
    levels: dict[str, float] = field(default_factory=dict)  # node to height
    ties: list[tuple[str, ...]] = field(default_factory=list)

    @property
    def tie_side(self) -> int:
        return -self.lead_side

    @property
    def anode(self) -> str:
        return self.section.node("a")

    @property
    def tie_reach(self) -> float:
        return self.half + _TIE_PITCH * len(self.ties)


class _grid_valve_t:
    """Lay out and route one or more anode, grid and cathode stacks."""

    def __init__(self, topology: tube_topology_t) -> None:
        self.topology = topology
        self.sketch = _sketch_t(topology)
        self.columns = [_column_t(section) for section in topology.sections]
        self.filament = topology.has("f#1")
        self.routed: set[str] = set()  # nodes whose net already has a lead
        self.shield = topology.net_of("s")
        self.shield_x = 0.0
        self.cathode_leads: list[float] = []
        self.filament_legs: dict[str, float] = {}

    def compose(self) -> tube_symbol_t:
        self.reject_unroutable()
        self.assign_levels()
        self.assign_ties()
        self.assign_positions()
        for column in self.columns:
            self.draw_electrodes(column)
        self.draw_cathodes()
        for column in self.columns:
            self.draw_ties(column)
        self.draw_shield()
        self.draw_cross_tie()
        self.draw_leads()
        self.draw_heater()
        gas = self.topology.subtype == "thyratron"
        half_width = max(
            max(abs(column.x) + column.tie_reach for column in self.columns) + 0.26,
            abs(self.shield_x) + 0.3,
            1.0 if len(self.columns) == 1 else 0.0,
        )
        highest = max(column.levels[column.anode] for column in self.columns)
        top = max(ENVELOPE_TOP, highest + 0.42)
        if gas:
            self.sketch.dots.append(dot_t((0.62, top - 0.42), 0.09, True))
        return self.sketch.finish(half_width, ENVELOPE_BOTTOM, top)

    def reject_unroutable(self) -> None:
        for index, column in enumerate(self.columns):
            if column.section.grids and 0 < index < len(self.columns) - 1:
                raise symbol_unavailable_t(
                    "no symbol for more than two sections that have grids"
                )
            if self.cathode_of(column) is None:
                raise symbol_unavailable_t("no symbol for this cathode connection")

    def cathode_of(self, column: _column_t) -> str | None:
        for node in (column.section.node("k"), "k"):
            if self.topology.has(node):
                return node
        return "f#1" if self.filament else None

    def assign_levels(self) -> None:
        for column in self.columns:
            section = column.section
            height = _FIRST_GRID_Y
            for grid in section.grids:
                column.levels[grid] = height
                height += GRID_PITCH
            if section.beam_node is not None:
                column.levels[section.beam_node] = height
                height += GRID_PITCH
            column.levels[column.anode] = max(_LOWEST_ANODE_Y, height)
            column.half = _GRID_HALF if section.grids else _DIODE_HALF

    def assign_ties(self) -> None:
        """Find grids joined inside the tube, innermost tie first."""
        for index, column in enumerate(self.columns):
            groups = []
            for net in self.topology.nets:
                own = [node for node in net.nodes if node in column.levels]
                cathode = self.cathode_of(column)
                has_cathode = cathode in net.nodes or (
                    self.filament and {"f#1", "f#2"} & set(net.nodes)
                )
                if own and has_cathode:
                    own.append("cathode")
                if len(own) > 1:
                    groups.append(tuple(own))
            column.ties = sorted(groups, key=lambda group: self.span(column, group))
            last = len(self.columns) - 1
            column.lead_side = 1 if index == last and last > 0 else -1
            column.alternate = last == 0 and not column.ties and self.shield is None

    def span(self, column: _column_t, group: tuple[str, ...]) -> float:
        heights = [column.levels.get(node, _CATHODE_Y) for node in group]
        return max(heights) - min(heights)

    def assign_positions(self) -> None:
        x = 0.0
        for index, column in enumerate(self.columns):
            if index:
                before = self.columns[index - 1]
                gap = 0.3
                gap += _TIE_PITCH * len(column.ties) if column.tie_side < 0 else 0.0
                gap += _TIE_PITCH * len(before.ties) if before.tie_side > 0 else 0.0
                extra = 0.24 if index == 1 and self.shield is not None else 0.0
                extra += 0.16 if index == 1 and self.cross_tie() else 0.0
                x += before.half + gap + extra + column.half
            column.x = x
        for column in self.columns:
            column.x -= x / 2.0
        if len(self.columns) > 1:
            self.shield_x = self.gap_centre(1)
        elif self.shield is not None:
            column = self.columns[0]
            self.shield_x = column.x + column.tie_side * (column.tie_reach + 0.2)

    def draw_electrodes(self, column: _column_t) -> None:
        sketch, section, x, half = self.sketch, column.section, column.x, column.half
        height = column.levels[column.anode]
        sketch.wire(
            (x - half, height), (x + half, height), node=column.anode, weight=ELECTRODE
        )
        for grid in section.grids:
            y, dash = column.levels[grid], 2.0 * half / 5.0
            for part in (0, 2, 4):
                start = x - half + part * dash
                sketch.wire((start, y), (start + dash, y), node=grid)
        if section.beam_node is not None:
            y = column.levels[section.beam_node]
            for side in (-1, 1):
                sketch.wire(
                    (x + side * half, y + 0.12),
                    (x + side * (half - 0.12), y),
                    (x + side * half, y),
                    node=section.beam_node,
                )

    def draw_cathodes(self) -> None:
        """Draw each cathode once, across every section that shares it."""
        if self.filament:
            self.draw_filament()
            return
        done: set[int] = set()
        for column in self.columns:
            cathode = self.cathode_of(column)
            assert cathode is not None
            net = self.topology.net_of(cathode)
            sharing = [
                item
                for item in self.columns
                if self.topology.net_of(self.cathode_of(item) or "") is net
            ]
            if id(net) in done:
                continue
            done.add(id(net))
            first, last = (
                self.columns.index(sharing[0]),
                self.columns.index(sharing[-1]),
            )
            if last - first + 1 != len(sharing):
                raise symbol_unavailable_t("no symbol for cathodes shared across")
            left = sharing[0].x - sharing[0].half + _CATHODE_LEAD_INSET
            right = sharing[-1].x + sharing[-1].half - _CATHODE_LEAD_INSET
            self.draw_cathode_bar(sharing, left, right)
            on_right = sharing[-1].x > 0 or len(self.columns) == 1
            if len(sharing) == 1 and sharing[0].x < 0:
                on_right = False
            lead, other = (right, left) if on_right else (left, right)
            self.sketch.wire((other, _CATHODE_Y), (other, _CATHODE_Y - 0.12))
            self.cathode_leads.append(lead)
            assert net is not None
            tied = [node for node in net.nodes if node.startswith("h#")]
            if tied:
                continue  # leaves with the heater end: see draw_heater
            self.sketch.exit((lead, _CATHODE_Y), "bottom", cathode)
            self.routed.update(net.nodes)

    def draw_cathode_bar(
        self, sharing: list[_column_t], left: float, right: float
    ) -> None:
        """One bar; cathodes that have their own names each own a part of it."""
        start, name = left, self.cathode_of(sharing[0])
        for before, column in zip(sharing, sharing[1:]):
            following = self.cathode_of(column)
            if following == name:
                continue
            joint = (before.x + column.x) / 2.0
            self.sketch.wire(
                (start, _CATHODE_Y), (joint, _CATHODE_Y), node=name, weight=1.3
            )
            start, name = joint, following
        self.sketch.wire(
            (start, _CATHODE_Y), (right, _CATHODE_Y), node=name, weight=1.3
        )

    def draw_filament(self) -> None:
        """A directly heated cathode: one filament under every section."""
        many = len(self.columns) > 1
        half = self.columns[-1].x + 0.18 if many else 0.3
        tapped = self.topology.has("fct")
        peaks = [column.x for column in self.columns]
        if len(peaks) == 1 and tapped:
            peaks = [-half / 2.0, half / 2.0]
        points: list[point] = [(-half, _CATHODE_Y - 0.25)]
        middle = 0.0
        for index, peak in enumerate(peaks):
            if index:
                if many:
                    middle = self.gap_centre(index)
                points.append((middle, _CATHODE_Y - 0.25))
            points.append((peak, _CATHODE_Y))
        points.append((half, _CATHODE_Y - 0.25))
        self.sketch.wire(*points, resistive=True, weight=1.3)
        if tapped:
            if len(peaks) % 2:
                raise symbol_unavailable_t("no symbol for this filament tap")
            self.sketch.exit((middle, _CATHODE_Y - 0.25), "bottom", "fct")
        ends = ["f#1", "f#2"]
        if self.filament_side("f#1") > 0 or self.filament_side("f#2") < 0:
            ends.reverse()
        for node, x in zip(ends, (-half, half), strict=True):
            self.filament_legs[node] = x
            net = self.topology.net_of(node)
            assert net is not None
            self.sketch.exit((x, _CATHODE_Y - 0.25), "bottom", node)
            self.routed.update(net.nodes)

    def gap_centre(self, index: int) -> float:
        """Middle of the free space between two sections and their ties."""
        before, column = self.columns[index - 1], self.columns[index]
        left, right = before.x + before.half, column.x - column.half
        if before.tie_side > 0:
            left += _TIE_PITCH * len(before.ties)
        if column.tie_side < 0:
            right -= _TIE_PITCH * len(column.ties)
        return (left + right) / 2.0

    def filament_side(self, end: str) -> int:
        """Side of the tube on which a tie reaches this end, 0 for no tie."""
        net = self.topology.net_of(end)
        for column in self.columns:
            if net is not None and any(node in column.levels for node in net.nodes):
                return column.tie_side if len(self.columns) == 1 else column.lead_side
        return 0

    def draw_ties(self, column: _column_t) -> None:
        for order, group in enumerate(column.ties):
            side = column.tie_side
            reach = column.x + side * (column.half + _TIE_PITCH * (order + 1))
            edge = column.x + side * column.half
            heights = []
            for node in group:
                if node != "cathode":
                    y = column.levels[node]
                    heights.append(y)
                    self.sketch.wire((edge, y), (reach, y), weight=FINE)
                    continue
                net = self.topology.net_of(group[0])
                assert net is not None
                if self.filament:
                    leg = next(
                        self.filament_legs[item]
                        for item in net.nodes
                        if item in self.filament_legs
                    )
                    y = _CATHODE_Y - 0.33
                    self.sketch.wire((leg, y), (reach, y), weight=FINE)
                else:
                    y = _CATHODE_Y
                    self.sketch.wire(
                        (edge - side * _CATHODE_LEAD_INSET, y), (reach, y), weight=FINE
                    )
                heights.append(y)
            self.sketch.wire((reach, min(heights)), (reach, max(heights)), weight=FINE)

    def draw_shield(self) -> None:
        if self.shield is None:
            return
        x, bottom, top = self.shield_x, -0.2, 0.55
        dash = (top - bottom) / 5.0
        starts = [bottom + part * dash for part in (0, 2, 4)]
        if self.cross_tie():
            # A tie between the sections passes through a gap in the shield.
            dash = GRID_PITCH / 2.0
            starts = [_FIRST_GRID_Y + GRID_PITCH * (step - 0.75) for step in range(4)]
            bottom, top = starts[0], starts[-1] + dash
        for start in starts:
            self.sketch.wire((x, start), (x, start + dash), node="s")
        others = [node for node in self.shield.nodes if node != "s"]
        if not others:
            if len(self.columns) > 1:
                self.sketch.exit((x, top), "top", "s")
            else:
                side = "right" if self.columns[0].tie_side > 0 else "left"
                self.sketch.exit((x, top), side, "s")
            self.routed.add("s")
            return
        for column in self.columns:
            cathode = self.cathode_of(column)
            if cathode not in others or self.filament:
                continue
            direction = 1 if x > column.x else -1
            edge = column.x + direction * (column.half - _CATHODE_LEAD_INSET)
            self.sketch.wire((x, bottom), (x, _CATHODE_Y), weight=FINE)
            if len(self.columns) == 1 or not self.spans(cathode, x):
                self.sketch.wire((edge, _CATHODE_Y), (x, _CATHODE_Y), weight=FINE)
            return
        raise symbol_unavailable_t("no symbol for this shield connection")

    def spans(self, cathode: str | None, x: float) -> bool:
        """Whether the drawn cathode bar passes ``x``."""
        return any(
            wire.node == cathode and wire.points[0][0] < x < wire.points[-1][0]
            for wire in self.sketch.wires
        )

    def cross_tie(self) -> tuple[str, str] | None:
        """A grid of one section joined to a grid of the next, if any."""
        if len(self.columns) < 2:
            return None
        first, second = self.columns[0].levels, self.columns[1].levels
        for net in self.topology.nets:
            left = [node for node in net.nodes if node in first]
            right = [node for node in net.nodes if node in second]
            if not left or not right:
                continue
            anodes = {self.columns[0].anode, self.columns[1].anode}
            if anodes & {*left, *right}:
                raise symbol_unavailable_t("no symbol for anodes joined across")
            if self.cathode_of(self.columns[0]) not in net.nodes and not (
                self.filament and {"f#1", "f#2"} & set(net.nodes)
            ):
                return left[0], right[0]
        return None

    def draw_cross_tie(self) -> None:
        pair = self.cross_tie()
        if pair is None:
            return
        first, second = self.columns[0], self.columns[1]
        x = self.shield_x - (0.12 if self.shield is not None else 0.0)
        low, high = first.levels[pair[0]], second.levels[pair[1]]
        self.sketch.wire(
            (first.x + first.half, low),
            (x, low),
            (x, high),
            (second.x - second.half, high),
            weight=FINE,
        )

    def draw_leads(self) -> None:
        """One lead for every net that has none yet."""
        for column in self.columns:
            x, half = column.x, column.half
            for node, y in column.levels.items():
                net = self.topology.net_of(node)
                assert net is not None
                if node in self.routed or any(
                    item in self.routed for item in net.nodes
                ):
                    continue
                if any(item.startswith("h#") for item in net.nodes) and not any(
                    item == self.cathode_of(column) for item in net.nodes
                ):
                    raise symbol_unavailable_t("no symbol for a grid on a heater pin")
                if any(item.startswith("h#") for item in net.nodes):
                    continue
                self.routed.update(net.nodes)
                if node == column.anode or column.anode in net.nodes:
                    self.sketch.exit(
                        (x, column.levels[column.anode]), "top", column.anode
                    )
                    continue
                side = column.lead_side
                if column.alternate and list(column.levels).index(node) % 2:
                    side = -side
                self.sketch.exit(
                    (x + side * half, y), "right" if side > 0 else "left", node
                )

    def draw_heater(self) -> None:
        if not self.topology.has("h#1"):
            return
        half = _HEATER_HALF + (0.08 if self.topology.has("hct") else 0.0)
        centre = self.heater_centre(half)
        nets = [self.topology.net_of(node) for node in ("h#1", "h#2")]
        ends = ["h#1", "h#2"]
        tied = [node for node, net in zip(ends, nets) if net and len(net.nodes) > 1]
        if len(tied) > 1:
            raise symbol_unavailable_t("no symbol for this heater connection")
        lead = self.cathode_leads[0]
        if tied and (tied[0] == "h#1") == (lead > centre):
            ends.reverse()
        _heater(self.sketch, centre, half, ends)
        if tied:
            if len(self.cathode_leads) > 1:
                raise symbol_unavailable_t("no symbol for this heater connection")
            leg = centre + (half if lead > centre else -half)
            self.sketch.wire((lead, _CATHODE_Y), (lead, -0.95), (leg, -0.95))

    def heater_centre(self, half: float) -> float:
        """Nearest place to the middle that keeps clear of the cathode leads."""
        for step in range(40):
            for x in (0.05 * step, -0.05 * step):
                if all(
                    abs(x - lead) >= half + _LEAD_CLEARANCE - 1e-9
                    for lead in self.cathode_leads
                ):
                    return x
        raise symbol_unavailable_t("no room for the heater")


def _heater(sketch: _sketch_t, centre: float, half: float, ends: list[str]) -> None:
    """Heater ends ``ends`` (left, right) and an optional centre tap."""
    low, high = -0.87, -0.64
    tapped = sketch.topology.has("hct")
    peaks = (centre - half / 2.0, centre + half / 2.0) if tapped else (centre,)
    points: list[point] = [(centre - half, low)]
    for index, peak in enumerate(peaks):
        if index:
            points.append((centre, low))
        points.append((peak, high))
    points.append((centre + half, low))
    sketch.wire(*points, resistive=True, weight=FINE)
    for node, x in zip(ends, (centre - half, centre + half), strict=True):
        sketch.exit((x, low), "bottom", node)
    if tapped:
        sketch.exit((centre, low), "bottom", "hct")


def _compose_grid_valve(topology: tube_topology_t) -> tube_symbol_t:
    return _grid_valve_t(topology).compose()


# ------------------------------------------------------- tuning indicator


def _compose_indicator(topology: tube_topology_t) -> tube_symbol_t:
    """Triode system on the left, deflection electrode and target on the right.

    A deflection electrode is drawn only where the pinout shows one.
    """
    sketch = _sketch_t(topology)
    letters = [section.letter for section in topology.sections]
    if len(letters) > 2:
        raise symbol_unavailable_t("no symbol for more than two indicator anodes")
    anodes = [section.node("a") for section in topology.sections]
    centres = (-0.72,) if len(anodes) == 1 else (-1.02, -0.36)
    half, anode_y = 0.27, 0.42
    for node, x in zip(anodes, centres):
        if not topology.has(node):
            raise symbol_unavailable_t("no symbol for this anode connection")
        sketch.wire((x - half, anode_y), (x + half, anode_y), node=node, weight=1.8)
        sketch.exit((x, anode_y), "top", node)
    left, right = centres[0] - half, centres[-1] + half
    dash = (right - left) / 5.0
    for part in (0, 2, 4):
        start = left + part * dash
        sketch.wire((start, 0.0), (start + dash, 0.0), node="g")
    sketch.exit((left, 0.0), "left", "g")
    sketch.wire((left, _CATHODE_Y), (1.25, _CATHODE_Y), node="k", weight=1.3)
    sketch.wire((1.25, _CATHODE_Y), (1.25, _CATHODE_Y - 0.12))
    sketch.exit((left, _CATHODE_Y), "bottom", "k")
    for name in ("g'", "g3"):
        net = topology.net_of(name)
        if net is None:
            continue
        for part in (0, 2, 4):
            start = 0.45 + part * 0.13
            sketch.wire((start, -0.15), (start + 0.13, -0.15), node=name)
        if "k" in net.nodes:
            sketch.wire((1.1, -0.15), (1.25, -0.15), (1.25, _CATHODE_Y), weight=FINE)
        else:
            sketch.exit((1.1, -0.15), "right", name)
    _deflectors(sketch, letters, anodes, centres, anode_y)
    sketch.wire((0.68, 0.2), (1.2, 0.55), node="target", weight=1.8)
    sketch.exit((0.94, 0.375), "top", "target")
    _heater(sketch, 0.1, _HEATER_HALF, ["h#1", "h#2"])
    return sketch.finish(1.55, ENVELOPE_BOTTOM, ENVELOPE_TOP)


def _deflectors(
    sketch: _sketch_t,
    letters: list[str | None],
    anodes: list[str],
    centres: tuple[float, ...],
    anode_y: float,
) -> None:
    """Draw D, tied to its anode inside the envelope or with its own lead."""
    nodes = [node for net in sketch.topology.nets for node in net.nodes]
    deflectors = [node for node in nodes if node.split("@")[0] == "d"]
    if len(deflectors) > 1:
        raise symbol_unavailable_t("no symbol for more than one deflection electrode")
    for node in deflectors:
        net = sketch.topology.net_of(node)
        assert net is not None
        x = 0.3
        sketch.wire((x, 0.08), (x, 0.55), node=node, weight=1.8)
        if len(net.nodes) == 1:
            sketch.exit((x, 0.55), "top", node)
        elif set(net.nodes) == {node, anodes[-1]}:
            sketch.wire((x, 0.55), (x, 0.74), (centres[-1], 0.74))
        else:
            raise symbol_unavailable_t("no symbol for this deflection connection")


# -------------------------------------------------------- cold cathode


def _compose_regulator(topology: tube_topology_t) -> tube_symbol_t:
    sketch = _sketch_t(topology)
    sketch.wire((-0.42, 0.38), (0.42, 0.38), node="a", weight=ELECTRODE)
    sketch.exit((0.0, 0.38), "top", "a")
    sketch.dots.append(dot_t((0.0, -0.3), 0.2, False))
    sketch.wire((0.0, -0.5), (0.0, -0.6), node="k")
    sketch.exit((0.0, -0.6), "bottom", "k")
    sketch.dots.append(dot_t((0.62, 0.0), 0.09, True))
    if topology.has("pr"):
        sketch.wire((-0.45, -0.15), (-0.45, 0.15), node="pr", weight=ELECTRODE)
        sketch.exit((-0.45, 0.0), "left", "pr")
    if topology.has("jumper#1"):
        # The link carries no electrode: it only joins its own two pins.
        sketch.wire((0.36, -0.7), (0.72, -0.7), node="jumper")
        for node, x in (("jumper#1", 0.36), ("jumper#2", 0.72)):
            sketch.exit((x, -0.7), "bottom", node)
    return sketch.finish(1.05, ENVELOPE_BOTTOM, ENVELOPE_TOP)


NUMERAL_PITCH = 0.36


def _compose_numeric(topology: tube_topology_t) -> tube_symbol_t:
    """Numeral cathodes in counting order below the anode or anodes."""
    sketch = _sketch_t(topology)
    order = ["ldp", *"0123456789", "rdp"]
    cathodes = [name for name in order if topology.has(f"k@{name}")]
    width = NUMERAL_PITCH * (len(cathodes) - 1)
    for index, name in enumerate(cathodes):
        x = index * NUMERAL_PITCH - width / 2.0
        sketch.glyphs.append(glyph_t("." if name.endswith("dp") else name, (x, -0.22)))
        sketch.wire((x, -0.45), (x, -0.55), node=f"k@{name}")
        sketch.exit((x, -0.55), "bottom", f"k@{name}")
    anodes = [
        node
        for net in topology.nets
        for node in net.nodes
        if node.split("#")[0].split("@")[0] == "a"
    ]
    reach = max(width / 2.0 + 0.15, 0.4)
    # Pins that the maker does not show as tied keep separate anode bars.
    each = 2.0 * reach / len(anodes)
    for index, node in enumerate(anodes):
        left = -reach + index * each
        gap = 0.08 if len(anodes) > 1 else 0.0
        sketch.wire(
            (left + gap, 0.3), (left + each - gap, 0.3), node=node, weight=ELECTRODE
        )
        sketch.exit((left + each / 2.0, 0.3), "top", node)
    half_width = reach + 0.45
    sketch.dots.append(dot_t((reach + 0.2, 0.0), 0.08, True))
    if topology.has("pr"):
        sketch.wire((-reach, 0.0), (-reach, 0.15), node="pr", weight=ELECTRODE)
        sketch.exit((-reach, 0.07), "left", "pr")
    return sketch.finish(half_width, _NUMERIC_BOTTOM, _NUMERIC_TOP)
