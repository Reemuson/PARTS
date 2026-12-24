"""The drawn symbol must connect exactly the pins that the pinout connects.

The composed wires are read back into nets by geometry, then compared with nets
worked out here from the pinout text, not from the production topology.
"""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations
from random import Random
from typing import Any, Mapping

import pytest

from src.config.models import decode_label_checked
from src.families.vacuum_tube.fields import SUBTYPES
from src.families.vacuum_tube.models import (
    linked_pins_t,
    pin_link_t,
    tube_pin_t,
    vacuum_tube_label_t,
)
from src.families.vacuum_tube.presets import (
    label_from_vacuum_tube_preset,
    vacuum_tube_presets,
)
from src.families.vacuum_tube.symbol import (
    compose_tube_symbol,
    symbol_unavailable_t,
    tube_symbol_t,
)
from src.families.vacuum_tube.symbol_check import check_symbol
from src.families.vacuum_tube.symbol_models import wire_t
from src.families.vacuum_tube.topology import build_topology, parse_electrodes

NEAR = 1e-6
# The reader sees a heater or a filament as one resistive line with ends and taps.
HEATER_PARTS = {
    "h": "heater end",
    "f": "heater end",
    "hct": "heater tap",
    "fct": "heater tap",
}
BROKEN = {"g", "g1", "g2", "g3", "g4", "g5", "g'", "s", "bp"}
GRID_SECTIONS = {f"{number}@" for number in range(1, 6)}
PRESET_IDS = [item.preset_id for item in vacuum_tube_presets()]
FREE_BASE = {
    "designation": "Test",
    "view": "bottom",
    "layout": "circle",
    "positions_from": "schematic",
    "numbering": "clockwise",
}
# One pinout for each subtype and for each way electrodes can be tied.
PINOUTS: dict[str, tuple[str, dict[str, str]]] = {
    "diode": ("diode", {"1": "a", "2": "k", "3": "h", "4": "h"}),
    "diode_direct": ("diode", {"1": "a", "2": "f", "3": "f"}),
    "diode_heater_tied": ("diode", {"1": "a", "2": "h,k", "3": "h"}),
    "double_diode": (
        "double_diode",
        {"1": "a@A", "2": "k@A", "3": "a@B", "4": "k@B", "5": "h", "6": "h"},
    ),
    "rectifier": ("rectifier", {"1": "a@A", "2": "a@B", "3": "k", "4": "h", "5": "h"}),
    "rectifier_direct": ("rectifier", {"1": "a@A", "2": "a@B", "3": "f", "4": "f"}),
    "triode": ("triode", {"1": "a", "2": "g", "3": "k", "4": "h", "5": "h"}),
    "triode_direct": (
        "triode",
        {"1": "a", "2": "g", "3": "f", "4": "f", "5": "fct"},
    ),
    "triode_two_anode_pins": (
        "triode",
        {"1": "a", "2": "g", "3": "k", "4": "h", "5": "h", "6": "a", "7": "g"},
    ),
    "double_triode": (
        "double_triode",
        {
            "1": "a@B",
            "2": "g@B",
            "3": "k@A,k@B",
            "4": "h",
            "5": "h",
            "6": "a@A",
            "7": "g@A",
            "8": "s",
            "9": "hct",
        },
    ),
    "tetrode": (
        "tetrode",
        {"1": "a", "2": "g2", "3": "g1", "4": "k", "5": "h", "6": "h"},
    ),
    "beam_tetrode": (
        "beam_tetrode",
        {"1": "a", "2": "g2", "3": "g1", "4": "k,bp", "5": "h", "6": "h"},
    ),
    "pentode": (
        "pentode",
        {
            "1": "a",
            "2": "g2",
            "3": "g1",
            "4": "k",
            "5": "h",
            "6": "h",
            "7": "g3",
            "8": "s",
        },
    ),
    "pentode_tied": (
        "pentode",
        {"1": "a", "2": "g2", "3": "g1", "4": "k,g3,s", "5": "h", "6": "h"},
    ),
    "pentode_direct": (
        "pentode",
        {"1": "a", "2": "g2", "3": "g1", "4": "f", "5": "f,g3"},
    ),
    "heptode": (
        "heptode",
        {"1": "g1", "2": "k,g5", "3": "h", "4": "h", "5": "a", "6": "g2,g4", "7": "g3"},
    ),
    "triode_pentode": (
        "triode_pentode",
        {
            "1": "a@T",
            "2": "g1@P",
            "3": "g2@P",
            "4": "h",
            "5": "h",
            "6": "a@P",
            "7": "k@P,g3@P,s",
            "8": "k@T",
            "9": "g@T",
        },
    ),
    "triode_hexode": (
        "triode_hexode",
        {
            "1": "g1@H",
            "2": "g2@H,g4@H",
            "3": "g3@H",
            "4": "h",
            "5": "h",
            "6": "a@H",
            "7": "k@H,k@T",
            "8": "a@T",
            "9": "g@T",
        },
    ),
    "triode_heptode": (
        "triode_heptode",
        {
            "1": "g1@H",
            "2": "g2@H,g4@H",
            "3": "g3@H",
            "4": "h",
            "5": "h",
            "6": "a@H",
            "7": "k@H,k@T,g5@H",
            "8": "a@T",
            "9": "g@T",
        },
    ),
    "multi_section": (
        "multi_section",
        {
            "1": "a@D",
            "2": "a@E",
            "3": "k@D,k@E,k@T",
            "4": "h",
            "5": "h",
            "6": "a@T",
            "7": "g@T",
        },
    ),
    "tuning_indicator": (
        "tuning_indicator",
        {
            "1": "a",
            "2": "g",
            "3": "k",
            "4": "h",
            "5": "h",
            "6": "target",
            "7": "d",
        },
    ),
    "voltage_regulator": ("voltage_regulator", {"1": "a", "2": "k", "3": "nc"}),
    "voltage_reference": (
        "voltage_reference",
        {"1": "a", "2": "k", "3": "k", "4": "pr"},
    ),
    "numeric_indicator": (
        "numeric_indicator",
        {
            "1": "a",
            "2": "k@0",
            "3": "k@1",
            "4": "k@2",
            "5": "k@ldp",
            "6": "k@rdp",
        },
    ),
    "thyratron": (
        "thyratron",
        {"1": "a", "2": "g1", "3": "g2", "4": "k", "5": "h", "6": "h"},
    ),
    "thyratron_triode": ("thyratron", {"1": "a", "2": "g", "3": "f", "4": "f"}),
    "thyratron_cold": ("thyratron", {"1": "a", "2": "g", "3": "k"}),
}


