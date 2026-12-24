"""The published pinout rules must be the rules that the engine applies."""

from __future__ import annotations

import json
from itertools import combinations_with_replacement

import pytest

from src.capabilities import capabilities
from src.families.vacuum_tube.presets import vacuum_tube_presets
from src.families.vacuum_tube.topology import build_topology, parse_electrodes
from src.families.vacuum_tube.models import tube_pin_t, tube_topology_t

RULES = capabilities()["vacuum_tubes"]
TOKENS = tuple(RULES["electrodes"])
SUBTYPE_NAMES = tuple(RULES["subtypes"])
INDIRECT = RULES["heating"]["indirect"]
DIRECT = RULES["heating"]["direct"]


def _build(subtype: str, entries: list[str]) -> tube_topology_t:
    numeric = RULES["subtypes"][subtype]["numeral_cathodes"]
    pins = tuple(
        tube_pin_t(str(number), parse_electrodes(text, numeric=numeric))
        for number, text in enumerate(entries, 1)
    )
    return build_topology(subtype, pins)


def _accepted(subtype: str, entries: list[str]) -> bool:
    try:
        _build(subtype, entries)
    except ValueError:
        return False
    return True


def _combination(subtype: str) -> list[str]:
    rule = RULES["subtypes"][subtype]
    if rule["section_combinations"]:
        return rule["section_combinations"][0]
    return ["diode"] * rule["minimum_sections"]


def _pinout(subtype: str, kinds: list[str]) -> list[str]:
    """A plain pinout with these sections, as an application would offer it."""
    rule = RULES["subtypes"][subtype]
    cathode = "k@0" if rule["numeral_cathodes"] else "k"
    if rule["cathode"] == "cold":
        return ["a", cathode]
    heater = [INDIRECT["end"]] * INDIRECT["minimum_pins"]
    if "target" in rule["electrodes"]:
        anodes = ["a"] if len(kinds) < 2 else [f"a@{x}" for x in "AB"[: len(kinds)]]
        return [*anodes, "g", "k", "target", *heater]
    entries = []
    for index, kind in enumerate(kinds):
        section = _section(kinds, index)
        grids = RULES["section_kinds"][kind]["grids"]
        names = ["a", "k", *(f"g{number}" for number in range(1, grids + 1))]
        entries += [f"{name}{section}" for name in names]
    return entries + heater


def _without_heating(entries: list[str]) -> list[str]:
    return [item for item in entries if item not in (INDIRECT["end"], DIRECT["end"])]


def _section(kinds: list[str], index: int) -> str:
    return f"@{'ABCDE'[index]}" if len(kinds) > 1 else ""


def _with(subtype: str, token: str) -> list[str]:
    """A suitable pinout that uses ``token``."""
    rule = RULES["subtypes"][subtype]
    kinds = _combination(subtype)
    choices = rule["section_combinations"]
    if choices is None and "target" not in rule["electrodes"]:  # any mix
        choices = [[kind, "diode"] for kind in RULES["section_kinds"]]
    for choice in choices or ():
        if any(token in RULES["section_kinds"][kind]["electrodes"] for kind in choice):
            kinds = choice
            break
    entries = _pinout(subtype, kinds)
    if any(item.split("@")[0] == token for item in entries):
        return entries
    if token == "g":
        index = next(
            index
            for index, kind in enumerate(kinds)
            if RULES["section_kinds"][kind]["grids"] == 1
        )
        section = _section(kinds, index)
        entries[entries.index(f"g1{section}")] = f"g{section}"
        return entries
    for heating in (INDIRECT, DIRECT):
        if token in (heating["end"], heating["tap"]):
            tap = [token] if token == heating["tap"] else []
            ends = [heating["end"]] * heating["minimum_pins"]
            return [*_without_heating(entries), *ends, *tap]
    if token == "jumper":
        return [*entries, token, token]
    lettered = token == "bp" and len(kinds) > 1
    return [*entries, f"{token}@A" if lettered else token]


@pytest.mark.parametrize("subtype", SUBTYPE_NAMES)
def test_every_published_electrode_is_accepted(subtype):
    for token in RULES["subtypes"][subtype]["electrodes"]:
        entries = _with(subtype, token)
        assert any(item.split("@")[0] == token for item in entries), token
        _build(subtype, entries)


def _adding(entries: list[str], token: str) -> list[str]:
    """Add ``token`` in the way that would suit a tube that had it."""
    for heating in (INDIRECT, DIRECT):
        if token == heating["end"]:
            return [*_without_heating(entries), *[token] * heating["minimum_pins"]]
        if token == heating["tap"]:
            ends = [heating["end"]] * heating["minimum_pins"]
            return [*_without_heating(entries), *ends, token]
    return [*entries, *[token] * (2 if token == "jumper" else 1)]


