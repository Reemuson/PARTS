"""WP-05b.1 mechanical refinement and correctness regressions (M01-M07)."""

from __future__ import annotations

import math
from dataclasses import replace
from decimal import Decimal

import pytest

from src.config.models import decode_schema_v1
from src.families.fastener.models import fastener_label_t
from src.core.errors import config_error_t
from src.core.fonts import load_font_family
from src.drawing.primitives import (
    circle_t,
    path_t,
    primitive_bounds,
    text_run_t,
)
from src.families.fastener.presentation import present_fastener
from src.mechanical import resolution
from src.mechanical.appearance import UNSPECIFIED
from src.mechanical.resolution import (
    calculated_dimension,
    provenance_t,
    resolved_dimension_t,
    thread_coverage_t,
)
from src.mechanical.side_profile import (
    NOMINAL_SCALE,
    POINTS_PER_MM,
    compose_screw,
    uses_detailed_thread,
)
from src.mechanical.sources import dimension_meaning_t
from src.mechanical.threads import (
    THREAD_SOURCE,
    parse_thread,
    thread_geometry,
    thread_role_t,
)
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t


def _job(*labels: dict, layout: str = "AVERY_L7144") -> dict:
    return {"schema_version": 1, "title": "t", "layout": layout, "labels": list(labels)}


def _screw(**spec) -> dict:
    label: dict = {"kind": "fastener", "subtype": "socket_cap_screw"}
    if "part_number" in spec:
        label["part_number"] = spec.pop("part_number")
    label["spec"] = {"thread": "M4", "length": "12 mm", **spec}
    return label


def _decode(**spec) -> fastener_label_t:
    label = decode_schema_v1(_job(_screw(**spec))).labels[0]
    assert isinstance(label, fastener_label_t)
    return label


# M01 thread geometry --------------------------------------------------------


@pytest.mark.parametrize("text", ["M3", "M4", "M5", "M6", "M5x0.5", "M6x0.75"])
def test_internal_and_external_minor_diameters_follow_iso_724(text):
    thread = parse_thread(text)
    geometry = thread_geometry(thread)
    pitch = float(thread.pitch_mm)
    h = math.sqrt(3.0) / 2.0 * pitch
    d = float(thread.size.major_diameter_mm)
    assert geometry.internal_minor_diameter_mm == pytest.approx(d - 1.25 * h, abs=1e-6)
    assert geometry.external_minor_diameter_mm == pytest.approx(
        d - 17.0 / 12.0 * h, abs=1e-6
    )
    assert geometry.internal_minor_diameter_mm == pytest.approx(d - 1.082532 * pitch)
    assert geometry.external_minor_diameter_mm == pytest.approx(d - 1.226869 * pitch)
    # The external design-profile root is below the internal basic minor.
    assert geometry.external_minor_diameter_mm < geometry.internal_minor_diameter_mm
    assert geometry.minor_diameter_mm(thread_role_t.INTERNAL) == pytest.approx(
        geometry.internal_minor_diameter_mm
    )
    assert geometry.minor_diameter_mm(thread_role_t.EXTERNAL) == pytest.approx(
        geometry.external_minor_diameter_mm
    )


def test_screw_illustration_uses_the_external_design_minor():
    geometry = _decode().spec.geometry
    assert geometry.external_minor_diameter.value_mm == pytest.approx(
        4 - 1.226869 * 0.7
    )
    assert geometry.external_minor_diameter.meaning is dimension_meaning_t.REFERENCE
    assert THREAD_SOURCE in geometry.external_minor_diameter.sources
    assert "reference" in THREAD_SOURCE.limitation.lower()


# M02 provenance -------------------------------------------------------------


def test_standard_derived_dimensions_keep_meaning_and_source():
    geometry = _decode(standard={"id": "ISO 4762"}).spec.geometry
    assert geometry.drive is not None
    for item, meaning in (
        (geometry.head.diameter, dimension_meaning_t.MAXIMUM),
        (geometry.head.height, dimension_meaning_t.MAXIMUM),
        (geometry.drive.size, dimension_meaning_t.NOMINAL),
        (geometry.drive.depth, dimension_meaning_t.MINIMUM),
    ):
        assert item is not None
        assert item.provenance is provenance_t.STANDARD_DERIVED
        assert item.meaning is meaning
        assert item.sources and item.sources[0].source_id == "iso4762-2004-catalogues"


