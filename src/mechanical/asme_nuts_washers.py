"""Selected inch nut and plain washer rows with edition-specific evidence."""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from src.mechanical.asme import _profile, _standards
from src.mechanical.forms import (
    HEX_NUT,
    NYLON_INSERT_LOCK_NUT,
    PLAIN_WASHER,
    THIN_HEX_NUT,
    THIN_NYLON_INSERT_LOCK_NUT,
    nut_form_t,
)
from src.mechanical.properties import J995_GRADES, inch_grade_t
from src.mechanical.sources import dimension_meaning_t as meaning_t
from src.mechanical.sources import dimensional_source_t
from src.mechanical.standard_types import (
    geometry_profile_t,
    product_standard_t,
    standard_identity_t,
)
from src.mechanical.threads import thread_class_t

_NUT = standard_identity_t("ASME", "B18.2.2", "2015")
_LOCK = standard_identity_t("ASME", "B18.16.6", "2017")
_WASHER = standard_identity_t("ASME", "B18.21.1", "2009")

_LOCK_GRADES = frozenset({inch_grade_t.N2, inch_grade_t.N5, inch_grade_t.N8})

_NUT_COLUMNS = (
    ("across_flats", meaning_t.BASIC),
    ("nut_height", meaning_t.MAXIMUM),
)


def _plain_nut(
    style: str,
    form: nut_form_t,
    title: str,
    table: str,
    rows: Mapping[str, tuple[str, ...]],
    grades: frozenset[inch_grade_t] = J995_GRADES,
) -> geometry_profile_t:
    source = dimensional_source_t(
        f"asme-b18.2.2-2015-{style}",
        f"ASME B18.2.2-2015 {table}, and §3.10 for threads (docs/data-validation.md).",
        "Selected rows. Across flats is basic; the drawing uses the maximum "
        "overall height. Neither records a measurement of stock.",
    )
    return _profile(
        source.source_id,
        form,
        source,
        _NUT_COLUMNS,
        rows,
        style=style,
        title=title,
        grades=grades,
        thread_class=thread_class_t.C2B,
        thread_class_default=True,
        thread_source=source,
    )


_PLAIN_NUTS = (
    _plain_nut(
        "hex",
        HEX_NUT,
        "Hex Nut",
        "Tables 4 and A-1",
        {
            "1/4": ("7/16", ".226"),
            "5/16": ("1/2", ".273"),
            "3/8": ("9/16", ".337"),
            "7/16": ("11/16", ".385"),
            "1/2": ("3/4", ".448"),
        },
    ),
    _plain_nut(
        "hex_jam",
        THIN_HEX_NUT,
        "Hex Jam Nut",
        "Tables 4 and A-1",
        {
            "1/4": ("7/16", ".163"),
            "5/16": ("1/2", ".195"),
            "3/8": ("9/16", ".227"),
            "7/16": ("11/16", ".260"),
            "1/2": ("3/4", ".323"),
        },
    ),
    _plain_nut(
        "machine_screw_hex",
        HEX_NUT,
        "Hex Machine Screw Nut",
        "Table 1-1",
        {
            "#6": ("5/16", ".114"),
            "#8": ("11/32", ".130"),
            "#10": ("3/8", ".130"),
            "1/4": ("7/16", ".193"),
            "5/16": ("9/16", ".225"),
            "3/8": ("5/8", ".257"),
        },
        frozenset(),
    ),
    _plain_nut(
        "heavy_hex",
        HEX_NUT,
        "Heavy Hex Nut",
        "Table 10",
        {
            "1/4": ("1/2", ".250"),
            "5/16": ("9/16", ".314"),
            "3/8": ("11/16", ".377"),
            "7/16": ("3/4", ".441"),
            "1/2": ("7/8", ".504"),
        },
    ),
)

_LOCK_COLUMNS = (
    ("across_flats", meaning_t.MAXIMUM),
    ("nut_height", meaning_t.MAXIMUM),
)


def _locknut(
    style: str, table: int, rows: Mapping[str, tuple[str | None, ...]]
) -> geometry_profile_t:
    thin = style in {"NTE", "NTU", "NTM"}
    form = THIN_NYLON_INSERT_LOCK_NUT if thin else NYLON_INSERT_LOCK_NUT
    columns: tuple[tuple[str, meaning_t], ...] = _LOCK_COLUMNS
    limitation = (
        "Selected dimensional limits. The drawing uses the maximum across "
        "flats and total height. Insert proportions remain illustrative."
    )
    if style == "NU":
        columns += (("hex_body_height_min", meaning_t.MINIMUM),)
        limitation += (
            " The 1/4 in row was inspected on a third-party mirror of Table 5."
        )
    source = dimensional_source_t(
        f"asme-b18.16.6-2017-{style.lower()}",
        f"ASME B18.16.6-2017 Table {table}, §9 and Tables 12–13 "
        "(docs/data-validation.md).",
        limitation,
    )
    return _profile(
        source.source_id,
        form,
        source,
        columns,
        rows,
        style=style,
        title=f"{style} Nylon Insert Locknut",
        grades=_LOCK_GRADES,
        thread_class=thread_class_t.C2B,
        thread_source=source,
    )