def _heater(pinout: Mapping[str, str]) -> dict[str, Any]:
    names = {token for text in pinout.values() for token in text.split(",")}
    if not names & {"h", "f"}:
        return {}
    kind = "indirect" if "h" in names else "direct"
    supplies = [{"voltage": "6.3 V", "current": "0.3 A"}]
    return {"spec": {"heater": {"type": kind, "supplies": supplies}}}


def _decode(raw: Mapping[str, Any]) -> vacuum_tube_label_t:
    label = decode_label_checked(raw, 0)
    assert isinstance(label, vacuum_tube_label_t)
    return label


def _symbol(label: vacuum_tube_label_t) -> tube_symbol_t:
    assert label.topology is not None
    return compose_tube_symbol(label.topology)


def _generic(name: str) -> dict[str, Any]:
    subtype, pinout = PINOUTS[name]
    return {
        "kind": "vacuum_tube",
        "subtype": subtype,
        "part_number": "TEST",
        "base": {**FREE_BASE, "position_count": max(len(pinout), 3)},
        "pinout": pinout,
        **_heater(pinout),
    }


def _join(groups: dict[Any, Any], first: Any, second: Any) -> None:
    groups[_root(groups, first)] = _root(groups, second)


def _root(groups: dict[Any, Any], item: Any) -> Any:
    groups.setdefault(item, item)
    while groups[item] != item:
        item = groups[item]
    return item


