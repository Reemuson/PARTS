"""WP-05d.1 set screws and scale quantisation."""

from __future__ import annotations

from src.mechanical.threads import metric_size

import math
from decimal import Decimal

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.families.fastener.models import fastener_label_t
from src.core.errors import config_error_t
from src.core.fonts import load_font_family
from src.drawing.primitives import line_to_t, move_to_t, path_t, primitive_bounds
from src.families.fastener.presentation import present_fastener
from src.mechanical import points
from src.mechanical.appearance import UNSPECIFIED
from src.mechanical.forms import FORMS, head_shape_t, length_convention_t, point_shape_t
from src.mechanical.resolution import provenance_t
from src.mechanical.side_profile import (
    MINIMUM_PERCENT,
    NOMINAL_SCALE,
    POINTS_PER_MM,
    SCALE_STEP_PERCENT,
    compose_screw,
    quantised_percent,
)
from src.mechanical.standards import resolve_standard
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t

SET_SCREWS = {
    "flat_point_set_screw": "ISO 4026",
    "cone_point_set_screw": "ISO 4027",
    "dog_point_set_screw": "ISO 4028",
    "cup_point_set_screw": "ISO 4029",
}
SIZES = ("2", "2.5", "3", "4", "5", "6", "8", "10", "12")
EXAMPLE = "config/examples/fasteners_set_screws.json"


def _decode(subtype: str, **spec) -> fastener_label_t:
    label = {
        "kind": "fastener",
        "subtype": subtype,
        "spec": {"thread": "M6", "length": "12 mm", **spec},
    }
    job = {
        "schema_version": 1,
        "title": "t",
        "layout": "AVERY_L7144",
        "labels": [label],
    }
    result = decode_schema_v1(job).labels[0]
    assert isinstance(result, fastener_label_t)
    return result


def _rejects(subtype: str, match: str, **spec) -> None:
    with pytest.raises(config_error_t) as error:
        _decode(subtype, **spec)
    assert match in str(error.value.detail)


def _compose(subtype: str, bounds: rect_t, **spec):
    geometry = _decode(subtype, **spec).spec.screw
    profile = compose_screw(
        geometry,
        UNSPECIFIED,
        bounds,
        load_font_family(),
        reportlab_font_metrics_t(),
    )
    return geometry, profile


# Scale quantisation ----------------------------------------------------------


def _pt(percent: float) -> float:
    return percent / 100.0 * POINTS_PER_MM


@pytest.mark.parametrize(
    ("percent", "expected"),
    [
        (50.0, 50),
        (49.999, 45),
        (45.0, 45),
        (44.999, 40),
        (47.4, 45),
        (10.0, 10),
        (9.99, 5),
        (4.99, 0),
        (0.0, 0),
    ],
)
def test_quantised_percent_never_rounds_upwards(percent, expected):
    assert quantised_percent(_pt(percent)) == expected
    assert expected <= percent + 1e-6


def test_quantised_percent_absorbs_float_noise_in_an_exact_step():
    assert quantised_percent(_pt(35.0) * (1 - 1e-12)) == 35


def test_nominal_scale_is_unmarked_and_exact():
    geometry, profile = _compose(
        "flat_point_set_screw", rect_t(0, 0, 400, 80), length="16 mm"
    )
    assert profile.scale == pytest.approx(NOMINAL_SCALE)
    assert not any(hasattr(item, "text") for item in profile.primitives)


def _marks(profile):
    return [item for item in profile.primitives if hasattr(item, "text")]


@pytest.mark.parametrize("width", [60.0, 75.0, 90.0, 110.0, 130.0, 160.0])
def test_reduced_scale_is_a_five_point_multiple_applied_to_the_geometry(width):
    geometry, profile = _compose(
        "flat_point_set_screw", rect_t(0, 0, width, 30), length="40 mm", thread="M8"
    )
    marks = _marks(profile)
    if profile.scale >= NOMINAL_SCALE - 1e-9:
        assert not marks
        return
    percent = round(profile.scale * 100)
    assert percent % SCALE_STEP_PERCENT == 0 and percent >= MINIMUM_PERCENT
    assert profile.scale == pytest.approx(percent / 100.0)
    assert [m.text for m in marks] == [f"{percent}%"]
    # Uniform: the drawn profile length is exactly the quantised length.
    drawn = geometry.overall_length_mm * profile.scale * POINTS_PER_MM
    assert drawn <= width


