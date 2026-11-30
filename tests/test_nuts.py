"""WP-05d.2 metric nuts: resolution, validation, presentation and drawing."""

from __future__ import annotations

from decimal import Decimal

import math
from dataclasses import replace

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.families.fastener.models import fastener_label_t
from src.core.errors import config_error_t
from src.core.fonts import load_font_family
from src.drawing.primitives import (
    circle_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_bounds,
    text_run_t,
)
from src.families.fastener.presentation import present_fastener
from src.mechanical.appearance import INSERT_UNSPECIFIED, UNSPECIFIED
from src.mechanical.forms import (
    FORMS,
    locking_t,
    nut_form_t,
    nut_proportion_t,
    property_family_t,
)
from src.mechanical.nut_drawing import compose_nut
from src.mechanical.resolution import provenance_t
from src.mechanical.side_profile import (
    DATUM_CLEARANCE,
    NOMINAL_SCALE,
    SCALE_STEP_PERCENT,
)
from src.mechanical.sources import dimension_meaning_t
from src.mechanical.standards import resolve_standard
from src.mechanical.threads import parse_thread, thread_geometry, thread_role_t
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t

NUTS = {
    "hex_nut": "ISO 4032",
    "high_hex_nut": "ISO 4033",
    "thin_hex_nut": "ISO 4035",
    "nylon_insert_lock_nut": "ISO 7040",
    "thin_nylon_insert_lock_nut": "ISO 10511",
}
EXAMPLE = "config/examples/fasteners_nuts.json"
WIDE = rect_t(0.0, 0.0, 160.0, 40.0)


def _decode(subtype: str = "hex_nut", part_number: str | None = None, **spec):
    label = {
        "kind": "fastener",
        "subtype": subtype,
        "spec": {"thread": "M6", **spec},
    }
    if part_number is not None:
        label["part_number"] = part_number
    job = {"schema_version": 1, "title": "t", "layout": "AVERY_L7144"}
    result = decode_schema_v1({**job, "labels": [label]}).labels[0]
    assert isinstance(result, fastener_label_t)
    return result


def _rejects(subtype: str, match: str, **spec) -> None:
    with pytest.raises(config_error_t) as error:
        _decode(subtype, **spec)
    assert match in str(error.value.detail)


def _compose(bounds: rect_t, subtype: str = "hex_nut", **spec):
    geometry = _decode(subtype, **spec).spec.nut
    drawing = compose_nut(
        geometry, UNSPECIFIED, bounds, load_font_family(), reportlab_font_metrics_t()
    )
    return geometry, drawing


# Forms and catalogue -----------------------------------------------------------


def test_nut_forms_share_one_hexagon_and_differ_in_proportion_and_locking():
    forms = {subtype: FORMS[subtype] for subtype in NUTS}
    assert all(isinstance(form, nut_form_t) for form in forms.values())
    assert {form.proportion for form in forms.values()} == set(nut_proportion_t)
    locking = {s for s, f in forms.items() if f.locking is locking_t.NYLON_INSERT}
    assert locking == {"nylon_insert_lock_nut", "thin_nylon_insert_lock_nut"}
    thin = {
        s for s, f in forms.items() if f.property_family is property_family_t.THIN_NUT
    }
    assert thin == {"thin_hex_nut", "thin_nylon_insert_lock_nut"}


@pytest.mark.parametrize(("subtype", "standard"), NUTS.items())
def test_every_nut_standard_selects_its_own_form(subtype, standard):
    profile = resolve_standard(standard, None).profile
    assert profile.form is FORMS[subtype]
    assert resolve_standard(standard, None).identity.edition == "2012"


def test_as_1112_1_is_an_identical_adoption_of_iso_4032():
    standard = resolve_standard("AS 1112.1", None)
    assert standard.profile is resolve_standard("ISO 4032", None).profile
    assert standard.equivalence is not None
    assert standard.equivalence.adopts.designation == "ISO 4032"


# Resolution --------------------------------------------------------------------


def test_iso_4032_m6_resolves_standard_dimensions_with_provenance():
    geometry = _decode(standard={"id": "ISO 4032"}).spec.nut
    assert geometry.across_flats.value_mm == 10.0
    assert geometry.across_flats.provenance is provenance_t.STANDARD_DERIVED
    assert geometry.height.value_mm == 5.2
    assert geometry.height.meaning is dimension_meaning_t.MAXIMUM
    assert geometry.bearing_diameter.value_mm == 8.9
    assert geometry.across_corners.value_mm == pytest.approx(20.0 / math.sqrt(3.0))
    assert geometry.insert is None
    assert geometry.profile_id == "iso-4032-2012"