def test_reference_thread_length_stays_illustrative_and_keeps_its_source():
    geometry = _decode(standard={"id": "ISO 4762"}, length="40 mm").spec.geometry
    threaded = geometry.threaded_length
    assert threaded.provenance is provenance_t.ILLUSTRATIVE
    assert not threaded.printable
    assert threaded.sources and threaded.basis


def test_calculation_takes_the_weakest_input_provenance_and_all_sources():
    printable = resolved_dimension_t(
        4.0, provenance_t.EXPLICIT, dimension_meaning_t.NOMINAL, (THREAD_SOURCE,)
    )
    guess = resolved_dimension_t(2.0, provenance_t.ILLUSTRATIVE)
    mixed = calculated_dimension(6.0, None, "sum", printable, guess)
    assert mixed.provenance is provenance_t.ILLUSTRATIVE
    assert not mixed.printable
    assert mixed.sources == (THREAD_SOURCE,)
    unknown = calculated_dimension(
        1.0, None, "x", mixed, resolved_dimension_t(0.0, provenance_t.UNKNOWN)
    )
    assert unknown.provenance is provenance_t.UNKNOWN
    assert calculated_dimension(1.0, None, "x", printable).printable


def test_full_coverage_thread_length_is_calculated_from_length():
    geometry = _decode(thread_coverage="full").spec.geometry
    assert geometry.threaded_length.provenance is provenance_t.CALCULATED
    assert geometry.threaded_length.value_mm == geometry.length.value_mm
    assert geometry.threaded_length.basis


# Thread coverage ------------------------------------------------------------


@pytest.mark.parametrize(
    ("spec", "line", "printable"),
    [
        ({"thread_coverage": "full"}, "Fully threaded", True),
        (
            {"thread_coverage": "partial", "thread_length": "8 mm"},
            "Thread Length = 8 mm",
            True,
        ),
        ({"thread_coverage": "partial"}, "Partially threaded", False),
        ({}, None, False),
    ],
)
def test_thread_coverage_presentation(spec, line, printable):
    label = _decode(**spec)
    lines = present_fastener(None, label.spec).specification_lines
    if line is None:
        assert len(lines) == 1
    else:
        assert line in lines
    assert label.spec.geometry.threaded_length.printable is printable


def test_unspecified_coverage_never_prints_a_thread_length():
    label = _decode(standard={"id": "ISO 4762"}, length="40 mm")
    assert label.spec.geometry.coverage is thread_coverage_t.PARTIAL
    assert label.spec.geometry.coverage_inherent
    assert not label.spec.geometry.threaded_length.printable
    lines = present_fastener(None, label.spec).specification_lines
    assert not any("hread" in line for line in lines)


@pytest.mark.parametrize(
    ("size", "last_full", "first_partial", "reference"),
    [
        ("M2", 16, 20, 16),
        ("M2.5", 20, 25, 17),
        ("M3", 20, 25, 18),
        ("M4", 25, 30, 20),
        ("M5", 25, 30, 22),
        ("M6", 30, 35, 24),
        ("M8", 35, 40, 28),
        ("M10", 40, 45, 32),
        ("M12", 50, 55, 36),
    ],
)
def test_iso4762_preferred_thread_coverage(size, last_full, first_partial, reference):
    from src.drawing.primitives import rectangle_t
    from src.mechanical.side_profile import POINTS_PER_MM

    for length, coverage, span in (
        (last_full, thread_coverage_t.FULL, last_full),
        (first_partial, thread_coverage_t.PARTIAL, reference),
    ):
        geometry = _decode(
            standard={"id": "ISO 4762", "edition": "2004"},
            thread=size,
            length=f"{length} mm",
        ).spec.screw
        assert geometry.coverage is coverage
        assert geometry.threaded_length.value_mm == span
        assert geometry.threaded_length.provenance is provenance_t.ILLUSTRATIVE
        drawing = _profile(f"{length} mm", rect_t(0, 0, 400, 80), thread=size)
        grips = [
            item.bounds.width
            for item in drawing.primitives
            if isinstance(item, rectangle_t)
        ]
        assert grips == pytest.approx(
            [] if span == length else [(length - span) * drawing.scale * POINTS_PER_MM]
        )


