"""WP-05e.1 Unified inch threads, exact inch lengths and imperial presentation."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
from typing import Any

import pytest

from src.core.units import MM_PER_INCH

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.core.errors import config_error_t
from src.families.fastener.presentation import intrinsic_identity, present_fastener
from src.mechanical.lengths import inch_text, length_unit_t, parse_length
from src.mechanical.resolution import provenance_t
from src.mechanical.standards import PRODUCT_STANDARDS
from src.mechanical.threads import (
    UNIFIED_THREAD_SOURCE,
    parse_nominal_size,
    parse_thread,
    thread_class_t,
    thread_family_t,
    thread_geometry,
    thread_role_t,
    thread_form_t,
    thread_series_t,
    unified_pitches,
    unified_sizes,
)
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job

EXAMPLE = "config/examples/fasteners_imperial.json"

# ASME B1.1-2003 (R2008) Table 1: basic major diameter (in), UNC, UNF.
TABLE_1 = {
    "#0": ("0.0600", None, 80),
    "#1": ("0.0730", 64, 72),
    "#2": ("0.0860", 56, 64),
    "#3": ("0.0990", 48, 56),
    "#4": ("0.1120", 40, 48),
    "#5": ("0.1250", 40, 44),
    "#6": ("0.1380", 32, 40),
    "#8": ("0.1640", 32, 36),
    "#10": ("0.1900", 24, 32),
    "#12": ("0.2160", 24, 28),
    "1/4": ("0.2500", 20, 28),
    "5/16": ("0.3125", 18, 24),
    "3/8": ("0.3750", 16, 24),
    "7/16": ("0.4375", 14, 20),
    "1/2": ("0.5000", 13, 20),
}


def _label(subtype: str, part_number: str | None = None, **spec: Any):
    label: dict[str, Any] = {"kind": "fastener", "subtype": subtype, "spec": spec}
    if part_number is not None:
        label["part_number"] = part_number
    job = {"schema_version": 1, "title": "t", "layout": "AVERY_L7144"}
    return decode_schema_v1({**job, "labels": [label]}).labels[0]


def _rejects(subtype: str, match: str, **spec: Any) -> None:
    with pytest.raises(config_error_t) as error:
        _label(subtype, **spec)
    assert match in str(error.value.detail)


# Thread catalogue ----------------------------------------------------------------


def test_catalogue_is_exactly_asme_b1_1_table_1():
    sizes = unified_sizes()
    assert [size.name for size in sizes] == list(TABLE_1)
    for size in sizes:
        major_in, unc, unf = TABLE_1[size.name]
        assert size.family is thread_family_t.UNIFIED
        assert size.major_diameter_mm == Decimal(major_in) * Decimal("25.4")
        expected = {
            series: count
            for series, count in (
                (thread_series_t.COARSE, unc),
                (thread_series_t.FINE, unf),
            )
            if count is not None
        }
        assert unified_pitches(size) == expected


@pytest.mark.parametrize(
    ("text", "name", "tpi", "series", "identity", "designation"),
    [
        ("#6-32 UNC", "#6", 32, thread_series_t.COARSE, "#6-32", "#6-32 UNC"),
        ("#0-80 UNF", "#0", 80, thread_series_t.FINE, "#0-80", "#0-80 UNF"),
        ("#12-24 UNC", "#12", 24, thread_series_t.COARSE, "#12-24", "#12-24 UNC"),
        ("1/4-20 UNC", "1/4", 20, thread_series_t.COARSE, "1/4-20", "1/4-20 UNC"),
        ("1/4-28 UNF", "1/4", 28, thread_series_t.FINE, "1/4-28", "1/4-28 UNF"),
        ("1/2-13 UNC", "1/2", 13, thread_series_t.COARSE, "1/2-13", "1/2-13 UNC"),
        ("0.250-20 UNC", "1/4", 20, thread_series_t.COARSE, "1/4-20", "1/4-20 UNC"),
        ("1/4 in-20 UNC", "1/4", 20, thread_series_t.COARSE, "1/4-20", "1/4-20 UNC"),
        ("3/8-16 UNC-2A", "3/8", 16, thread_series_t.COARSE, "3/8-16", "3/8-16 UNC-2A"),
    ],
)
def test_numbered_and_fractional_designations(
    text, name, tpi, series, identity, designation
):
    thread = parse_thread(text)
    assert thread.family is thread_family_t.UNIFIED
    assert (thread.size.name, thread.tpi, thread.series) == (name, tpi, series)
    assert thread.identity_text == identity
    assert thread.text == designation


def test_nominal_identity_is_distinct_from_major_diameter_and_pitch():
    thread = parse_thread("#6-32 UNC")
    assert thread.size.name == "#6"
    assert thread.size.major_diameter_mm == Decimal("3.5052")  # 0.1380 in
    assert thread.pitch_mm == Fraction(254, 320)  # 25.4 / 32, exact
    # 13 TPI has no terminating decimal pitch: kept exact, never rounded.
    assert parse_thread("1/2-13 UNC").pitch_mm == Fraction(MM_PER_INCH) / 13


@pytest.mark.parametrize(
    ("text", "match"),
    [
        ("#0-80 UNC", "defines no UNC thread for #0"),
        ("1/4-28 UNC", "is 20 threads per inch, not 28; 1/4-28 is UNF"),
        ("1/4-24 UNF", "is 28 threads per inch, not 24"),
        ("1/4-20", "no series; state UNC or UNF"),
        ("#7-32 UNC", "#7 is not defined"),
        ("#14-24 UNC", "#14 is not defined"),
        ("6-32 UNC", "for numbered size 6 write #6"),
        ("5/8-11 UNC", "not a registered UNC/UNF size"),
        ("2/8-20 UNC", "not in lowest terms"),
        ("0 1/4-20 UNC", "not a proper mixed fraction"),
        ("#6 in-32 UNC", "takes no inch unit"),
        ("0.26-20 UNC", "not a registered"),
        ("1/4-32 UNEF", r"UNEF \(extra fine\) threads are not supported yet"),
        ("1/4-20 UNR", r"constant-pitch UNR threads are not supported yet"),
        ("1/4-28 UNRC", "1/4 UNRC is 20 threads per inch, not 28"),
        ("#0-80 UNRC", "defines no UNRC thread for #0"),
        ("1/4-20 BSW", "unknown thread series"),
        ("1/4-20 UNC-4A", "unknown Unified thread class"),
        ("quarter", "unsupported thread designation"),
    ],
)
def test_malformed_and_contradictory_designations_are_rejected(text, match):
    with pytest.raises(ValueError, match=match):
        parse_thread(text)


def test_thread_classes_are_representable_by_role_and_never_inferred():
    assert parse_thread("1/4-20 UNC").thread_class is None
    assert parse_thread("1/4-20 UNC-2B").thread_class is thread_class_t.C2B
    assert thread_class_t.C2A.role is thread_role_t.EXTERNAL
    assert thread_class_t.C3B.role is thread_role_t.INTERNAL
    _rejects("hex_nut", "class 2A is for external threads", thread="1/4-20 UNC-2A")
    _rejects(
        "socket_cap_screw",
        "class 2B is for internal threads",
        thread="1/4-20 UNC-2B",
        length="1 in",
    )


# Geometry -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "pitch_in", "minor_in", "unr_minor_in"),
    [
        # UN basic minor D - 1.082532 P (internal and external, 4 places);
        # the UNR design root D - 1.190785 P differs and is never selected.
        ("#6-32 UNC", "0.1177", "0.1042", "0.1008"),
        ("#10-24 UNC", "0.1629", "0.1449", "0.1404"),
        ("#4-40 UNC", "0.0958", "0.0849", "0.0822"),
        ("1/4-20 UNC", "0.2175", "0.1959", "0.1905"),
        ("1/4-28 UNF", "0.2268", "0.2113", "0.2075"),
    ],
)
def test_unified_series_uses_the_un_basic_profile_not_unr(
    text, pitch_in, minor_in, unr_minor_in
):
    thread = parse_thread(text)
    geometry = thread_geometry(thread)
    inch = 25.4
    major_in = geometry.major_diameter_mm / inch
    pitch = geometry.pitch_mm / inch
    assert geometry.source is UNIFIED_THREAD_SOURCE
    assert geometry.internal_minor_diameter_mm / inch == pytest.approx(
        float(minor_in), abs=6e-5
    )
    assert geometry.external_minor_diameter_mm / inch == pytest.approx(
        float(minor_in), abs=6e-5
    )
    assert geometry.external_minor_diameter_mm / inch == pytest.approx(
        major_in - 1.082532 * pitch, abs=1e-6
    )
    # Not the UNR external design profile.
    assert major_in - 1.190785 * pitch == pytest.approx(float(unr_minor_in), abs=6e-5)
    assert geometry.external_minor_diameter_mm / inch > float(unr_minor_in) + 1e-4
    pitch_diameter = geometry.major_diameter_mm - 0.64951905 * geometry.pitch_mm
    assert pitch_diameter / inch == pytest.approx(float(pitch_in), abs=6e-5)
    assert thread.thread_class is None


def test_unr_threads_stay_unregistered_and_class_never_changes_geometry():
    plain = thread_geometry(parse_thread("1/4-20 UNC"))
    classed = thread_geometry(parse_thread("1/4-20 UNC-3A"))
    assert classed.external_minor_diameter_mm == plain.external_minor_diameter_mm
    unr = parse_thread("1/4-20 UNRC-3A")
    assert unr.thread_form is thread_form_t.UNR
    assert unr.text == "1/4-20 UNRC-3A" and unr.pitch_text == "UNRC-3A"
    assert parse_thread("1/4-20 UNC").thread_form is thread_form_t.UN
    geometry = thread_geometry(unr)
    assert geometry.external_minor_diameter_mm / 25.4 == pytest.approx(
        0.25 - 1.190785 / 20, abs=1e-6
    )
    # UNR is the external form only; the internal minor stays the UN basic.
    assert geometry.internal_minor_diameter_mm == plain.internal_minor_diameter_mm
    assert "UNR" in geometry.external_basis
    _rejects("hex_nut", "UNR external thread form", thread="1/4-20 UNRC")
    screw = _label("socket_cap_screw", thread="1/4-20 UNRC", length="1 in").spec.screw
    assert screw.external_minor_diameter.value_mm / 25.4 == pytest.approx(
        0.25 - 1.190785 / 20, abs=1e-6
    )


def test_screw_and_nut_use_their_own_unified_minor_diameter_with_provenance():
    screw = _label("socket_cap_screw", thread="1/4-20 UNC", length="1 in").spec.screw
    nut = _label("hex_nut", thread="1/4-20 UNC").spec.nut
    assert screw.major_diameter.value_mm == pytest.approx(6.35)
    assert screw.major_diameter.sources == (UNIFIED_THREAD_SOURCE,)
    assert screw.external_minor_diameter.basis is not None
    assert "UN basic" in screw.external_minor_diameter.basis
    assert "UNR" in screw.external_minor_diameter.basis  # named only to exclude it
    assert nut.internal_minor_diameter.basis is not None
    assert "UN basic internal" in nut.internal_minor_diameter.basis
    assert screw.length.value_mm == pytest.approx(25.4)
    assert screw.length.provenance is provenance_t.EXPLICIT
    # Generic forms only: no ASME standard, so drawn proportions are
    # illustrative and never printed.
    assert screw.standard is None and not screw.head.diameter.printable


def test_iso_standards_reject_unified_threads_and_inch_sizes():
    _rejects(
        "socket_cap_screw",
        "ISO 4762 specifies ISO metric sizes; 1/4-20 UNC is Unified inch",
        thread="1/4-20 UNC",
        length="1 in",
        standard={"id": "ISO 4762"},
    )
    _rejects(
        "hex_nut",
        "ISO metric sizes",
        thread="#10-32 UNF",
        standard={"id": "ISO 4032"},
    )
    _rejects(
        "plain_washer",
        "ISO 7089 specifies ISO metric sizes; 1/4″ is Unified inch",
        nominal_size="1/4 in",
        standard={"id": "ISO 7089"},
    )
    assert all(
        standard.profile.thread_family is thread_family_t.ISO_METRIC
        for key, editions in PRODUCT_STANDARDS.items()
        if not key.startswith("ASME")
        for standard in editions
    )
    assert all(
        standard.profile.thread_family is thread_family_t.UNIFIED
        for editions in (
            PRODUCT_STANDARDS["ASME B18.3"],
            PRODUCT_STANDARDS["ASME B18.2.1"],
        )
        for standard in editions
    )


# Lengths --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "millimetres", "unit"),
    [
        ("12 mm", "12", length_unit_t.MILLIMETRE),
        ("1/2 in", "12.7", length_unit_t.INCH),
        ("1 1/4 in", "31.75", length_unit_t.INCH),
        ("0.75 in", "19.05", length_unit_t.INCH),
        (".5 in", "12.7", length_unit_t.INCH),
        ("1/2″", "12.7", length_unit_t.INCH),
        ('3/64"', "1.190625", length_unit_t.INCH),
        ("1 in", "25.4", length_unit_t.INCH),
    ],
)
def test_exact_inch_conversion_and_fractional_parsing(text, millimetres, unit):
    parsed = parse_length(text)
    assert parsed.millimetres == Decimal(millimetres)
    assert parsed.unit is unit


@pytest.mark.parametrize(
    ("text", "match"),
    [
        ("1/3 in", "no exact millimetre value"),
        ("1 5/4 in", "not a proper mixed fraction"),
        ("1/0 in", "zero denominator"),
        ("1 0/4 in", "not a proper mixed fraction"),
        ("12", "expected a length in mm or inches"),
        ("1/2 mm", "expected a length"),
        ("0 in", "must be positive"),
    ],
)
def test_malformed_lengths_are_rejected(text, match):
    with pytest.raises(ValueError, match=match):
        parse_length(text)


@pytest.mark.parametrize(
    ("millimetres", "text"),
    [
        (12.7, "1/2″"),
        (25.4, "1″"),
        (31.75, "1 1/4″"),
        (0.396875, "1/64″"),
        (5.5626, "0.219″"),
        (20.0, "0.7874″"),  # not an exact binary fraction: decimal, 4 places
        (0.1984375, "0.0078″"),  # 1/128 in is finer than 1/64: decimal
    ],
)
def test_inch_display_uses_exact_fractions_only(millimetres, text):
    assert inch_text(millimetres) == text


def test_metric_screws_accept_inch_lengths_but_print_millimetres():
    spec = _label("socket_cap_screw", thread="M6", length="1/2 in").spec
    assert intrinsic_identity(spec) == "M6 × 12.7"


# Washers ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "name", "display"),
    [("1/4 in", "1/4", "1/4″"), ("#10", "#10", "#10"), ("0.375 in", "3/8", "3/8″")],
)
def test_inch_washer_nominal_size(text, name, display):
    size = parse_nominal_size(text)
    assert (size.name, size.text) == (name, display)


@pytest.mark.parametrize(
    ("text", "match"),
    [
        ("1/4", "has no unit"),
        ("1/4-20 UNC", "includes threads per inch"),
        ("5/8 in", "not a registered"),
        ("#7", "not defined"),
        ("#10 in", "takes no inch unit"),
    ],
)
def test_inch_washer_nominal_size_rejections(text, match):
    with pytest.raises(ValueError, match=match):
        parse_nominal_size(text)


# Grades ------------------------------------------------------------------------------


def test_inch_grades_are_a_separate_system_from_iso_classes():
    screw = _label(
        "hex_screw", thread="1/4-20 UNC", length="1 in", grade="SAE J429 Grade 5"
    ).spec
    assert screw.grade is not None and screw.property_class is None
    assert screw.material is not None and screw.material.value == "steel"
    assert screw.material_inferred
    nut = _label("hex_nut", thread="1/4-20 UNC", grade="SAE J995 Grade 8").spec
    assert nut.grade is not None and nut.grade.text == "Grade 8"
    _rejects(
        "hex_screw",
        "ISO property class for metric threads",
        thread="1/4-20 UNC",
        length="1 in",
        property_class="8.8",
    )
    _rejects(
        "hex_screw",
        "is an inch grade; M6 is an ISO metric thread",
        thread="M6",
        length="20 mm",
        grade="SAE J429 Grade 5",
    )
    _rejects(
        "hex_nut",
        "does not apply to a Hex Nut",
        thread="#10-24 UNC",
        grade="SAE J429 Grade 5",
    )
    for subtype in ("socket_cap_screw", "button_head_screw"):
        _rejects(
            subtype,
            "registered: none yet",
            thread="1/4-20 UNC",
            length="1 in",
            grade="SAE J429 Grade 8",
        )
    _rejects(
        "nylon_insert_lock_nut",
        "registered: none yet",
        thread="1/4-20 UNC",
        grade="SAE J995 Grade 5",
    )
    long = "0.1234567890123456789012345678901"
    exact = Fraction(parse_length(f"{long} in").millimetres)
    assert exact == Fraction(long) * Fraction(MM_PER_INCH)  # no 28-digit rounding
    _rejects(
        "cup_point_set_screw",
        "registered: none yet",
        thread="#10-24 UNC",
        length="1/4 in",
        grade="SAE J429 Grade 8",
    )
    _rejects(
        "hex_screw",
        "does not apply to material stainless_a2",
        thread="1/4-20 UNC",
        length="1 in",
        grade="SAE J429 Grade 5",
        material="stainless_a2",
    )
    _rejects(
        "plain_washer",
        "has no thread, property class or grade",
        nominal_size="1/4 in",
        grade="SAE J429 Grade 5",
    )


def test_material_and_grade_are_never_inferred_from_the_thread():
    spec = _label("hex_screw", thread="3/8-16 UNC", length="1 in").spec
    assert spec.material is None and spec.grade is None


# Presentation ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subtype", "spec", "title", "lines"),
    [
        (
            "socket_cap_screw",
            {"thread": "#6-32 UNC", "length": "1/2 in"},
            "#6-32 × 1/2″",
            ("UNC",),
        ),
        (
            "hex_screw",
            {"thread": "1/4-28 UNF", "length": "1 in", "grade": "SAE J429 Grade 5"},
            "1/4-28 × 1″",
            ("UNF · Grade 5", "Steel"),
        ),
        (
            "hex_nut",
            {"thread": "1/4-20 UNC", "dimensions": {"across_flats": "7/16 in"}},
            "1/4-20",
            ("UNC", "s = 7/16″"),
        ),
        (
            "nylon_insert_lock_nut",
            {"thread": "#8-32 UNC-2B"},
            "#8-32",
            ("UNC-2B",),
        ),
        ("plain_washer", {"nominal_size": "1/4 in"}, "1/4″", ()),
        (
            "plain_washer",
            {
                "nominal_size": "#10",
                "dimensions": {"inner_diameter": "5.5626 mm", "thickness": "1/16 in"},
            },
            "#10",
            ("ID = 0.219″", "Thickness = 1/16″"),
        ),
    ],
)
def test_imperial_presentation(subtype, spec, title, lines):
    label = _label(subtype, **spec)
    content = present_fastener(None, label.spec)
    assert content.title == title
    assert content.specification_lines == lines


def test_part_number_title_keeps_identity_and_series():
    label = _label(
        "hex_bolt",
        part_number="HB-1",
        thread="3/8-16 UNC-2A",
        length="1 1/4 in",
        thread_length="1 in",
    )
    content = present_fastener("HB-1", label.spec)
    assert content.title == "HB-1"
    assert content.specification_lines[0] == "3/8-16 × 1 1/4″ · UNC-2A"
    assert "Thread Length = 1″" in content.specification_lines


# Example and galleries ---------------------------------------------------------------


def test_example_job_plans_on_every_layout_with_scale_policy():
    job = load_job_config(EXAMPLE)
    for layout in get_paper_layouts():
        from dataclasses import replace

        plan = preflight_job(replace(job, layout=layout))
        assert plan.pages
