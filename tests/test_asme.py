"""ASME B18.3 socket screws and B18.2.1 hex bolts and cap screws (WP-05e.2)."""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any

import pytest

from src.core.errors import config_error_t
from src.config.models import decode_schema_v1
from src.mechanical.properties import GRADE_SCOPES, inch_grade_t
from src.mechanical.asme import ASME_STANDARDS, UNREGISTERED_EDITIONS, inches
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
)
from src.mechanical.resolution import provenance_t, thread_coverage_t
from src.mechanical.sources import dimension_meaning_t
from src.mechanical.standards import PRODUCT_STANDARDS, resolve_standard
from src.mechanical.threads import (
    thread_family_t,
    unified_size,
)
from src.planning.preflight import preflight_job

INCH = 25.4
EXAMPLE = "config/examples/fasteners_asme.json"


def _label(subtype: str, **spec: Any):
    job = {"schema_version": 1, "title": "t", "layout": "AVERY_L7144"}
    label = {"kind": "fastener", "subtype": subtype, "spec": spec}
    return decode_schema_v1({**job, "labels": [label]}).labels[0]


def _screw(subtype: str, **spec: Any):
    return _label(subtype, **spec).spec.screw


def _rejects(subtype: str, match: str, **spec: Any) -> None:
    with pytest.raises(config_error_t) as error:
        _label(subtype, **spec)
    assert match in str(error.value.detail)


def _asme(**extra: Any) -> dict[str, Any]:
    return {"standard": {"id": "ASME B18.3"}, **extra}


# Registration -----------------------------------------------------------------

ALL_SIZES = ["#0", "#1", "#2", "#3", "#4", "#5", "#6", "#8", "#10"]
FRACTIONS = ["1/4", "5/16", "3/8", "7/16", "1/2"]
COVERAGE = {
    SOCKET_CAP_SCREW.subtype: ALL_SIZES + FRACTIONS,  # #12 single-source
    COUNTERSUNK_SCREW.subtype: ALL_SIZES + FRACTIONS,
    BUTTON_HEAD_SCREW.subtype: ALL_SIZES
    + ["1/4", "5/16", "3/8", "1/2"],  # no #12, 7/16
    FLAT_POINT_SET_SCREW.subtype: ALL_SIZES + FRACTIONS,  # #12 not listed
    CONE_POINT_SET_SCREW.subtype: ALL_SIZES + FRACTIONS,
    DOG_POINT_SET_SCREW.subtype: ALL_SIZES + FRACTIONS,
    CUP_POINT_SET_SCREW.subtype: ALL_SIZES + FRACTIONS,
    HEX_BOLT.subtype: FRACTIONS,  # no numbered sizes
    HEX_SCREW.subtype: FRACTIONS,
}


def test_asme_standards_cover_exactly_the_requested_forms_once():
    assert set(ASME_STANDARDS) == {"ASME B18.3", "ASME B18.2.1"}
    forms = [item.profile.form for item in ASME_STANDARDS["ASME B18.3"]] + [
        item.profile.form for item in ASME_STANDARDS["ASME B18.2.1"]
    ]
    assert sorted(f.subtype for f in forms) == sorted(COVERAGE)
    for key in ("ASME B18.3", "ASME B18.2.1"):
        assert PRODUCT_STANDARDS[key] is ASME_STANDARDS[key]


FORMS = (
    SOCKET_CAP_SCREW,
    COUNTERSUNK_SCREW,
    BUTTON_HEAD_SCREW,
    FLAT_POINT_SET_SCREW,
    CONE_POINT_SET_SCREW,
    DOG_POINT_SET_SCREW,
    CUP_POINT_SET_SCREW,
    HEX_BOLT,
    HEX_SCREW,
)


@pytest.mark.parametrize("form", FORMS, ids=lambda form: form.subtype)
def test_rows_are_exactly_the_corroborated_sizes(form):
    standard_id = "ASME B18.2.1" if form in (HEX_BOLT, HEX_SCREW) else "ASME B18.3"
    standard = resolve_standard(standard_id, None, form)
    assert standard.profile.form is form
    assert standard.profile.thread_family is thread_family_t.UNIFIED
    assert set(standard.profile.rows) == {
        unified_size(n) for n in COVERAGE[form.subtype]
    }