def test_as1420_and_historical_din912_have_separate_illustrations():
    for standard, edition, span in (
        ("AS 1420", "2008", 27),
        ("DIN 912", "1983", 22),
    ):
        geometry = _decode(
            standard={"id": standard, "edition": edition},
            thread="M5",
            length="27 mm",
        ).spec.screw
        assert geometry.standard.identity.designation == standard
        assert geometry.threaded_length.value_mm == span
        assert not geometry.threaded_length.printable


def test_explicit_full_socket_cap_can_allow_three_incomplete_pitches():
    geometry = _decode(
        standard={"id": "ISO 4762"},
        thread="M5",
        length="25 mm",
        thread_length="22.6 mm",
        thread_coverage="full",
    ).spec.screw
    assert geometry.coverage is thread_coverage_t.FULL
    assert geometry.threaded_length.value_mm == 22.6
    assert geometry.threaded_length.provenance is provenance_t.EXPLICIT


def test_explicit_full_long_socket_cap_uses_the_supplied_span():
    geometry = _decode(
        standard={"id": "ISO 4762"},
        thread="M5",
        length="30 mm",
        thread_length="30 mm",
        thread_coverage="full",
    ).spec.screw
    assert geometry.coverage is thread_coverage_t.FULL
    assert geometry.threaded_length.value_mm == 30
    assert geometry.threaded_length.provenance is provenance_t.EXPLICIT


def test_supplier_sample_retains_its_measured_thread_span():
    from src.config.config_loader import load_job_config

    job = load_job_config("config/fixtures/metric_supplier_identified.json")
    spec = next(
        label.spec
        for label in job.labels
        if isinstance(label, fastener_label_t)
        and label.spec.supplier_part_number == "CASE-07"
    )
    assert spec.screw.standard.identity.designation == "ISO 4762"
    assert spec.screw.length.value_mm == 80
    assert spec.screw.coverage is thread_coverage_t.PARTIAL
    assert spec.screw.threaded_length.value_mm == 22
    assert spec.screw.threaded_length.provenance is provenance_t.EXPLICIT
    assert "Thread Length = 22 mm" in present_fastener(None, spec).specification_lines


# M03 socket geometry --------------------------------------------------------


def test_explicit_socket_corner_outside_the_head_is_rejected():
    # s = 5.0 is below dk = 5.5 but its corner diameter 5.77 is not.
    with pytest.raises(config_error_t) as raised:
        _decode(dimensions={"head_diameter": "5.5 mm", "socket_size": "5 mm"})
    assert "corner diameter" in (raised.value.detail or "")


def test_explicit_socket_corner_just_inside_the_head_is_accepted():
    geometry = _decode(
        dimensions={"head_diameter": "5.8 mm", "socket_size": "5 mm"}
    ).spec.geometry
    assert geometry.drive.corner_diameter_mm == pytest.approx(2 * 5 / math.sqrt(3))
    assert geometry.drive.corner_diameter_mm < geometry.head.diameter.value_mm


def test_corner_diameter_marginally_above_the_head_is_rejected():
    # Corner diameter of s = 5 is 5.7735 mm.
    with pytest.raises(config_error_t):
        _decode(dimensions={"head_diameter": "5.77 mm", "socket_size": "5 mm"})
    _decode(dimensions={"head_diameter": "5.78 mm", "socket_size": "5 mm"})


def test_illustrative_head_grows_for_an_explicit_socket_without_rejecting():
    geometry = _decode(thread="M4", dimensions={"socket_size": "6 mm"}).spec.geometry
    assert geometry.head.diameter.provenance is provenance_t.ILLUSTRATIVE
    assert geometry.drive.corner_diameter_mm < geometry.head.diameter.value_mm
    assert geometry.drive.size.value_mm == 6.0


def test_illustrative_socket_yields_to_an_explicit_small_head():
    geometry = _decode(
        thread="M6", dimensions={"head_diameter": "6.5 mm"}
    ).spec.geometry
    assert geometry.drive.size.provenance is provenance_t.ILLUSTRATIVE
    assert geometry.drive.corner_diameter_mm < 6.5


def test_illustrative_depth_never_rejects_an_explicit_thin_head():
    geometry = _decode(thread="M6", dimensions={"head_height": "2 mm"}).spec.geometry
    assert geometry.drive.depth.value_mm < 2.0
    assert geometry.drive.depth.provenance is provenance_t.ILLUSTRATIVE