def expected_nets(raw: Mapping[str, Any]) -> set[tuple[frozenset[str], frozenset]]:
    """Pins and electrodes joined inside the valve, from the pinout text alone.

    Pins that share an electrode are joined, except the two ends of a heater or
    filament and pins listed in ``pin_links``.
    """
    groups: dict[Any, Any] = {}
    apart = {pin for link in raw.get("pin_links", ()) for pin in link["pins"]}
    every = [token for text in raw["pinout"].values() for token in text.split(",")]
    # A grid without a letter belongs to the only section that has grids.
    owners = {token[2:] for token in every if token[1:3] in GRID_SECTIONS}
    implied = next(iter(owners)) if len(owners) == 1 and "target" not in every else ""
    for pin, text in raw["pinout"].items():
        for token in text.split(","):
            if token in ("nc", "ic"):
                continue
            if token in ("g1", "g2", "g3", "g4", "g5", "bp"):
                token += implied
            is_own = token in ("h", "f") or pin in apart
            _join(groups, ("pin", pin), (token, pin if is_own else ""))
    nets: dict[Any, tuple[set[str], set[str]]] = {}
    for item in list(groups):
        pins, names = nets.setdefault(_root(groups, item), (set(), set()))
        if item[0] == "pin":
            pins.add(item[1])
        else:
            names.add(HEATER_PARTS.get(item[0], item[0]))
    return {(frozenset(pins), frozenset(names)) for pins, names in nets.values()}


def _on(point: tuple[float, float], a: Any, b: Any) -> bool:
    cross = (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0])
    if abs(cross) > NEAR:
        return False
    return all(
        min(a[axis], b[axis]) - NEAR <= point[axis] <= max(a[axis], b[axis]) + NEAR
        for axis in (0, 1)
    )


def drawn_nets(symbol: tube_symbol_t) -> set[tuple[frozenset[str], frozenset]]:
    """Read nets back from the lines: ends and T joints connect, crossings do not."""
    groups: dict[Any, Any] = {}
    segments = []
    wires = [wire for wire in symbol.wires if not wire.resistive]
    for index, wire in enumerate(wires):
        _root(groups, index)
        if wire.node is not None:
            # Only grids, shields and beam plates are drawn in several pieces.
            is_broken = wire.node.split("@")[0] in BROKEN
            _join(groups, index, ("node", wire.node, 0 if is_broken else index))
        segments += [(index, a, b) for a, b in zip(wire.points, wire.points[1:])]
    for (first, a, b), (second, c, d) in combinations(segments, 2):
        touches = any(_on(point, c, d) for point in (a, b)) or any(
            _on(point, a, b) for point in (c, d)
        )
        if touches:
            _join(groups, first, second)
    for terminal in symbol.terminals:
        on = [i for i, a, b in segments if _on(terminal.at, a, b)]
        assert on, f"terminal {terminal.pins} is not on a wire"
        for pin in terminal.pins:
            _join(groups, on[0], ("pin", pin))
    # A heater conducts between its nets, so it names them and does not join them.
    for wire in symbol.wires:
        if wire.resistive:
            for index, a, b in segments:
                for place, point in enumerate(wire.points):
                    if _on(point, a, b):
                        is_end = place in (0, len(wire.points) - 1)
                        name = "heater end" if is_end else "heater tap"
                        _join(groups, (name, point), index)
    nets: dict[Any, tuple[set[str], set[str]]] = {}
    for item in list(groups):
        pins, names = nets.setdefault(_root(groups, item), (set(), set()))
        if isinstance(item, tuple) and item[0].startswith("heater"):
            names.add(item[0])
        elif isinstance(item, tuple):
            text = item[1].split("#")[0]
            (pins if item[0] == "pin" else names).add(text)
    return {(frozenset(pins), frozenset(names)) for pins, names in nets.values()}


def test_every_subtype_has_a_pinout_here():
    assert {subtype for subtype, _ in PINOUTS.values()} == set(SUBTYPES)


@pytest.mark.parametrize("name", PINOUTS)
def test_generic_symbol_matches_its_pinout(name):
    raw = _generic(name)
    symbol = _symbol(_decode(raw))
    assert drawn_nets(symbol) == expected_nets(raw)


@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_preset_symbol_matches_its_pinout(preset_id):
    raw = label_from_vacuum_tube_preset(preset_id)
    symbol = _symbol(_decode(raw))
    assert drawn_nets(symbol) == expected_nets(raw)


def _pins_joined_to(preset_id: str, pin: str) -> set[str]:
    label = _decode(label_from_vacuum_tube_preset(preset_id))
    nets = drawn_nets(_symbol(label))
    return next(
        {name.split("@")[0] for name in names} for pins, names in nets if pin in pins
    )


