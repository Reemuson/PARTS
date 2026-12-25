"""Decode schema-valid vacuum-tube labels and job settings into typed records."""

from __future__ import annotations

import re
from dataclasses import replace
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping, NoReturn, TypeVar

from src.core.errors import config_error_t
from src.core.units import ELECTRICAL_UNITS
from src.families.models import quantity_t
from src.families.vacuum_tube.bases import (
    ADDED_BASES,
    STANDARD_BASES,
    decode_base_definition,
)
from src.families.vacuum_tube.fields import FIELDS, SUBTYPES
from src.families.vacuum_tube.models import (
    choice_source_t,
    heater_kind_t,
    heater_pins_t,
    heater_supply_t,
    heater_t,
    illustration_choice_t,
    illustration_t,
    linked_pins_t,
    on_unfit_t,
    pin_link_t,
    rating_group_t,
    rating_scalar_t,
    rating_system_t,
    rating_t,
    rating_value_t,
    tube_base_t,
    tube_job_settings_t,
    tube_pin_t,
    tube_ratings_t,
    vacuum_tube_label_t,
    vacuum_tube_spec_t,
)
from src.families.vacuum_tube.topology import (
    HEATING,
    build_topology,
    parse_electrodes,
)

BASE_ERROR = "Invalid vacuum tube base"
PINOUT_ERROR = "Invalid vacuum tube pinout"
SPEC_ERROR = "Invalid vacuum tube specification"
SETTINGS_PATH = "vacuum_tube"


def _spellings(names: Iterable[str]) -> frozenset[str]:
    """The names and printed designations of standard bases, in upper case."""
    return frozenset(
        text.upper()
        for name in names
        for text in (name, STANDARD_BASES[name].designation)
    )


# A job cannot redefine these, in any letter case. It keeps a base of its own under
# the name of one that was added later.
_RESERVED_BASES = _spellings(STANDARD_BASES.keys() - ADDED_BASES)
_ADDED_NAMES = _spellings(ADDED_BASES)
# Input bounds, checked before parsing. The longest label text is far shorter.
MAXIMUM_TEXT = 200
MAXIMUM_NUMBER_TEXT = 60
MAXIMUM_ITEMS = 12
_HUGE_EXPONENT = re.compile(r"[eE][+-]?0*\d{3}")
_MAGNITUDES = (Decimal("1e-12"), Decimal("1e12"))

quantity_parser_t = Callable[..., quantity_t]
_T = TypeVar("_T")


def _fail(title: str, path: str, message: str) -> NoReturn:
    raise config_error_t(title, detail=f"{path}: {message}")


def _guard(title: str, path: str, action: Callable[..., _T], *args: Any, **kw: Any):
    """Run ``action`` and attribute its ``ValueError`` to ``path``."""
    try:
        return action(*args, **kw)
    except ValueError as error:
        _fail(title, path, str(error))


def decode_tube_settings(raw: Mapping[str, Any] | None) -> tube_job_settings_t:
    """Decode the job's ``vacuum_tube`` object: defaults and named bases."""
    raw = raw or {}
    bases: list[tuple[str, tube_base_t]] = []
    for name, definition in raw.get("bases", {}).items():
        path = f"{SETTINGS_PATH}.bases.{name}"
        if name.upper() in _RESERVED_BASES:
            message = f"{name!r} is a standard base; choose another name"
            _fail(BASE_ERROR, path, f"standard-name: {message}")
        base = _guard(BASE_ERROR, path, decode_base_definition, definition)
        if name.upper() in _ADDED_NAMES:
            base = replace(base, shadows_standard=True)
        bases.append((name, base))
    engine = illustration_choice_t()
    choice = _choice(raw, engine, choice_source_t.JOB)
    return tube_job_settings_t(choice, tuple(bases))