def test_registered_standard_rows_have_sockets_inside_their_heads():
    for size in ("M3", "M4", "M5", "M6"):
        geometry = _decode(thread=size, standard={"id": "ISO 4762"}).spec.geometry
        assert geometry.drive.corner_diameter_mm < geometry.head.diameter.value_mm
        assert geometry.drive.depth.value_mm < geometry.head.height.value_mm


# M04 / M05 identity and single resolution -----------------------------------


def test_selected_standard_is_held_once_and_profile_identity_separately():
    iso = _decode(standard={"id": "ISO 4762"}).spec
    as_ = _decode(standard={"id": "AS 1420"}).spec
    assert not hasattr(iso.geometry, "request")
    assert iso.standard is iso.geometry.standard
    assert iso.standard.identity.designation == "ISO 4762"
    assert as_.standard.identity.designation == "AS 1420"
    assert iso.geometry.profile_id == as_.geometry.profile_id == "iso-4762-2004"
    assert _decode().spec.standard is None
    assert _decode().spec.geometry.profile_id is None


def test_geometry_is_resolved_once_per_decoded_component(monkeypatch):
    calls = 0
    real = resolution.resolve_screw

    def counting(request):
        nonlocal calls
        calls += 1
        return real(request)

    import src.families.fastener.decode as decode_module

    monkeypatch.setattr(decode_module, "resolve_screw", counting)
    job = decode_schema_v1(_job(_screw(standard={"id": "ISO 4762"})))
    assert calls == 1
    monkeypatch.setattr(
        resolution,
        "resolve_screw",
        lambda request: pytest.fail("geometry resolved again after decode"),
    )
    preflight_job(job)
    assert calls == 1


# Stacked layout (M07) -------------------------------------------------------


def _plan(label: dict, layout: str = "AVERY_L7144"):
    plan = preflight_job(decode_schema_v1(_job(label, layout=layout)))
    return plan, plan.pages[0].labels[0]


def _illustration_box(label_plan) -> rect_t:
    boxes = [
        primitive_bounds(item)
        for illustration in label_plan.illustrations
        for item in illustration.primitives
    ]
    return rect_t(
        min(b.left for b in boxes),
        min(b.bottom for b in boxes),
        max(b.right for b in boxes) - min(b.left for b in boxes),
        max(b.top for b in boxes) - min(b.bottom for b in boxes),
    )


def _text_top(label_plan) -> float:
    """Ink top of the title row (title baseline plus its ascent)."""
    metrics = reportlab_font_metrics_t()
    title = next(i for i in label_plan.primitives if isinstance(i, text_run_t))
    ascent, _ = metrics.ascent_descent(title.style.font_name, title.style.font_size)
    return title.origin.y + ascent


def _text_bottom(label_plan) -> float:
    return min(
        primitive_bounds(item).bottom
        for item in label_plan.primitives
        if isinstance(item, text_run_t)
    )


@pytest.mark.parametrize("layout", sorted(get_paper_layouts()))
def test_text_is_top_aligned_and_space_follows_content(layout):
    few = _plan(_screw(), layout)[1]
    many = _plan(
        _screw(
            standard={"id": "ISO 4762"},
            property_class="8.8",
            finish="zinc_clear",
            thread_coverage="partial",
            thread_length="8 mm",
            manufacturer="Maker",
            supplier="Supplier",
        ),
        layout,
    )[1]
    assert _text_top(few) == pytest.approx(_text_top(many), abs=0.01)
    assert _text_bottom(many) < _text_bottom(few)
    # Fewer lines leave more height to the illustration region; it never
    # overlaps the text ink.
    assert _illustration_box(few).top <= _text_bottom(few)
    assert _illustration_box(many).top <= _text_bottom(many)
    cell = few.cell
    assert _text_top(few) < cell.top


def test_top_alignment_holds_for_long_part_numbers_and_all_line_counts():
    tops = []
    for spec in (
        {"part_number": "A"},
        {"part_number": "LONG-PART-NUMBER-0123456789"},
        {"part_number": "X", "manufacturer": "M", "supplier": "S"},
    ):
        label = _plan(_screw(**spec))[1]
        tops.append(_text_top(label))
        assert _illustration_box(label).top <= _text_bottom(label)
    assert max(tops) - min(tops) < 0.6  # title ascent shrinks with the title size