def test_known_internal_ties_are_drawn():
    assert _pins_joined_to("el84", "3") == {"k", "g3"}
    assert _pins_joined_to("ech81", "3") == {"k", "g5", "s"}
    assert _pins_joined_to("gz34", "8") == {"heater end", "k"}
    assert _pins_joined_to("6l6gc", "8") == {"k", "bp"}


def test_em80_ties_anode_and_deflector_but_em84_and_em87_do_not():
    assert _pins_joined_to("em80", "7") == {"a", "d"}
    for preset_id in ("em84", "em87"):
        assert _pins_joined_to(preset_id, "7") == {"d"}
        assert _pins_joined_to(preset_id, "9") == {"a"}


def test_0d3_jumper_is_isolated_and_zm1040_anodes_are_apart():
    assert _pins_joined_to("0d3", "3") == {"jumper"}
    label = _decode(label_from_vacuum_tube_preset("zm1040"))
    nets = drawn_nets(_symbol(label))
    assert {pins for pins, names in nets if names == {"a"}} == {
        frozenset("1"),
        frozenset("2"),
    }


@pytest.mark.parametrize("name", PINOUTS)
def test_every_lead_ends_in_its_own_place(name):
    symbol = _symbol(_decode(_generic(name)))
    ends = [terminal.at for terminal in symbol.terminals]
    assert len(set(ends)) == len(ends)


def _nets_or_none(subtype: str, pinout: Mapping[str, str]) -> set | None:
    """Nets of the composed symbol, or None when it is refused."""
    pins = tuple(
        tube_pin_t(pin, parse_electrodes(text, numeric=subtype == "numeric_indicator"))
        for pin, text in pinout.items()
    )
    topology = build_topology(subtype, pins)
    try:
        return drawn_nets(compose_tube_symbol(topology))
    except symbol_unavailable_t:
        return None


HEAT = {"8": "h", "9": "h"}
# Pinouts that a symbol once showed with a connection missing or added.
HARD_PINOUTS: dict[str, tuple[str, dict[str, str]]] = {
    "two_section_ties": (
        "double_triode",
        {"1": "g@A,g@B", "2": "a@A,a@B", "3": "k@A,k@B", **HEAT},
    ),
    "two_grid_ties": (
        "multi_section",
        {"1": "g1@A,g1@B", "2": "g2@A,g2@B", "3": "k", "4": "a@A", "5": "a@B", **HEAT},
    ),
    "anode_to_next_cathode": (
        "double_triode",
        {"1": "a@A,k@B", "2": "g@A", "3": "k@A", "6": "a@B", "7": "g@B", **HEAT},
    ),
    "both_filament_ends": (
        "pentode",
        {"1": "f,g1", "2": "f,g3", "3": "g2", "4": "a"},
    ),
    "both_filament_ends_far": (
        "multi_section",
        {"1": "f,g@A", "2": "f,g@B", "3": "a@A", "4": "a@B"},
    ),
    "two_loose_grids": (
        "tuning_indicator",
        {"1": "a", "2": "g", "3": "k", "4": "g'", "5": "g3", "6": "target", **HEAT},
    ),
    "g3_and_g1": (
        "pentode",
        {"1": "a", "2": "g2", "3": "g1,g3", "4": "k", **HEAT},
    ),
}


@pytest.mark.parametrize("name", HARD_PINOUTS)
def test_a_hard_pinout_is_drawn_right_or_refused(name):
    subtype, pinout = HARD_PINOUTS[name]
    nets = _nets_or_none(subtype, pinout)
    assert nets is None or nets == expected_nets({"pinout": pinout})


@pytest.mark.parametrize("letters", ["DP", "PD"])
@pytest.mark.parametrize("ends", [("f,g3", "f"), ("f", "f,g3")])
def test_battery_diode_pentode_has_a_symbol(letters, ends):
    diode, pentode = ("A", "B") if letters == "DP" else ("B", "A")
    pinout = {
        "1": ends[0].replace("g3", f"g3@{pentode}"),
        "3": f"a@{diode}",
        "4": f"g2@{pentode}",
        "5": f"a@{pentode}",
        "6": f"g1@{pentode}",
        "7": ends[1].replace("g3", f"g3@{pentode}"),
    }
    nets = _nets_or_none("multi_section", pinout)
    assert nets == expected_nets({"pinout": pinout})


