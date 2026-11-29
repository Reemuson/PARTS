"""ASME inch product standards: B18.3 socket screws, B18.2.1 hex bolts and screws
(docs/mechanical-fasteners.md §18).

Declarative tables only; resolution applies them (``resolution.py``). Rows are
keyed by Unified nominal size (``threads.unified_size``) and written in inches
as the standards tabulate them; ``_inch_table`` converts exactly to the
canonical millimetres. A value is encoded only for an inch quantity whose
millimetre equivalent terminates (docs/mechanical-fasteners.md §18.1).

Every row is corroborated by at least two public sources, and the edition each
table was read in is the registered edition: B18.3-2012 and B18.2.1-2010. The
current B18.3-2026 and B18.2.1-2012 (R2021) tables were not obtained and are
not registered, so nothing here is attributed to them. A value that only one
source gave (sizes #12 and 7/16 button head), a disagreement between sources
(flat head #3 maximum thread length, B18.3-2012 versus older head minima) and
the short-screw key engagement table are not encoded. Mechanical properties
(ASTM A574, F835, F912; SAE J429) are independent of these geometry records.
"""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
from types import MappingProxyType
from typing import Mapping, Sequence

from src.mechanical.forms import (
    BUTTON_HEAD_SCREW,
    CONE_POINT_SET_SCREW,
    COUNTERSUNK_SCREW,
    CUP_POINT_SET_SCREW,
    DOG_POINT_SET_SCREW,
    FLAT_POINT_SET_SCREW,
    HEX_BOLT,
    HEX_SCREW,
    SOCKET_CAP_SCREW,
    component_form_t,
    nut_form_t,
    washer_form_t,
)
from src.mechanical.sources import dimension_meaning_t, dimensional_source_t
from src.mechanical.standard_types import (
    dimension_row_t,
    dimension_row_type,
    geometry_profile_t,
    product_standard_t,
    standard_dimension_t,
    standard_identity_t,
    thread_rule_t,
)
from src.mechanical.threads import (
    MM_PER_INCH,
    thread_class_t,
    thread_family_t,
    thread_form_t,
    thread_series_t,
    unified_size,
)

_M = dimension_meaning_t
_COARSE_FINE = frozenset({thread_series_t.COARSE, thread_series_t.FINE})
_MM_PER_INCH = Decimal(MM_PER_INCH.numerator) / Decimal(MM_PER_INCH.denominator)

ASME_B18_3_2012 = standard_identity_t("ASME", "B18.3", "2012")
ASME_B18_2_1_2010 = standard_identity_t("ASME", "B18.2.1", "2010")

# Editions known to exist whose tables were not obtained, named in the
# rejection of a request for them (not registered, not attributed).
UNREGISTERED_EDITIONS: Mapping[str, Mapping[str, str]] = MappingProxyType(
    {
        "ASME B18.2.2": MappingProxyType(
            {"2022": "its dimensional tables were not verified; 2015 is registered"}
        ),
        "ASME B18.3": MappingProxyType(
            {
                "2026": "published 2026-09-08; its tables were not obtained",
                "2003": "its tables were not consulted",
            }
        ),
        "ASME B18.2.1": MappingProxyType(
            {
                "2012": "current edition, reaffirmed 2021; its text was not "
                "obtained, only the 2010 edition was read",
                "2021": "reaffirmation of 2012; its text was not obtained",
            }
        ),
    }
)


def inches(text: str) -> Decimal:
    """Exact inches from ``.028`` or ``5/64``; a quantity whose millimetre
    equivalent does not terminate is rejected, never rounded."""
    value = Fraction(text)
    denominator = value.denominator
    for prime in (2, 5):
        while denominator % prime == 0:
            denominator //= prime
    if denominator != 1:
        raise ValueError(f"{text} in has no terminating decimal millimetre value")
    return Decimal(value.numerator) / Decimal(value.denominator)


def _dimension(
    text: str, meaning: dimension_meaning_t, source: dimensional_source_t
) -> standard_dimension_t:
    return standard_dimension_t(inches(text) * _MM_PER_INCH, meaning, source)