def test_every_dimension_has_source_meaning_and_exact_millimetres():
    for editions in ASME_STANDARDS.values():
        for standard in editions:
            for row in standard.profile.rows.values():
                for name in row.__slots__:
                    item = getattr(row, name)
                    if item is None:
                        continue
                    assert item.source.citation and item.source.limitation
                    assert isinstance(item.meaning, dimension_meaning_t)
                    # Inches convert exactly: the mm value is a whole number
                    # of micro-inches times 25.4.
                    assert (item.value_mm / Decimal("25.4")) * 10**6 % 1 == 0


def test_editions_registered_are_those_the_evidence_supports():
    assert {s.identity.edition for s in ASME_STANDARDS["ASME B18.3"]} == {"2012"}
    assert {s.identity.edition for s in ASME_STANDARDS["ASME B18.2.1"]} == {"2010"}
    _rejects(
        "socket_cap_screw",
        "'2026' is not registered (2012); 2026 exists but",
        thread="1/4-20 UNRC",
        length="1 in",
        standard={"id": "ASME B18.3", "edition": "2026"},
    )
    _rejects(
        "hex_bolt",
        "exists but current edition",
        thread="1/4-20 UNC",
        length="1 in",
        standard={"id": "ASME B18.2.1", "edition": "2012"},
    )
    assert set(ASME_STANDARDS) <= set(UNREGISTERED_EDITIONS)
    ok = _screw(
        "socket_cap_screw",
        thread="1/4-20 UNRC",
        length="1 in",
        standard={"id": "ASME B18.3", "edition": "2012"},
    )
    assert ok.standard.identity.edition == "2012"


# Applicability ----------------------------------------------------------------


def test_standards_check_form_thread_family_and_size_scope():
    _rejects("hex_nut", "does not cover hex_nut", thread="1/4-20 UNC", **_asme())
    _rejects(
        "hex_bolt",
        "does not cover hex_bolt",
        thread="1/4-20 UNC",
        length="1 in",
        **_asme(),
    )
    _rejects(
        "socket_cap_screw",
        "specifies Unified inch sizes; M6 is ISO metric",
        thread="M6",
        length="12 mm",
        **_asme(),
    )
    _rejects(
        "socket_cap_screw",
        "no registered row for #12-24 UNC",
        thread="#12-24 UNC",
        length="1/2 in",
        **_asme(),
    )
    _rejects(
        "hex_bolt",
        "numbered sizes are outside its scope",
        thread="#10-24 UNC",
        length="1 in",
        standard={"id": "ASME B18.2.1"},
    )
    _rejects(
        "hex_screw",
        "ISO 4017 specifies ISO metric sizes",
        thread="1/4-20 UNC",
        length="1 in",
        standard={"id": "ISO 4017"},
    )


def test_asme_accepts_both_unified_series_and_rejects_property_classes():
    for thread in ("1/4-20 UNC", "1/4-28 UNF"):
        assert _screw("cup_point_set_screw", thread=thread, length="1/2 in", **_asme())
    _rejects(
        "socket_cap_screw",
        "ISO property class",
        thread="1/4-20 UNRC",
        length="1 in",
        property_class="12.9",
        **_asme(),
    )
    # Socket screw material specifications (ASTM A574, F835, F912) are not
    # modelled: no inch grade applies to socket screws.
    _rejects(
        "socket_cap_screw",
        "does not apply to a Socket Head Cap Screw",
        thread="1/4-20 UNRC",
        length="1 in",
        grade="SAE J429 Grade 8",
        **_asme(),
    )