def _choice(
    raw: Mapping[str, Any], default: illustration_choice_t, source: choice_source_t
) -> illustration_choice_t:
    stated = "illustration" in raw
    return illustration_choice_t(
        illustration_t(raw["illustration"]) if stated else default.illustration,
        source if stated else default.illustration_source,
        on_unfit_t(raw["on_unfit"]) if "on_unfit" in raw else default.on_unfit,
        heater_pins_t(raw.get("heater_pins", default.heater_pins)),
    )


def decode_vacuum_tube_label(
    raw: Mapping[str, Any],
    path: str,
    settings: tube_job_settings_t,
    parse_quantity: quantity_parser_t,
) -> vacuum_tube_label_t:
    subtype = raw["subtype"]
    base = _decode_base(raw["base"], f"{path}.base", settings)
    base = _take_external(base, raw["pinout"], f"{path}.pinout")
    numeric = SUBTYPES[subtype].numeral_cathodes
    pins = _decode_pins(raw["pinout"], base, f"{path}.pinout", numeric)
    links = _decode_links(raw.get("pin_links", ()), pins, f"{path}.pin_links")
    topology = _guard(
        PINOUT_ERROR, f"{path}.pinout", build_topology, subtype, pins, links
    )
    decoder = _spec_decoder_t(
        path,
        subtype,
        frozenset(item.letter for item in topology.sections if item.letter),
        parse_quantity,
    )
    spec = decoder.spec(raw.get("spec", {}), pins)
    return vacuum_tube_label_t(
        kind=raw["kind"],
        subtype=subtype,
        part_number=raw["part_number"],
        metadata=MappingProxyType(dict(raw.get("metadata", {}))),
        base=base,
        pins=pins,
        links=links,
        topology=topology,
        spec=spec,
        choice=_choice(raw, settings.choice, choice_source_t.LABEL),
    )


def _decode_base(raw: Any, path: str, settings: tube_job_settings_t) -> tube_base_t:
    if isinstance(raw, Mapping):
        return _guard(BASE_ERROR, path, decode_base_definition, raw)
    own = {name.upper(): name for name, _ in settings.bases}
    base = settings.base(raw)
    # Another letter case of a job's own name must not select a standard base.
    if base is None and raw.upper() not in own:
        base = STANDARD_BASES.get(raw.upper())
    if base is None:
        if raw.upper() in own:
            _fail(
                BASE_ERROR,
                path,
                f"unknown-base: {raw!r} differs in letter case from this job's "
                f"own base {own[raw.upper()]!r}",
            )
        known = ", ".join(dict.fromkeys((*STANDARD_BASES, *own.values())))
        _fail(BASE_ERROR, path, f"unknown-base: {raw!r} is not one of {known}")
    return base


def _take_external(
    base: tube_base_t, pinout: Mapping[str, str], path: str
) -> tube_base_t:
    """Give the tube the optional external terminals that its pinout names."""
    named = tuple(item for item in base.optional_external if item.id in pinout)
    for item in named:
        if item.requires is not None and item.requires not in pinout:
            _fail(
                PINOUT_ERROR,
                f"{path}.{item.id}",
                f"terminal-requires: {item.id!r} is used only with {item.requires!r}",
            )
    return replace(base, external=(*base.external, *named)) if named else base


def _decode_pins(
    raw: Mapping[str, str], base: tube_base_t, path: str, numeric: bool
) -> tuple[tube_pin_t, ...]:
    order = {pin.terminal: index for index, pin in enumerate(base.pins)}
    order.update({item.id: len(order) + i for i, item in enumerate(base.external)})
    pins = []
    for terminal, text in raw.items():
        if terminal not in order:
            _fail(
                PINOUT_ERROR,
                f"{path}.{terminal}",
                f"pin-not-on-base: {base.designation} has no pin {terminal!r}",
            )
        pins.append(
            tube_pin_t(
                terminal,
                _guard(
                    PINOUT_ERROR,
                    f"{path}.{terminal}",
                    parse_electrodes,
                    text,
                    numeric=numeric,
                ),
            )
        )
    return tuple(sorted(pins, key=lambda pin: order[pin.terminal]))


