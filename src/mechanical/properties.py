"""Supported mechanical classifications and generic applicability."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from src.core.units import MM_PER_INCH

from src.mechanical.forms import property_family_t


class material_t(Enum):
    STEEL = "steel"
    ALLOY_STEEL = "alloy_steel"
    STAINLESS_A2 = "stainless_a2"
    STAINLESS_A4 = "stainless_a4"
    BRASS = "brass"
    NYLON = "nylon"


class finish_t(Enum):
    PLAIN = "plain"
    BLACK_OXIDE = "black_oxide"
    ZINC_PLATED = "zinc_plated"
    ZINC_CLEAR = "zinc_clear"
    ZINC_YELLOW = "zinc_yellow"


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
J429_GRADES = frozenset({inch_grade_t.J429_2, inch_grade_t.J429_5, inch_grade_t.J429_8})
J995_GRADES = frozenset({inch_grade_t.J995_2, inch_grade_t.J995_5, inch_grade_t.J995_8})
INCH_GRADES: dict[str, frozenset[inch_grade_t]] = {
    "hex_bolt": J429_GRADES,
    "hex_screw": J429_GRADES,
    "hex_nut": J995_GRADES,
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


_SIZE_RANGE = "nominal sizes 1/4 to 1 1/2 in (no numbered sizes)"
_QUARTER, _THREE_HALVES = Decimal("0.25") * MM_PER_INCH, Decimal("1.5") * MM_PER_INCH
# SAE J429: Grade 2 (1/4 to 3/4 in) is defined for bolts and screws up to 6 in
# long; longer parts fall under Grade 1 (J429 Jan 1999 Table 1 note; the
# current J429 revision's table was not obtained).
GRADE_SCOPES: dict[inch_grade_t, grade_scope_t] = {
    inch_grade_t.J429_2: grade_scope_t(
        _SIZE_RANGE,
        _QUARTER,
        _THREE_HALVES,
        Decimal(6) * MM_PER_INCH,
        Decimal("0.75") * MM_PER_INCH,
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
# The compatibility table has either one named stainless group, an
# unambiguous generic steel designation, or no modelled material.
INFERRED_MATERIAL = {
    classification: material_t.STEEL if materials == _STEEL else next(iter(materials))
    for classification, materials in COMPATIBLE_MATERIALS.items()
    if materials
}