def test_quantised_scale_is_the_largest_step_that_fits():
    bounds = rect_t(0, 0, 50, 30)
    _, profile = _compose("flat_point_set_screw", bounds, length="40 mm", thread="M8")
    percent = round(profile.scale * 100)
    # The next step up must not fit beside its own mark and one gap.
    next_text = f"{percent + SCALE_STEP_PERCENT}%"
    mark = reportlab_font_metrics_t().text_width(next_text, load_font_family(), 4.5)
    wider = (percent + SCALE_STEP_PERCENT) / 100.0 * POINTS_PER_MM * 40
    assert wider > bounds.width - 0.5 - 0.3 - mark - 2.0


def test_unusably_small_illustration_is_rejected_not_drawn():
    with pytest.raises(ValueError, match="minimum legible scale"):
        _compose("flat_point_set_screw", rect_t(0, 0, 12, 30), length="40 mm")


def test_end_view_is_rechecked_after_quantisation():
    # Wide enough for the profile at its quantised scale but not for the end
    # view: the end view is dropped and the scale is not reduced for it.
    bounds = rect_t(0, 0, 50, 30)
    _, profile = _compose("flat_point_set_screw", bounds, length="30 mm", thread="M8")
    assert profile.scale == pytest.approx(NOMINAL_SCALE)
    assert not profile.end_view
    for item in profile.primitives:
        assert bounds.contains(primitive_bounds(item))


# Presentation ----------------------------------------------------------------


@pytest.mark.parametrize("subtype", ["hex_bolt", "hex_screw", *SET_SCREWS])
def test_inherent_thread_coverage_is_not_printed(subtype):
    lines = present_fastener(None, _decode(subtype).spec).specification_lines
    assert not any("threaded" in line for line in lines)


def test_explicit_coverage_and_thread_length_are_retained():
    explicit = _decode("hex_screw", thread_coverage="full").spec
    assert "Fully threaded" in present_fastener(None, explicit).specification_lines
    bolt = _decode("hex_bolt", length="30 mm", thread_length="18 mm").spec
    assert "Thread Length = 18 mm" in present_fastener(None, bolt).specification_lines
    cap = _decode("socket_cap_screw", thread_coverage="partial").spec
    assert "Partially threaded" in present_fastener(None, cap).specification_lines


def test_standard_prefixed_designation_is_kept():
    spec = _decode("cone_point_set_screw", standard={"id": "ISO 4027"}).spec
    assert (
        present_fastener(None, spec).secondary_text == "ISO 4027 Cone Point Set Screw"
    )


# Catalogue, evidence and validity ---------------------------------------------


def test_set_screw_forms_are_headless_overall_length_and_fully_threaded():
    for subtype in SET_SCREWS:
        form = FORMS[subtype]
        assert form.head is head_shape_t.HEADLESS
        assert form.length_convention is length_convention_t.OVERALL
        assert "head_diameter" not in form.overrides
    assert {FORMS[s].point for s in SET_SCREWS} == {
        point_shape_t.FLAT,
        point_shape_t.CONE,
        point_shape_t.DOG,
        point_shape_t.CUP,
    }


@pytest.mark.parametrize(
    ("standard", "size", "point"),
    [
        ("ISO 4026", "6", "4"),
        ("ISO 4026", "12", "8.5"),
        ("ISO 4027", "2", "0.5"),
        ("ISO 4027", "6", "1.5"),
        ("ISO 4028", "8", "5.5"),
        ("ISO 4029", "6", "3"),
        ("ISO 4029", "12", "8"),
    ],
)
def test_point_diameters_match_the_iso_tables(standard, size, point):
    row = resolve_standard(standard, None).profile.rows[metric_size(Decimal(size))]
    assert row.point_diameter is not None
    assert row.point_diameter.value_mm == Decimal(point)