def _inch_table(
    source: dimensional_source_t,
    columns: Sequence[tuple[str, dimension_meaning_t]],
    rows: Mapping[str, Sequence[str | None]],
    row_type: type[dimension_row_t],
) -> Mapping:
    """Rows by Unified size name; ``None`` leaves that value unencoded."""
    table = {}
    for name, values in rows.items():
        if len(values) != len(columns):
            raise ValueError(f"row {name} does not match its columns")
        record = {
            field: _dimension(value, meaning, source)
            for (field, meaning), value in zip(columns, values, strict=True)
            if value is not None
        }
        table[unified_size(name)] = row_type(**record)
    return MappingProxyType(table)


def _profile(
    profile_id: str,
    form: component_form_t | nut_form_t | washer_form_t,
    source: dimensional_source_t,
    columns: Sequence[tuple[str, dimension_meaning_t]],
    rows: Mapping[str, Sequence[str | None]],
    **options,
) -> geometry_profile_t:
    return geometry_profile_t(
        profile_id,
        form,
        _COARSE_FINE,
        _inch_table(source, columns, rows, dimension_row_type(form)),
        thread_family=thread_family_t.UNIFIED,
        **options,
    )


# --- ASME B18.3-2012 hexagon socket head screws -----------------------------

_HEAD_SOURCE = dimensional_source_t(
    "asme-b18.3-2012-socket-heads",
    "ASME B18.3-2012 Tables 1 (socket head cap screw), 8 (flat countersunk) "
    "and 11 (button head), read from a public copy of the standard and "
    "agreeing with Stanley Engineered Fastening Socket Screw Tech Manual "
    "Rev2024 (edition unstated), Unbrako, Brighton-Best and Global Supply "
    "datasheets (docs/data-validation.md).",
    "B18.3-2012 only; the current B18.3-2026 tables were not obtained. The "
    "flat head A is the theoretical sharp maximum and H a reference value. "
    "The socket head A minimum differs between 2012 and older catalogues and "
    "is not encoded. Sizes #12 (socket cap, flat) and 7/16 (button) are "
    "single-source and not encoded. The Tables 4 and 9 heavy-line cutoff "
    "is not encoded. LT can seed a drawing and applies as a minimum after "
    "the last grip-table entry for the size. No owner-held copy.",
)
_SHORT_SCREW_NOTE = (
    "Table 14 key engagement T applies only to lengths from the tabulated B; "
    "the short-screw table (Table 15) was not cleanly read and is not encoded."
)

_SOCKET_CAP_ROWS = {
    # A max, H max, J, T min, LT min, LTT max
    "#0": (".096", ".060", ".050", ".025", ".50", ".62"),
    "#1": (".118", ".073", "1/16", ".031", ".62", ".77"),
    "#2": (".140", ".086", "5/64", ".038", ".62", ".80"),
    "#3": (".161", ".099", "5/64", ".044", ".62", ".83"),
    "#4": (".183", ".112", "3/32", ".051", ".75", ".99"),
    "#5": (".205", ".125", "3/32", ".057", ".75", "1.00"),
    "#6": (".226", ".138", "7/64", ".064", ".75", "1.05"),
    "#8": (".270", ".164", "9/64", ".077", ".88", "1.19"),
    "#10": (".312", ".190", "5/32", ".090", ".88", "1.27"),
    "1/4": (".375", ".250", "3/16", ".120", "1.00", "1.50"),
    "5/16": (".469", ".312", "1/4", ".151", "1.12", "1.71"),
    "3/8": (".562", ".375", "5/16", ".182", "1.25", "1.94"),
    "7/16": (".656", ".438", "3/8", ".213", "1.38", "2.17"),
    "1/2": (".750", ".500", "3/8", ".245", "1.50", "2.38"),
}
# Final populated nominal lengths in Tables 4 and 9. Beyond these,
# general note (d) refers to the minimum complete LT in Tables 5 and 10.
_CAP_GRIP_TABLE_END = {
    "#0": "1.25",
    "#1": "1.50",
    "#2": "1.75",
    "#3": "2.00",
    "#4": "2.25",
    "#5": "2.50",
    "#6": "2.75",
    "#8": "3.25",
    "#10": "4.00",
    "1/4": "5.00",
    "5/16": "6.25",
    "3/8": "7.50",
    "7/16": "9.00",
    "1/2": "10.00",
}
_FLAT_GRIP_TABLE_END = {
    **_CAP_GRIP_TABLE_END,
    "#5": "2.25",
    "1/4": "5.25",
    "5/16": "6.50",
    "3/8": "7.75",
    "7/16": "9.50",
}