@pytest.mark.parametrize(
    "subtype", ["socket_cap_screw", "button_head_screw", "countersunk_screw"]
)
def test_socket_heads_resolve_form_and_class_separately_from_input(subtype):
    base = {"length": "1 in", **_asme()}
    ordinary = _screw(subtype, thread="1/4-28 UNF", **base)
    explicit = _screw(subtype, thread="1/4-28 UNRF-3A", **base)
    assert ordinary.thread.pitch_text == "UNF"
    assert ordinary.effective_thread.pitch_text == "UNRF-3A"
    assert explicit.thread == explicit.effective_thread
    assert ordinary.external_minor_diameter.value_mm == pytest.approx(
        explicit.external_minor_diameter.value_mm
    )
    assert len(ordinary.external_minor_diameter.sources) == 2
    _rejects(subtype, "requires thread class 3A", thread="1/4-20 UNC-2A", **base)


@pytest.mark.parametrize(
    "subtype",
    [
        "flat_point_set_screw",
        "cone_point_set_screw",
        "dog_point_set_screw",
        "cup_point_set_screw",
    ],
)
def test_set_screws_enforce_their_own_b18_3_thread_rule(subtype):
    base = {"length": "1/2 in", **_asme()}
    screw = _screw(subtype, thread="1/4-20 UNC", **base)
    assert screw.thread.pitch_text == "UNC"
    assert screw.effective_thread.pitch_text == "UNC-3A"
    _rejects(subtype, "requires thread class 3A", thread="1/4-20 UNC-2A", **base)
    _rejects(subtype, "requires UNC or UNF", thread="1/4-20 UNRC-3A", **base)


# Dimensions -------------------------------------------------------------------


def _mm(inches_text: str) -> float:
    return float(inches(inches_text)) * INCH


def test_socket_cap_values_are_the_table_1_row():
    head = _screw("socket_cap_screw", thread="1/4-20 UNRC", length="1 in", **_asme())
    assert head.head.diameter.value_mm == pytest.approx(_mm(".375"))
    assert head.head.diameter.meaning is dimension_meaning_t.MAXIMUM
    assert head.head.height.value_mm == pytest.approx(_mm(".250"))
    assert head.drive.size.value_mm == pytest.approx(_mm("3/16"))
    assert head.drive.size.meaning is dimension_meaning_t.NOMINAL
    assert head.drive.depth.value_mm == pytest.approx(_mm(".120"))
    assert head.drive.depth.meaning is dimension_meaning_t.MINIMUM
    assert head.head.diameter.provenance is provenance_t.STANDARD_DERIVED
    assert head.head.diameter.sources[0].source_id == "asme-b18.3-2012-socket-heads"
    assert head.profile_id == "asme-b18.3-2012-socket-cap"


def test_head_limits_are_enforced_and_sizes_differ_from_iso():
    _rejects(
        "socket_cap_screw",
        "exceeds the standard maximum",
        thread="1/4-20 UNRC",
        length="1 in",
        dimensions={"head_diameter": "0.4 in"},
        **_asme(),
    )
    button = _screw("button_head_screw", thread="1/4-20 UNRC", length="1 in", **_asme())
    assert button.head.diameter.value_mm == pytest.approx(_mm(".437"))
    assert button.head.height.value_mm == pytest.approx(_mm(".132"))
    assert button.drive.size.value_mm == pytest.approx(_mm("5/32"))


@pytest.mark.parametrize("standard_id", ["ISO 10642", "ASME B18.3"])
def test_countersunk_angle_and_geometry_are_independent(standard_id):
    metric = standard_id == "ISO 10642"
    thread = "M6" if metric else "1/4-20 UNRC"
    length = "20 mm" if metric else "1 in"
    screw = _screw(
        "countersunk_screw", thread=thread, length=length, standard={"id": standard_id}
    )
    expected = 90.0 if metric else 82.0
    assert screw.head.included_angle_deg == expected
    # The tabulated A, H and D agree with the stated included angle: the head
    # cone from the shank diameter to A rises by H (A is the theoretical sharp
    # diameter, H a reference value).
    rise = (screw.head.diameter.value_mm - screw.major_diameter.value_mm) / 2.0
    assert rise / math.tan(math.radians(expected / 2.0)) == pytest.approx(
        screw.head.height.value_mm, rel=0.04
    )
    # Length is overall, including the head, for both.
    assert screw.length_convention.value == "overall"
    assert screw.shank_length_mm == pytest.approx(
        screw.length.value_mm - screw.head.height.value_mm
    )
    other = 82.0 if metric else 90.0
    assert (
        abs(
            math.tan(math.radians(expected / 2.0)) - math.tan(math.radians(other / 2.0))
        )
        > 0.05
    )


