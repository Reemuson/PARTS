"""Declarative component forms (docs/mechanical-fasteners.md §13).

A form is what a screw *is*, independent of any product standard: head shape,
drive, length convention, thread-coverage rule, the dimension overrides that
apply to it, and drawing-only proportions used when no printable value exists.
A product standard selects a form and supplies dimensional rows; a generic
non-standard component uses the form alone.

Forms share geometry foundations: the two hexagon-head forms share one head,
and the two button forms share one dome. Nuts (``nut_form_t``) have no length
or head; their forms share one hexagon body and differ only in proportion and
locking element (§15). Washers (``washer_form_t``) have no thread: their
forms share one annular body and differ in series proportion and edge (§16).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping


class length_convention_t(Enum):
    UNDER_HEAD = "under_head"  # bearing face to tip
    OVERALL = "overall"  # top of head to tip (countersunk)


class head_shape_t(Enum):
    CYLINDRICAL = "cylindrical"
    BUTTON = "button"
    FLANGED_BUTTON = "flanged_button"
    COUNTERSUNK = "countersunk"
    HEXAGON = "hexagon"
    HEADLESS = "headless"  # set screws: no head, the thread runs to both ends


class point_shape_t(Enum):
    """The point (tip) form. ``CHAMFER`` is the plain thread-end chamfer."""

    CHAMFER = "chamfer"
    FLAT = "flat"
    CONE = "cone"
    DOG = "dog"
    CUP = "cup"


class property_family_t(Enum):
    """Which property-class system applies: tensile (ISO 898-1, ISO 3506-1)
    for headed screws and bolts, hardness (ISO 898-5, ISO 3506-3) for set
    screws, which are not under tensile stress."""

    TENSILE = "tensile"
    HARDNESS = "hardness"
    # Nuts (ISO 898-2, ISO 3506-2): full-loadability classes for regular and
    # high nuts, reduced-loadability classes for thin nuts.
    NUT = "nut"
    THIN_NUT = "thin_nut"


class drive_t(Enum):
    NONE = "none"
    HEX_SOCKET = "hex_socket"


class coverage_rule_t(Enum):
    """What the form's own definition says about thread coverage."""

    ANY = "any"
    FULL = "full"  # e.g. hexagon head screw, threaded to the head
    PARTIAL = "partial"  # e.g. hexagon head bolt, with a plain shank


# Dimension override names (schema ``spec.dimensions``) by head shape.
_SOCKET = ("socket_size", "socket_depth")
_HEAD = ("head_diameter", "head_height")


@dataclass(frozen=True, slots=True)
class component_form_t:
    subtype: str
    designation: str
    head: head_shape_t
    drive: drive_t
    length_convention: length_convention_t
    coverage: coverage_rule_t
    overrides: frozenset[str]
    # Drawing-only proportions of the nominal diameter d, never printed.
    illustrative: Mapping[str, float]
    point: point_shape_t = point_shape_t.CHAMFER

    @property
    def property_family(self) -> property_family_t:
        if self.head is head_shape_t.HEADLESS:
            return property_family_t.HARDNESS
        return property_family_t.TENSILE


def _form(
    subtype: str,
    designation: str,
    head: head_shape_t,
    drive: drive_t,
    convention: length_convention_t,
    coverage: coverage_rule_t,
    overrides: tuple[str, ...],
    point: point_shape_t = point_shape_t.CHAMFER,
    **illustrative: float,
) -> component_form_t:
    return component_form_t(
        subtype,
        designation,
        head,
        drive,
        convention,
        coverage,
        frozenset(overrides),
        MappingProxyType(illustrative),
        point,
    )