def _head_rows(
    rows: Mapping[str, tuple[str | None, ...]], grip_table_end: Mapping[str, str]
) -> dict[str, tuple[str | None, ...]]:
    return {name: (*values, grip_table_end[name]) for name, values in rows.items()}


_HEAD_COLUMNS = (
    ("head_diameter", _M.MAXIMUM),
    ("head_height", _M.MAXIMUM),
    ("socket_size", _M.NOMINAL),
    ("socket_depth", _M.MINIMUM),
    ("thread_length_min", _M.MINIMUM),
    ("thread_length_max", _M.MAXIMUM),
    ("grip_table_end", _M.REFERENCE),
)
ASME_B18_3_SOCKET_CAP_PROFILE = _profile(
    "asme-b18.3-2012-socket-cap",
    SOCKET_CAP_SCREW,
    _HEAD_SOURCE,
    _HEAD_COLUMNS,
    _head_rows(_SOCKET_CAP_ROWS, _CAP_GRIP_TABLE_END),
    thread_form=thread_form_t.UNR,
    thread_class=thread_class_t.C3A,
    thread_source=_HEAD_SOURCE,
    thread_rule=thread_rule_t.TABLE_LT,
    scope_note="Table 1 covers #0 to 1/2 in here; #12 is single-source",
)

_FLAT_ROWS = {
    # A theoretical sharp max, H reference, J, T min, LT min, LTT max
    "#0": (".138", ".044", ".035", ".025", ".50", ".62"),
    "#1": (".168", ".054", ".050", ".031", ".62", ".77"),
    "#2": (".197", ".064", ".050", ".038", ".62", ".80"),
    # #3 LTT is .93 here and .83 for the socket cap in sources that each
    # agree with themselves: unresolved, so not encoded.
    "#3": (".226", ".073", "1/16", ".044", ".62", None),
    "#4": (".255", ".083", "1/16", ".055", ".75", ".99"),
    "#5": (".281", ".090", "5/64", ".061", ".75", "1.00"),
    "#6": (".307", ".097", "5/64", ".066", ".75", "1.05"),
    "#8": (".359", ".112", "3/32", ".076", ".88", "1.19"),
    "#10": (".411", ".127", "1/8", ".087", ".88", "1.27"),
    "1/4": (".531", ".161", "5/32", ".111", "1.00", "1.50"),
    "5/16": (".656", ".198", "3/16", ".135", "1.12", "1.71"),
    "3/8": (".781", ".234", "7/32", ".159", "1.25", "1.94"),
    "7/16": (".844", ".234", "1/4", ".159", "1.38", "2.17"),
    "1/2": (".938", ".251", "5/16", ".172", "1.50", "2.38"),
}
ASME_B18_3_FLAT_PROFILE = _profile(
    "asme-b18.3-2012-flat-countersunk",
    COUNTERSUNK_SCREW,
    _HEAD_SOURCE,
    (
        ("head_diameter", _M.MAXIMUM),
        ("head_height", _M.REFERENCE),
        ("socket_size", _M.NOMINAL),
        ("socket_depth", _M.MINIMUM),
        ("thread_length_min", _M.MINIMUM),
        ("thread_length_max", _M.MAXIMUM),
        ("grip_table_end", _M.REFERENCE),
    ),
    _head_rows(_FLAT_ROWS, _FLAT_GRIP_TABLE_END),
    thread_form=thread_form_t.UNR,
    thread_class=thread_class_t.C3A,
    thread_source=_HEAD_SOURCE,
    thread_rule=thread_rule_t.TABLE_LT,
    head_angle_deg=82.0,
    scope_note="Table 8 covers #0 to 1/2 in here; #12 is single-source",
)