@pytest.mark.parametrize(
    ("subtype", "thread", "height"),
    (
        ("high_hex_nut", "M8", 7.5),
        ("thin_hex_nut", "M10", 5.0),
        ("nylon_insert_lock_nut", "M12", 14.9),
        ("thin_nylon_insert_lock_nut", "M8", 6.76),
    ),
)
def test_each_standard_supplies_its_own_height(subtype, thread, height):
    spec = {"thread": thread, "standard": {"id": NUTS[subtype]}}
    geometry = _decode(subtype, **spec).spec.nut
    assert geometry.height.value_mm == height


def test_the_bore_uses_the_internal_basic_minor_diameter():
    geometry = _decode(thread="M8x1").spec.nut
    expected = thread_geometry(parse_thread("M8x1"))
    assert geometry.internal_minor_diameter.value_mm == pytest.approx(
        expected.minor_diameter_mm(thread_role_t.INTERNAL)
    )
    assert geometry.internal_minor_diameter.value_mm != pytest.approx(
        expected.minor_diameter_mm(thread_role_t.EXTERNAL)
    )


def test_generic_nuts_are_illustrative_until_dimensions_are_supplied():
    generic = _decode().spec.nut
    assert not generic.across_flats.printable and not generic.height.printable
    explicit = _decode(dimensions={"across_flats": "10 mm", "nut_height": "5 mm"})
    assert explicit.spec.nut.across_flats.provenance is provenance_t.EXPLICIT
    assert explicit.spec.nut.height.value_mm == 5.0


def test_insert_height_resolves_and_is_bounded_by_the_nut():
    spec = {"nut_height": "8 mm", "insert_height": "2 mm"}
    geometry = _decode("nylon_insert_lock_nut", dimensions=spec).spec.nut
    assert geometry.insert is not None
    assert geometry.insert.height.provenance is provenance_t.EXPLICIT
    assert geometry.hexagon_height_mm == 6.0
    _rejects(
        "nylon_insert_lock_nut",
        "must be smaller than the nut height",
        dimensions={"nut_height": "4 mm", "insert_height": "4 mm"},
    )
    # An illustrative height yields to an explicit insert.
    grown = _decode("nylon_insert_lock_nut", dimensions={"insert_height": "9 mm"})
    assert grown.spec.nut.height.value_mm > 9.0


def test_overrides_respect_standard_limits_and_the_thread():
    _rejects(
        "hex_nut",
        "exceeds the standard maximum",
        standard={"id": "ISO 4032"},
        dimensions={"nut_height": "6 mm"},
    )
    _rejects("hex_nut", "must exceed the thread", dimensions={"across_flats": "6 mm"})


# Validation --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("length", "12 mm"),
        ("thread_coverage", "full"),
        ("thread_length", "6 mm"),
    ),
)
def test_screw_only_fields_are_rejected_for_nuts(field, value):
    _rejects("hex_nut", f"spec.{field}: does not apply to a Hex Nut", **{field: value})


@pytest.mark.parametrize(
    "name", ("head_diameter", "socket_size", "point_diameter", "insert_height")
)
def test_irrelevant_dimensions_are_rejected_for_plain_nuts(name):
    _rejects(
        "hex_nut", f"{name} does not apply to a Hex Nut", dimensions={name: "3 mm"}
    )


def test_nut_dimensions_are_rejected_for_screws_and_length_stays_required():
    label = _decode("socket_cap_screw", length="12 mm")
    assert label.spec.screw.length.value_mm == 12.0
    _rejects(
        "socket_cap_screw",
        "nut_height does not apply",
        length="12 mm",
        dimensions={"nut_height": "3 mm"},
    )
    _rejects("socket_cap_screw", "spec.length: required")


def test_standard_scope_and_thread_series_are_enforced():
    _rejects(
        "high_hex_nut",
        "no registered row for M3",
        thread="M3",
        standard={"id": "ISO 4033"},
    )
    _rejects("hex_nut", "coarse-pitch", thread="M8x1", standard={"id": "ISO 4032"})
    _rejects("hex_nut", "does not cover", standard={"id": "ISO 4035"})


# Property classes ---------------------------------------------------------------


def test_nut_classes_are_a_separate_system():
    spec = _decode(property_class="8").spec
    assert spec.material is not None and spec.material.value == "steel"
    assert spec.material_inferred
    assert _decode(property_class="A2-70").spec.material.value == "stainless_a2"
    _rejects("hex_nut", "headed-screw tensile class", property_class="8.8")
    _rejects("hex_nut", "set screw hardness class", property_class="45H")
    _rejects("hex_nut", "thin nut class", property_class="04")
    _rejects("thin_hex_nut", "regular or high nut class", property_class="8")
    _rejects("socket_cap_screw", "nut class", length="8 mm", property_class="8")
    _decode("thin_hex_nut", property_class="A2-035")


