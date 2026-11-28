"""Product standard identities and dimensional tables (mechanical-fasteners §5.2, §13).

Each dimension keeps its meaning (nominal, basic, minimum, maximum or
reference) and its source. A geometry profile selects a component form
(``forms.py``) and supplies rows keyed by nominal size (``threads.nominal_size_t``)
within one thread family. A profile is
shared by standards only through an evidence-backed equivalence record; the
selected standard identity and edition are always retained.

All rows are corroborated from independent public technical catalogues
(docs/data-validation.md "Mechanical fasteners"); no owner-held copy of any
standard has been consulted. A row exists only for a diameter the standard's
scope covers *and* the catalogue supports; standard scope beyond M2-M12 is not
encoded. Nominal length ranges, preferred lengths and fully threaded length
limits are not corroborated and are therefore not encoded.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace
from decimal import Decimal
from types import MappingProxyType
from typing import Mapping

from src.mechanical.forms import (
    BUTTON_HEAD_SCREW,
    CONE_POINT_SET_SCREW,
    COUNTERSUNK_SCREW,
    CUP_POINT_SET_SCREW,
    DOG_POINT_SET_SCREW,
    FLANGED_BUTTON_HEAD_SCREW,
    FLAT_POINT_SET_SCREW,
    HEX_BOLT,
    HEX_NUT,
    HEX_SCREW,
    HIGH_HEX_NUT,
    CHAMFERED_PLAIN_WASHER,
    LARGE_SERIES_PLAIN_WASHER,
    NYLON_INSERT_LOCK_NUT,
    PLAIN_WASHER,
    SMALL_SERIES_PLAIN_WASHER,
    SOCKET_CAP_SCREW,
    THIN_HEX_NUT,
    THIN_NYLON_INSERT_LOCK_NUT,
    component_form_t,
    nut_form_t,
    washer_form_t,
)
from src.mechanical.appearance import material_t
from src.mechanical.sources import dimension_meaning_t, dimensional_source_t
from src.mechanical.threads import (
    metric_size,
    nominal_size_t,
    thread_designation_t,
    thread_family_t,
    thread_series_t,
)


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
class dimension_row_t:
    """One diameter's tabulated dimensions; a form uses only its own fields.

    ``across_corners`` (e) is recorded for provenance only: the drawing uses
    the regular-hexagon value calculated from s, which a minimum e does not
    constrain upward.
    """

    head_height: standard_dimension_t | None = None  # k; none for set screws
    head_diameter: standard_dimension_t | None = None  # dk
    socket_size: standard_dimension_t | None = None  # s, hexagon socket
    socket_depth: standard_dimension_t | None = None  # t
    thread_length: standard_dimension_t | None = None  # b, reference
    flange_diameter: standard_dimension_t | None = None  # dc
    flange_thickness: standard_dimension_t | None = None  # c
    across_flats: standard_dimension_t | None = None  # s, external hexagon
    across_corners: standard_dimension_t | None = None  # e
    # Set screws: tip diameter (flat dp, cone dt, dog dp, cup dz), maximum.
    point_diameter: standard_dimension_t | None = None
    # Dog length z: long- and short-dog minima. Which applies depends on the
    # nominal length (graphical table, not encoded), so both are references.
    point_length: standard_dimension_t | None = None
    point_length_short: standard_dimension_t | None = None
    # Nuts: overall height (m, or h with an insert collar) and the bearing
    # face diameter dw. ``across_flats`` and ``across_corners`` are shared.
    nut_height: standard_dimension_t | None = None
    bearing_diameter: standard_dimension_t | None = None
    # Washers: the nominal d1, d2 and h of the standard's table, with its
    # tolerance limits (d1 max, d2 min, h max and min) kept separately so that
    # explicit job values can be checked against them.
    inner_diameter: standard_dimension_t | None = None
    inner_diameter_max: standard_dimension_t | None = None
    outer_diameter: standard_dimension_t | None = None
    outer_diameter_min: standard_dimension_t | None = None
    thickness: standard_dimension_t | None = None
    thickness_max: standard_dimension_t | None = None
    thickness_min: standard_dimension_t | None = None


@dataclass(frozen=True, slots=True)
class geometry_profile_t:
    profile_id: str
    form: component_form_t | nut_form_t | washer_form_t
    thread_series: frozenset[thread_series_t]
    rows: Mapping[nominal_size_t, dimension_row_t]
    # Property classes the standard's mechanical-properties clause lists, or
    # None when that list is not corroborated (then nothing is checked).
    property_classes: frozenset[str] | None = None
    # Washers: the hardness classes and materials this edition's own table
    # lists (ISO 7089 and related, Table 3), checked in addition to the
    # generic washer rule. None when the table is not corroborated.
    hardness_materials: Mapping[str, frozenset[material_t]] | None = None
    thread_family: thread_family_t = thread_family_t.ISO_METRIC

    @property
    def subtype(self) -> str:
        return self.form.subtype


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


_M = dimension_meaning_t
_COARSE = frozenset({thread_series_t.COARSE})


def _table(
    source: dimensional_source_t,
    columns: tuple[tuple[str, dimension_meaning_t], ...],
    rows: Mapping[str, tuple[str, ...]],
) -> Mapping[nominal_size_t, dimension_row_t]:
    """Build rows from a declarative column list and per-diameter values."""
    names = {item.name for item in fields(dimension_row_t)}
    table: dict[nominal_size_t, dimension_row_t] = {}
    for diameter, values in rows.items():
        if len(values) != len(columns):
            raise ValueError(f"row M{diameter} does not match its columns")
        record = {}
        for (name, meaning), value in zip(columns, values, strict=True):
            if name not in names:
                raise ValueError(f"unknown dimension {name!r}")
            record[name] = standard_dimension_t(Decimal(value), meaning, source)
        table[metric_size(Decimal(diameter))] = dimension_row_t(**record)
    return MappingProxyType(table)


# --- ISO 4762:2004 socket head cap screw -----------------------------------

_ISO_4762_SOURCE = dimensional_source_t(
    "iso4762-2004-catalogues",
    "ISO 4762:2004 tables as republished by fasten.it (DIN EN ISO 4762, "
    "06-2004), torqbolt.com and whole-spec.com; values agree.",
    "Secondary sources; not checked against an owner-held ISO 4762 copy.",
)
ISO_4762_2004 = standard_identity_t("ISO", "4762", "2004")
AS_1420_2008 = standard_identity_t("AS", "1420", "2008")
ISO_4762_PROFILE = geometry_profile_t(
    "iso-4762-2004",
    SOCKET_CAP_SCREW,
    _COARSE,
    _table(
        _ISO_4762_SOURCE,
        (
            ("head_diameter", _M.MAXIMUM),
            ("head_height", _M.MAXIMUM),
            ("socket_size", _M.NOMINAL),
            ("socket_depth", _M.MINIMUM),
            ("thread_length", _M.REFERENCE),
        ),
        {
            "2": ("3.8", "2", "1.5", "1", "16"),
            "2.5": ("4.5", "2.5", "2", "1.1", "17"),
            "3": ("5.5", "3", "2.5", "1.3", "18"),
            "4": ("7", "4", "3", "2", "20"),
            "5": ("8.5", "5", "4", "2.5", "22"),
            "6": ("10", "6", "5", "3", "24"),
            "8": ("13", "8", "6", "4", "28"),
            "10": ("16", "10", "8", "5", "32"),
            "12": ("18", "12", "10", "6", "36"),
        },
    ),
)

# --- ISO 7380-1:2011 / ISO 7380-2:2011 button head --------------------------

_ISO_7380_SOURCE = dimensional_source_t(
    "iso7380-2022-catalogues",
    "ISO 7380-1:2022 and ISO 7380-2:2022 Table 1 (ISO preview text) and "
    "independent technical catalogues (docs/data-validation.md); values agree.",
    "Public preview and secondary sources; no owner-held ISO 7380 copy. The "
    "2022 editions specify reduced loadability (class marked 08.8, 010.9).",
)
ISO_7380_1_2022 = standard_identity_t("ISO", "7380-1", "2022")
ISO_7380_2_2022 = standard_identity_t("ISO", "7380-2", "2022")
# k max, s nominal, t min: shared by both parts. dk differs between parts.
_BUTTON_ROWS = {
    "3": ("1.65", "2", "1.04"),
    "4": ("2.2", "2.5", "1.3"),
    "5": ("2.75", "3", "1.56"),
    "6": ("3.3", "4", "2.08"),
    "8": ("4.4", "5", "2.6"),
    "10": ("5.5", "6", "3.12"),
    "12": ("6.6", "8", "4.16"),
}
# ISO 7380-1 dk max and b reference (b unchanged for M3-M12 in 2022).
_BUTTON_1 = {
    "3": ("5.7", "18"),
    "4": ("7.6", "20"),
    "5": ("9.5", "22"),
    "6": ("10.5", "24"),
    "8": ("14", "28"),
    "10": ("17.5", "32"),
    "12": ("21", "36"),
}
_BUTTON_COLUMNS = (
    ("head_height", _M.MAXIMUM),
    ("socket_size", _M.NOMINAL),
    ("socket_depth", _M.MINIMUM),
)
ISO_7380_1_PROFILE = geometry_profile_t(
    "iso-7380-1-2011",
    BUTTON_HEAD_SCREW,
    _COARSE,
    _table(
        _ISO_7380_SOURCE,
        _BUTTON_COLUMNS
        + (("head_diameter", _M.MAXIMUM), ("thread_length", _M.REFERENCE)),
        {size: _BUTTON_ROWS[size] + _BUTTON_1[size] for size in _BUTTON_1},
    ),
)
# ISO 7380-2 dk max, dc max, c max. No b: only one source tabulates it.
_FLANGE = {
    "3": ("5.2", "6.9", "0.7"),
    "4": ("7.2", "9.4", "0.8"),
    "5": ("8.8", "11.8", "1"),
    "6": ("10", "13.6", "1.2"),
    "8": ("13.2", "17.8", "1.5"),
    "10": ("16.5", "21.9", "2"),
    "12": ("19.4", "26", "2.4"),
}
ISO_7380_2_PROFILE = geometry_profile_t(
    "iso-7380-2-2011",
    FLANGED_BUTTON_HEAD_SCREW,
    _COARSE,
    _table(
        _ISO_7380_SOURCE,
        _BUTTON_COLUMNS
        + (
            ("head_diameter", _M.MAXIMUM),
            ("flange_diameter", _M.MAXIMUM),
            ("flange_thickness", _M.MAXIMUM),
        ),
        {size: _BUTTON_ROWS[size] + _FLANGE[size] for size in _FLANGE},
    ),
    # ISO 7380-2:2022 scope is steel only (preview text).
    property_classes=frozenset({"8.8", "10.9", "12.9"}),
)

# --- ISO 10642:2004 countersunk head socket screw ---------------------------

_ISO_10642_SOURCE = dimensional_source_t(
    "iso10642-2004-catalogues",
    "ISO 10642:2004 tables as republished by Engineers Edge (BS EN ISO "
    "10642:2004), Fuller and normtorial (docs/data-validation.md); values agree.",
    "Secondary sources; not checked against an owner-held ISO 10642 copy. "
    "dk is the theoretical maximum (sharp edge). Superseded by the 2019 "
    "and 2026 editions, whose tables have not been seen.",
)
ISO_10642_2004 = standard_identity_t("ISO", "10642", "2004")
ISO_10642_PROFILE = geometry_profile_t(
    "iso-10642-2004",
    COUNTERSUNK_SCREW,
    _COARSE,
    _table(
        _ISO_10642_SOURCE,
        (
            ("head_diameter", _M.MAXIMUM),
            ("head_height", _M.MAXIMUM),
            ("socket_size", _M.NOMINAL),
            ("socket_depth", _M.MINIMUM),
        ),
        {
            "3": ("6.72", "1.86", "2", "1.1"),
            "4": ("8.96", "2.48", "2.5", "1.5"),
            "5": ("11.2", "3.1", "3", "1.9"),
            "6": ("13.44", "3.72", "4", "2.2"),
            "8": ("17.92", "4.96", "5", "3"),
            "10": ("22.4", "6.2", "6", "3.6"),
            "12": ("26.88", "7.44", "8", "4.3"),
        },
    ),
    # ISO 10642:2004 scope: steel 8.8, 10.9, 12.9 (Fuller, fasteners.eu).
    property_classes=frozenset({"8.8", "10.9", "12.9"}),
)

# --- ISO 4014:2011 / ISO 4017:2014 hexagon head -----------------------------

_ISO_HEX_SOURCE = dimensional_source_t(
    "iso4014-4017-catalogues",
    "ISO 4017 tables as republished by lz-engineering and fasteners.eu, "
    "and the ISO 4014 head row at fasteners.eu (docs/data-validation.md).",
    "Secondary sources; no owner-held copies. e is the product grade A "
    "minimum. ISO across-flats differ from DIN 931/933 at M10 and M12. "
    "Superseded by the 2022 editions, whose tables have not been seen.",
)
ISO_4014_2011 = standard_identity_t("ISO", "4014", "2011")
ISO_4017_2014 = standard_identity_t("ISO", "4017", "2014")
# Identical adoptions (Intertek Inform, ANSI webstore, Accuris, codehub
# listings); both superseded by AS/NZS 1110.x:2026, not registered here.
AS_1110_1_2015 = standard_identity_t("AS", "1110.1", "2015")
AS_1110_2_2015 = standard_identity_t("AS", "1110.2", "2015")
_HEX_COLUMNS = (
    ("across_flats", _M.MAXIMUM),
    ("head_height", _M.NOMINAL),
    ("across_corners", _M.MINIMUM),
)
_HEX_ROWS = {
    "2": ("4", "1.4", "4.32"),
    "2.5": ("5", "1.7", "5.45"),
    "3": ("5.5", "2", "6.01"),
    "4": ("7", "2.8", "7.66"),
    "5": ("8", "3.5", "8.79"),
    "6": ("10", "4", "11.05"),
    "8": ("13", "5.3", "14.38"),
    "10": ("16", "6.4", "17.77"),
    "12": ("18", "7.5", "20.03"),
}
ISO_4014_PROFILE = geometry_profile_t(
    "iso-4014-2011",
    HEX_BOLT,
    _COARSE,
    # M2 and M2.5 rows and b are not corroborated for ISO 4014.
    _table(
        _ISO_HEX_SOURCE,
        _HEX_COLUMNS,
        {size: row for size, row in _HEX_ROWS.items() if size not in {"2", "2.5"}},
    ),
)
ISO_4017_PROFILE = geometry_profile_t(
    "iso-4017-2014",
    HEX_SCREW,
    _COARSE,
    _table(_ISO_HEX_SOURCE, _HEX_COLUMNS, _HEX_ROWS),
)


# --- ISO 4026 / 4027 / 4028 / 4029:2003 hexagon socket set screws ----------

_SET_SCREW_CLASSES = frozenset(
    {"45H", "A1-12H", "A2-21H", "A3-21H", "A4-21H", "A5-21H"}
)


def _set_screw_source(number: str, point: str) -> dimensional_source_t:
    return dimensional_source_t(
        f"iso{number}-2003-table-1",
        f"ISO {number}:2003 Table 1 (iTeh preview text and rendered table) for "
        f"the {point} set screw, agreeing with fasteners.eu "
        "(docs/data-validation.md).",
        "Preview of the third edition, withdrawn 2026-02-18 and replaced by "
        f"ISO {number}:2026, whose tables have not been seen. Socket depth t "
        "depends on nominal length (shaded table region, graphical): the lower "
        "(short-screw) minimum is encoded. The cone angle and dog length "
        "likewise vary with length and are not encoded as limits.",
    )


# Per diameter: s nominal, t min (short lengths), then the point column(s).
_SET_SCREW_SOCKET = {
    "2": ("0.9", "0.8"),
    "2.5": ("1.3", "1.2"),
    "3": ("1.5", "1.2"),
    "4": ("2", "1.5"),
    "5": ("2.5", "2"),
    "6": ("3", "2"),
    "8": ("4", "3"),
    "10": ("5", "4"),
    "12": ("6", "4.8"),
}
_FLAT_DP = dict(
    zip(
        _SET_SCREW_SOCKET,
        ("1", "1.5", "2", "2.5", "3.5", "4", "5.5", "7", "8.5"),
        strict=True,
    )
)
_CONE_DT = dict(
    zip(
        _SET_SCREW_SOCKET,
        ("0.5", "0.65", "0.75", "1", "1.25", "1.5", "2", "2.5", "3"),
        strict=True,
    )
)
_CUP_DZ = dict(
    zip(
        _SET_SCREW_SOCKET,
        ("1", "1.2", "1.4", "2", "2.5", "3", "5", "6", "8"),
        strict=True,
    )
)
_DOG_Z_LONG = dict(
    zip(
        _SET_SCREW_SOCKET,
        ("1", "1.25", "1.5", "2", "2.5", "3", "4", "5", "6"),
        strict=True,
    )
)
_DOG_Z_SHORT = dict(
    zip(
        _SET_SCREW_SOCKET,
        ("0.5", "0.63", "0.75", "1", "1.25", "1.5", "2", "2.5", "3"),
        strict=True,
    )
)
_SET_COLUMNS = (
    ("socket_size", _M.NOMINAL),
    ("socket_depth", _M.MINIMUM),
    ("point_diameter", _M.MAXIMUM),
)


def _set_screw_profile(
    profile_id: str,
    form: component_form_t,
    number: str,
    point: str,
    diameters: Mapping[str, str],
) -> geometry_profile_t:
    return geometry_profile_t(
        profile_id,
        form,
        _COARSE,
        _table(
            _set_screw_source(number, point),
            _SET_COLUMNS,
            {size: _SET_SCREW_SOCKET[size] + (diameters[size],) for size in diameters},
        ),
        property_classes=_SET_SCREW_CLASSES,
    )


ISO_4026_2003 = standard_identity_t("ISO", "4026", "2003")
ISO_4027_2003 = standard_identity_t("ISO", "4027", "2003")
ISO_4028_2003 = standard_identity_t("ISO", "4028", "2003")
ISO_4029_2003 = standard_identity_t("ISO", "4029", "2003")
ISO_4026_PROFILE = _set_screw_profile(
    "iso-4026-2003", FLAT_POINT_SET_SCREW, "4026", "flat point", _FLAT_DP
)
ISO_4027_PROFILE = _set_screw_profile(
    "iso-4027-2003", CONE_POINT_SET_SCREW, "4027", "cone point", _CONE_DT
)
ISO_4029_PROFILE = _set_screw_profile(
    "iso-4029-2003", CUP_POINT_SET_SCREW, "4029", "cup point", _CUP_DZ
)


def _dog_profile() -> geometry_profile_t:
    base = _set_screw_profile(
        "iso-4028-2003", DOG_POINT_SET_SCREW, "4028", "dog point", _FLAT_DP
    )
    source = _set_screw_source("4028", "dog point")
    rows = {}
    for size, row in base.rows.items():
        key = format(size.major_diameter_mm, "f")
        rows[size] = replace(
            row,
            point_length=standard_dimension_t(
                Decimal(_DOG_Z_LONG[key]), _M.REFERENCE, source
            ),
            point_length_short=standard_dimension_t(
                Decimal(_DOG_Z_SHORT[key]), _M.REFERENCE, source
            ),
        )
    return replace(base, rows=MappingProxyType(rows))


ISO_4028_PROFILE = _dog_profile()


# --- ISO 4032 / 4033 / 4035 / 7040 / 10511:2012 hexagon nuts ---------------


def _nut_source(number: str, title: str, successor: str) -> dimensional_source_t:
    return dimensional_source_t(
        f"iso{number}-2012-table-1",
        f"ISO {number}:2012 Table 1 ({title}; iTeh preview) agreeing with "
        "fasten.it DIN EN ISO tables (docs/data-validation.md).",
        f"Preview of the withdrawn 2012 edition, replaced by ISO {successor}. "
        "No owner-held copy. e and dw are minima; m or h is the maximum.",
    )


_NUT_COLUMNS = (
    ("across_flats", _M.MAXIMUM),
    ("across_corners", _M.MINIMUM),
    ("bearing_diameter", _M.MINIMUM),
    ("nut_height", _M.MAXIMUM),
)
# s max, e min and dw min shared by ISO 4032, 4033 and 4035:2012.
_NUT_HEXAGON = {
    "2": ("4", "4.32", "3.1"),
    "2.5": ("5", "5.45", "4.1"),
    "3": ("5.5", "6.01", "4.6"),
    "4": ("7", "7.66", "5.9"),
    "5": ("8", "8.79", "6.9"),
    "6": ("10", "11.05", "8.9"),
    "8": ("13", "14.38", "11.6"),
    "10": ("16", "17.77", "14.6"),
    "12": ("18", "20.03", "16.6"),
}
_M_REGULAR = {
    "2": "1.6",
    "2.5": "2",
    "3": "2.4",
    "4": "3.2",
    "5": "4.7",
    "6": "5.2",
    "8": "6.8",
    "10": "8.4",
    "12": "10.8",
}
_M_HIGH = {"5": "5.1", "6": "5.7", "8": "7.5", "10": "9.3", "12": "12"}
_M_THIN = {
    "2": "1.2",
    "2.5": "1.6",
    "3": "1.8",
    "4": "2.2",
    "5": "2.7",
    "6": "3.2",
    "8": "4",
    "10": "5",
    "12": "6",
}
# ISO 7040 / 10511:2012: s max, e min, dw min, h max. dw differs from 4032.
_INSERT_REGULAR = {
    "3": ("5.5", "6.01", "4.57", "4.5"),
    "4": ("7", "7.66", "5.88", "6"),
    "5": ("8", "8.79", "6.88", "6.8"),
    "6": ("10", "11.05", "8.88", "8"),
    "8": ("13", "14.38", "11.63", "9.5"),
    "10": ("16", "17.77", "14.63", "11.9"),
    "12": ("18", "20.03", "16.63", "14.9"),
}
_INSERT_THIN = {
    "3": ("5.5", "6.01", "4.56", "3.9"),
    "4": ("7", "7.66", "5.9", "5"),
    "5": ("8", "8.79", "6.9", "5"),
    "6": ("10", "11.05", "8.9", "6"),
    "8": ("13", "14.38", "11.6", "6.76"),
    "10": ("16", "17.77", "14.6", "8.56"),
    "12": ("18", "20.03", "16.6", "10.23"),
}


def _plain_nut(
    profile_id: str,
    form: nut_form_t,
    source: dimensional_source_t,
    heights: Mapping[str, str],
) -> geometry_profile_t:
    return geometry_profile_t(
        profile_id,
        form,
        _COARSE,
        _table(
            source,
            _NUT_COLUMNS,
            {size: _NUT_HEXAGON[size] + (heights[size],) for size in heights},
        ),
        # The 2012 class clauses were not in the previews: not checked.
        property_classes=None,
    )


ISO_4032_2012 = standard_identity_t("ISO", "4032", "2012")
ISO_4033_2012 = standard_identity_t("ISO", "4033", "2012")
ISO_4035_2012 = standard_identity_t("ISO", "4035", "2012")
ISO_7040_2012 = standard_identity_t("ISO", "7040", "2012")
ISO_10511_2012 = standard_identity_t("ISO", "10511", "2012")
# Identical adoption of ISO 4032:2012 (Intertek Inform, ANSI webstore
# listings); superseded by AS/NZS 1112.1:2026 (IDT ISO 4032:2023), not
# registered. AS 1112.2 and 1112.4:2015 relations are not confirmed identical.
AS_1112_1_2015 = standard_identity_t("AS", "1112.1", "2015")
ISO_4032_PROFILE = _plain_nut(
    "iso-4032-2012",
    HEX_NUT,
    _nut_source("4032", "hexagon regular nuts, style 1", "4032:2023"),
    _M_REGULAR,
)
# ISO 4033 scope starts at M5.
ISO_4033_PROFILE = _plain_nut(
    "iso-4033-2012",
    HIGH_HEX_NUT,
    _nut_source("4033", "hexagon high nuts, style 2", "4033:2023"),
    _M_HIGH,
)
ISO_4035_PROFILE = _plain_nut(
    "iso-4035-2012",
    THIN_HEX_NUT,
    _nut_source("4035", "hexagon thin nuts, chamfered", "4035:2023"),
    _M_THIN,
)
# ISO 7040 and 10511 scope starts at M3; classes from the 2012 Table 2.
ISO_7040_PROFILE = geometry_profile_t(
    "iso-7040-2012",
    NYLON_INSERT_LOCK_NUT,
    _COARSE,
    _table(
        _nut_source(
            "7040", "prevailing torque regular nuts, non-metallic insert", "7040:2025"
        ),
        _NUT_COLUMNS,
        _INSERT_REGULAR,
    ),
    property_classes=frozenset({"5", "8", "10"}),
)
ISO_10511_PROFILE = geometry_profile_t(
    "iso-10511-2012",
    THIN_NYLON_INSERT_LOCK_NUT,
    _COARSE,
    _table(
        _nut_source(
            "10511", "prevailing torque thin nuts, non-metallic insert", "10511:2025"
        ),
        _NUT_COLUMNS,
        _INSERT_THIN,
    ),
    property_classes=frozenset({"04", "05"}),
)


# --- ISO 7089 / 7090 / 7092 / 7093-1:2000 plain washers ---------------------


def _washer_source(number: str, title: str) -> dimensional_source_t:
    return dimensional_source_t(
        f"iso{number.lower()}-2000-table-1",
        f"ISO {number}:2000 Table 1 ({title}; iTeh preview, text extracted) "
        "agreeing with fasteners.eu (docs/data-validation.md).",
        "Preview of the 2000 edition; no owner-held copy. d1, d2 and h are the "
        "table's nominal values, with their limits as tolerance bounds. "
        "Non-preferred sizes (Table 2) and sizes above M12 are not encoded.",
    )


_WASHER_COLUMNS = (
    ("inner_diameter", _M.NOMINAL),
    ("inner_diameter_max", _M.MAXIMUM),
    ("outer_diameter", _M.NOMINAL),
    ("outer_diameter_min", _M.MINIMUM),
    ("thickness", _M.NOMINAL),
    ("thickness_max", _M.MAXIMUM),
    ("thickness_min", _M.MINIMUM),
)
# d1 nom, d1 max, d2 nom, d2 min, h nom, h max, h min; M2-M12.
_WASHER_NORMAL = {
    "2": ("2.2", "2.34", "5", "4.7", "0.3", "0.35", "0.25"),
    "2.5": ("2.7", "2.84", "6", "5.7", "0.5", "0.55", "0.45"),
    "3": ("3.2", "3.38", "7", "6.64", "0.5", "0.55", "0.45"),
    "4": ("4.3", "4.48", "9", "8.64", "0.8", "0.9", "0.7"),
    "5": ("5.3", "5.48", "10", "9.64", "1", "1.1", "0.9"),
    "6": ("6.4", "6.62", "12", "11.57", "1.6", "1.8", "1.4"),
    "8": ("8.4", "8.62", "16", "15.57", "1.6", "1.8", "1.4"),
    "10": ("10.5", "10.77", "20", "19.48", "2", "2.2", "1.8"),
    "12": ("13", "13.27", "24", "23.48", "2.5", "2.7", "2.3"),
}
_WASHER_SMALL = {
    "2": ("2.2", "2.34", "4.5", "4.2", "0.3", "0.35", "0.25"),
    "2.5": ("2.7", "2.84", "5", "4.7", "0.5", "0.55", "0.45"),
    "3": ("3.2", "3.38", "6", "5.7", "0.5", "0.55", "0.45"),
    "4": ("4.3", "4.48", "8", "7.64", "0.5", "0.55", "0.45"),
    "5": ("5.3", "5.48", "9", "8.64", "1", "1.1", "0.9"),
    "6": ("6.4", "6.62", "11", "10.57", "1.6", "1.8", "1.4"),
    "8": ("8.4", "8.62", "15", "14.57", "1.6", "1.8", "1.4"),
    "10": ("10.5", "10.77", "18", "17.57", "1.6", "1.8", "1.4"),
    "12": ("13", "13.27", "20", "19.48", "2", "2.2", "1.8"),
}
# ISO 7093-1 scope starts at M3.
_WASHER_LARGE = {
    "3": ("3.2", "3.38", "9", "8.64", "0.8", "0.9", "0.7"),
    "4": ("4.3", "4.48", "12", "11.57", "1", "1.1", "0.9"),
    "5": ("5.3", "5.48", "15", "14.57", "1", "1.1", "0.9"),
    "6": ("6.4", "6.62", "18", "17.57", "1.6", "1.8", "1.4"),
    "8": ("8.4", "8.62", "24", "23.48", "2", "2.2", "1.8"),
    "10": ("10.5", "10.77", "30", "29.48", "2.5", "2.7", "2.3"),
    "12": ("13", "13.27", "37", "36.38", "3", "3.3", "2.7"),
}


# Table 3 of each of the four standards (2000 editions, re-read from the
# previews): steel 200 HV and 300 HV (hardened and tempered); stainless
# steel grades A2, F1, C1, A4, C4 (ISO 3506) 200 HV. F1, C1 and C4 are not
# modelled materials. Other materials are "as agreed", so no class is listed.
_TABLE_3_STEEL = frozenset({material_t.STEEL, material_t.ALLOY_STEEL})
_WASHER_TABLE_3: Mapping[str, frozenset[material_t]] = MappingProxyType(
    {
        "200 HV": _TABLE_3_STEEL | {material_t.STAINLESS_A2, material_t.STAINLESS_A4},
        "300 HV": _TABLE_3_STEEL,
    }
)


def _washer_profile(
    profile_id: str,
    form: washer_form_t,
    number: str,
    title: str,
    rows: Mapping[str, tuple[str, ...]],
) -> geometry_profile_t:
    return geometry_profile_t(
        profile_id,
        form,
        _COARSE,
        _table(_washer_source(number, title), _WASHER_COLUMNS, rows),
        hardness_materials=_WASHER_TABLE_3,
    )


ISO_7089_2000 = standard_identity_t("ISO", "7089", "2000")
ISO_7090_2000 = standard_identity_t("ISO", "7090", "2000")
ISO_7092_2000 = standard_identity_t("ISO", "7092", "2000")
ISO_7093_1_2000 = standard_identity_t("ISO", "7093-1", "2000")
ISO_7089_PROFILE = _washer_profile(
    "iso-7089-2000",
    PLAIN_WASHER,
    "7089",
    "plain washers, normal series, product grade A",
    _WASHER_NORMAL,
)
# ISO 7090 scope starts at M5; sizes and tolerances equal ISO 7089 there.
ISO_7090_PROFILE = _washer_profile(
    "iso-7090-2000",
    CHAMFERED_PLAIN_WASHER,
    "7090",
    "chamfered plain washers, normal series, product grade A",
    {size: _WASHER_NORMAL[size] for size in ("5", "6", "8", "10", "12")},
)
ISO_7092_PROFILE = _washer_profile(
    "iso-7092-2000",
    SMALL_SERIES_PLAIN_WASHER,
    "7092",
    "plain washers, small series, product grade A",
    _WASHER_SMALL,
)
ISO_7093_1_PROFILE = _washer_profile(
    "iso-7093-1-2000",
    LARGE_SERIES_PLAIN_WASHER,
    "7093-1",
    "plain washers, large series, product grade A",
    _WASHER_LARGE,
)


def _only(
    identity: standard_identity_t, profile: geometry_profile_t
) -> tuple[product_standard_t, ...]:
    return (product_standard_t(identity, profile),)


def _adopted(
    identity: standard_identity_t,
    profile: geometry_profile_t,
    adopts: standard_identity_t,
) -> tuple[product_standard_t, ...]:
    evidence = (
        f"{identity.designation}:{identity.edition} listed as identical (IDT) "
        f"adoption of {adopts.designation}:{adopts.edition} "
        "(Intertek Inform, ANSI webstore; docs/data-validation.md)",
    )
    return (
        product_standard_t(
            identity,
            profile,
            standard_equivalence_t(adopts, "identical adoption", evidence),
        ),
    )


PRODUCT_STANDARDS: Mapping[str, tuple[product_standard_t, ...]] = MappingProxyType(
    {
        "ISO 4762": _only(ISO_4762_2004, ISO_4762_PROFILE),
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
        "ISO 7380-1": _only(ISO_7380_1_2022, ISO_7380_1_PROFILE),
        "ISO 7380-2": _only(ISO_7380_2_2022, ISO_7380_2_PROFILE),
        "ISO 10642": _only(ISO_10642_2004, ISO_10642_PROFILE),
        "ISO 4014": _only(ISO_4014_2011, ISO_4014_PROFILE),
        "ISO 4017": _only(ISO_4017_2014, ISO_4017_PROFILE),
        "ISO 4026": _only(ISO_4026_2003, ISO_4026_PROFILE),
        "ISO 4027": _only(ISO_4027_2003, ISO_4027_PROFILE),
        "ISO 4028": _only(ISO_4028_2003, ISO_4028_PROFILE),
        "ISO 4029": _only(ISO_4029_2003, ISO_4029_PROFILE),
        "ISO 4032": _only(ISO_4032_2012, ISO_4032_PROFILE),
        "ISO 4033": _only(ISO_4033_2012, ISO_4033_PROFILE),
        "ISO 4035": _only(ISO_4035_2012, ISO_4035_PROFILE),
        "ISO 7040": _only(ISO_7040_2012, ISO_7040_PROFILE),
        "ISO 10511": _only(ISO_10511_2012, ISO_10511_PROFILE),
        "ISO 7089": _only(ISO_7089_2000, ISO_7089_PROFILE),
        "ISO 7090": _only(ISO_7090_2000, ISO_7090_PROFILE),
        "ISO 7092": _only(ISO_7092_2000, ISO_7092_PROFILE),
        "ISO 7093-1": _only(ISO_7093_1_2000, ISO_7093_1_PROFILE),
        "AS 1112.1": _adopted(AS_1112_1_2015, ISO_4032_PROFILE, ISO_4032_2012),
        "AS 1110.1": _adopted(AS_1110_1_2015, ISO_4014_PROFILE, ISO_4014_2011),
        "AS 1110.2": _adopted(AS_1110_2_2015, ISO_4017_PROFILE, ISO_4017_2014),
    }
)


def standard_row(
    standard: product_standard_t,
    form: component_form_t | nut_form_t | washer_form_t,
    size: nominal_size_t,
    thread: thread_designation_t | None = None,
) -> dimension_row_t:
    """The selected standard's row for ``size``, after checking that the
    standard covers the form, the thread family and (when threaded) series."""
    name = standard.identity.designation
    profile = standard.profile
    if profile.form is not form:
        raise ValueError(f"{name} does not cover {form.subtype}")
    label = size.text if thread is None else thread.text
    if size.family is not profile.thread_family:
        raise ValueError(
            f"{name} specifies {profile.thread_family.title} sizes; {label} is "
            f"{size.family.title}. Remove the standard for a generic part"
        )
    if thread is not None and thread.series not in profile.thread_series:
        raise ValueError(
            f"{name} specifies coarse-pitch threads; {thread.text} is "
            "fine pitch. Use the coarse designation or remove the standard"
        )
    row = profile.rows.get(size)
    if row is None:
        raise ValueError(f"{name} has no registered row for {label}")
    return row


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