SOCKET_CAP_SCREW = _form(
    "socket_cap_screw",
    "Socket Head Cap Screw",
    head_shape_t.CYLINDRICAL,
    drive_t.HEX_SOCKET,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.ANY,
    _HEAD + _SOCKET,
    head_diameter=1.5,
    head_height=1.0,
    socket_size=0.8,
    socket_depth=0.5,
)
BUTTON_HEAD_SCREW = _form(
    "button_head_screw",
    "Button Head Socket Screw",
    head_shape_t.BUTTON,
    drive_t.HEX_SOCKET,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.ANY,
    _HEAD + _SOCKET,
    head_diameter=1.8,
    head_height=0.55,
    socket_size=0.6,
    socket_depth=0.33,
)
FLANGED_BUTTON_HEAD_SCREW = _form(
    "flanged_button_head_screw",
    "Flanged Button Head Socket Screw",
    head_shape_t.FLANGED_BUTTON,
    drive_t.HEX_SOCKET,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.ANY,
    _HEAD + _SOCKET + ("flange_diameter", "flange_thickness"),
    head_diameter=1.8,
    head_height=0.55,
    socket_size=0.6,
    socket_depth=0.33,
    flange_diameter=2.2,
    flange_thickness=0.2,
)
COUNTERSUNK_SCREW = _form(
    "countersunk_screw",
    "Countersunk Head Socket Screw",
    head_shape_t.COUNTERSUNK,
    drive_t.HEX_SOCKET,
    length_convention_t.OVERALL,
    coverage_rule_t.ANY,
    _HEAD + _SOCKET,
    head_diameter=2.2,
    head_height=0.6,
    socket_size=0.6,
    socket_depth=0.35,
)
HEX_BOLT = _form(
    "hex_bolt",
    "Hex Head Bolt",
    head_shape_t.HEXAGON,
    drive_t.NONE,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.PARTIAL,
    ("across_flats", "head_height"),
    across_flats=1.6,
    head_height=0.65,
)
HEX_SCREW = _form(
    "hex_screw",
    "Hex Head Screw",
    head_shape_t.HEXAGON,
    drive_t.NONE,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.FULL,
    ("across_flats", "head_height"),
    across_flats=1.6,
    head_height=0.65,
)


def _set_screw(
    subtype: str,
    designation: str,
    point: point_shape_t,
    point_diameter: float,
    point_length: float | None = None,
) -> component_form_t:
    """A headless hexagon socket set screw: ``l`` is the overall length, the
    thread covers the body, and only the point form differs between forms."""
    proportions = {"point_diameter": point_diameter}
    overrides: tuple[str, ...] = (*_SOCKET, "point_diameter")
    if point_length is not None:
        proportions["point_length"] = point_length
        overrides = (*overrides, "point_length")
    return _form(
        subtype,
        designation,
        head_shape_t.HEADLESS,
        drive_t.HEX_SOCKET,
        length_convention_t.OVERALL,
        coverage_rule_t.FULL,
        overrides,
        point,
        socket_size=0.5,
        socket_depth=0.4,
        **proportions,
    )


FLAT_POINT_SET_SCREW = _set_screw(
    "flat_point_set_screw", "Flat Point Set Screw", point_shape_t.FLAT, 0.65
)
CONE_POINT_SET_SCREW = _set_screw(
    "cone_point_set_screw", "Cone Point Set Screw", point_shape_t.CONE, 0.2
)
DOG_POINT_SET_SCREW = _set_screw(
    "dog_point_set_screw", "Dog Point Set Screw", point_shape_t.DOG, 0.65, 0.5
)
CUP_POINT_SET_SCREW = _set_screw(
    "cup_point_set_screw", "Cup Point Set Screw", point_shape_t.CUP, 0.5
)


class nut_proportion_t(Enum):
    """Nut height relative to the thread: ISO style 1, style 2, thin (style 0)."""

    REGULAR = "regular"
    HIGH = "high"
    THIN = "thin"


class locking_t(Enum):
    NONE = "none"
    NYLON_INSERT = "nylon_insert"  # prevailing torque, non-metallic insert


@dataclass(frozen=True, slots=True)
class nut_form_t:
    """What a nut *is*: proportion, locking element and applicable overrides.

    ``nut_height`` is always the overall height (m for a plain nut, h for a
    nut with an insert collar). Drawing-only proportions are of d.
    """

    subtype: str
    designation: str
    proportion: nut_proportion_t
    locking: locking_t
    overrides: frozenset[str]
    illustrative: Mapping[str, float]

    @property
    def property_family(self) -> property_family_t:
        if self.proportion is nut_proportion_t.THIN:
            return property_family_t.THIN_NUT
        return property_family_t.NUT


def _nut(
    subtype: str,
    designation: str,
    proportion: nut_proportion_t,
    locking: locking_t,
    nut_height: float,
) -> nut_form_t:
    overrides: tuple[str, ...] = ("across_flats", "nut_height")
    if locking is locking_t.NYLON_INSERT:
        overrides += ("insert_height",)
    illustrative = {"across_flats": 1.6, "nut_height": nut_height}
    return nut_form_t(
        subtype,
        designation,
        proportion,
        locking,
        frozenset(overrides),
        MappingProxyType(illustrative),
    )