_BUTTON_ROWS = {
    # A max, H max, J, T min, longest screw threaded to within two pitches
    "#0": (".114", ".032", ".035", ".020", ".50"),
    "#1": (".139", ".039", ".050", ".028", ".50"),
    "#2": (".164", ".046", ".050", ".028", ".50"),
    "#3": (".188", ".052", "1/16", ".035", ".50"),
    "#4": (".213", ".059", "1/16", ".035", ".50"),
    "#5": (".238", ".066", "5/64", ".044", ".50"),
    "#6": (".262", ".073", "5/64", ".044", ".63"),
    "#8": (".312", ".087", "3/32", ".052", ".75"),
    "#10": (".361", ".101", "1/8", ".070", "1.00"),
    "1/4": (".437", ".132", "5/32", ".087", "1.00"),
    "5/16": (".547", ".166", "3/16", ".105", "1.00"),
    "3/8": (".656", ".199", "7/32", ".122", "1.25"),
    "1/2": (".875", ".265", "5/16", ".175", "2.00"),
}
_MAJOR_IN = {
    "#0": ".060",
    "#1": ".073",
    "#2": ".086",
    "#3": ".099",
    "#4": ".112",
    "#5": ".125",
    "#6": ".138",
    "#8": ".164",
    "#10": ".190",
    "1/4": ".250",
    "5/16": "5/16",
    "3/8": "3/8",
    "7/16": "7/16",
    "1/2": "1/2",
}


def _button_rows() -> Mapping[str, tuple[str, ...]]:
    """Add the minimum complete thread 2D + 0.50 in (note 4) for longer
    screws, calculated from the basic major diameter."""
    rows = {}
    for name, values in _BUTTON_ROWS.items():
        minimum = Fraction(2) * Fraction(_MAJOR_IN[name]) + Fraction(1, 2)
        rows[name] = (*values, str(minimum))
    return rows


ASME_B18_3_BUTTON_PROFILE = _profile(
    "asme-b18.3-2012-button-head",
    BUTTON_HEAD_SCREW,
    _HEAD_SOURCE,
    (
        ("head_diameter", _M.MAXIMUM),
        ("head_height", _M.MAXIMUM),
        ("socket_size", _M.NOMINAL),
        ("socket_depth", _M.MINIMUM),
        ("full_thread_length", _M.MAXIMUM),
        ("thread_length_min", _M.MINIMUM),
    ),
    _button_rows(),
    thread_form=thread_form_t.UNR,
    thread_class=thread_class_t.C3A,
    thread_source=_HEAD_SOURCE,
    thread_rule=thread_rule_t.BUTTON,
    scope_note="Table 11 covers #0 to 1/2 in here; 7/16 is single-source and "
    "#12 is not listed",
)


# --- ASME B18.3-2012 hexagon socket set screws (Table 14) --------------------

_SET_SOURCE = dimensional_source_t(
    "asme-b18.3-2012-set-screws",
    "ASME B18.3-2012 Table 14 (read from a public copy of the standard), "
    "agreeing with Stanley Engineered Fastening Socket Screw Tech Manual "
    "Rev2024 Table I-24 (edition unstated) and, for #4 to 1/2, the Brassland "
    "derived chart (docs/data-validation.md).",
    "B18.3-2012 only; the current B18.3-2026 tables were not obtained. "
    + _SHORT_SCREW_NOTE
    + " Size #12 is not listed. Cup and flat points share one diameter C. "
    "Only a half dog point is standardised. The cone apex may be flatted or "
    "rounded to 10% of the basic diameter, encoded as that maximum. The cone "
    "angle is 90° from the tabulated nominal length Y and 118° below it. No "
    "owner-held copy.",
)
_SET_ROWS = {
    # J, T, C(cup, flat) max, Y, P(dog) max, Q max, Q min, B(cup/flat, cone, dog)
    "#0": (".028", ".050", ".033", ".09", ".040", ".017", ".013", ".13", ".13", ".13"),
    "#1": (".035", ".060", ".040", ".09", ".049", ".021", ".017", ".13", ".19", ".13"),
    "#2": (".035", ".060", ".047", ".13", ".057", ".024", ".020", ".13", ".19", ".19"),
    "#3": (".050", ".070", ".054", ".13", ".066", ".027", ".023", ".19", ".19", ".19"),
    "#4": (".050", ".070", ".061", ".19", ".075", ".030", ".026", ".19", ".19", ".19"),
    "#5": ("1/16", ".080", ".067", ".19", ".083", ".033", ".027", ".19", ".19", ".19"),
    "#6": ("1/16", ".080", ".074", ".19", ".092", ".038", ".032", ".19", ".25", ".19"),
    "#8": ("5/64", ".090", ".087", ".25", ".109", ".043", ".037", ".19", ".25", ".25"),
    "#10": ("3/32", ".100", ".102", ".25", ".127", ".049", ".041", ".19", ".25", ".25"),
    "1/4": ("1/8", ".125", ".132", ".31", ".156", ".067", ".059", ".25", ".31", ".31"),
    "5/16": (
        "5/32",
        ".156",
        ".172",
        ".38",
        ".203",
        ".082",
        ".074",
        ".31",
        ".44",
        ".38",
    ),
    "3/8": ("3/16", ".188", ".212", ".44", ".250", ".099", ".089", ".38", ".44", ".44"),
    "7/16": (
        "7/32",
        ".219",
        ".252",
        ".50",
        ".297",
        ".114",
        ".104",
        ".44",
        ".63",
        ".50",
    ),
    "1/2": ("1/4", ".250", ".291", ".57", ".344", ".130", ".120", ".50", ".63", ".63"),
}
_J, _T, _C, _Y, _P, _QMAX, _QMIN, _B_CUP, _B_CONE, _B_DOG = range(10)