def test_flat_head_values_follow_the_stated_meanings():
    flat = _screw("countersunk_screw", thread="1/4-20 UNRC", length="1 in", **_asme())
    assert flat.head.diameter.value_mm == pytest.approx(_mm(".531"))  # sharp max
    assert flat.head.height.meaning is dimension_meaning_t.REFERENCE
    assert flat.head.height.value_mm == pytest.approx(_mm(".161"))
    generic = _screw("countersunk_screw", thread="1/4-20 UNC", length="1 in")
    assert generic.head.included_angle_deg is None
    # A reference H is not a limit: an explicit value is accepted.
    assert _screw(
        "countersunk_screw",
        thread="1/4-20 UNRC",
        length="1 in",
        dimensions={"head_height": "0.2 in"},
        **_asme(),
    )


# Set screws -------------------------------------------------------------------


def test_set_screw_points_follow_table_14():
    kwargs = {"thread": "1/4-20 UNC", "length": "1/2 in", **_asme()}
    cup = _screw("cup_point_set_screw", **kwargs)
    flat = _screw("flat_point_set_screw", **kwargs)
    assert cup.point.diameter.value_mm == pytest.approx(_mm(".132"))
    assert flat.point.diameter.value_mm == pytest.approx(_mm(".132"))
    assert cup.drive.size.value_mm == pytest.approx(_mm("1/8"))
    assert cup.drive.depth.value_mm == pytest.approx(_mm(".125"))
    dog = _screw("dog_point_set_screw", **kwargs)
    assert dog.point.diameter.value_mm == pytest.approx(_mm(".156"))
    assert dog.point.length.value_mm == pytest.approx(_mm(".067"))  # Q max
    assert dog.point.length.provenance is provenance_t.STANDARD_DERIVED
    cone = _screw("cone_point_set_screw", **kwargs)
    assert cone.point.diameter.value_mm == pytest.approx(0.1 * 0.25 * INCH)
    assert cone.point.diameter.meaning is dimension_meaning_t.MAXIMUM
    assert cup.coverage is thread_coverage_t.FULL and cup.coverage_inherent


def test_half_dog_accepts_shorter_points_that_fit():
    base = {"thread": "1/4-20 UNC", "length": "1/2 in", **_asme()}
    assert _screw(
        "dog_point_set_screw", dimensions={"point_length": ".060 in"}, **base
    ).point.length.value_mm == pytest.approx(_mm(".060"))
    _rejects(
        "dog_point_set_screw",
        "exceeds the standard maximum",
        dimensions={"point_length": ".070 in"},
        **base,
    )
    measured = _screw(
        "dog_point_set_screw", dimensions={"point_length": ".050 in"}, **base
    )
    assert measured.point.length.value_mm == pytest.approx(_mm(".050"))
    assert measured.point.length.provenance is provenance_t.EXPLICIT
    _rejects(
        "dog_point_set_screw",
        "must be shorter than the length",
        dimensions={"point_length": ".050 in"},
        **(base | {"length": ".08 in"}),
    )
    present = _label("dog_point_set_screw", **base)
    from src.families.fastener.presentation import present_fastener

    assert present_fastener(None, present.spec).secondary_text == (
        "ASME B18.3 Half Dog Point Set Screw"
    )


@pytest.mark.parametrize(
    ("length", "angle"), [("0.25 in", 118.0), ("0.3 in", 118.0), ("5/16 in", 90.0)]
)
def test_cone_angle_is_90_from_length_y_and_118_below_it(length, angle):
    point = _screw(
        "cone_point_set_screw", thread="1/4-20 UNC", length=length, **_asme()
    ).point
    assert point.included_angle_deg == angle  # Y = .31 in for 1/4