def test_socket_dimensions_match_across_the_four_standards():
    rows = [resolve_standard(s, None).profile.rows for s in SET_SCREWS.values()]
    for size in (metric_size(Decimal(item)) for item in SIZES):
        assert (
            len(
                {
                    (r[size].socket_size.value_mm, r[size].socket_depth.value_mm)
                    for r in rows
                }
            )
            == 1
        )
    m12 = rows[0][metric_size(Decimal("12"))]
    assert (m12.socket_size.value_mm, m12.socket_depth.value_mm) == (6, Decimal("4.8"))


def test_dog_length_rows_hold_both_cases_as_limits():
    row = resolve_standard("ISO 4028", None).profile.rows[metric_size(Decimal("6"))]
    assert row.point_length.value_mm == Decimal("3")
    assert row.point_length_short.value_mm == Decimal("1.5")
    assert (
        row.point_length.meaning.value
        == row.point_length_short.meaning.value
        == "minimum"
    )
    assert row.point_length_long_max.value_mm == Decimal("3.25")
    assert row.point_length_short_max.value_mm == Decimal("1.75")


@pytest.mark.parametrize("subtype", SET_SCREWS)
def test_every_standard_row_decodes_at_a_representative_length(subtype):
    for size in SIZES:
        spec = _decode(
            subtype,
            thread=f"M{size}",
            length=f"{max(12, int(float(size) * 3))} mm",
            standard={"id": SET_SCREWS[subtype]},
        ).spec
        assert spec.geometry.coverage_inherent


def test_standard_with_another_subtype_or_unregistered_row_is_rejected():
    _rejects("flat_point_set_screw", "does not cover", standard={"id": "ISO 4027"})
    _rejects(
        "flat_point_set_screw",
        "coarse-pitch",
        thread="M8x1",
        standard={"id": "ISO 4026"},
    )


def test_unsupported_diameter_is_distinct_from_an_invalid_configuration():
    _rejects("flat_point_set_screw", "is not supported", thread="M14")
    # Same diameter-independent invalidity: a socket longer than the screw.
    _rejects(
        "flat_point_set_screw",
        "socket_depth",
        thread="M12",
        length="4 mm",
        dimensions={"socket_depth": "4.8 mm"},
        standard={"id": "ISO 4026"},
    )


def test_set_screw_overrides_apply_only_where_the_form_has_the_feature():
    _rejects(
        "flat_point_set_screw", "does not apply", dimensions={"head_diameter": "9 mm"}
    )
    _rejects(
        "flat_point_set_screw", "does not apply", dimensions={"point_length": "2 mm"}
    )
    _decode("dog_point_set_screw", dimensions={"point_length": "2 mm"})


def test_explicit_dimensions_are_checked_against_standard_maxima():
    _rejects(
        "flat_point_set_screw",
        "exceeds the standard maximum",
        standard={"id": "ISO 4026"},
        dimensions={"point_diameter": "4.5 mm"},
    )
    _rejects(
        "flat_point_set_screw",
        "point_diameter must be smaller",
        dimensions={"point_diameter": "6 mm"},
    )
    _rejects(
        "flat_point_set_screw", "corner diameter", dimensions={"socket_size": "6 mm"}
    )


# Length convention and geometry ----------------------------------------------


@pytest.mark.parametrize("subtype", SET_SCREWS)
def test_nominal_length_is_overall_including_the_point(subtype):
    geometry = _decode(subtype, length="16 mm").spec.geometry
    assert geometry.head.height.value_mm == 0.0
    assert geometry.shank_length_mm == 16.0
    assert geometry.overall_length_mm == 16.0
    assert geometry.threaded_length.value_mm == 16.0
    assert geometry.envelope_diameter_mm == geometry.major_diameter.value_mm
    assert geometry.point is not None and geometry.point.extent_mm < 16.0


