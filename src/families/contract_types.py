"""Record types of the component field contract (``families/contract.py``).

Standard library only, so any family, the configuration boundary and the
capability interface can depend on them. One field of one subtype is in exactly
one state:

required     absent is an error
conditional  absent is an error unless the label's metadata waives it
printed      optional, and visible as text, symbol or package artwork
retained     optional, accepted, and never visible on the label
(no entry)   the field does not apply to the subtype
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Mapping


class field_type_t(Enum):
    QUANTITY = "quantity"  # one magnitude and unit
    RANGE = "range"  # "<minimum>..<maximum>", both quantities
    NUMBER = "number"  # a plain number without a unit
    INTEGER = "integer"
    ENUM = "enum"
    TEXT = "text"
    MARKING = "marking"  # printed marking object
    LENGTH = "length"  # fastener length, mm or inches
    THREAD = "thread"  # fastener thread designation
    SIZE = "size"  # nominal size of the mating fastener
    STANDARD = "standard"  # product standard object
    DIMENSIONS = "dimensions"  # object of named lengths


@dataclass(frozen=True, slots=True)
class field_definition_t:
    """What one specification field holds, independent of any subtype.

    ``always_enforced``: a wrong unit category is an error in both strictness
    modes, as it was before strict validation existed. ``at_most`` names the
    field this value must not exceed. ``known_values`` lists the text values
    that change the label; other text is accepted but has no effect.
    """

    type: field_type_t
    category: str | None = None
    units: tuple[str, ...] = ()
    signed: bool = False
    values: tuple[str | int, ...] = ()
    known_values: tuple[str, ...] = ()
    minimum: int | None = None
    maximum: int | None = None
    at_most: str | None = None
    always_enforced: bool = False


class field_need_t(Enum):
    REQUIRED = "required"
    CONDITIONAL = "conditional"
    OPTIONAL = "optional"


class field_shows_t(Enum):
    TEXT = "text"
    SYMBOL = "symbol"
    ARTWORK = "artwork"  # package drawing, or the code beside it
    NONE = "none"


@dataclass(frozen=True, slots=True)
class field_use_t:
    """How one subtype uses one field.

    ``caption`` is the printed rating symbol. A field that ``joins`` another is
    printed on that field's line. ``with_fields``, ``composers`` and ``unless``
    are conditions for the value to appear; when one is not met
    the value is kept but not printed, or rejected when ``unmet_is_error``.
    ``offered`` is false for a value that is accepted and printed but not
    expected for the subtype, so an editor can keep it out of the main list.
    """

    need: field_need_t = field_need_t.OPTIONAL
    shows: field_shows_t = field_shows_t.NONE
    caption: str | None = None
    joins: str | None = None
    offered: bool = True
    with_fields: tuple[str, ...] = ()
    composers: tuple[str, ...] = ()  # shown only on a package drawn by these
    unless: tuple[str, str] | None = None
    unmet_is_error: bool = False
    waived_by_metadata: tuple[str, str] | None = None
    # Accepted unit categories when a value may take more than one.
    categories: tuple[str, ...] = ()
    # Values accepted for this subtype, when fewer than the definition lists.
    values: tuple[str | int, ...] = ()
    keys: tuple[str, ...] = ()  # accepted names inside a dimensions object
    unprinted_keys: tuple[str, ...] = ()  # those of them the label never shows
    thread_family: str | None = None  # applies only to threads of this family

    @property
    def state(self) -> str:
        if self.need is not field_need_t.OPTIONAL:
            return self.need.value
        return "retained" if self.shows is field_shows_t.NONE else "printed"


# Spellings of one terminal role that hold the joining character.
ROLE_SPELLINGS: Mapping[str, str] = MappingProxyType(
    {"N/C": "NC", "N.C.": "NC", "I/O": "IO"}
)
ROLE_JOINER = "/"


def base_roles(function: str) -> tuple[str, ...]:
    """The roles a terminal function names, without case or a final number.

    ``K1/A2`` joins two roles; ``N/C`` is one.
    """
    text = function.upper()
    for spelling, role in ROLE_SPELLINGS.items():
        text = text.replace(spelling, role)
    parts = (part.strip() for part in text.split(ROLE_JOINER))
    return tuple(part.rstrip("0123456789") or part for part in parts)


@dataclass(frozen=True, slots=True)
class package_profile_t:
    """Which packages suit a subtype, and what its terminals may be called.

    A package in neither set is unsuitable, except that a text-only record is then
    unusual. An ``unusual`` package is accepted without comment, but a picker
    should not offer it. ``roles`` is
    empty when the family prints no terminal captions. ``contradicting_roles``
    name terminals of another device; any other name is used without change.
    """

    compatible: frozenset[str]
    unusual: frozenset[str]
    terminal_count: int
    roles: tuple[str, ...]
    reason: str
    contradicting_roles: tuple[str, ...] = ()

    def knows_role(self, function: str) -> bool:
        known = {base for role in self.roles for base in base_roles(role)}
        return known.issuperset(base_roles(function))

    def contradicts_role(self, function: str) -> bool:
        return not set(self.contradicting_roles).isdisjoint(base_roles(function))


@dataclass(frozen=True, slots=True)
class subtype_contract_t:
    """One subtype. ``fields`` is ordered: text fields print in this order.

    ``synonym_of`` names the subtype this one duplicates under another name.
    ``group`` is the broad form an editor can group by, such as ``nut``.
    ``drop_order`` lists the fields whose lines may be left off a full label,
    the least important first; a line whose field is not listed is never
    omitted.
    """

    label: str
    fields: Mapping[str, field_use_t]
    package_profile: str | None = None
    synonym_of: str | None = None
    group: str | None = None
    drop_order: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class kind_contract_t:
    """Everything the engine states about one component kind.

    ``drawable_composers`` restricts the package composers the family can use
    at all; ``None`` leaves the choice to the package profiles.
    """

    kind: str
    label: str
    definitions: Mapping[str, field_definition_t]
    subtypes: Mapping[str, subtype_contract_t]
    profiles: Mapping[str, package_profile_t] = field(
        default_factory=lambda: MappingProxyType({})
    )
    drawable_composers: frozenset[str] | None = None

    def __post_init__(self) -> None:
        for name, subtype in self.subtypes.items():
            where = f"{self.kind}/{name}"
            unknown = set(subtype.fields) - set(self.definitions)
            if unknown:
                raise ValueError(f"{where}: undefined fields {sorted(unknown)}")
            for field_name, use in subtype.fields.items():
                partners = {*use.with_fields, *((use.joins,) if use.joins else ())}
                if partners - set(subtype.fields):
                    raise ValueError(f"{where}.{field_name}: unknown partner field")
            if subtype.package_profile not in (None, *self.profiles):
                raise ValueError(f"{where}: unknown package profile")
            if subtype.synonym_of not in (None, *self.subtypes):
                raise ValueError(f"{where}: unknown synonym")