def test_iso_cone_rule_is_unchanged():
    point = _screw(
        "cone_point_set_screw",
        thread="M6",
        length="3 mm",
        standard={"id": "ISO 4027"},
    ).point
    assert point.included_angle_deg == 120.0


def test_key_engagement_applies_only_from_length_b():
    long = _screw(
        "cup_point_set_screw", thread="1/4-20 UNC", length="1/4 in", **_asme()
    )
    short = _screw(
        "cup_point_set_screw", thread="1/4-20 UNC", length="3/16 in", **_asme()
    )
    assert long.drive.depth.provenance is provenance_t.STANDARD_DERIVED  # B = .25
    assert short.drive.depth.provenance is provenance_t.ILLUSTRATIVE
    # Column B differs by point: cone 1/4 needs .31 in.
    cone = _screw(
        "cone_point_set_screw", thread="1/4-20 UNC", length="1/4 in", **_asme()
    )
    assert cone.drive.depth.provenance is provenance_t.ILLUSTRATIVE


# Thread coverage --------------------------------------------------------------


def test_socket_cap_drawing_cutoff_does_not_override_supplied_coverage():
    base = {"thread": "1/4-20 UNC", **_asme()}
    short = _screw("socket_cap_screw", length="1 in", **base)
    assert short.coverage is thread_coverage_t.FULL
    assert short.threaded_length.provenance is provenance_t.ILLUSTRATIVE
    long = _screw("socket_cap_screw", length="2 in", **base)
    assert long.coverage is thread_coverage_t.PARTIAL
    full = _screw("socket_cap_screw", length="2 in", thread_coverage="full", **base)
    assert full.coverage is thread_coverage_t.FULL
    measured = _screw(
        "socket_cap_screw", length="1 in", thread_length="0.97 in", **base
    )
    assert measured.coverage is thread_coverage_t.PARTIAL
    assert measured.threaded_length.provenance is provenance_t.EXPLICIT


@pytest.mark.parametrize(
    "subtype,first_long",
    [("socket_cap_screw", "5.125 in"), ("countersunk_screw", "5.375 in")],
)
def test_socket_lt_minimum_beyond_grip_table(subtype, first_long):
    _rejects(
        subtype,
        "below the ASME B18.3 minimum thread length",
        thread="1/4-20 UNC",
        length=first_long,
        thread_length="3/4 in",
        **_asme(),
    )


def test_button_head_coverage_and_minimum_thread():
    full = _screw("button_head_screw", thread="1/4-20 UNRC", length="1 in", **_asme())
    assert full.coverage is thread_coverage_t.FULL
    measured = _screw(
        "button_head_screw",
        thread="1/4-20 UNC",
        length="1 in",
        thread_coverage="full",
        thread_length="0.88 in",
        **_asme(),
    )
    assert measured.threaded_length.value_mm == pytest.approx(_mm("0.88"))
    partial = _screw(
        "button_head_screw", thread="1/4-20 UNRC", length="1 1/2 in", **_asme()
    )
    assert partial.coverage is thread_coverage_t.PARTIAL
    # 2D + 0.50 in = 1.00 in for 1/4.
    with pytest.raises(config_error_t) as error:
        _label(
            "button_head_screw",
            thread="1/4-20 UNRC",
            length="1 1/2 in",
            thread_length="3/4 in",
            **_asme(),
        )
    assert "below the ASME B18.3 minimum thread length" in str(error.value.detail)