@pytest.mark.parametrize("subtype", SET_SCREWS)
def test_drawn_length_equals_the_nominal_length(subtype):
    bounds = rect_t(0, 0, 400, 80)
    geometry, profile = _compose(subtype, bounds, length="16 mm")
    scale = NOMINAL_SCALE * POINTS_PER_MM
    datum = bounds.right - 0.5
    side = [
        primitive_bounds(item)
        for item in profile.primitives
        if primitive_bounds(item).left > datum - 16 * scale - 1
    ]
    assert datum - min(b.left for b in side) == pytest.approx(16 * scale, abs=0.4)


def test_point_profiles():
    r = 3.0
    flat = points.profile(point_shape_t.FLAT, r, 2.0)
    assert flat[0] == (0.0, 2.0)
    assert flat[1] == pytest.approx((1.0, 3.0))  # 45° chamfer
    cone90 = points.profile(point_shape_t.CONE, r, 0.5, included_angle=90.0)
    assert cone90[-1][0] == pytest.approx(2.5)
    cone120 = points.profile(point_shape_t.CONE, r, 0.5, included_angle=120.0)
    assert cone120[-1][0] == pytest.approx(2.5 / math.tan(math.radians(60)))
    dog = points.profile(point_shape_t.DOG, r, 2.0, dog_length=3.0)
    assert dog[:2] == ((0.0, 2.0), (3.0, 2.0))
    assert dog[2] == pytest.approx((4.0, 3.0))
    assert points.extent(point_shape_t.DOG, r, 2.0, 3.0) == pytest.approx(4.0)
    with pytest.raises(ValueError):
        points.profile(point_shape_t.FLAT, r, 3.0)


def test_cone_angle_follows_the_length():
    assert points.cone_angle(3.0, 0.75, 12.0) == 90.0
    assert points.cone_angle(6.0, 1.5, 6.0) == 120.0


@pytest.mark.parametrize(
    ("subtype", "tip", "z", "angle"),
    [
        ("flat_point_set_screw", 4.0, None, None),
        ("cone_point_set_screw", 1.5, None, 90.0),
        ("dog_point_set_screw", 4.0, 3.125, None),
        ("cup_point_set_screw", 3.0, None, None),
    ],
)
def test_resolved_point_geometry_m6(subtype, tip, z, angle):
    point = _decode(
        subtype, length="16 mm", standard={"id": SET_SCREWS[subtype]}
    ).spec.geometry.point
    assert point.diameter.value_mm == tip
    assert point.diameter.provenance is provenance_t.STANDARD_DERIVED
    assert (point.length.value_mm if point.length else None) == z
    assert point.included_angle_deg == angle


def test_dog_length_is_illustrative_and_keeps_its_sources():
    point = _decode(
        "dog_point_set_screw", standard={"id": "ISO 4028"}
    ).spec.geometry.point
    assert point.length.provenance is provenance_t.ILLUSTRATIVE
    assert point.length.sources
    explicit = _decode("dog_point_set_screw", dimensions={"point_length": "2 mm"})
    assert explicit.spec.geometry.point.length.provenance is provenance_t.EXPLICIT


def test_short_screw_uses_the_short_dog_and_never_overruns_its_length():
    point = _decode(
        "dog_point_set_screw", length="6 mm", standard={"id": "ISO 4028"}
    ).spec.geometry.point
    assert point.length.value_mm == 1.5
    assert point.extent_mm <= 3.0
    tiny = _decode(
        "dog_point_set_screw", thread="M12", length="6 mm"
    ).spec.geometry.point
    assert tiny.extent_mm < 6.0


def test_printable_point_longer_than_the_screw_is_rejected():
    _rejects(
        "dog_point_set_screw",
        "must be shorter than the length",
        length="5 mm",
        dimensions={"point_length": "8 mm"},
    )