def _set_screw_profile(
    profile_id: str,
    form: component_form_t,
    tip,
    depth_length: int,
    extra: Sequence[tuple[str, dimension_meaning_t, int]] = (),
    **options,
) -> geometry_profile_t:
    """Common J, T and tip diameter columns; ``tip`` is a column index or a
    function of the basic diameter (the cone apex limit)."""
    columns: list[tuple[str, dimension_meaning_t]] = [
        ("socket_size", _M.NOMINAL),
        ("socket_depth", _M.MINIMUM),
        ("socket_depth_min_length", _M.MINIMUM),
        ("point_diameter", _M.MAXIMUM),
    ]
    columns += [(name, meaning) for name, meaning, _ in extra]
    rows = {}
    for name, values in _SET_ROWS.items():
        point = tip(name) if callable(tip) else values[tip]
        rows[name] = (
            values[_J],
            values[_T],
            values[depth_length],
            point,
            *(values[index] for _, _, index in extra),
        )
    return _profile(
        profile_id,
        form,
        _SET_SOURCE,
        columns,
        rows,
        thread_form=thread_form_t.UN,
        thread_class=thread_class_t.C3A,
        thread_source=_SET_SOURCE,
        **options,
    )


def _cone_apex(name: str) -> str:
    """10% of the basic major diameter (note 4)."""
    return str(Fraction(_MAJOR_IN[name]) / 10)


ASME_B18_3_FLAT_POINT_PROFILE = _set_screw_profile(
    "asme-b18.3-2012-flat-point-set-screw",
    FLAT_POINT_SET_SCREW,
    _C,
    _B_CUP,
)
ASME_B18_3_CUP_POINT_PROFILE = _set_screw_profile(
    "asme-b18.3-2012-cup-point-set-screw",
    CUP_POINT_SET_SCREW,
    _C,
    _B_CUP,
)
ASME_B18_3_CONE_POINT_PROFILE = _set_screw_profile(
    "asme-b18.3-2012-cone-point-set-screw",
    CONE_POINT_SET_SCREW,
    _cone_apex,
    _B_CONE,
    extra=(("cone_angle_length", _M.MINIMUM, _Y),),
    cone_angles=(90.0, 118.0),
)
ASME_B18_3_DOG_POINT_PROFILE = _set_screw_profile(
    "asme-b18.3-2012-dog-point-set-screw",
    DOG_POINT_SET_SCREW,
    _P,
    _B_DOG,
    extra=(
        ("point_length", _M.MAXIMUM, _QMAX),
        ("point_length_min", _M.MINIMUM, _QMIN),
    ),
    title="Half Dog Point Set Screw",
)


# --- ASME B18.2.1-2010 hex bolts and hex cap screws -------------------------