def test_asme_hex_bolt_and_cap_screw_do_not_follow_the_iso_distinction():
    asme = {"standard": {"id": "ASME B18.2.1"}}
    # Both are partially threaded beyond LT, fully threaded when short.
    for subtype in ("hex_bolt", "hex_screw"):
        long = _screw(subtype, thread="1/4-20 UNC", length="2 in", **asme)
        short = _screw(subtype, thread="1/4-20 UNC", length="1/2 in", **asme)
        assert long.coverage is thread_coverage_t.PARTIAL
        assert short.coverage is thread_coverage_t.FULL
        assert long.coverage_inherent
    # ISO: a hex screw is fully threaded by definition, a hex bolt partial.
    assert _screw("hex_screw", thread="M6", length="40 mm").coverage is (
        thread_coverage_t.FULL
    )
    assert _screw("hex_bolt", thread="M6", length="40 mm").coverage is (
        thread_coverage_t.PARTIAL
    )


def test_hex_lt_formula_pitch_allowance_and_length_break():
    asme = {"standard": {"id": "ASME B18.2.1"}}
    row = resolve_standard("ASME B18.2.1", None, HEX_BOLT).profile.rows[
        unified_size("1/4")
    ]
    assert float(row.thread_length.value_mm) == pytest.approx((2 * 0.25 + 0.25) * INCH)
    assert float(row.thread_length_long.value_mm) == pytest.approx(
        (2 * 0.25 + 0.5) * INCH
    )
    # Hex bolt: threaded full length up to LT + 2.5 pitches (0.75 + 0.125 in).
    assert _screw(
        "hex_bolt", thread="1/4-20 UNC", length="7/8 in", **asme
    ).coverage is (thread_coverage_t.FULL)
    assert _screw("hex_bolt", thread="1/4-20 UNC", length="1 in", **asme).coverage is (
        thread_coverage_t.PARTIAL
    )
    # A cap screw has no pitch allowance in the evidenced text.
    assert _screw(
        "hex_screw", thread="1/4-20 UNC", length="7/8 in", **asme
    ).coverage is (thread_coverage_t.PARTIAL)
    explicit = _screw(
        "hex_bolt",
        thread="1/4-20 UNC",
        length="3 in",
        thread_coverage="full",
        **asme,
    )
    assert explicit.coverage is thread_coverage_t.FULL
    long = _screw("hex_bolt", thread="1/4-20 UNC", length="8 in", **asme)
    assert long.threaded_length.value_mm == pytest.approx(1.0 * INCH)  # > 6 in LT


def test_hex_bolt_and_cap_screw_head_values_differ():
    asme = {"standard": {"id": "ASME B18.2.1"}}
    bolt = _screw("hex_bolt", thread="1/4-20 UNC", length="1 in", **asme)
    screw = _screw("hex_screw", thread="1/4-20 UNC", length="1 in", **asme)
    assert bolt.head.across_flats.value_mm == pytest.approx(_mm(".438"))
    assert bolt.head.height.value_mm == pytest.approx(_mm(".188"))
    assert screw.head.height.value_mm == pytest.approx(_mm(".163"))
    assert screw.head.across_corners.value_mm == pytest.approx(
        2 * _mm(".438") / math.sqrt(3)
    )
    assert bolt.profile_id != screw.profile_id


# Mechanical grades ------------------------------------------------------------


def test_grade_scopes_follow_sae_j429_and_j995_size_ranges():
    for scope in GRADE_SCOPES.values():
        assert scope.minimum_mm == Decimal("6.35")
        assert scope.maximum_mm == Decimal("38.1")


@pytest.mark.parametrize(
    ("subtype", "grade", "extra"),
    [
        ("hex_screw", "SAE J429 Grade 5", {"length": "1/2 in"}),
        ("hex_bolt", "SAE J429 Grade 8", {"length": "1/2 in"}),
        ("hex_nut", "SAE J995 Grade 5", {}),
        ("hex_nut", "SAE J995 Grade 8", {}),
    ],
)
def test_grades_are_rejected_below_the_defined_diameter(subtype, grade, extra):
    _rejects(
        subtype,
        "covers nominal sizes 1/4 to 1 1/2 in",
        thread="#10-32 UNF",
        grade=grade,
        **extra,
    )
    spec = {"thread": "1/4-20 UNC", "grade": grade, **extra}
    assert _label(subtype, **spec)