def test_unused_text_height_goes_to_the_illustration_region():
    # A tall M6 screw is limited by region height on a short stack of text.
    plan_few, few = _plan(_screw(thread="M6", length="8 mm"), "AVERY_L7144")
    many = _plan(
        _screw(
            thread="M6",
            length="8 mm",
            property_class="8.8",
            finish="zinc_clear",
            thread_coverage="partial",
            thread_length="4 mm",
            manufacturer="Maker",
            supplier="Supplier",
        )
    )[1]
    assert _illustration_box(few).height >= _illustration_box(many).height - 1e-6


# Side profile (M06) ---------------------------------------------------------


def _profile(length: str, bounds: rect_t, thread="M6", layout_scale=1.0, **spec):
    geometry = _decode(
        standard={"id": "ISO 4762"}, thread=thread, length=length, **spec
    ).spec.screw
    return compose_screw(
        geometry,
        UNSPECIFIED,
        bounds,
        load_font_family(),
        reportlab_font_metrics_t(),
        layout_scale,
    )


def _boxes(profile):
    return [primitive_bounds(item) for item in profile.primitives]


def test_end_view_sits_immediately_left_of_the_head_with_a_fixed_gap():
    for length in ("8 mm", "12 mm", "16 mm"):
        profile = _profile(length, rect_t(0.0, 0.0, 100.0, 20.0))
        assert profile.end_view
        circle = next(i for i in profile.primitives if isinstance(i, circle_t))
        head = [
            primitive_bounds(i)
            for i in profile.primitives
            if not isinstance(i, (circle_t, text_run_t))
            and i is not circle
            and not isinstance(i, path_t)
        ]
        head_left = min(b.left for b in head)
        end = primitive_bounds(circle)
        # Stroke adds half an edge width either side; the gap is between
        # the geometric outlines.
        assert head_left - end.right == pytest.approx(2.0, abs=0.35)


def test_end_view_gap_scales_with_the_layout_scale():
    narrow = _profile("12 mm", rect_t(0.0, 0.0, 150.0, 30.0), layout_scale=1.0)
    wide = _profile("12 mm", rect_t(0.0, 0.0, 150.0, 30.0), layout_scale=1.35)

    def gap(profile):
        circle = next(i for i in profile.primitives if isinstance(i, circle_t))
        left = min(
            primitive_bounds(i).left
            for i in profile.primitives
            if not isinstance(i, (circle_t, text_run_t))
            and primitive_bounds(i).left >= primitive_bounds(circle).right - 1e-9
        )
        return left - primitive_bounds(circle).right

    assert gap(wide) > gap(narrow)


def test_end_view_is_omitted_when_it_would_not_fit_and_never_shrinks_the_profile():
    # 24 + 6 = 30 mm part at 1:2 is 42.5 pt; the end view needs 14 pt + gap.
    tight = _profile("24 mm", rect_t(0.0, 0.0, 50.0, 20.0))
    roomy = _profile("24 mm", rect_t(0.0, 0.0, 200.0, 20.0))
    assert not tight.end_view and roomy.end_view
    assert tight.scale == pytest.approx(NOMINAL_SCALE)
    assert roomy.scale == pytest.approx(NOMINAL_SCALE)


def test_reduced_profile_with_scale_mark_keeps_the_end_view_when_it_fits():
    profile = _profile("60 mm", rect_t(0.0, 0.0, 300.0, 12.0))
    assert profile.scale < NOMINAL_SCALE
    marks = [i for i in profile.primitives if isinstance(i, text_run_t)]
    assert len(marks) == 1 and marks[0].text.endswith("%")
    assert " " not in marks[0].text
    # Height limited: the head is 10 mm and the region only 12 pt.
    assert profile.end_view
    mark_box = primitive_bounds(marks[0])
    circle = next(i for i in profile.primitives if isinstance(i, circle_t))
    end = primitive_bounds(circle)
    gap = 2.0
    assert (
        end.left >= mark_box.right + gap - 1e-9
        or end.bottom >= mark_box.top + gap - 1e-9
    )