# 1T4 (DF91): the maker joins pins 1 and 5 to filament negative and grid 3.
TYPE_1T4 = {
    "1": "f,g3",
    "2": "a",
    "3": "g2",
    "4": "ic",
    "5": "f,g3",
    "6": "g1",
    "7": "f",
}


@pytest.mark.parametrize(
    "subtype, pinout",
    [
        ("pentode", TYPE_1T4),
        ("pentode", {**TYPE_1T4, "1": "f", "7": "f,g3"}),
        ("pentode", {**TYPE_1T4, "4": "f,g3"}),
        ("triode", {"1": "f,g", "2": "a", "3": "f,g", "4": "f"}),
        (
            "multi_section",
            {
                "1": "f,g3@P",
                "2": "a@D",
                "3": "a@P",
                "4": "g2@P",
                "5": "f,g3@P",
                "6": "g1@P",
                "7": "f",
            },
        ),
    ],
)
def test_pins_joined_by_another_electrode_are_one_filament_end(subtype, pinout):
    nets = _nets_or_none(subtype, pinout)
    assert nets is not None
    assert nets == expected_nets({"pinout": pinout})


def test_the_1t4_symbol_names_both_pins_of_the_shared_end():
    pins = [
        tube_pin_t(pin, parse_electrodes(text, numeric=False))
        for pin, text in TYPE_1T4.items()
    ]
    symbol = compose_tube_symbol(build_topology("pentode", pins))
    drawn = {frozenset(terminal.pins) for terminal in symbol.terminals}
    assert drawn == {frozenset(p) for p in ("15", "2", "3", "6", "7")}


@pytest.mark.parametrize(
    "pinout, links",
    [
        ({**TYPE_1T4, "1": "f"}, ()),  # nothing says that pins 1 and 5 are joined
        ({**TYPE_1T4, "1": "f", "4": "g3", "5": "f"}, ()),
        (TYPE_1T4, (linked_pins_t(("1", "5"), pin_link_t.NOT_STATED),)),
    ],
)
def test_filament_pins_that_nothing_joins_have_no_symbol(pinout, links):
    pins = [
        tube_pin_t(pin, parse_electrodes(text, numeric=False))
        for pin, text in pinout.items()
    ]
    topology = build_topology("pentode", pins, links)
    with pytest.raises(symbol_unavailable_t, match="more than two separate f pins"):
        compose_tube_symbol(topology)


@pytest.mark.parametrize(
    "case, subtype, pinout",
    [
        ("heater-shorted", "triode", {"1": "a", "2": "g", "3": "h,k", "4": "h,k"}),
        ("heater-shorted", "triode", {"1": "a", "2": "g", "3": "f,fct", "4": "f"}),
        ("heater-shorted", "triode", {"1": "a", "2": "f,g", "3": "f,g"}),
        ("heater-shorted", "pentode", {**TYPE_1T4, "7": "f,g3"}),
        ("anode-shorted", "triode", {"1": "a,k", "2": "g", **HEAT}),
        ("anode-shorted", "triode", {"1": "f,g", "2": "f,a"}),
        ("anode-shorted", "triode", {"1": "f", "2": "a", "3": "f,a", "4": "g"}),
        ("anode-shorted", "double_diode", {"1": "f,a@A", "2": "a@B", "3": "f"}),
        ("section-not-allowed", "voltage_regulator", {"1": "a@A", "2": "k@B"}),
        ("anode-shorted", "voltage_regulator", {"1": "a,k", "2": "k"}),
        ("anode-shorted", "numeric_indicator", {"1": "a,k@1", "2": "k@2"}),
        (
            "anode-shorted",
            "double_triode",
            {"1": "a@A,k@A", "2": "g@A", "3": "a@B", "4": "g@B", "5": "k@B", **HEAT},
        ),
    ],
)
def test_a_join_or_section_no_tube_has_is_a_pinout_error(case, subtype, pinout):
    with pytest.raises(ValueError, match=f"^{case}: "):
        _nets_or_none(subtype, pinout)


GRID_NAMES = {
    "diode": [],
    "triode": ["g"],
    "tetrode": ["g1", "g2"],
    "pentode": ["g1", "g2", "g3"],
    "hexode": ["g1", "g2", "g3", "g4"],
    "heptode": ["g1", "g2", "g3", "g4", "g5"],
}