_LOCKNUTS = (
    _locknut(
        "NE",
        3,
        {
            "1/4": (".439", ".328"),
            "3/8": (".564", ".468"),
        },
    ),
    _locknut(
        "NTE",
        4,
        {
            "1/4": (".439", ".218"),
            "3/8": (".564", ".281"),
        },
    ),
    _locknut(
        "NU",
        5,
        {
            "1/4": (".506", ".390", ".290"),
            "3/8": (".691", ".562", None),
        },
    ),
    _locknut(
        "NTU",
        6,
        {
            "1/4": (".502", ".296"),
            "3/8": (".690", ".421"),
        },
    ),
    _locknut(
        "NM",
        7,
        {
            "#6": (".313", ".188"),
            "#8": (".345", ".239"),
        },
    ),
    _locknut(
        "NTM",
        8,
        {
            "#6": (".313", ".140"),
            "#8": (".345", ".187"),
        },
    ),
)

_WASHER_COLUMNS = (
    ("inner_diameter", meaning_t.BASIC),
    ("outer_diameter", meaning_t.BASIC),
    ("thickness", meaning_t.BASIC),
)


def _washer(
    style: str, series: str, table: int, rows: Mapping[str, str]
) -> geometry_profile_t:
    source = dimensional_source_t(
        f"asme-b18.21.1-2009-{style}",
        f"ASME B18.21.1-2009 (R2016) Table {table} (docs/data-validation.md).",
        "Selected basic dimensions in inches, independent of compatible size. "
        "No hardness or stock dimensions are implied.",
    )
    return _profile(
        source.source_id,
        PLAIN_WASHER,
        source,
        _WASHER_COLUMNS,
        {size: values.split() for size, values in rows.items()},
        style=style,
        title=f"Type {series} Plain Washer",
        hardness_materials=MappingProxyType({}),
    )


# Basic ID, OD and thickness.
_WASHERS = (
    _washer(
        "type_a",
        "A",
        11,
        {
            "#6": ".156 .375 .049",
            "#8": ".188 .438 .049",
            "#10": ".219 .500 .049",
            "#12": ".250 .562 .065",
        },
    ),
    _washer(
        "type_a_narrow",
        "A Narrow",
        11,
        {
            "1/4": ".281 .625 .065",
            "5/16": ".344 .688 .065",
            "3/8": ".406 .812 .065",
            "7/16": ".469 .922 .065",
            "1/2": ".531 1.062 .095",
        },
    ),
    _washer(
        "type_a_wide",
        "A Wide",
        11,
        {
            "1/4": ".312 .734 .065",
            "5/16": ".375 .875 .083",
            "3/8": ".438 1.000 .083",
            "7/16": ".500 1.250 .083",
            "1/2": ".562 1.375 .109",
        },
    ),
    _washer(
        "type_b_narrow",
        "B Narrow",
        12,
        {
            "#6": ".156 .312 .032",
            "#8": ".188 .375 .040",
            "#10": ".203 .406 .040",
            "#12": ".234 .438 .040",
            "1/4": ".281 .500 .063",
            "5/16": ".344 .625 .063",
            "3/8": ".406 .734 .063",
            "7/16": ".469 .875 .063",
            "1/2": ".531 1.000 .063",
        },
    ),
    _washer(
        "type_b_regular",
        "B Regular",
        12,
        {
            "#6": ".156 .438 .040",
            "#8": ".188 .500 .040",
            "#10": ".203 .562 .040",
            "#12": ".234 .625 .063",
            "1/4": ".281 .734 .063",
            "5/16": ".344 .875 .063",
            "3/8": ".406 1.000 .063",
            "7/16": ".469 1.125 .063",
            "1/2": ".531 1.250 .100",
        },
    ),
    _washer(
        "type_b_wide",
        "B Wide",
        12,
        {
            "#6": ".156 .562 .040",
            "#8": ".188 .625 .063",
            "#10": ".203 .734 .063",
            "#12": ".234 .875 .063",
            "1/4": ".281 1.000 .063",
            "5/16": ".344 1.125 .063",
            "3/8": ".406 1.250 .100",
            "7/16": ".469 1.469 .100",
            "1/2": ".531 1.750 .100",
        },
    ),
)

ASME_NUT_WASHER_STANDARDS: Mapping[str, tuple[product_standard_t, ...]] = (
    MappingProxyType(
        {
            _NUT.designation: _standards(_NUT, *_PLAIN_NUTS),
            _LOCK.designation: _standards(_LOCK, *_LOCKNUTS),
            _WASHER.designation: _standards(_WASHER, *_WASHERS),
        }
    )
)