@pytest.mark.parametrize("subtype", SET_SCREWS)
def test_end_view_shows_the_internal_drive(subtype):
    geometry, profile = _compose(subtype, rect_t(0, 0, 400, 80))
    assert profile.end_view
    recess = [
        item
        for item in profile.primitives
        if getattr(getattr(item, "fill", None), "colour", None) == UNSPECIFIED.recess
    ]
    assert recess, "the hexagon socket is drawn in the end view"


@pytest.mark.parametrize(
    ("subtype", "last_short", "first_long"),
    [
        ("flat_point_set_screw", 4, 5),
        ("cone_point_set_screw", 5, 6),
        ("dog_point_set_screw", 6, 8),
        ("cup_point_set_screw", 5, 6),
    ],
)
def test_m4_set_screw_uses_one_length_case_for_drive_and_point(
    subtype, last_short, first_long
):
    for length, depth, angle, dog in (
        (last_short, 1.5, 120, 1.125),
        (first_long, 2.5, 90, 2.125),
    ):
        geometry, drawing = _compose(
            subtype,
            rect_t(0, 0, 400, 80),
            thread="M4",
            length=f"{length} mm",
            standard={"id": SET_SCREWS[subtype], "edition": "2003"},
        )
        assert geometry.drive.depth.value_mm == depth
        assert geometry.drive.depth.meaning.value == "minimum"
        point = geometry.point
        outline = next(
            item
            for item in drawing.primitives
            if isinstance(item, path_t)
            and item.fill is not None
            and item.fill.colour == UNSPECIFIED.thread
        )
        vertices = [
            command.point
            for command in outline.commands
            if isinstance(command, (move_to_t, line_to_t))
        ]
        tip_x = max(vertex.x for vertex in vertices)
        axis = (
            max(vertex.y for vertex in vertices) + min(vertex.y for vertex in vertices)
        ) / 2
        upper_tip = next(
            vertex for vertex in vertices if vertex.x == tip_x and vertex.y > axis
        )
        index = vertices.index(upper_tip)
        scale = drawing.scale * POINTS_PER_MM
        if subtype == "cone_point_set_screw":
            shoulder = vertices[index - 1]
            drawn_angle = math.degrees(
                2 * math.atan2(shoulder.y - upper_tip.y, tip_x - shoulder.x)
            )
            assert point.included_angle_deg == angle
            assert drawn_angle == pytest.approx(angle)
        if subtype == "dog_point_set_screw":
            assert point.length.value_mm == dog
            assert not point.length.printable
            assert (tip_x - vertices[index - 1].x) / scale == pytest.approx(dog)


@pytest.mark.parametrize(
    ("subtype", "last_short", "first_long"),
    [
        (
            "flat_point_set_screw",
            (3, 3, 3, 4, 5, 6, 8, 10, 12),
            (4, 4, 4, 5, 6, 8, 10, 12, 16),
        ),
        (
            "cone_point_set_screw",
            (3, 3, 4, 5, 6, 6, 8, 10, 12),
            (4, 4, 5, 6, 8, 8, 10, 12, 16),
        ),
        (
            "dog_point_set_screw",
            (3, 4, 5, 6, 6, 8, 10, 12, 16),
            (4, 5, 6, 8, 8, 10, 12, 16, 20),
        ),
        (
            "cup_point_set_screw",
            (2.5, 3, 4, 5, 5, 6, 8, 10, 12),
            (3, 4, 5, 6, 6, 8, 10, 12, 16),
        ),
    ],
)
def test_every_set_screw_engagement_transition(subtype, last_short, first_long):
    for lengths, depths in (
        (last_short, (0.8, 1.2, 1.2, 1.5, 2, 2, 3, 4, 4.8)),
        (first_long, (1.7, 2, 2, 2.5, 3, 3.5, 5, 6, 8)),
    ):
        for size, length, depth in zip(SIZES, lengths, depths, strict=True):
            geometry = _decode(
                subtype,
                thread=f"M{size}",
                length=f"{length} mm",
                standard={"id": SET_SCREWS[subtype]},
            ).spec.screw
            assert geometry.drive.depth.value_mm == depth
            assert geometry.drive.depth.printable