def test_generic_numbered_hardware_without_a_grade_is_unchanged():
    for subtype, extra in (
        ("hex_screw", {"length": "1/2 in"}),
        ("hex_bolt", {"length": "1/2 in"}),
        ("hex_nut", {}),
    ):
        assert _label(subtype, thread="#10-32 UNF", **extra)


def test_grade_2_applies_to_lengths_up_to_6_in_for_small_diameters():
    base = {"thread": "1/4-20 UNC", "grade": "SAE J429 Grade 2"}
    assert _label("hex_bolt", length="6 in", **base)
    _rejects("hex_bolt", "up to 6 in long", length="7 in", **base)
    # Grades 5 and 8 carry no such limit.
    assert _label(
        "hex_bolt", thread="1/4-20 UNC", length="7 in", grade="SAE J429 Grade 5"
    )


def test_asme_hex_parts_take_a_j429_grade_independently_of_the_geometry():
    screw = _label(
        "hex_screw",
        thread="3/8-16 UNC",
        length="1 in",
        grade="SAE J429 Grade 8",
        standard={"id": "ASME B18.2.1"},
    ).spec
    assert screw.grade is inch_grade_t.J429_8
    assert screw.standard.identity.designation == "ASME B18.2.1"


# Presentation and example -----------------------------------------------------


def test_presentation_names_the_standard_and_shows_series_and_class():
    from src.families.fastener.presentation import present_fastener

    content = present_fastener(
        None,
        _label(
            "socket_cap_screw",
            thread="1/4-20 UNRC-3A",
            length="1 in",
            material="alloy_steel",
            **_asme(),
        ).spec,
    )
    assert content.title == "1/4-20 × 1″"
    assert content.secondary_text == "ASME B18.3 Socket Head Cap Screw"
    assert content.specification_lines[0] == "UNRC-3A"
    bolt = present_fastener(
        None,
        _label(
            "hex_bolt",
            thread="3/8-16 UNC-2A",
            length="1 1/2 in",
            grade="SAE J429 Grade 5",
            standard={"id": "ASME B18.2.1"},
        ).spec,
    )
    assert bolt.secondary_text == "ASME B18.2.1 Hex Head Bolt"
    assert bolt.specification_lines[0] == "UNC-2A · Grade 5"
    cap = present_fastener(
        None,
        _label(
            "hex_screw",
            thread="3/8-24 UNF",
            length="1 in",
            standard={"id": "ASME B18.2.1"},
        ).spec,
    )
    assert cap.secondary_text == "ASME B18.2.1 Hex Cap Screw"
    assert cap.component_classification == "Hex Head Screw"


def test_inch_quantities_must_have_terminating_millimetre_values():
    assert inches(".028") == Decimal("0.028")
    assert inches("5/64") == Decimal("0.078125")
    with pytest.raises(ValueError, match="terminating"):
        inches("1/3")


def test_example_job_plans_on_every_layout_with_every_form():
    from src.config.config_loader import load_job_config
    from src.planning.paper_layouts import get_paper_layouts
    from dataclasses import replace

    job = load_job_config(EXAMPLE)
    subtypes = {label.spec.subtype.value for label in job.labels}
    assert set(COVERAGE) <= subtypes
    for layout in get_paper_layouts():
        assert preflight_job(replace(job, layout=layout)).pages


# Values pinned independently of the tables (read from the standards' rows) ---