def test_end_view_never_overlaps_or_obscures_the_scale_mark():
    for width in (60.0, 80.0, 100.0, 140.0, 200.0):
        profile = _profile("60 mm", rect_t(0.0, 0.0, width, 20.0))
        marks = [i for i in profile.primitives if isinstance(i, text_run_t)]
        if not profile.end_view or not marks:
            continue
        mark = primitive_bounds(marks[0])
        circle = next(i for i in profile.primitives if isinstance(i, circle_t))
        end = primitive_bounds(circle)
        separated = (
            end.left >= mark.right + 2.0 - 1e-9
            or end.bottom >= mark.top + 2.0 - 1e-9
            or end.top <= mark.bottom - 2.0 + 1e-9
        )
        assert separated


def test_socket_depth_hint_line_is_removed():
    from src.drawing.primitives import line_t, rounded_rectangle_t

    profile = _profile("12 mm", rect_t(0.0, 0.0, 100.0, 20.0))
    head = next(i for i in profile.primitives if isinstance(i, rounded_rectangle_t))
    inside = [
        i
        for i in profile.primitives
        if isinstance(i, line_t) and head.bounds.contains(primitive_bounds(i))
    ]
    assert not inside


# Thread rendering threshold -------------------------------------------------


@pytest.mark.parametrize(
    ("drawn_pitch", "detailed"),
    [(0.9 - 1e-9, False), (0.9, True), (0.9 + 1e-9, True)],
)
def test_detailed_thread_threshold(drawn_pitch, detailed):
    assert uses_detailed_thread(drawn_pitch) is detailed


def _vertex_count(profile) -> int:
    return max(len(p.commands) for p in profile.primitives if isinstance(p, path_t))


def test_rendering_follows_the_physical_drawn_pitch_not_the_designation():
    bounds = rect_t(0.0, 0.0, 120.0, 20.0)
    for thread, expected in (
        ("M3", False),  # 0.5 mm
        ("M4", True),  # 0.7 mm
        ("M5", True),  # 0.8 mm
        ("M6", True),  # 1.0 mm
    ):
        profile = _profile("10 mm", bounds, thread=thread)
        drawn = float(parse_thread(thread).pitch_mm) * profile.scale * POINTS_PER_MM
        assert uses_detailed_thread(drawn) is expected
        assert (_vertex_count(profile) > 12) is expected
    for width, expected in ((60.0, False), (85.0, True)):
        reduced = _profile("60 mm", rect_t(0.0, 0.0, width, 20.0))
        drawn = reduced.scale * POINTS_PER_MM  # M6 coarse has 1 mm pitch
        assert reduced.scale < NOMINAL_SCALE
        assert uses_detailed_thread(drawn) is expected
        assert (_vertex_count(reduced) > 12) is expected


def test_fine_pitch_is_drawn_from_its_own_physical_pitch():
    coarse = _profile("10 mm", rect_t(0.0, 0.0, 120.0, 20.0), thread="M5")
    label = _decode(thread="M5x0.5", length="10 mm")
    fine = compose_screw(
        label.spec.screw,
        UNSPECIFIED,
        rect_t(0.0, 0.0, 120.0, 20.0),
        load_font_family(),
        reportlab_font_metrics_t(),
    )
    assert _vertex_count(coarse) > 12
    assert _vertex_count(fine) <= 12  # 0.5 mm at 1:2 is below the threshold


@pytest.mark.parametrize("thread", ["M3", "M6"])
@pytest.mark.parametrize("layout_scale", [1.0, 1.3])
def test_thread_strokes_are_local_to_the_side_thread(thread, layout_scale):
    from src.drawing.primitives import line_t, rounded_rectangle_t

    profile = _profile("12 mm", rect_t(0.0, 0.0, 100.0, 30.0), thread, layout_scale)
    outline = next(
        item
        for item in profile.primitives
        if isinstance(item, path_t)
        and item.fill is not None
        and item.fill.colour == UNSPECIFIED.thread
    )
    assert outline.stroke.width == pytest.approx(0.20 * layout_scale)
    thread_lines = [item for item in profile.primitives if isinstance(item, line_t)]
    assert thread_lines
    assert all(
        item.stroke.width == pytest.approx(0.14 * layout_scale) for item in thread_lines
    )
    head = next(
        item for item in profile.primitives if isinstance(item, rounded_rectangle_t)
    )
    assert head.stroke.width == pytest.approx(0.30 * layout_scale)


