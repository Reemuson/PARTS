"""Product standard identities and dimensional tables (mechanical-fasteners §5.2).

Each dimension keeps its meaning (nominal, basic, minimum, maximum or
reference) and its source. A geometry profile is shared by standards only
through an evidence-backed equivalence record; the selected standard identity
and edition are always retained.

ISO 4762:2004 rows are corroborated from independent technical catalogues
(docs/data-validation.md "Mechanical fasteners"); no owner-held copy of the
standard has been consulted. Nominal length ranges and the fully threaded
length limits are *not* corroborated and are therefore not encoded.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from src.mechanical.threads import thread_series_t


class dimension_meaning_t(Enum):
    NOMINAL = "nominal"
    BASIC = "basic"
    MINIMUM = "minimum"
    MAXIMUM = "maximum"
    REFERENCE = "reference"


class length_convention_t(Enum):
    UNDER_HEAD = "under_head"
    OVERALL = "overall"


@dataclass(frozen=True, slots=True)
class dimensional_source_t:
    source_id: str
    citation: str
    limitation: str


@dataclass(frozen=True, slots=True)
class standard_dimension_t:
    value_mm: Decimal
    meaning: dimension_meaning_t
    source: dimensional_source_t


@dataclass(frozen=True, slots=True)
class standard_identity_t:
    body: str
    number: str
    edition: str

    @property
    def designation(self) -> str:
        """Printable identifier; the edition is stored, not printed (D9)."""
        return f"{self.body} {self.number}"


@dataclass(frozen=True, slots=True)
class socket_cap_row_t:
    head_diameter: standard_dimension_t  # dk, plain head
    head_height: standard_dimension_t  # k
    socket_size: standard_dimension_t  # s
    socket_depth: standard_dimension_t  # t
    thread_length: standard_dimension_t  # b


@dataclass(frozen=True, slots=True)
class geometry_profile_t:
    profile_id: str
    subtype: str
    head: str
    drive: str
    point: str
    length_convention: length_convention_t
    thread_series: frozenset[thread_series_t]
    rows: Mapping[Decimal, socket_cap_row_t]


@dataclass(frozen=True, slots=True)
class standard_equivalence_t:
    adopts: standard_identity_t
    relation: str
    evidence: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class product_standard_t:
    identity: standard_identity_t
    profile: geometry_profile_t
    equivalence: standard_equivalence_t | None = None


_CATALOGUES = dimensional_source_t(
    "iso4762-2004-catalogues",
    "ISO 4762:2004 tables as republished by fasten.it (DIN EN ISO 4762, "
    "06-2004), torqbolt.com and whole-spec.com; values agree.",
    "Secondary sources; not checked against an owner-held ISO 4762 copy.",
)


def _d(value: str, meaning: dimension_meaning_t) -> standard_dimension_t:
    return standard_dimension_t(Decimal(value), meaning, _CATALOGUES)


def _row(dk: str, k: str, s: str, t: str, b: str) -> socket_cap_row_t:
    return socket_cap_row_t(
        _d(dk, dimension_meaning_t.MAXIMUM),
        _d(k, dimension_meaning_t.MAXIMUM),
        _d(s, dimension_meaning_t.NOMINAL),
        _d(t, dimension_meaning_t.MINIMUM),
        _d(b, dimension_meaning_t.REFERENCE),
    )


ISO_4762_2004 = standard_identity_t("ISO", "4762", "2004")
AS_1420_2008 = standard_identity_t("AS", "1420", "2008")

ISO_4762_PROFILE = geometry_profile_t(
    "iso-4762-2004",
    "socket_cap_screw",
    head="socket_cap",
    drive="hex_socket",
    point="chamfered",
    length_convention=length_convention_t.UNDER_HEAD,
    thread_series=frozenset({thread_series_t.COARSE}),
    rows=MappingProxyType(
        {
            Decimal("3"): _row("5.5", "3", "2.5", "1.3", "18"),
            Decimal("4"): _row("7", "4", "3", "2", "20"),
            Decimal("5"): _row("8.5", "5", "4", "2.5", "22"),
            Decimal("6"): _row("10", "6", "5", "3", "24"),
        }
    ),
)

PRODUCT_STANDARDS: Mapping[str, tuple[product_standard_t, ...]] = MappingProxyType(
    {
        "ISO 4762": (product_standard_t(ISO_4762_2004, ISO_4762_PROFILE),),
        "AS 1420": (
            product_standard_t(
                AS_1420_2008,
                ISO_4762_PROFILE,
                standard_equivalence_t(
                    ISO_4762_2004,
                    "identical adoption",
                    (
                        "AS 1420-2008 preface: identical adoption of ISO 4762:2004 "
                        "(owner-reviewed, store.standards.org.au/product/as-1420-2008)",
                    ),
                ),
            ),
        ),
    }
)


def resolve_standard(standard_id: str, edition: str | None) -> product_standard_t:
    editions = PRODUCT_STANDARDS.get(standard_id)
    if editions is None:
        supported = ", ".join(PRODUCT_STANDARDS)
        raise ValueError(f"unsupported product standard {standard_id!r} ({supported})")
    if edition is None:
        return editions[-1]
    for standard in editions:
        if standard.identity.edition == edition:
            return standard
    registered = ", ".join(item.identity.edition for item in editions)
    raise ValueError(
        f"{standard_id} edition {edition!r} is not registered ({registered})"
    )