HEX_NUT = _nut("hex_nut", "Hex Nut", nut_proportion_t.REGULAR, locking_t.NONE, 0.85)
HIGH_HEX_NUT = _nut(
    "high_hex_nut", "High Hex Nut", nut_proportion_t.HIGH, locking_t.NONE, 0.95
)
THIN_HEX_NUT = _nut(
    "thin_hex_nut", "Thin Hex Nut", nut_proportion_t.THIN, locking_t.NONE, 0.5
)
NYLON_INSERT_LOCK_NUT = _nut(
    "nylon_insert_lock_nut",
    "Nylon Insert Lock Nut",
    nut_proportion_t.REGULAR,
    locking_t.NYLON_INSERT,
    1.3,
)
THIN_NYLON_INSERT_LOCK_NUT = _nut(
    "thin_nylon_insert_lock_nut",
    "Thin Nylon Insert Lock Nut",
    nut_proportion_t.THIN,
    locking_t.NYLON_INSERT,
    1.0,
)


class washer_series_t(Enum):
    """ISO 7089 normal, ISO 7092 small and ISO 7093-1 large outside diameter."""

    NORMAL = "normal"
    SMALL = "small"
    LARGE = "large"


class washer_edge_t(Enum):
    PLAIN = "plain"
    CHAMFERED = "chamfered"  # outside diameter chamfer on one face (ISO 7090)


@dataclass(frozen=True, slots=True)
class washer_form_t:
    """What a plain washer *is*: series proportion and edge treatment.

    A washer has no thread. Its nominal size names the compatible fastener
    and is independent of the actual hole. Drawing-only proportions are of
    that nominal size.
    """

    subtype: str
    designation: str
    series: washer_series_t
    edge: washer_edge_t
    overrides: frozenset[str]
    illustrative: Mapping[str, float]


def _washer(
    subtype: str,
    designation: str,
    series: washer_series_t,
    edge: washer_edge_t,
    outer_diameter: float,
    thickness: float,
) -> washer_form_t:
    return washer_form_t(
        subtype,
        designation,
        series,
        edge,
        frozenset(("inner_diameter", "outer_diameter", "thickness")),
        MappingProxyType(
            {
                "inner_diameter": 1.1,
                "outer_diameter": outer_diameter,
                "thickness": thickness,
            }
        ),
    )


PLAIN_WASHER = _washer(
    "plain_washer",
    "Plain Washer",
    washer_series_t.NORMAL,
    washer_edge_t.PLAIN,
    2.0,
    0.2,
)
CHAMFERED_PLAIN_WASHER = _washer(
    "chamfered_plain_washer",
    "Chamfered Plain Washer",
    washer_series_t.NORMAL,
    washer_edge_t.CHAMFERED,
    2.0,
    0.2,
)
SMALL_SERIES_PLAIN_WASHER = _washer(
    "small_series_plain_washer",
    "Small Series Plain Washer",
    washer_series_t.SMALL,
    washer_edge_t.PLAIN,
    1.75,
    0.2,
)
LARGE_SERIES_PLAIN_WASHER = _washer(
    "large_series_plain_washer",
    "Large Series Plain Washer",
    washer_series_t.LARGE,
    washer_edge_t.PLAIN,
    3.0,
    0.25,
)

FORMS: Mapping[str, component_form_t | nut_form_t | washer_form_t] = MappingProxyType(
    {
        form.subtype: form
        for form in (
            SOCKET_CAP_SCREW,
            BUTTON_HEAD_SCREW,
            FLANGED_BUTTON_HEAD_SCREW,
            COUNTERSUNK_SCREW,
            HEX_BOLT,
            HEX_SCREW,
            FLAT_POINT_SET_SCREW,
            CONE_POINT_SET_SCREW,
            DOG_POINT_SET_SCREW,
            CUP_POINT_SET_SCREW,
            HEX_NUT,
            HIGH_HEX_NUT,
            THIN_HEX_NUT,
            NYLON_INSERT_LOCK_NUT,
            THIN_NYLON_INSERT_LOCK_NUT,
            PLAIN_WASHER,
            CHAMFERED_PLAIN_WASHER,
            SMALL_SERIES_PLAIN_WASHER,
            LARGE_SERIES_PLAIN_WASHER,
        )
    }
)