PINNED = [
    # (subtype, thread, standard, field, inches)
    ("socket_cap_screw", "#6-32 UNRC", "ASME B18.3", "head_diameter", ".226"),
    ("socket_cap_screw", "#6-32 UNRC", "ASME B18.3", "head_height", ".138"),
    ("socket_cap_screw", "#6-32 UNRC", "ASME B18.3", "socket_size", "7/64"),
    ("socket_cap_screw", "1/2-13 UNRC", "ASME B18.3", "head_diameter", ".750"),
    ("socket_cap_screw", "1/2-13 UNRC", "ASME B18.3", "socket_size", "3/8"),
    ("socket_cap_screw", "1/2-13 UNRC", "ASME B18.3", "socket_depth", ".245"),
    ("button_head_screw", "#10-24 UNRC", "ASME B18.3", "head_diameter", ".361"),
    ("button_head_screw", "#10-24 UNRC", "ASME B18.3", "head_height", ".101"),
    ("button_head_screw", "1/2-13 UNRC", "ASME B18.3", "socket_size", "5/16"),
    ("countersunk_screw", "#8-32 UNRC", "ASME B18.3", "head_diameter", ".359"),
    ("countersunk_screw", "#8-32 UNRC", "ASME B18.3", "head_height", ".112"),
    ("countersunk_screw", "1/2-13 UNRC", "ASME B18.3", "head_diameter", ".938"),
    ("countersunk_screw", "1/2-13 UNRC", "ASME B18.3", "socket_depth", ".172"),
    ("hex_bolt", "5/16-18 UNC", "ASME B18.2.1", "across_flats", ".500"),
    ("hex_bolt", "5/16-18 UNC", "ASME B18.2.1", "head_height", ".235"),
    ("hex_bolt", "1/2-13 UNC", "ASME B18.2.1", "head_height", ".364"),
    ("hex_screw", "5/16-18 UNC", "ASME B18.2.1", "head_height", ".211"),
    ("hex_screw", "1/2-13 UNC", "ASME B18.2.1", "across_flats", ".750"),
    ("hex_screw", "1/2-13 UNC", "ASME B18.2.1", "head_height", ".323"),
]


@pytest.mark.parametrize(("subtype", "thread", "standard", "field", "value"), PINNED)
def test_pinned_standard_values(subtype, thread, standard, field, value):
    screw = _screw(subtype, thread=thread, length="2 in", standard={"id": standard})
    head = screw.head
    resolved = {
        "head_diameter": head.diameter,
        "head_height": head.height,
        "across_flats": head.across_flats,
        "socket_size": None if screw.drive is None else screw.drive.size,
        "socket_depth": None if screw.drive is None else screw.drive.depth,
    }[field]
    assert resolved.provenance is provenance_t.STANDARD_DERIVED
    assert resolved.value_mm == pytest.approx(_mm(value))


PINNED_POINTS = [
    # (subtype, thread, length, attribute, inches)
    ("cup_point_set_screw", "#0-80 UNF", "1/4 in", "diameter", ".033"),
    ("flat_point_set_screw", "#6-32 UNC", "1/2 in", "diameter", ".074"),
    ("cup_point_set_screw", "1/2-13 UNC", "1 in", "diameter", ".291"),
    ("dog_point_set_screw", "#10-24 UNC", "1/2 in", "diameter", ".127"),
    ("dog_point_set_screw", "#10-24 UNC", "1/2 in", "length", ".049"),
    ("dog_point_set_screw", "1/2-13 UNC", "1 in", "length", ".130"),
]


@pytest.mark.parametrize(
    ("subtype", "thread", "length", "attribute", "value"), PINNED_POINTS
)
def test_pinned_set_screw_point_values(subtype, thread, length, attribute, value):
    point = _screw(
        subtype, thread=thread, length=length, standard={"id": "ASME B18.3"}
    ).point
    assert getattr(point, attribute).value_mm == pytest.approx(_mm(value))


def test_default_partial_thread_is_seeded_from_the_minimum_and_never_printed():
    for subtype, thread, length, minimum in (
        ("socket_cap_screw", "1/4-20 UNRC", "1.1 in", "1.00"),
        ("countersunk_screw", "1/4-20 UNRC", "1.6 in", "1.00"),
        ("button_head_screw", "1/4-20 UNRC", "1.5 in", "1.00"),
    ):
        screw = _screw(subtype, thread=thread, length=length, **_asme())
        assert screw.coverage is thread_coverage_t.PARTIAL
        assert screw.threaded_length.value_mm == pytest.approx(_mm(minimum))
        assert screw.threaded_length.provenance is provenance_t.ILLUSTRATIVE
