"""Typed records of product standards (docs/mechanical-fasteners.md §5.2, §18).

Split from ``standards.py`` so that more than one table module (ISO in
``standards.py``, ASME in ``asme.py``) can define profiles with the same
declarative records.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Mapping

from src.mechanical.properties import material_t
from src.mechanical.forms import (
    component_form_t,
    head_shape_t,
    nut_form_t,
    washer_form_t,
)
from src.mechanical.sources import dimension_meaning_t, dimensional_source_t
from src.mechanical.properties import inch_grade_t
from src.mechanical.threads import (
    nominal_size_t,
    thread_class_t,
    thread_family_t,
    thread_form_t,
    thread_series_t,
)


class thread_rule_t(Enum):
    """How a standard defines thread coverage, replacing the form's own
    full/partial definition (the ISO hex bolt and hex screw distinction does
    not exist in ASME B18.2.1).

    ``TABLE_LT``: a minimum thread length LT and maximum total thread length
    LTT per size (B18.3 socket head cap and flat head screws): a screw no
    longer than LT is threaded full length, none longer than LTT may be.
    ``BUTTON``: threads run to within two pitches of the head up to a
    tabulated length; a longer screw has a complete thread of at least
    2D + 0.50 in (B18.3 button head).
    ``HEX_LT``: LT = 2D + 1/4 in (L up to 6 in) or 2D + 1/2 in (longer), a
    reference value used to seed the drawing (B18.2.1).
    ``ISO_CAP``: ISO 4762 preferred-length illustration, yielding to explicit coverage.
    """

    TABLE_LT = "table_lt"
    BUTTON = "button"
    HEX_LT = "hex_lt"
    ISO_CAP = "iso_cap"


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
class headed_dimension_row_t:
    """One diameter's tabulated dimensions for a headed screw or bolt.

    ``across_corners`` (e) is recorded for provenance only: the drawing uses
    the regular-hexagon value calculated from s, which a minimum e does not
    constrain upward.
    """

    head_height: standard_dimension_t  # k
    head_diameter: standard_dimension_t | None = None  # dk
    socket_size: standard_dimension_t | None = None  # s, hexagon socket
    socket_depth: standard_dimension_t | None = None  # t
    thread_length: standard_dimension_t | None = None  # b, reference
    flange_diameter: standard_dimension_t | None = None  # dc
    flange_thickness: standard_dimension_t | None = None  # c
    across_flats: standard_dimension_t | None = None  # s, external hexagon
    across_corners: standard_dimension_t | None = None  # e
    # ASME B18.3 / B18.2.1 thread coverage (``thread_rule_t``). LT is the
    # minimum thread length (B18.3) or the reference LT for a length up to 6 in
    # (B18.2.1, ``thread_length``); ``thread_length_long`` is the B18.2.1 LT for
    # lengths over 6 in; LTT the maximum total thread length;
    # ``full_thread_length`` the longest button head screw threaded to within
    # two pitches of the head.
    thread_length_min: standard_dimension_t | None = None
    grip_table_end: standard_dimension_t | None = None
    thread_length_max: standard_dimension_t | None = None
    thread_length_long: standard_dimension_t | None = None
    full_thread_length: standard_dimension_t | None = None
    first_partial_length: standard_dimension_t | None = None  # ISO 4762
    # ISO 4014 reference b for l > 200 mm; thread_length_long is the middle band.
    thread_length_over_200: standard_dimension_t | None = None


@dataclass(frozen=True, slots=True)
class set_screw_dimension_row_t:
    """Socket and point dimensions for a screw without a head."""

    socket_size: standard_dimension_t
    socket_depth: standard_dimension_t
    point_diameter: standard_dimension_t | None = None
    # ISO dog length z has two references selected by nominal length.
    point_length: standard_dimension_t | None = None
    point_length_short: standard_dimension_t | None = None
    # ASME set screws: the dog length Q minimum (``point_length`` is the
    # maximum); the shortest nominal length B to which the tabulated key
    # engagement applies; the nominal length Y from which a cone point is 90
    # degrees rather than the short-screw angle.
    point_length_min: standard_dimension_t | None = None
    socket_depth_min_length: standard_dimension_t | None = None
    cone_angle_length: standard_dimension_t | None = None
    socket_depth_long: standard_dimension_t | None = None
    point_length_short_max: standard_dimension_t | None = None
    point_length_long_max: standard_dimension_t | None = None


@dataclass(frozen=True, slots=True)
class nut_dimension_row_t:
    """External hex dimensions, overall height (m or h), and bearing face dw."""

    across_flats: standard_dimension_t
    nut_height: standard_dimension_t
    across_corners: standard_dimension_t | None = None
    across_flats_min: standard_dimension_t | None = None
    across_flats_max: standard_dimension_t | None = None
    nut_height_min: standard_dimension_t | None = None
    bearing_diameter: standard_dimension_t | None = None
    hex_body_height_min: standard_dimension_t | None = None  # m below insert collar
    wrenching_height_min: standard_dimension_t | None = (
        None  # m_w, full wrench engagement
    )


@dataclass(frozen=True, slots=True)
class washer_dimension_row_t:
    """Nominal bore, outside diameter and thickness, with separate limits."""

    inner_diameter: standard_dimension_t
    outer_diameter: standard_dimension_t
    thickness: standard_dimension_t
    inner_diameter_min: standard_dimension_t | None = None
    inner_diameter_max: standard_dimension_t | None = None
    outer_diameter_max: standard_dimension_t | None = None
    outer_diameter_min: standard_dimension_t | None = None
    thickness_max: standard_dimension_t | None = None
    thickness_min: standard_dimension_t | None = None


screw_dimension_row_t = headed_dimension_row_t | set_screw_dimension_row_t
dimension_row_t = screw_dimension_row_t | nut_dimension_row_t | washer_dimension_row_t


def dimension_row_type(
    form: component_form_t | nut_form_t | washer_form_t,
) -> type[dimension_row_t]:
    if isinstance(form, nut_form_t):
        return nut_dimension_row_t
    if isinstance(form, washer_form_t):
        return washer_dimension_row_t
    if form.head is head_shape_t.HEADLESS:
        return set_screw_dimension_row_t
    return headed_dimension_row_t


@dataclass(frozen=True, slots=True)
class set_screw_length_cases_t:
    """Nominal lengths in the shaded and longer populated Table 1 cells."""

    shaded: frozenset[Decimal]
    longer: frozenset[Decimal]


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
    thread_form: thread_form_t | None = None
    thread_class: thread_class_t | None = None
    thread_class_default: bool = False
    thread_source: dimensional_source_t | None = None
    style: str | None = None
    # The selected style can restrict generic grades or register its own
    # grades. An empty set explicitly disallows grades for the style.
    grades: frozenset[inch_grade_t] | None = None
    # Countersunk head included angle (ISO 10642 90°, ASME B18.3 82°).
    head_angle_deg: float | None = None
    # Cone point included angles (from the length Y, shorter than Y).
    cone_angles: tuple[float, float] | None = None
    thread_rule: thread_rule_t | None = None
    set_screw_length_cases: Mapping[nominal_size_t, set_screw_length_cases_t] | None = (
        None
    )
    # Drawing allowance above the hex reference length, in coarse pitches.
    hex_grip_allowance_pitches: float = 0.0
    # Printable product name when the standard names the product differently
    # from the form (ASME B18.2.1 "Hex Cap Screw").
    title: str | None = None
    # Sizes the standard does not cover, named in the rejection.
    scope_note: str | None = None

    def __post_init__(self) -> None:
        row_type = dimension_row_type(self.form)
        if any(not isinstance(row, row_type) for row in self.rows.values()):
            raise ValueError(f"{self.profile_id} requires {row_type.__name__} rows")
        if self.thread_rule is not None and row_type is not headed_dimension_row_t:
            raise ValueError("thread coverage rules require a headed screw profile")
        if (
            self.hex_grip_allowance_pitches
            and self.thread_rule is not thread_rule_t.HEX_LT
        ):
            raise ValueError("hex grip allowance requires the hex thread rule")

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