def test_standard_class_lists_are_checked_where_corroborated():
    _decode("nylon_insert_lock_nut", standard={"id": "ISO 7040"}, property_class="10")
    _rejects(
        "nylon_insert_lock_nut",
        "ISO 7040 lists 10, 5, 8",
        standard={"id": "ISO 7040"},
        property_class="6",
    )
    _rejects(
        "thin_nylon_insert_lock_nut",
        "ISO 10511 lists 04, 05",
        standard={"id": "ISO 10511"},
        property_class="A2-035",
    )


def test_material_compatibility_is_checked_and_unknowns_are_not_inferred():
    _rejects(
        "hex_nut", "does not apply to material", property_class="8", material="brass"
    )
    plain = _decode(material="brass").spec
    assert plain.property_class is None and plain.material.value == "brass"
    insert = _decode("nylon_insert_lock_nut").spec
    assert insert.property_class is None and insert.material is None


# Presentation --------------------------------------------------------------------


def test_example_presentation_matches_the_contract():
    spec = _decode(
        standard={"id": "ISO 4032"}, property_class="8", finish="zinc_clear"
    ).spec
    content = present_fastener(None, spec)
    assert content.title == "M6"
    assert content.secondary_text == "ISO 4032 Hex Nut"
    assert content.specification_lines == (
        "P = 1 mm · Class 8",
        "Steel · Clear Zinc",
        "s = 10 mm",
    )


def test_fine_pitch_and_explicit_heights_are_printed_illustrative_ones_are_not():
    spec = _decode(thread="M8x1", dimensions={"nut_height": "6.5 mm"}).spec
    content = present_fastener(None, spec)
    assert content.title == "M8 × 1"
    assert content.specification_lines[-1] == "m = 6.5 mm"
    generic = present_fastener(None, _decode().spec)
    assert generic.specification_lines == ("P = 1 mm",)


def test_part_number_precedence():
    spec = _decode(supplier="Supply", supplier_part_number="SPN-1").spec
    assert present_fastener(None, spec).title == "SPN-1"
    content = present_fastener("MPN-1", spec)
    assert content.title == "MPN-1"
    assert content.specification_lines[0] == "M6 · P = 1 mm"
    assert content.specification_lines[-1] == "Supply SPN-1"


@pytest.mark.parametrize(
    ("size", "total", "height_min", "body_min", "wrenching_min", "drawn_body"),
    [
        ("M3", 4.5, "4.02", "2.15", "1.72", 2.25),
        ("M4", 6, "5.52", "2.90", "2.32", 3),
        ("M5", 6.8, "6.22", "4.40", "3.52", 4.4),
        ("M6", 8, "7.42", "4.90", "3.92", 4.9),
        ("M8", 9.5, "8.92", "6.44", "5.15", 6.44),
        ("M10", 11.9, "11.20", "8.04", "6.43", 8.04),
        ("M12", 14.9, "14.20", "10.37", "8.30", 10.37),
    ],
)
def test_iso_7040_distinguishes_overall_body_and_wrenching_heights(
    size, total, height_min, body_min, wrenching_min, drawn_body
):
    geometry, drawing = _compose(
        WIDE,
        "nylon_insert_lock_nut",
        thread=size,
        standard={"id": "ISO 7040", "edition": "2012"},
    )
    row = resolve_standard("ISO 7040", "2012").profile.rows[parse_thread(size).size]
    assert row.nut_height_min.value_mm == Decimal(height_min)
    assert row.hex_body_height_min.value_mm == Decimal(body_min)
    assert row.wrenching_height_min.value_mm == Decimal(wrenching_min)
    assert geometry.height.value_mm == total
    assert geometry.height.meaning.value == "maximum"
    assert geometry.hexagon_height_mm == pytest.approx(drawn_body)
    assert geometry.insert.height.value_mm == pytest.approx(total - drawn_body)
    assert not geometry.insert.height.printable
    assert drawing.side_view
    body, _, _, collar = drawing.primitives[:4]
    assert isinstance(body, path_t) and isinstance(collar, path_t)
    body_points = [
        command.point
        for command in body.commands
        if isinstance(command, (move_to_t, line_to_t))
    ]
    collar_points = [
        command.point
        for command in collar.commands
        if isinstance(command, (move_to_t, line_to_t))
    ]
    scale = drawing.scale * 72 / 25.4
    left = min(point.x for point in body_points)
    assert (max(point.x for point in body_points) - left) / scale == pytest.approx(
        drawn_body
    )
    assert (max(point.x for point in collar_points) - left) / scale == pytest.approx(
        total
    )
    assert (body_points[1].x - body_points[0].x) / scale >= float(wrenching_min)