def _decode_links(
    raw: Any, pins: tuple[tube_pin_t, ...], path: str
) -> tuple[linked_pins_t, ...]:
    by_terminal = {pin.terminal: pin for pin in pins}
    seen: set[str] = set()
    result = []
    for index, item in enumerate(raw):
        where = f"{path}[{index}]"
        names = tuple(item["pins"])
        for name in names:
            if name not in by_terminal:
                _fail(PINOUT_ERROR, where, f"link-unknown-pin: no pin {name!r}")
            if name in seen:
                _fail(PINOUT_ERROR, where, f"link-repeated-pin: {name!r}")
            seen.add(name)
        if len({by_terminal[name].electrodes for name in names}) != 1:
            _fail(PINOUT_ERROR, where, "link-different-electrodes: pins must match")
        result.append(linked_pins_t(names, pin_link_t(item["link"])))
    return tuple(result)


def _base_magnitude(value: quantity_t) -> Decimal:
    """Magnitude in the unprefixed unit, so that mA and A compare."""
    return value.magnitude.scaleb(ELECTRICAL_UNITS[value.unit].exponent)


class _spec_decoder_t:
    """Decode the ``spec`` object of one label."""

    def __init__(
        self,
        path: str,
        subtype: str,
        sections: frozenset[str],
        parse_quantity: quantity_parser_t,
    ) -> None:
        self.path = path
        self.subtype = subtype
        self.sections = sections
        self.parse_quantity = parse_quantity

    def fail(self, field: str, message: str) -> NoReturn:
        _fail(SPEC_ERROR, f"{self.path}.{field}", message)

    def spec(
        self, raw: Mapping[str, Any], pins: tuple[tube_pin_t, ...]
    ) -> vacuum_tube_spec_t:
        if len(raw.get("equivalents", ())) > MAXIMUM_ITEMS:
            self.fail("spec.equivalents", f"too-many-values: at most {MAXIMUM_ITEMS}")
        ratings = raw.get("ratings")
        typical = raw.get("characteristics")
        return vacuum_tube_spec_t(
            tuple(
                self.text(item, f"spec.equivalents[{index}]")
                for index, item in enumerate(raw.get("equivalents", ()))
            ),
            self.heater(raw.get("heater"), pins),
            None
            if ratings is None
            else tube_ratings_t(
                self.text(ratings["maker"], "spec.ratings.maker"),
                rating_system_t(ratings["system"]),
                self.group(ratings, "spec.ratings"),
            ),
            None if typical is None else self.group(typical, "spec.characteristics"),
        )

    def text(self, value: str, field: str) -> str:
        """Free text prints as given, so it must not contain text markup."""
        if len(value) > MAXIMUM_TEXT:
            self.fail(field, f"text-too-long: at most {MAXIMUM_TEXT} characters")
        if any(mark in value for mark in ("_", "^", "[[", "]]")):
            self.fail(field, "markup-in-text: _, ^, [[ and ]] are not allowed")
        return value.strip()

    def heater(
        self, raw: Mapping[str, Any] | None, pins: tuple[tube_pin_t, ...]
    ) -> heater_t | None:
        names = {item.name for pin in pins for item in pin.electrodes}
        wanted = next(
            (kind for kind, item in HEATING.items() if item.end in names), None
        )
        if raw is None:
            if wanted is not None:
                self.fail("spec.heater", "heater-missing: state voltage and current")
            return None
        if wanted is None:
            self.fail("spec.heater", "heater-not-allowed: the pinout has no heater")
        kind = heater_kind_t(raw["type"])
        if kind is not wanted:
            self.fail(
                "spec.heater.type",
                f"heater-type: the pinout shows {wanted.value} heating",
            )
        supplies = tuple(
            heater_supply_t(
                self.quantity(item["voltage"], f"{where}.voltage", "voltage"),
                self.quantity(item["current"], f"{where}.current", "current"),
                item.get("arrangement"),
            )
            for index, item in enumerate(raw["supplies"])
            for where in (f"spec.heater.supplies[{index}]",)
        )
        return heater_t(kind, supplies)

    def quantity(self, text: str, field: str, category: str) -> quantity_t:
        self.check_number_text(text, field)
        found = self.parse_quantity(
            text, f"{self.path}.{field}", reference_category=category
        )
        self.check_magnitude(found.magnitude, field)
        return found

    def check_number_text(self, text: str, field: str) -> None:
        """Reject text that is slow to parse or cannot be a real value."""
        if len(text) > MAXIMUM_NUMBER_TEXT or _HUGE_EXPONENT.search(text):
            self.fail(field, "number-out-of-range: write a shorter value")

    def check_magnitude(self, number: Decimal, field: str) -> None:
        low, high = _MAGNITUDES
        if number and not low <= abs(number) <= high:
            self.fail(field, f"number-out-of-range: use {low:g} to {high:g}")

    def group(self, raw: Mapping[str, Any], field: str) -> rating_group_t:
        ratings = self.values(raw.get("values", {}), None, f"{field}.values")
        for letter, values in raw.get("sections", {}).items():
            where = f"{field}.sections.{letter}"
            if letter not in self.sections:
                known = ", ".join(sorted(self.sections)) or "none"
                self.fail(where, f"unknown-section: the pinout has {known}")
            ratings += self.values(values, letter, where)
        if not ratings:
            self.fail(field, "no-values: give values or sections")
        conditions = raw.get("conditions")
        return rating_group_t(
            ratings,
            None
            if conditions is None
            else self.text(conditions, f"{field}.conditions"),
        )

    def values(
        self, raw: Mapping[str, Any], section: str | None, field: str
    ) -> tuple[rating_t, ...]:
        allowed = SUBTYPES[self.subtype].fields
        result = []
        for name, value in raw.items():
            where = f"{field}.{name}"
            if name not in FIELDS:
                self.fail(where, "unknown-rating: not a vacuum-tube rating")
            if name not in allowed:
                self.fail(
                    where, f"rating-not-applicable: not a rating of a {self.subtype}"
                )
            items = value if isinstance(value, list) else [value]
            if len(items) > MAXIMUM_ITEMS:
                self.fail(where, f"too-many-values: at most {MAXIMUM_ITEMS}")
            result.append(
                rating_t(
                    name,
                    section,
                    tuple(self.value(item, name, where) for item in items),
                    where,
                )
            )
        result.sort(key=lambda item: allowed.index(item.field))
        return tuple(result)

    def value(self, raw: Any, name: str, where: str) -> rating_value_t:
        condition = None
        if isinstance(raw, Mapping):
            condition = self.text(raw["condition"], f"{where}.condition")
            raw = raw["value"]
        return rating_value_t(self.scalar(raw, name, where), condition)

    def scalar(self, raw: Any, name: str, where: str) -> rating_scalar_t:
        category = FIELDS[name].category
        if category is None:
            if isinstance(raw, int) and abs(raw) > _MAGNITUDES[1]:
                self.fail(where, "number-out-of-range: the number is too large")
            self.check_number_text(str(raw), where)
            try:
                number = Decimal(str(raw))
            except InvalidOperation:
                self.fail(where, "not-a-number: give a plain number without a unit")
            if not number.is_finite() or number <= 0:
                self.fail(where, "not-a-number: must be greater than zero")
            self.check_magnitude(number, where)
            return number
        if not isinstance(raw, str):
            self.fail(where, f"unit-missing: give a {category} with its unit")
        if ".." not in raw:
            return self.quantity(raw, where, category)
        low, _, high = raw.partition("..")
        first = self.quantity(low, where, category)
        second = self.quantity(high, where, category)
        if _base_magnitude(first) >= _base_magnitude(second):
            self.fail(where, "range-order: write the lower value first")
        return (first, second)
