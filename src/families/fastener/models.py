"""Typed fastener specification decoded at the configuration boundary."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from src.mechanical.appearance import finish_t, material_t
from src.mechanical.forms import (
    FORMS,
    component_form_t,
    nut_form_t,
    property_family_t,
    washer_form_t,
)
from src.mechanical.nuts import nut_geometry_t
from src.mechanical.resolution import screw_geometry_t
from src.mechanical.standards import product_standard_t
from src.mechanical.washers import washer_geometry_t


class fastener_subtype_t(Enum):
    SOCKET_CAP_SCREW = "socket_cap_screw"
    BUTTON_HEAD_SCREW = "button_head_screw"
    FLANGED_BUTTON_HEAD_SCREW = "flanged_button_head_screw"
    COUNTERSUNK_SCREW = "countersunk_screw"
    HEX_BOLT = "hex_bolt"
    HEX_SCREW = "hex_screw"
    FLAT_POINT_SET_SCREW = "flat_point_set_screw"
    CONE_POINT_SET_SCREW = "cone_point_set_screw"
    DOG_POINT_SET_SCREW = "dog_point_set_screw"
    CUP_POINT_SET_SCREW = "cup_point_set_screw"
    HEX_NUT = "hex_nut"
    HIGH_HEX_NUT = "high_hex_nut"
    THIN_HEX_NUT = "thin_hex_nut"
    NYLON_INSERT_LOCK_NUT = "nylon_insert_lock_nut"
    THIN_NYLON_INSERT_LOCK_NUT = "thin_nylon_insert_lock_nut"
    PLAIN_WASHER = "plain_washer"
    CHAMFERED_PLAIN_WASHER = "chamfered_plain_washer"
    SMALL_SERIES_PLAIN_WASHER = "small_series_plain_washer"
    LARGE_SERIES_PLAIN_WASHER = "large_series_plain_washer"

    @property
    def form(self) -> component_form_t | nut_form_t | washer_form_t:
        return FORMS[self.value]

    @property
    def is_nut(self) -> bool:
        return isinstance(self.form, nut_form_t)

    @property
    def is_washer(self) -> bool:
        return isinstance(self.form, washer_form_t)

    @property
    def designation(self) -> str:
        return self.form.designation


class property_class_t(Enum):
    """Property classes, in separate systems (``property_family_t``).

    Tensile classes (ISO 898-1 steel, ISO 3506-1 stainless) apply to headed
    screws and bolts. Hardness classes (ISO 898-5 steel, ISO 3506-3 stainless)
    apply to set screws, which are not under tensile stress. Nut classes
    (ISO 898-2 steel, ISO 3506-2 stainless) state proof-load stress; thin nuts
    take the reduced-loadability classes (04, 05; A2-025 ...). The systems are
    never interchanged; a designation such as A2-70 exists in both ISO 3506-1
    and ISO 3506-2 and is accepted in each for its own part type.
    """

    C8_8 = "8.8"
    C10_9 = "10.9"
    C12_9 = "12.9"
    A2_70 = "A2-70"
    A2_80 = "A2-80"
    A4_70 = "A4-70"
    A4_80 = "A4-80"
    H45 = "45H"
    A1_12H = "A1-12H"
    A2_21H = "A2-21H"
    A3_21H = "A3-21H"
    A4_21H = "A4-21H"
    A5_21H = "A5-21H"
    N5 = "5"
    N6 = "6"
    N8 = "8"
    N10 = "10"
    N12 = "12"
    A2_50 = "A2-50"
    A4_50 = "A4-50"
    N04 = "04"
    N05 = "05"
    A2_025 = "A2-025"
    A2_035 = "A2-035"
    A4_025 = "A4-025"
    A4_035 = "A4-035"
    A4_040 = "A4-040"


class hardness_class_t(Enum):
    """Washer Vickers hardness classes (ISO 7089, 7090, 7092, 7093-1 Table 3).

    200 HV (200 to 300 HV) and 300 HV (hardened and tempered steel, 300 to
    370 HV). Distinct from the property classes of screws, set screws and
    nuts and from inch strength grades.
    """

    HV200 = "200 HV"
    HV300 = "300 HV"


_STEEL = frozenset({material_t.STEEL, material_t.ALLOY_STEEL})
# Generic washer rule, independent of any product standard: a Vickers class
# states a measured hardness range of a metallic washer. 200 HV is
# documented for steel and for austenitic stainless A2 and A4 (ISO 7089 and
# related Table 3); 300 HV names hardened and tempered steel. Brass is not
# documented in either range and nylon is not metallic, so both are
# rejected. A selected standard's own table (``hardness_materials`` on its
# profile) is checked in addition. Hardness is never inferred.
HARDNESS_MATERIALS: dict[hardness_class_t, frozenset[material_t]] = {
    hardness_class_t.HV200: _STEEL | {material_t.STAINLESS_A2, material_t.STAINLESS_A4},
    hardness_class_t.HV300: _STEEL,
}


class inch_grade_t(Enum):
    """Inch strength grades, a separate system from ISO property classes.

    SAE J429 grades apply to inch hexagon bolts and screws, SAE J995 grades
    to inch hex nuts. They require a Unified thread and are never equated with ISO
    classes of similar number (J995 Grade 5 is not ISO 898-2 class 5). No
    grade is inferred from a thread. B18.16.6 grades require a registered
    nylon insert locknut profile.
    """

    J429_2 = "SAE J429 Grade 2"
    J429_5 = "SAE J429 Grade 5"
    J429_8 = "SAE J429 Grade 8"
    J995_2 = "SAE J995 Grade 2"
    J995_5 = "SAE J995 Grade 5"
    J995_8 = "SAE J995 Grade 8"
    N2 = "ASME B18.16.6 Grade N2"
    N5 = "ASME B18.16.6 Grade N5"
    N8 = "ASME B18.16.6 Grade N8"

    @property
    def text(self) -> str:
        """Printed form, ``Grade 5``; the system follows from the part type."""
        return self.value.split(" ", 2)[2]


# Per subtype: J429 grades are hexagon bolt and screw grades (inch socket
# screws are ASTM A574/F835 parts), J995 grades plain hex nut grades (insert
# nuts are graded within ASME B18.16.6). Other forms take none yet.
_J429 = frozenset({inch_grade_t.J429_2, inch_grade_t.J429_5, inch_grade_t.J429_8})
_J995 = frozenset({inch_grade_t.J995_2, inch_grade_t.J995_5, inch_grade_t.J995_8})
INCH_GRADES: dict[str, frozenset[inch_grade_t]] = {
    "hex_bolt": _J429,
    "hex_screw": _J429,
    "hex_nut": _J995,
}


@dataclass(frozen=True, slots=True)
class grade_scope_t:
    """Nominal diameter range a grade is defined for (SAE J429 sizes to
    1 1/2 in; J995 sizes 1/4 to 1 1/2 in, excluding machine screw nuts), and
    for J429 Grade 2 the 6 in length limit up to 3/4 in diameter."""

    text: str
    minimum_mm: Decimal
    maximum_mm: Decimal
    short_length_mm: Decimal | None = None
    short_diameter_mm: Decimal = Decimal(0)
    short_length_text: str = ""


_MM = Decimal("25.4")
_SIZE_RANGE = "nominal sizes 1/4 to 1 1/2 in (no numbered sizes)"
_QUARTER, _THREE_HALVES = Decimal("0.25") * _MM, Decimal("1.5") * _MM
# SAE J429: Grade 2 (1/4 to 3/4 in) is defined for bolts and screws up to 6 in
# long; longer parts fall under Grade 1 (J429 Jan 1999 Table 1 note; the
# current J429 revision's table was not obtained).
GRADE_SCOPES: dict[inch_grade_t, grade_scope_t] = {
    inch_grade_t.J429_2: grade_scope_t(
        _SIZE_RANGE,
        _QUARTER,
        _THREE_HALVES,
        Decimal(6) * _MM,
        Decimal("0.75") * _MM,
        "6 in",
    ),
    inch_grade_t.J429_5: grade_scope_t(_SIZE_RANGE, _QUARTER, _THREE_HALVES),
    inch_grade_t.J429_8: grade_scope_t(_SIZE_RANGE, _QUARTER, _THREE_HALVES),
    inch_grade_t.J995_2: grade_scope_t(_SIZE_RANGE, _QUARTER, _THREE_HALVES),
    inch_grade_t.J995_5: grade_scope_t(_SIZE_RANGE, _QUARTER, _THREE_HALVES),
    inch_grade_t.J995_8: grade_scope_t(_SIZE_RANGE, _QUARTER, _THREE_HALVES),
}
# The grades describe steel; "steel" is the only unambiguous
# inference (D8), as for ISO 898-1 classes.
INCH_GRADE_MATERIALS = _STEEL


TENSILE_CLASSES = frozenset(
    {
        property_class_t.C8_8,
        property_class_t.C10_9,
        property_class_t.C12_9,
        property_class_t.A2_70,
        property_class_t.A2_80,
        property_class_t.A4_70,
        property_class_t.A4_80,
    }
)
# ISO 898-5 lists 14H, 22H, 33H and 45H, but not 14H-33H for hexagon socket
# set screws; ISO 4026-4029 Table 2 lists 45H (steel) and these stainless
# classes (ISO 3506-3). Groups A1, A3 and A5 are not in the material catalogue.
_C = property_class_t
HARDNESS_CLASSES = frozenset(
    {_C.H45, _C.A1_12H, _C.A2_21H, _C.A3_21H, _C.A4_21H, _C.A5_21H}
)
# ISO 898-2:2022 regular and high nut classes (9 deleted) and ISO 3506-2:2020
# stainless 50/70/80; thin nuts 04/05 and 025/035/040 (leading zero: m < 0.8D).
# Duplex grades D4/D6 are not modelled materials and are not accepted.
NUT_CLASSES = frozenset(
    {_C.N5, _C.N6, _C.N8, _C.N10, _C.N12, _C.A2_50, _C.A2_70, _C.A2_80}
    | {_C.A4_50, _C.A4_70, _C.A4_80}
)
THIN_NUT_CLASSES = frozenset(
    {_C.N04, _C.N05, _C.A2_025, _C.A2_035, _C.A4_025, _C.A4_035, _C.A4_040}
)
CLASSES: dict[property_family_t, frozenset[property_class_t]] = {
    property_family_t.TENSILE: TENSILE_CLASSES,
    property_family_t.HARDNESS: HARDNESS_CLASSES,
    property_family_t.NUT: NUT_CLASSES,
    property_family_t.THIN_NUT: THIN_NUT_CLASSES,
}


COMPATIBLE_MATERIALS: dict[property_class_t, frozenset[material_t]] = {
    property_class_t.C8_8: _STEEL,
    property_class_t.C10_9: _STEEL,
    property_class_t.C12_9: _STEEL,
    property_class_t.A2_70: frozenset({material_t.STAINLESS_A2}),
    property_class_t.A2_80: frozenset({material_t.STAINLESS_A2}),
    property_class_t.A4_70: frozenset({material_t.STAINLESS_A4}),
    property_class_t.A4_80: frozenset({material_t.STAINLESS_A4}),
    property_class_t.H45: _STEEL,
    property_class_t.A2_21H: frozenset({material_t.STAINLESS_A2}),
    property_class_t.A4_21H: frozenset({material_t.STAINLESS_A4}),
    # Stainless groups A1, A3 and A5 are not modelled materials: no material
    # can be stated alongside these classes, and none is inferred.
    property_class_t.A1_12H: frozenset(),
    property_class_t.A3_21H: frozenset(),
    property_class_t.A5_21H: frozenset(),
    **{item: _STEEL for item in (_C.N5, _C.N6, _C.N8, _C.N10, _C.N12)},
    **{item: _STEEL for item in (_C.N04, _C.N05)},
    **{
        item: frozenset({material_t.STAINLESS_A2})
        for item in (_C.A2_50, _C.A2_025, _C.A2_035)
    },
    **{
        item: frozenset({material_t.STAINLESS_A4})
        for item in (_C.A4_50, _C.A4_025, _C.A4_035, _C.A4_040)
    },
}
# Unambiguous inference only (D8): a stainless class names its steel group;
# ISO 898-1 classes cover carbon and alloy steels, which infers only "steel".
INFERRED_MATERIAL: dict[property_class_t, material_t] = {
    property_class_t.C8_8: material_t.STEEL,
    property_class_t.C10_9: material_t.STEEL,
    property_class_t.C12_9: material_t.STEEL,
    property_class_t.A2_70: material_t.STAINLESS_A2,
    property_class_t.A2_80: material_t.STAINLESS_A2,
    property_class_t.A4_70: material_t.STAINLESS_A4,
    property_class_t.A4_80: material_t.STAINLESS_A4,
    property_class_t.H45: material_t.STEEL,
    property_class_t.A2_21H: material_t.STAINLESS_A2,
    property_class_t.A4_21H: material_t.STAINLESS_A4,
    **{
        item: material_t.STEEL
        for item in (_C.N5, _C.N6, _C.N8, _C.N10, _C.N12, _C.N04, _C.N05)
    },
    **{item: material_t.STAINLESS_A2 for item in (_C.A2_50, _C.A2_025, _C.A2_035)},
    **{
        item: material_t.STAINLESS_A4
        for item in (_C.A4_50, _C.A4_025, _C.A4_035, _C.A4_040)
    },
}


@dataclass(frozen=True, slots=True)
class fastener_spec_t:
    """``geometry`` is resolved once at decode and reused (immutable): a
    screw, nut or washer geometry by subtype. ``hardness`` is a washer's
    Vickers class; screws and nuts use ``property_class`` (ISO metric) or
    ``grade`` (inch)."""

    subtype: fastener_subtype_t
    geometry: screw_geometry_t | nut_geometry_t | washer_geometry_t
    property_class: property_class_t | None = None
    grade: inch_grade_t | None = None
    material: material_t | None = None
    material_inferred: bool = False
    hardness: hardness_class_t | None = None
    finish: finish_t | None = None
    manufacturer: str | None = None
    supplier: str | None = None
    supplier_part_number: str | None = None

    @property
    def screw(self) -> screw_geometry_t:
        """The geometry of a screw subtype; ``TypeError`` for a nut."""
        if not isinstance(self.geometry, screw_geometry_t):
            raise TypeError(f"{self.subtype.value} is not a screw")
        return self.geometry

    @property
    def nut(self) -> nut_geometry_t:
        """The geometry of a nut subtype; ``TypeError`` for a screw."""
        if not isinstance(self.geometry, nut_geometry_t):
            raise TypeError(f"{self.subtype.value} is not a nut")
        return self.geometry

    @property
    def washer(self) -> washer_geometry_t:
        """The geometry of a washer subtype; ``TypeError`` otherwise."""
        if not isinstance(self.geometry, washer_geometry_t):
            raise TypeError(f"{self.subtype.value} is not a washer")
        return self.geometry

    @property
    def standard(self) -> product_standard_t | None:
        """The one selected standard; held by the resolved geometry."""
        return self.geometry.standard