def test_iso_7040_preserves_explicit_height_and_insert():
    geometry = _decode(
        "nylon_insert_lock_nut",
        thread="M5",
        standard={"id": "ISO 7040"},
        dimensions={"nut_height": "6.5 mm", "insert_height": "1.5 mm"},
    ).spec.geometry
    assert geometry.height.value_mm == 6.5
    assert geometry.insert.height.value_mm == 1.5
    assert geometry.insert.height.provenance is provenance_t.EXPLICIT


# Drawing ---------------------------------------------------------------------


@pytest.mark.parametrize("subtype", NUTS)
def test_face_view_is_right_aligned_at_nominal_scale_with_the_side_to_its_left(
    subtype,
):
    geometry, drawing = _compose(WIDE, subtype)
    assert drawing.scale == NOMINAL_SCALE and drawing.side_view
    drawn = [primitive_bounds(p) for p in drawing.primitives]
    outlines = [
        primitive_bounds(p) for p in drawing.primitives if isinstance(p, path_t)
    ]
    face = max(outlines, key=lambda box: box.right)
    side = min(drawn, key=lambda box: box.left)
    assert face.right == pytest.approx(WIDE.right - DATUM_CLEARANCE, abs=0.2)
    assert side.right < face.left
    # Both views share one scale: the side height is the across-corners e.
    e = geometry.across_corners.value_mm * NOMINAL_SCALE * 72.0 / 25.4
    assert side.height == pytest.approx(e, abs=0.5)
    assert face.height == pytest.approx(e, abs=0.5)


def test_side_view_is_dropped_rather_than_reducing_the_face_view():
    narrow = rect_t(0.0, 0.0, 24.0, 40.0)
    _, drawing = _compose(narrow, "nylon_insert_lock_nut", thread="M8")
    assert drawing.scale == NOMINAL_SCALE and not drawing.side_view


def test_reduced_scale_is_quantised_and_marked():
    short = rect_t(0.0, 0.0, 120.0, 14.0)
    _, drawing = _compose(short, thread="M12", standard={"id": "ISO 4032"})
    percent = round(drawing.scale * 100)
    assert drawing.scale < NOMINAL_SCALE and percent % SCALE_STEP_PERCENT == 0
    marks = [p for p in drawing.primitives if isinstance(p, text_run_t)]
    assert [mark.text for mark in marks] == [f"{percent}%"]


def test_nylon_insert_is_drawn_distinctly_without_a_claimed_colour():
    _, drawing = _compose(WIDE, "nylon_insert_lock_nut")
    fills = [
        p.fill.colour
        for p in drawing.primitives
        if isinstance(p, circle_t) and p.fill is not None
    ]
    assert INSERT_UNSPECIFIED in fills
    _, plain = _compose(WIDE)
    assert all(
        p.fill is None or p.fill.colour != INSERT_UNSPECIFIED
        for p in plain.primitives
        if isinstance(p, circle_t)
    )


def test_internal_thread_arc_is_simplified_when_illegible():
    _, large = _compose(WIDE, thread="M12")
    _, small = _compose(rect_t(0.0, 0.0, 160.0, 5.5), thread="M2")
    assert small.scale < NOMINAL_SCALE
    arcs = [p for p in large.primitives if isinstance(p, path_t) and p.fill is None]
    assert arcs
    assert not [p for p in small.primitives if isinstance(p, path_t) and p.fill is None]


@pytest.mark.parametrize("layout", get_paper_layouts())
def test_example_job_plans_within_bounds_on_every_layout(layout):
    plan = preflight_job(replace(load_job_config(EXAMPLE), layout=layout))
    labels = [label for page in plan.pages for label in page.labels]
    drawn = [label for label in labels if label.illustrations]
    assert len(drawn) == len(load_job_config(EXAMPLE).labels)
    for label in drawn:
        for illustration in label.illustrations:
            for primitive in illustration.primitives:
                assert label.clip.contains(primitive_bounds(primitive))


def test_illustrative_insert_collar_can_fit_a_narrow_explicit_hexagon():
    geometry = _decode(
        "nylon_insert_lock_nut", dimensions={"across_flats": "6.1 mm"}
    ).spec.nut
    assert geometry.insert is not None
    assert geometry.across_flats.provenance is provenance_t.EXPLICIT
    assert (
        6.0
        < geometry.insert.ring_diameter_mm
        < geometry.insert.collar_diameter_mm
        < 6.1
    )
