"""Printed content of a vacuum-tube label: aligned quantities with drop priorities.

The label reads like a semiconductor label: title, one designation line, then
``symbol = value`` cells. Cells are grouped; a group always starts a new row.
Remarks about the data are not printed: they are returned as notes, which the
handler reports as diagnostics.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from decimal import Decimal

from src.core.units import format_decimal
from src.families.vacuum_tube.fields import FIELDS, SUBTYPES
from src.families.vacuum_tube.models import (
    heater_kind_t,
    numbering_basis_t,
    pin_link_t,
    pin_position_t,
    rating_scalar_t,
    rating_system_t,
    rating_t,
    vacuum_tube_label_t,
)
from src.families.vacuum_tube.topology import UNCONNECTED, pin_caption
from src.presentation.formatting import format_quantity
from src.presentation.text_markup import literal

# Printed as a reversed tag; a system that is not stated has none.
SYSTEM_TAG = {
    rating_system_t.DESIGN_CENTRE: "DES CTR",
    rating_system_t.DESIGN_MAXIMUM: "DES MAX",
    rating_system_t.ABSOLUTE_MAXIMUM: "ABS MAX",
}
# Drop orders: 0 is required and the highest goes first. Main current limits are
# kept longest, then other secondary limits, then an amplifier's g_m and µ ahead
# of total dissipation and heater-cathode limits. Behaviour and typical figures
# go before any limit.
_MAIN_LIMITS = (
    "cathode_current",
    "anode_current",
    "peak_cathode_current",
    "minimum_cathode_current",
)
# Main limits of one subtype only: a thyratron keeps its peak anode current as it
# keeps its peak cathode current.
_SUBTYPE_MAIN_LIMITS = (("thyratron", "peak_anode_current"),)
_MAIN_ORDER = 1
_LIMIT_ORDER = 2
_AMPLIFIER_FIGURES = (
    "transconductance",
    "amplification_factor",
    "screen_amplification_factor",
)
_FIGURE_ORDER = 40
_LATE_LIMITS = ("total_anode_dissipation", "heater_cathode_voltage")
_LATE_LIMIT_ORDER = 50
TYPICAL_ORDER = 60
_OTHER_TYPICAL_ORDER = 90
# Behaviour fields whose single value is a typical one, and is marked so.
_TYPICAL_BEHAVIOUR = (
    "maintaining_voltage",
    "voltage_drop",
    "ionisation_time",
    "deionisation_time",
)
# Shorter wordings of a condition that keep its meaning. A section condition
# may leave out the total dissipation, whose own caption says that it is total.
_PER_SECTION = re.compile(r"^each (section|diode)(?: except Pa total)?$")
_MAXIMUM_TIME = (re.compile(r"(\bover|,) (\d[\d.]* [a-zµ]+) max\b"), r"\1 ≤ \2")
# A closed list of symbols, each a whole word: V, I, P or R of an electrode. A
# word that touches markup, typed or escaped, is left alone.
_MARKS = re.escape("_^" + literal("_^"))
_SYMBOL = re.compile(rf"(?<![\w{_MARKS}])([VIPR])(a|k|g[1-5]?)(?![\w{_MARKS}])")
# "Pa" after a number is the pascal; every other listed word there is a symbol,
# because volt-ampere is written "VA", which the list does not hold.
_NUMBER_BEFORE = re.compile(r"(?<!\w)[\d.,]*\d(?:[eE][+-]?\d+|[⁺⁻]?[⁰¹²³⁴-⁹]+)?\s*$")


@dataclass(frozen=True, slots=True)
class cell_t:
    """One quantity or short instruction. ``drop_order`` 0 is required."""

    text: str
    drop_order: int = 0
    path: str = ""
    # Follows the text on its row, or takes the next row when it does not fit.
    condition: str = ""
    # Path of the cell with the conditions this one holds under. It is never
    # printed without them.
    needs: str = ""

    @property
    def full_text(self) -> str:
        return f"{self.text} {self.condition}" if self.condition else self.text


@dataclass(frozen=True, slots=True)
class note_t:
    """A supplied detail or remark that is kept off the label by design."""

    path: str
    text: str


def classification(label: vacuum_tube_label_t) -> str:
    title = SUBTYPES[label.subtype].title
    if label.subtype == "rectifier" and label.topology is not None:
        waves = "Full-wave" if len(label.topology.sections) == 2 else "Half-wave"
        return f"{waves} rectifier"
    if label.subtype == "multi_section" and label.topology is not None:
        kinds = [section.kind for section in label.topology.sections]
        return "-".join(kinds).capitalize()
    return title


def designation(label: vacuum_tube_label_t) -> str:
    """Class and base, as a semiconductor prints its package."""
    assert label.base is not None
    return f"{classification(label)}, {literal(label.base.designation)}"


def equivalents(label: vacuum_tube_label_t) -> str:
    return literal("/".join(label.spec.equivalents))


def compact_condition(text: str) -> str:
    """A condition in its printed form, as markup."""
    result = _PER_SECTION.sub(r"per \1", literal(text))
    pattern, replacement = _MAXIMUM_TIME
    return _SYMBOL.sub(_subscripted, pattern.sub(replacement, result))


def _subscripted(match: re.Match[str]) -> str:
    symbol, electrode = match.groups()
    before, after = match.string[: match.start()], match.string[match.end() :]
    if match[0] == "Pa" and _NUMBER_BEFORE.search(before):
        return match[0]
    # A bare subscript would take a bracket that follows it down with it.
    if after.startswith(("(", ")")):
        electrode = f"{{{electrode}}}"
    return f"{symbol}_{electrode}"


def rating_tag(label: vacuum_tube_label_t) -> str:
    """Short name of the rating system, when there are limits it applies to."""
    ratings = label.spec.ratings
    if ratings is None or not any(
        FIELDS[r.field].is_limit for r in ratings.limits.ratings
    ):
        return ""
    return SYSTEM_TAG.get(ratings.system, "")


def cell_groups(
    label: vacuum_tube_label_t, *, pins: str
) -> tuple[tuple[cell_t, ...], ...]:
    """Heater, limits, behaviour and typical figures, links and undrawn pins.

    ``pins`` is ``undrawn`` for the pins a symbol leaves out; other values add
    none. The full pinout of a text-only label is a table of its own.
    """
    limits, behaviour = _rating_cells(label)
    heading = _condition_cell(label, limits)
    if heading is not None:
        limits = [replace(cell, needs=heading.path) for cell in limits]
    # The condition has a row to itself above the limits.
    condition = [] if heading is None else [heading]
    groups = [
        _heater_cells(label),
        condition,
        limits,
        behaviour,
        _typical_cells(label),
    ]
    for link in label.links:
        if link.link is pin_link_t.EXTERNAL:
            groups.append([cell_t(f"Link pins {'+'.join(link.pins)} externally")])
    if pins == "undrawn":
        unused = [c.text for c in pin_cells(label) if c.path == "unconnected"]
        if unused:
            groups.append([cell_t(f"Not drawn: {', '.join(unused)}")])
    return tuple(tuple(group) for group in groups if group)


def pin_cells(label: vacuum_tube_label_t) -> tuple[cell_t, ...]:
    """Every terminal with its electrodes; ``path`` marks unconnected pins."""
    return tuple(
        cell_t(
            f"{literal(pin.terminal)} {literal(pin_caption(pin))}",
            path="unconnected" if pin.electrodes[0].name in UNCONNECTED else "",
        )
        for pin in label.pins
    )


def notes(label: vacuum_tube_label_t) -> tuple[note_t, ...]:
    """Everything that the label leaves to diagnostics by design."""
    assert label.base is not None and label.topology is not None
    found: list[note_t] = []
    base = label.base
    if base.shadows_standard:
        text = "this is the job's own base, not the standard base of the same name"
        found.append(note_t("base", text))
    if base.numbering is numbering_basis_t.INFERRED:
        found.append(note_t("base", "the pin numbering of this base is inferred"))
    elif base.numbering is numbering_basis_t.NOT_STATED:
        found.append(note_t("base", "the basis of the pin numbering is not stated"))
    if base.positions is pin_position_t.SCHEMATIC:
        found.append(note_t("base", "the pin positions of this base are schematic"))
    heater = label.spec.heater
    if heater is not None:
        for index, supply in enumerate(heater.supplies):
            if supply.arrangement:
                path = f"spec.heater.supplies[{index}].arrangement"
                text = f"heater arrangement {supply.arrangement!r} is not printed"
                found.append(note_t(path, text))
    ratings = label.spec.ratings
    if ratings is not None:
        stated = ratings.limits.conditions
        if stated and _PER_SECTION.match(stated) and "except" in stated:
            text = f"condition {stated!r} is printed as {compact_condition(stated)!r}"
            found.append(note_t("spec.ratings.conditions", text))
        path = "spec.ratings.maker"
        found.append(note_t(path, f"rating maker {ratings.maker!r} is not printed"))
        if ratings.system is rating_system_t.NOT_STATED:
            found.append(note_t("spec.ratings.system", "rating system not stated"))
        if _is_basis_unknown(label):
            text = "limits do not say whether they are per section or total"
            found.append(note_t("spec.ratings.conditions", text))
    for link in label.links:
        if link.link is pin_link_t.NOT_STATED:
            names = " and ".join(link.pins)
            text = f"pins {names}: an internal link is not stated"
            found.append(note_t("pin_links", text))
    return tuple(found)


def _is_basis_unknown(label: vacuum_tube_label_t) -> bool:
    """Whether limits of a tube with several sections could mean one or all."""
    assert label.topology is not None and label.spec.ratings is not None
    limits = label.spec.ratings.limits
    return (
        len(label.topology.sections) > 1
        and label.subtype not in ("rectifier", "tuning_indicator")
        and limits.conditions is None
        and any(r.section is None and FIELDS[r.field].is_limit for r in limits.ratings)
    )


def _heater_cells(label: vacuum_tube_label_t) -> list[cell_t]:
    heater = label.spec.heater
    if heater is None:
        cold = SUBTYPES[label.subtype].cathode.value != "heated"
        return [cell_t("Cold cathode")] if cold else []
    letter = "h" if heater.kind is heater_kind_t.INDIRECT else "f"
    return [
        cell_t(f"V_{letter} = {_alternatives([s.voltage for s in heater.supplies])}"),
        cell_t(f"I_{letter} = {_alternatives([s.current for s in heater.supplies])}"),
    ]


def _alternatives(values: list) -> str:
    """``6.3 / 12.6 V``: arrangements in the order the job gives them."""
    if len({value.unit for value in values}) > 1:
        return " / ".join(format_quantity(value) for value in values)
    leading = [format(value.magnitude, "f") for value in values[:-1]]
    return " / ".join((*leading, format_quantity(values[-1])))


def format_scalar(value: rating_scalar_t) -> str:
    if isinstance(value, Decimal):
        return format_decimal(value)
    if isinstance(value, tuple):
        low, high = value
        if low.unit == high.unit:
            return f"{format(low.magnitude, 'f')}–{format_quantity(high)}"
        return f"{format_quantity(low)}–{format_quantity(high)}"
    return format_quantity(value)


def caption(field: str, section: str | None) -> str:
    """Field symbol, with the section letter in its subscript: ``V_aT``.

    The letter follows the electrode, before a qualifier: ``I_{kT,peak}``.
    """
    name = FIELDS[field].caption
    if section is None:
        return name
    electrode, comma, qualifier = name.partition(",")
    if comma:
        return f"{electrode}{section},{qualifier}"
    symbol, space, rest = name.partition(" ")
    joined = f"{symbol}{section}" if "_" in symbol else f"{symbol}_{section}"
    return f"{joined}{space}{rest}"


def _cells(
    rating: rating_t, drop_order: int, suffix: str = "", *, mark_ranges: bool = False
) -> list[cell_t]:
    """One cell for each value of a rating, with its condition."""
    definition = FIELDS[rating.field]
    sign = "≥" if definition.is_minimum else "≤" if definition.is_maximum else "="
    cells = []
    for item in rating.values:
        text = f"{caption(rating.field, rating.section)} {sign} "
        text += format_scalar(item.value)
        # The range of a behaviour field says by its caption that it is a spread.
        if mark_ranges or not isinstance(item.value, tuple):
            text += suffix
        condition = compact_condition(item.condition) if item.condition else ""
        cells.append(cell_t(text, drop_order, rating.path, condition))
    return cells


def _rating_cells(label: vacuum_tube_label_t) -> tuple[list[cell_t], list[cell_t]]:
    """Limits, and values that describe behaviour and are not limits."""
    ratings = label.spec.ratings
    if ratings is None:
        return [], []
    rule = SUBTYPES[label.subtype]
    sections = list(dict.fromkeys(r.section for r in ratings.limits.ratings))
    limits: list[cell_t] = []
    behaviour: list[cell_t] = []
    for rating in sorted(
        ratings.limits.ratings,
        key=lambda r: (sections.index(r.section), rule.fields.index(r.field)),
    ):
        index = rule.fields.index(rating.field)
        if not FIELDS[rating.field].is_limit:
            suffix = " typ" if rating.field in _TYPICAL_BEHAVIOUR else ""
            behaviour.extend(_cells(rating, TYPICAL_ORDER + index, suffix))
            continue
        order = 0
        own = (label.subtype, rating.field) in _SUBTYPE_MAIN_LIMITS
        if own or rating.field in _MAIN_LIMITS:
            order = _MAIN_ORDER if rating.field in rule.secondary else 0
        elif rating.field in _LATE_LIMITS:
            order = _LATE_LIMIT_ORDER
        elif rating.field in rule.secondary:
            order = _LIMIT_ORDER + index
        limits.extend(_cells(rating, order))
    return limits, behaviour


def _condition_cell(label: vacuum_tube_label_t, limits: list[cell_t]) -> cell_t | None:
    """A condition common to all the limits, heading them."""
    ratings = label.spec.ratings
    if ratings is None or not ratings.limits.conditions:
        return None
    order = min((cell.drop_order for cell in limits), default=0)
    text = compact_condition(ratings.limits.conditions)
    return cell_t(text, order, "spec.ratings.conditions")


def _typical_cells(label: vacuum_tube_label_t) -> list[cell_t]:
    typical = label.spec.characteristics
    if typical is None:
        return []
    cells: list[cell_t] = []
    for rating in typical.ratings:
        order = _OTHER_TYPICAL_ORDER
        if rating.field in _AMPLIFIER_FIGURES:
            order = _FIGURE_ORDER + _AMPLIFIER_FIGURES.index(rating.field)
        cells.extend(_cells(rating, order, " typ", mark_ranges=True))
    cells.sort(key=lambda cell: cell.drop_order)
    if typical.conditions and cells:
        # They print with the first value that is kept, and go with the last.
        order = min(cell.drop_order for cell in cells)
        path = "spec.characteristics.conditions"
        cells = [replace(cell, needs=path) for cell in cells]
        cells.append(cell_t(f"({compact_condition(typical.conditions)})", order, path))
    return cells