@pytest.mark.parametrize("subtype", SUBTYPE_NAMES)
def test_every_other_electrode_is_refused(subtype):
    rule = RULES["subtypes"][subtype]
    combinations = rule["section_combinations"] or [_combination(subtype)]
    for token in set(TOKENS) - set(rule["electrodes"]):
        for kinds in combinations:
            entries = _pinout(subtype, kinds)
            assert _accepted(subtype, entries)
            variants = [_adding(entries, token)]
            if RULES["electrodes"][token]["scope"] == "section" and len(kinds) > 1:
                variants += [
                    [*entries, f"{token}{_section(kinds, index)}"]
                    for index in range(len(kinds))
                ]
            for variant in variants:
                assert not _accepted(subtype, variant), (token, variant)


@pytest.mark.parametrize("subtype", SUBTYPE_NAMES)
def test_published_section_combinations(subtype):
    rule = RULES["subtypes"][subtype]
    published = rule["section_combinations"]
    if rule["cathode"] == "cold":
        assert published == [] and rule["minimum_sections"] == 0
        assert _build(subtype, _pinout(subtype, [])).sections == ()
        return
    if "target" in rule["electrodes"]:
        assert published is None and rule["minimum_sections"] == 1
        for count in (1, 2):
            assert _accepted(subtype, _pinout(subtype, ["diode"] * count))
        return
    for size in range(1, RULES["maximum_sections"] + 1):
        for found in combinations_with_replacement(RULES["section_kinds"], size):
            kinds = sorted(found)
            if rule["beam_plates_grid"]:  # its third grid reads as beam plates
                kinds = ["tetrode" if item == "pentode" else item for item in kinds]
            expected = (
                size >= rule["minimum_sections"]
                if published is None
                else kinds in published
            )
            assert _accepted(subtype, _pinout(subtype, list(found))) == expected, found
    too_many = ["diode"] * (RULES["maximum_sections"] + 1)
    assert not _accepted(subtype, _pinout(subtype, too_many))


@pytest.mark.parametrize("heating", [INDIRECT, DIRECT])
def test_published_heating_pin_counts(heating):
    end, tap = heating["end"], heating["tap"]
    most = heating["maximum_pins"]
    base = ["a", "g", "k"]
    for count in range(1, 5):
        expected = heating["minimum_pins"] <= count and (most is None or count <= most)
        assert _accepted("triode", base + [end] * count) == expected, count
    ends = [end] * heating["minimum_pins"]
    assert _accepted("triode", [*base, *ends, tap])
    assert not _accepted("triode", [*base, *ends, tap, tap])
    assert not _accepted("triode", [*base, tap])
    cathodeless = ["a", "g", *ends]
    assert _accepted("triode", cathodeless) == heating["acts_as_cathode"]


def test_published_section_kind_tokens_are_accepted():
    for kind, item in RULES["section_kinds"].items():
        kinds = [kind, "diode"]
        for token in item["electrodes"]:
            entries = _pinout("multi_section", kinds)
            if token == "g":
                entries[entries.index("g1@A")] = "g@A"
            elif f"{token}@A" not in entries:
                entries.append(f"{token}@A")
            sections = _build("multi_section", entries).sections
            assert sections[0].kind == kind, (kind, token)


@pytest.mark.parametrize("token", TOKENS)
def test_published_scope_and_standing_alone(token):
    item = RULES["electrodes"][token]
    numeric = token == "k"
    section = "1" if numeric else "A"
    other = "a" if token != "a" else "s"
    for text, allowed in (
        (f"{token}@{section}", item["scope"] == "section"),
        (
            f"{token}@{section},{other}" if numeric else f"{token},{other}",
            not item["stands_alone"],
        ),
    ):
        if allowed:
            parse_electrodes(text, numeric=numeric)
        else:
            with pytest.raises(ValueError):
                parse_electrodes(text, numeric=numeric)


def test_published_letters_agree_with_every_preset():
    for preset in vacuum_tube_presets():
        label = preset.label
        if label["subtype"] == "multi_section":
            continue  # it has no conventional letters
        topology = _build(label["subtype"], list(label["pinout"].values()))
        found = {s.letter: s.kind for s in topology.sections if s.letter}
        published = {
            item["letter"]: item["kind"]
            for item in RULES["subtypes"][label["subtype"]]["section_letters"]
        }
        assert found.items() <= published.items(), preset.preset_id


def test_published_letters_match_a_section_combination():
    for name, rule in RULES["subtypes"].items():
        kinds = sorted(item["kind"] for item in rule["section_letters"])
        if kinds and rule["section_combinations"]:
            assert kinds == max(rule["section_combinations"], key=len), name


def test_published_rules_are_fresh_json_data():
    first = capabilities()["vacuum_tubes"]
    assert json.loads(json.dumps(first)) == first
    first["subtypes"]["pentode"]["electrodes"].clear()
    first["section_kinds"]["triode"]["electrodes"].clear()
    first["heating"]["indirect"]["end"] = ""
    assert capabilities()["vacuum_tubes"] == RULES