def test_detailed_thread_keeps_three_quarters_of_the_reference_depth():
    from src.drawing.primitives import line_to_t

    bounds = rect_t(0.0, 0.0, 120.0, 20.0)
    profile = _profile("10 mm", bounds)
    outline = max(
        (item for item in profile.primitives if isinstance(item, path_t)),
        key=lambda item: len(item.commands),
    )
    first_root = outline.commands[1]
    first_crest = outline.commands[2]
    assert isinstance(first_root, line_to_t) and isinstance(first_crest, line_to_t)
    screw = _decode(thread="M6", length="10 mm").spec.screw
    radial_depth = (
        screw.major_diameter.value_mm - screw.external_minor_diameter.value_mm
    ) / 2.0
    drawn_depth = radial_depth * profile.scale * POINTS_PER_MM
    assert first_crest.point.y - first_root.point.y == pytest.approx(0.75 * drawn_depth)


# Bounds, uniform scale and datum --------------------------------------------


@pytest.mark.parametrize("layout", sorted(get_paper_layouts()))
def test_illustration_stays_in_bounds_on_a_common_tip_datum(layout):
    tips = set()
    scales = set()
    for length in ("6 mm", "12 mm", "30 mm", "80 mm"):
        plan, label = _plan(
            _screw(standard={"id": "ISO 4762"}, thread="M5", length=length), layout
        )
        box = _illustration_box(label)
        assert label.cell.contains(box)
        tips.add(round(box.right, 6))
        percent = [
            i for i in label.illustrations[0].primitives if isinstance(i, text_run_t)
        ]
        scales.add(bool(percent))
    assert len(tips) == 1  # every tip lands on the same datum
    assert scales == {False, True} or scales == {False}


def test_uniform_scale_applies_to_the_whole_assembly():
    bounds = rect_t(0.0, 0.0, 80.0, 20.0)
    profile = _profile("60 mm", bounds)
    boxes = _boxes(profile)
    # Overall extent equals (length + head height) at the one reported scale
    # within edge-width tolerance; the head height is drawn at that scale too.
    geometry = _decode(standard={"id": "ISO 4762"}, thread="M6", length="60 mm").spec
    expected = (
        (60.0 + geometry.geometry.head.height.value_mm) * profile.scale * POINTS_PER_MM
    )
    shank_head = [
        b
        for b, i in zip(boxes, profile.primitives, strict=True)
        if not isinstance(i, (circle_t, text_run_t))
    ]
    extent = max(b.right for b in shank_head) - min(b.left for b in shank_head)
    assert extent == pytest.approx(expected, abs=0.6)


# Presentation formatting ----------------------------------------------------


def test_presentation_formats():
    plain = present_fastener(None, _decode(thread="M5x0.5", length="20 mm").spec)
    assert plain.title == "M5 × 0.5 × 20"
    assert plain.specification_lines[0] == "P = 0.5 mm"
    coarse = present_fastener(None, _decode().spec)
    assert coarse.title == "M4 × 12"
    assert coarse.specification_lines[0] == "P = 0.7 mm"
    partial = present_fastener(
        None,
        _decode(
            thread="M5",
            length="30 mm",
            thread_coverage="partial",
            thread_length="22 mm",
        ).spec,
    )
    assert "Thread Length = 22 mm" in partial.specification_lines
    iso = present_fastener(None, _decode(standard={"id": "ISO 4762"}).spec)
    assert iso.secondary_text == "ISO 4762 Socket Head Cap Screw"


def test_scale_mark_is_a_compact_percentage():
    profile = _profile("60 mm", rect_t(0.0, 0.0, 80.0, 20.0))
    mark = next(i for i in profile.primitives if isinstance(i, text_run_t))
    assert mark.text.endswith("%") and mark.text[:-1].isdigit()


def test_replace_does_not_leave_a_stale_geometry():
    # fastener_spec_t carries only the resolved record.
    spec = _decode().spec
    assert replace(spec, finish=None).geometry is spec.geometry


def test_length_text_keeps_decimal_lengths():
    assert present_fastener(None, _decode(length="12.5 mm").spec).title == "M4 × 12.5"
    assert Decimal("12.5") == Decimal(repr(12.5))