def test_explicit_engagement_above_the_long_minimum_is_preserved():
    spec = {"thread": "M4", "length": "5 mm", "standard": {"id": "ISO 4026"}}
    geometry = _decode(
        "flat_point_set_screw",
        dimensions={"socket_depth": "2.8 mm"},
        **spec,
    ).spec.screw
    assert geometry.drive.depth.value_mm == 2.8
    assert geometry.drive.depth.provenance is provenance_t.EXPLICIT
    _rejects(
        "flat_point_set_screw",
        "below the standard minimum",
        dimensions={"socket_depth": "2.4 mm"},
        **spec,
    )


def test_unlisted_length_and_explicit_z_keep_their_provenance():
    geometry = _decode(
        "dog_point_set_screw",
        length="11 mm",
        standard={"id": "ISO 4028"},
    ).spec.screw
    assert not geometry.drive.depth.printable
    assert geometry.drive.depth.sources
    listed = _decode(
        "dog_point_set_screw", length="12 mm", standard={"id": "ISO 4028"}
    ).spec.screw
    assert listed.drive.depth.printable and listed.drive.depth.value_mm == 3.5
    explicit = _decode(
        "dog_point_set_screw",
        length="8 mm",
        standard={"id": "ISO 4028"},
        dimensions={"point_length": "1.6 mm", "socket_depth": "2.4 mm"},
    ).spec.screw
    assert explicit.point.length.value_mm == 1.6
    assert explicit.drive.depth.value_mm == 2.4
    assert explicit.point.length.provenance is provenance_t.EXPLICIT
    assert explicit.drive.depth.provenance is provenance_t.EXPLICIT


# Property classes and materials ----------------------------------------------


def test_hardness_classes_apply_to_set_screws_and_tensile_classes_do_not():
    spec = _decode("flat_point_set_screw", property_class="45H").spec
    assert spec.material.value == "steel" and spec.material_inferred
    assert (
        _decode("cup_point_set_screw", property_class="A2-21H").spec.material.value
        == "stainless_a2"
    )
    _rejects("flat_point_set_screw", "not under tensile stress", property_class="8.8")
    _rejects("socket_cap_screw", "set screw hardness class", property_class="45H")


def test_standard_hardness_lists_follow_table_2():
    _decode(
        "flat_point_set_screw", standard={"id": "ISO 4026"}, property_class="A4-21H"
    )
    _decode(
        "flat_point_set_screw", standard={"id": "ISO 4026"}, property_class="A1-12H"
    )


def test_stainless_groups_outside_the_material_catalogue_state_no_material():
    spec = _decode("flat_point_set_screw", property_class="A1-12H").spec
    assert spec.material is None
    _rejects(
        "flat_point_set_screw",
        "not in the material catalogue",
        property_class="A3-21H",
        material="stainless_a2",
    )
    _rejects(
        "flat_point_set_screw",
        "does not apply to material",
        property_class="45H",
        material="brass",
    )


def test_unlisted_hardness_classes_are_not_in_the_schema():
    for unlisted in ("14H", "22H", "33H"):
        with pytest.raises(config_error_t):
            _decode("flat_point_set_screw", property_class=unlisted)


# Example job on all layouts --------------------------------------------------


@pytest.mark.parametrize("layout", get_paper_layouts())
def test_set_screw_example_plans_on_every_layout(layout):
    from dataclasses import replace

    job = replace(load_job_config(EXAMPLE), layout=layout)
    plan = preflight_job(job)
    assert plan.pages and not plan.warnings


def test_illustrative_point_diameter_yields_to_an_explicit_dog_length():
    point = _decode(
        "dog_point_set_screw", length="5 mm", dimensions={"point_length": "4.5 mm"}
    ).spec.geometry.point
    assert point is not None and point.length is not None
    assert point.length.value_mm == 4.5
    assert point.length.provenance is provenance_t.EXPLICIT
    assert point.diameter.provenance is provenance_t.ILLUSTRATIVE
    assert 4.5 < point.extent_mm < 5.0
