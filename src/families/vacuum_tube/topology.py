"""Pin vocabulary and the electrical topology derived from a pinout."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Mapping, Sequence

from src.families.vacuum_tube.fields import SUBTYPES, cathode_rule_t, subtype_t
from src.families.vacuum_tube.models import (
    electrode_t,
    heater_kind_t,
    linked_pins_t,
    net_t,
    section_t,
    tube_pin_t,
    tube_topology_t,
)

GRIDS = ("g1", "g2", "g3", "g4", "g5")
SINGLE_GRID = "g"  # or g1
BEAM_PLATES = "bp"
SHIELD = "s"
UNCONNECTED = frozenset({"nc", "ic"})
NUMERALS = (*"0123456789", "ldp", "rdp")


@dataclass(frozen=True, slots=True)
class electrode_rule_t:
    """One token of the pin vocabulary. ``caption`` and ``meaning`` are fixed text.

    ``name`` is a short noun phrase. In ``symbol`` the text after "_" is a
    subscript. A ``whole_tube`` electrode takes no section letter, and one that
    ``stands_alone`` shares its pin with no other.
    """

    caption: str
    meaning: str
    name: str
    symbol: str
    whole_tube: bool = False
    stands_alone: bool = False


# The table is the whole vocabulary.
ELECTRODES: dict[str, electrode_rule_t] = {
    "a": electrode_rule_t("a", "anode", "anode", "a"),
    "k": electrode_rule_t(
        "k",
        "cathode, or k@0 to k@9, k@ldp, k@rdp in a numeric indicator",
        "cathode",
        "k",
    ),
    "g": electrode_rule_t("g", "the only grid of a section", "grid", "g"),
    **{
        grid: electrode_rule_t(
            grid,
            f"grid {grid[1]}, counted from the cathode",
            f"grid {grid[1]}",
            f"g_{grid[1]}",
        )
        for grid in GRIDS
    },
    "g'": electrode_rule_t(
        "g'",
        "g prime, as some tuning-indicator sheets print it",
        "grid g prime",
        "g'",
        whole_tube=True,
    ),
    "bp": electrode_rule_t("bp", "beam plates", "beam plates", "bp"),
    "s": electrode_rule_t("s", "internal shield", "internal shield", "s"),
    "h": electrode_rule_t("h", "heater end", "heater", "h", whole_tube=True),
    "hct": electrode_rule_t(
        "hct", "heater centre tap", "heater centre tap", "h_ct", whole_tube=True
    ),
    "f": electrode_rule_t(
        "f",
        "filament end (directly heated cathode)",
        "filament",
        "f",
        whole_tube=True,
    ),
    "fct": electrode_rule_t(
        "fct", "filament centre tap", "filament centre tap", "f_ct", whole_tube=True
    ),
    "d": electrode_rule_t("D", "deflection electrode", "deflection electrode", "D"),
    "target": electrode_rule_t(
        "target", "fluorescent target", "target", "target", whole_tube=True
    ),
    "pr": electrode_rule_t(
        "pr", "primer or keep-alive electrode", "primer", "pr", whole_tube=True
    ),
    "jumper": electrode_rule_t(
        "jumper",
        "link inside the base, isolated from the electrodes",
        "base jumper",
        "jumper",
        whole_tube=True,
        stands_alone=True,
    ),
    "ic": electrode_rule_t(
        "IC",
        "internal connection, do not use",
        "internal connection",
        "IC",
        whole_tube=True,
        stands_alone=True,
    ),
    "nc": electrode_rule_t(
        "NC",
        "no connection",
        "no connection",
        "NC",
        whole_tube=True,
        stands_alone=True,
    ),
}
# Electrodes that only an indicator or a cold tube has.
_SPECIAL = frozenset({"d", "target", "g'", "pr"})


@dataclass(frozen=True, slots=True)
class heating_t:
    """Pins of one way of heating. A centre tap needs one pin and both ends."""

    end: str
    tap: str
    minimum_pins: int
    maximum_pins: int | None
    is_cathode: bool


HEATING: dict[heater_kind_t, heating_t] = {
    heater_kind_t.INDIRECT: heating_t("h", "hct", 2, 2, False),
    heater_kind_t.DIRECT: heating_t("f", "fct", 2, None, True),
}
_ENDS = tuple(item.end for item in HEATING.values())
_TAPS = frozenset(item.tap for item in HEATING.values())
_CATHODES = frozenset({"k", *(x.end for x in HEATING.values() if x.is_cathode)})
_TOKEN = re.compile(r"^(?P<name>[^@\s]+)(?:@(?P<section>[^@\s]+))?$")
# The position is the number of grids.
SECTION_KINDS = ("diode", "triode", "tetrode", "pentode", "hexode", "heptode")
MAXIMUM_SECTIONS = 4


def section_electrodes(grids: int) -> tuple[str, ...]:
    """Tokens of a section with this many grids. A filament may be its cathode."""
    own = (SINGLE_GRID, GRIDS[0]) if grids == 1 else GRIDS[:grids]
    return ("a", "k", *own, BEAM_PLATES, SHIELD)


def subtype_electrodes(subtype: str) -> tuple[str, ...]:
    """Tokens that a pinout of this subtype may use, in vocabulary order."""
    rule = SUBTYPES[subtype]
    found = _named_electrodes(rule)
    if rule.electrodes is None:  # the section kinds bound the grids
        kinds: tuple[str, ...] = SECTION_KINDS
        if rule.sections is not None:
            kinds = tuple(kind for item in rule.sections for kind in item)
        grids = {
            name
            for kind in kinds
            for name in section_electrodes(SECTION_KINDS.index(kind))
        }
        found -= {SINGLE_GRID, *GRIDS} - grids
        if rule.beam_grid is not None:
            found.add(rule.beam_grid)
    return tuple(name for name in ELECTRODES if name in found | UNCONNECTED)


def _named_electrodes(rule: subtype_t) -> set[str]:
    if rule.electrodes is None:
        return set(ELECTRODES) - _SPECIAL
    return set(rule.electrodes)


def parse_electrodes(text: str, *, numeric: bool) -> tuple[electrode_t, ...]:
    """Parse one pin entry such as ``k,g3`` or ``a@T``."""
    found: list[electrode_t] = []
    for raw in text.split(","):
        match = _TOKEN.match(raw.strip())
        name = match["name"] if match else ""
        if match is None or name not in ELECTRODES:
            raise ValueError(
                f"unknown-electrode: {raw.strip()!r} is not one of "
                + ", ".join(ELECTRODES)
            )
        section = match["section"]
        if section is not None:
            if numeric:
                if name != "k" or section not in NUMERALS:
                    raise ValueError(
                        f"unknown-numeral: {raw.strip()!r}; numeral cathodes are "
                        "k@0 to k@9, k@ldp and k@rdp"
                    )
            elif ELECTRODES[name].whole_tube:
                raise ValueError(
                    f"section-not-allowed: {name!r} belongs to the whole tube"
                )
            elif not re.fullmatch(r"[A-Z]", section):
                raise ValueError(
                    f"section-not-a-letter: {raw.strip()!r}; name sections with one "
                    "capital letter, because a digit reads as a grid number"
                )
        elif numeric and name == "k":
            raise ValueError("numeral-missing: name each cathode, for example k@7")
        electrode = electrode_t(name, section)
        if electrode in found:
            raise ValueError(f"duplicate-electrode: {electrode.token!r} is repeated")
        found.append(electrode)
    if len(found) > 1 and any(ELECTRODES[item.name].stands_alone for item in found):
        raise ValueError("unconnected-with-electrode: nc, ic and jumper stand alone")
    return tuple(found)


def electrode_caption(electrode: electrode_t) -> str:
    """Printed name. Sections print as letters: ``aT``, ``g1P``."""
    if electrode.name == "k" and electrode.section in NUMERALS:
        return {"ldp": "dpL", "rdp": "dpR"}.get(
            electrode.section or "", f"k{electrode.section}"
        )
    return ELECTRODES[electrode.name].caption + (electrode.section or "")


def pin_caption(pin: tube_pin_t) -> str:
    return ",".join(electrode_caption(item) for item in pin.electrodes)


def build_topology(
    subtype: str, pins: Sequence[tube_pin_t], links: Sequence[linked_pins_t] = ()
) -> tube_topology_t:
    """Check a pinout against its subtype and derive sections and nets."""
    pins = _resolve_implied_sections(pins)
    names = Counter(item.name for pin in pins for item in pin.electrodes)
    _check_heating(subtype, names)
    sections = _sections(subtype, pins)
    _check_subtype(subtype, sections, names, pins)
    nets = _nets(pins, links)
    _check_shorts(nets)
    return tube_topology_t(
        subtype,
        sections,
        nets,
    )


def _resolve_implied_sections(pins: Sequence[tube_pin_t]) -> tuple[tube_pin_t, ...]:
    """Give an unqualified numbered grid the only section that has such grids.

    Makers print ``g3`` for ECL82 pin 2 because only the pentode has one.
    """
    letters = {item.section for pin in pins for item in pin.electrodes if item.section}
    owners = {
        item.section
        for pin in pins
        for item in pin.electrodes
        if item.section and item.name in GRIDS
    }
    if not letters:
        return tuple(pins)

    def resolve(item: electrode_t) -> electrode_t:
        if item.section is not None or item.name not in {
            SINGLE_GRID,
            BEAM_PLATES,
            *GRIDS,
        }:
            return item
        if len(owners) != 1 or item.name == SINGLE_GRID:
            raise ValueError(
                f"section-missing: say which section {item.name!r} belongs to"
            )
        return electrode_t(item.name, next(iter(owners)))

    if any(item.name == "target" for pin in pins for item in pin.electrodes):
        return tuple(pins)  # an indicator grid is common to all its anodes
    return tuple(
        tube_pin_t(pin.terminal, tuple(resolve(item) for item in pin.electrodes))
        for pin in pins
    )


def _check_heating(subtype: str, names: Mapping[str, int]) -> None:
    rule = SUBTYPES[subtype].cathode
    if names["h"] and names["f"]:
        raise ValueError("heater-and-filament: use h (indirect) or f (direct)")
    for heating in HEATING.values():
        end, tap = heating.end, heating.tap
        most = heating.maximum_pins
        if names[end] and (
            names[end] < heating.minimum_pins or (most and names[end] > most)
        ):
            count = "two or more" if most is None else "exactly two"
            raise ValueError(f"heater-ends: {end!r} needs {count} pins")
        if names[tap] > 1 or (names[tap] and not names[end]):
            raise ValueError(f"heater-tap: {tap!r} needs one pin and two {end!r} pins")
    heated = any(names[end] for end in _ENDS)
    if rule is cathode_rule_t.COLD and heated:
        raise ValueError(f"heater-not-allowed: {subtype} has a cold cathode")
    if rule is cathode_rule_t.HEATED and not heated:
        raise ValueError(f"heater-missing: {subtype} needs two h or two f pins")


def _sections(subtype: str, pins: Sequence[tube_pin_t]) -> tuple[section_t, ...]:
    electrodes = {item for pin in pins for item in pin.electrodes}
    letters = sorted({item.section for item in electrodes if item.section})
    if SUBTYPES[subtype].cathode is cathode_rule_t.COLD:
        # A numeral after a cathode is not a section.
        if letters and not SUBTYPES[subtype].numeral_cathodes:
            raise ValueError(f"section-not-allowed: {subtype} has no sections")
        return ()
    if len(letters) > MAXIMUM_SECTIONS:
        raise ValueError(f"too-many-sections: at most {MAXIMUM_SECTIONS}")
    if subtype == "tuning_indicator":
        return tuple(section_t(item, "diode", ()) for item in letters or (None,))
    beam_grid = SUBTYPES[subtype].beam_grid
    result = []
    for letter in letters or (None,):
        own = {item.name for item in electrodes if item.section == letter}
        shared = {item.name for item in electrodes if item.section is None}
        where = f"section {letter}" if letter else "the tube"
        if "a" not in own:
            raise ValueError(f"anode-missing: {where} has no anode pin")
        if not (own | shared) & _CATHODES:
            raise ValueError(f"cathode-missing: {where} has no cathode pin")
        grids = tuple(name for name in GRIDS if name in own)
        beam = BEAM_PLATES if BEAM_PLATES in own else None
        if (
            beam is None
            and beam_grid is not None
            and grids == GRIDS[: GRIDS.index(beam_grid) + 1]
        ):
            # Some makers call the beam plates grid 3; the caption keeps "g3".
            beam, grids = beam_grid, grids[:-1]
        if SINGLE_GRID in own:
            if grids:
                raise ValueError(f"grid-names: {where} mixes g with numbered grids")
            grids = (SINGLE_GRID,)
        elif grids != GRIDS[: len(grids)]:
            raise ValueError(f"grid-names: {where} must number grids from g1, no gaps")
        section = section_t(letter, SECTION_KINDS[len(grids)], ())
        result.append(
            section_t(
                letter,
                section.kind,
                tuple(section.node(name) for name in grids),
                None if beam is None else section.node(beam),
            )
        )
    return tuple(result)


def _check_subtype(
    subtype: str,
    sections: tuple[section_t, ...],
    names: Mapping[str, int],
    pins: Sequence[tube_pin_t],
) -> None:
    rule = SUBTYPES[subtype]
    if rule.sections is not None:
        kinds = tuple(sorted(section.kind for section in sections))
        if kinds not in rule.sections:
            wanted = " or ".join(" + ".join(item) for item in rule.sections)
            raise ValueError(
                f"wrong-electrodes: {subtype} needs {wanted}; "
                f"the pinout gives {' + '.join(kinds)}"
            )
    elif len(sections) < rule.least_sections:
        raise ValueError(f"wrong-electrodes: {subtype} needs two or more sections")
    for name in rule.required:
        if not names[name]:
            raise ValueError(f"wrong-electrodes: {subtype} needs a {name!r} pin")
    allowed = _named_electrodes(rule) | UNCONNECTED
    for name in names:
        if name not in allowed:
            raise ValueError(f"wrong-electrodes: {subtype} has no {name!r}")
    if names["jumper"] not in (0, 2):
        raise ValueError("jumper-ends: a jumper needs exactly two pins")
    numerals = Counter(
        item.token
        for pin in pins
        for item in pin.electrodes
        if item.name == "k" and item.section in NUMERALS
    )
    repeated = [token for token, count in numerals.items() if count > 1]
    if repeated:
        raise ValueError(f"duplicate-numeral: {repeated[0]!r} is on two pins")


def _check_shorts(nets: Sequence[net_t]) -> None:
    """Refuse joins that no working tube has."""
    marks = tuple(f"{end}#" for end in _ENDS)
    ends = {node for net in nets for node in net.nodes if node.startswith(marks)}
    drawn = {node for net in nets for node in net.nodes}
    for net in nets:
        nodes = set(net.nodes)
        where = f"pins {', '.join(net.pins)}"
        if (ends and ends <= nodes) or (nodes & ends and nodes & _TAPS):
            raise ValueError(f"heater-shorted: {where} join the ends of the heater")
        for node in nodes:
            name, _, section = node.split("#")[0].partition("@")
            if name != "a":
                continue
            own = f"k@{section}"
            cathodes = {own if section and own in drawn else "k"}
            if not any(item == "k" or item.startswith("k@") for item in drawn):
                cathodes = {item for item in ends if item.startswith("f#")}
            if cathodes & nodes or (
                not section and any(item.startswith("k@") for item in nodes)
            ):
                raise ValueError(f"anode-shorted: {where} join an anode to its cathode")


def _nets(
    pins: Sequence[tube_pin_t], links: Sequence[linked_pins_t]
) -> tuple[net_t, ...]:
    """Join pins that share an electrode, except where a link says otherwise."""
    separate = {pin for link in links for pin in link.pins}
    ends: Counter[str] = Counter()
    groups: list[tuple[list[str], list[str]]] = []
    for pin in pins:
        if pin.electrodes[0].name in UNCONNECTED:
            continue
        nodes = []
        for item in pin.electrodes:
            node = item.token
            if item.name in {*_ENDS, "jumper"}:
                ends[item.name] += 1
                node = f"{item.name}#{ends[item.name]}"
            elif pin.terminal in separate:
                node = f"{node}#{pin.terminal}"
            nodes.append(node)
        joined = [group for group in groups if set(group[1]) & set(nodes)]
        merged: tuple[list[str], list[str]] = ([], [])
        for group in joined:
            groups.remove(group)
            merged[0].extend(group[0])
            merged[1].extend(group[1])
        merged[0].append(pin.terminal)
        merged[1].extend(node for node in nodes if node not in merged[1])
        groups.append(merged)
    return tuple(
        net_t(tuple(pins), tuple(nodes)) for pins, nodes in _filament_ends(groups)
    )


def _filament_ends(
    groups: Sequence[tuple[list[str], list[str]]],
) -> list[tuple[list[str], list[str]]]:
    """Number the filament ends by connection instead of by pin.

    Two ``f`` pins that another electrode joins are one end: pins 1 and 5 of a
    1T4 are both ``f,g3``. Only a join that the pinout states counts.
    """

    def number(nodes: list[str]) -> int | None:
        return min((int(node[2:]) for node in nodes if node[:2] == "f#"), default=None)

    found = [number(nodes) for _, nodes in groups]
    order = sorted(item for item in found if item is not None)
    result = []
    for (pins, nodes), first in zip(groups, found, strict=True):
        if first is not None:
            end = f"f#{order.index(first) + 1}"
            nodes = list(
                dict.fromkeys(end if node[:2] == "f#" else node for node in nodes)
            )
        result.append((pins, nodes))
    return result