_HEX_SOURCE = dimensional_source_t(
    "asme-b18.2.1-2010-hex",
    "ASME B18.2.1-2010 Table 2 (hex bolts) and Table 6 (hex cap screws) with "
    "paragraphs 2.2, 3.7 and 4.7, read from a public copy of the standard, "
    "agreeing with the Boltport tables for 1/4 to 1/2 in (docs/data-"
    "validation.md; Boltport states no edition and may share the table).",
    "B18.2.1-2010 only; the current B18.2.1-2012 (R2021) text was not "
    "obtained. Rows 1/4 to 1/2 in; the standard continues to 4 in (bolts). "
    "No numbered sizes. LT is a reference dimension for calculation. The "
    "Table 11 and 12 short-screw lengths for cap screws were not read, so a "
    "cap screw is classed fully threaded only up to LT. The bolt full-thread "
    "allowance of 2.5 pitches (para 3.7) is single-source and applied with "
    "the coarse pitch. Washer face, body "
    "and fillet dimensions are not encoded. Thread series 8UN is not "
    "registered. No owner-held copy.",
)
_HEX_ROWS = {
    # F max, G min, H max, LT (L <= 6 in), LT (L > 6 in)
    "bolt": {
        "1/4": (".438", ".484", ".188", ".750", "1.000"),
        "5/16": (".500", ".552", ".235", ".875", "1.125"),
        "3/8": (".562", ".620", ".268", "1.000", "1.250"),
        "7/16": (".625", ".687", ".316", "1.125", "1.375"),
        "1/2": (".750", ".826", ".364", "1.250", "1.500"),
    },
    "screw": {
        "1/4": (".438", ".488", ".163", ".750", "1.000"),
        "5/16": (".500", ".557", ".211", ".875", "1.125"),
        "3/8": (".562", ".628", ".243", "1.000", "1.250"),
        "7/16": (".625", ".698", ".291", "1.125", "1.375"),
        "1/2": (".750", ".840", ".323", "1.250", "1.500"),
    },
}
_HEX_COLUMNS = (
    ("across_flats", _M.MAXIMUM),
    ("across_corners", _M.MINIMUM),
    ("head_height", _M.MAXIMUM),
    ("thread_length", _M.REFERENCE),
    ("thread_length_long", _M.REFERENCE),
)
_HEX_SCOPE = (
    "covers 1/4 in and larger; numbered sizes are outside its scope, and "
    "rows are registered here for 1/4 to 1/2 in"
)
ASME_B18_2_1_HEX_BOLT_PROFILE = _profile(
    "asme-b18.2.1-2010-hex-bolt",
    HEX_BOLT,
    _HEX_SOURCE,
    _HEX_COLUMNS,
    _HEX_ROWS["bolt"],
    thread_rule=thread_rule_t.HEX_LT,
    hex_grip_allowance_pitches=2.5,
    scope_note=f"B18.2.1 hex bolts {_HEX_SCOPE}",
)
ASME_B18_2_1_HEX_CAP_SCREW_PROFILE = _profile(
    "asme-b18.2.1-2010-hex-cap-screw",
    HEX_SCREW,
    _HEX_SOURCE,
    _HEX_COLUMNS,
    _HEX_ROWS["screw"],
    thread_rule=thread_rule_t.HEX_LT,
    title="Hex Cap Screw",
    scope_note=f"B18.2.1 hex cap screws {_HEX_SCOPE}",
)


def _standards(
    identity: standard_identity_t, *profiles: geometry_profile_t
) -> tuple[product_standard_t, ...]:
    return tuple(product_standard_t(identity, profile) for profile in profiles)


ASME_STANDARDS: Mapping[str, tuple[product_standard_t, ...]] = MappingProxyType(
    {
        "ASME B18.3": _standards(
            ASME_B18_3_2012,
            ASME_B18_3_SOCKET_CAP_PROFILE,
            ASME_B18_3_BUTTON_PROFILE,
            ASME_B18_3_FLAT_PROFILE,
            ASME_B18_3_FLAT_POINT_PROFILE,
            ASME_B18_3_CONE_POINT_PROFILE,
            ASME_B18_3_DOG_POINT_PROFILE,
            ASME_B18_3_CUP_POINT_PROFILE,
        ),
        "ASME B18.2.1": _standards(
            ASME_B18_2_1_2010,
            ASME_B18_2_1_HEX_BOLT_PROFILE,
            ASME_B18_2_1_HEX_CAP_SCREW_PROFILE,
        ),
    }
)