def _random_pinout(random: Random, subtype: str) -> dict[str, str]:
    """A plausible electrode set, dealt onto pins with some random ties."""
    if subtype in ("voltage_regulator", "voltage_reference"):
        names = ["a", "k", *random.choice([[], ["pr"], ["jumper", "jumper"], ["k"]])]
    elif subtype == "numeric_indicator":
        names = ["a", *(f"k@{digit}" for digit in range(random.randint(1, 10)))]
    elif subtype == "tuning_indicator":
        names = random.choice([["a"], ["a@A", "a@B"]]) + ["g", "k", "target", "h", "h"]
        names += [name for name in ("g'", "g3", "d", "hct") if random.random() < 0.3]
    else:
        choices = SUBTYPES[subtype].sections
        kinds = (
            random.choices(["diode", "triode", "pentode"], k=random.randint(2, 4))
            if choices is None
            else list(random.choice(choices))
        )
        random.shuffle(kinds)
        heat = random.choice("hhf")
        is_shared = random.random() < 0.4
        names = [heat, heat]
        for letter, kind in zip("ABCD", kinds):
            suffix = f"@{letter}" if len(kinds) > 1 else ""
            own = ["a", *GRID_NAMES[kind]]
            own += ["k"] if heat == "h" and not is_shared else []
            names += [name + suffix for name in own]
        names += ["k"] if heat == "h" and is_shared else []
        names += [heat + "ct"] if random.random() < 0.2 else []
        names += ["s"] if random.random() < 0.3 else []
    random.shuffle(names)
    pins = [[name] for name in names]
    for _ in range(random.choice((0, 1, 1, 2, 3))):
        first, second = random.sample(range(len(pins)), 2)
        joined = pins[first] + pins[second]
        if len(set(joined)) == len(joined) and "jumper" not in joined:
            pins[first] = joined
            del pins[second]
        if len(pins) < 3:
            break
    return {str(index + 1): ",".join(pin) for index, pin in enumerate(pins)}


@pytest.mark.parametrize("subtype", SUBTYPES)
def test_random_pinouts_are_drawn_right_or_refused(subtype):
    random = Random(f"valve {subtype}")
    drawn = 0
    for _ in range(120):
        pinout = _random_pinout(random, subtype)
        try:
            nets = _nets_or_none(subtype, pinout)
        except ValueError:
            continue  # not a valid pinout of this subtype
        if nets is not None:
            drawn += 1
            assert nets == expected_nets({"pinout": pinout}), pinout
    assert drawn >= 10


def _el84_symbol() -> tuple[tube_symbol_t, Any]:
    topology = _decode(label_from_vacuum_tube_preset("el84")).topology
    assert topology is not None
    return compose_tube_symbol(topology), topology


def test_the_check_refuses_a_missing_an_extra_and_a_close_line():
    symbol, topology = _el84_symbol()
    check_symbol(symbol, topology)
    fine = [w for w in symbol.wires if w.node is None and w.weight < 1 and w.points]
    tie = next(wire for wire in fine if not wire.resistive)
    missing = tuple(wire for wire in symbol.wires if wire is not tie)
    ends = [terminal.at for terminal in symbol.terminals]
    extra = (*symbol.wires, wire_t((ends[0], ends[1])))
    x, y = ends[0]
    close = (*symbol.wires, wire_t(((x + 0.02, y), (x + 0.02, y + 1.0))))
    for wires in (missing, extra, close):
        with pytest.raises(symbol_unavailable_t):
            check_symbol(replace(symbol, wires=wires), topology)


def test_the_check_refuses_a_line_on_the_middle_of_a_filament():
    label = _decode(label_from_vacuum_tube_preset("5y3gt"))
    assert label.topology is not None
    symbol = compose_tube_symbol(label.topology)
    filament = next(wire for wire in symbol.wires if wire.resistive)
    x, y = filament.points[2]
    anode = next(wire for wire in symbol.wires if wire.node == "a@A")
    wires = (*symbol.wires, wire_t((anode.points[1], (x, y))))
    with pytest.raises(symbol_unavailable_t):
        check_symbol(replace(symbol, wires=wires), label.topology)
