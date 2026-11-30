"""WP-05c metric screw and bolt forms: catalogue, resolution and drawing."""

from __future__ import annotations

from src.mechanical.threads import metric_size

import math
from decimal import Decimal
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.families.fastener.models import fastener_label_t
from src.core.errors import config_error_t
from src.core.fonts import load_font_family
from src.drawing.primitives import curve_to_t, path_t, primitive_bounds, rectangle_t
from src.families.fastener.presentation import present_fastener
from src.mechanical.appearance import UNSPECIFIED
from src.mechanical.forms import (
    FORMS,
    component_form_t,
    head_shape_t,
    length_convention_t,
)
from src.mechanical.resolution import hexagon_corner_diameter, provenance_t
from src.core.units import POINTS_PER_MM
from src.mechanical.side_profile import NOMINAL_SCALE, compose_screw
from src.mechanical.sources import dimension_meaning_t
from src.mechanical.standards import PRODUCT_STANDARDS, resolve_standard
from src.mechanical.threads import parse_thread, thread_series_t
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t
from tools.generate_review_galleries import FASTENER_JOBS

WORKSHOP_DIAMETERS = ("2", "2.5", "3", "4", "5", "6", "8", "10", "12")


def _job(*labels: dict, layout: str = "AVERY_L7144") -> dict:
    return {"schema_version": 1, "title": "t", "layout": layout, "labels": list(labels)}


def _label(subtype: str, **spec) -> dict:
    label: dict = {"kind": "fastener", "subtype": subtype}
    if "part_number" in spec:
        label["part_number"] = spec.pop("part_number")
    label["spec"] = {"thread": "M6", "length": "20 mm", **spec}
    return label


def _decode(subtype: str, **spec) -> fastener_label_t:
    label = decode_schema_v1(_job(_label(subtype, **spec))).labels[0]
    assert isinstance(label, fastener_label_t)
    return label


def _rejects(subtype: str, match: str, **spec) -> None:
    with pytest.raises(config_error_t) as error:
        _decode(subtype, **spec)
    assert match in str(error.value.detail)


# Thread catalogue -----------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "pitch", "series"),
    [
        ("M2", "0.4", thread_series_t.COARSE),
        ("M2.5", "0.45", thread_series_t.COARSE),
        ("M8", "1.25", thread_series_t.COARSE),
        ("M10", "1.5", thread_series_t.COARSE),
        ("M12", "1.75", thread_series_t.COARSE),
        ("M2x0.25", "0.25", thread_series_t.FINE),
        ("M8x0.75", "0.75", thread_series_t.FINE),
        ("M10x1.25", "1.25", thread_series_t.FINE),
        ("M12x1.5", "1.5", thread_series_t.FINE),
    ],
)
def test_iso_261_catalogue_covers_the_workshop_diameters(text, pitch, series):
    thread = parse_thread(text)
    assert thread.pitch_mm == Decimal(pitch)
    assert thread.series is series


def test_fine_pitch_is_independent_of_product_standards():
    # Catalogued, usable without a standard, rejected by a coarse-only one.
    assert _decode("hex_screw", thread="M10x1.25").spec.geometry.pitch.value_mm == 1.25
    _rejects(
        "hex_screw", "coarse-pitch", thread="M10x1.25", standard={"id": "ISO 4017"}
    )


# Standards catalogue ---------------------------------------------------------


# Screw and bolt forms; nuts are covered by tests/test_nuts.py.
SCREW_FORMS = {
    subtype: form
    for subtype, form in FORMS.items()
    if isinstance(form, component_form_t)
}
EXPECTED_COVERAGE = {
    "ISO 4762": WORKSHOP_DIAMETERS,
    "ISO 7380": ("3", "4", "5"),
    "DIN 912": ("4", "5"),
    "DIN 934": ("4", "5"),
    "DIN 985": ("5",),
    "AS 1420": WORKSHOP_DIAMETERS,
    "ISO 7380-1": WORKSHOP_DIAMETERS[2:],
    "ISO 7380-2": WORKSHOP_DIAMETERS[2:],
    "ISO 10642": WORKSHOP_DIAMETERS[2:],
    "ISO 4014": WORKSHOP_DIAMETERS[2:],
    "AS 1110.1": WORKSHOP_DIAMETERS[2:],
    "ISO 4017": WORKSHOP_DIAMETERS,
    "AS 1110.2": WORKSHOP_DIAMETERS,
    "ISO 4026": WORKSHOP_DIAMETERS,
    "ISO 4027": WORKSHOP_DIAMETERS,
    "ISO 4028": WORKSHOP_DIAMETERS,
    "ISO 4029": WORKSHOP_DIAMETERS,
    "ISO 4032": WORKSHOP_DIAMETERS,
    "AS 1112.1": WORKSHOP_DIAMETERS,
    "ISO 4033": WORKSHOP_DIAMETERS[4:],
    "ISO 4035": WORKSHOP_DIAMETERS,
    "ISO 7040": WORKSHOP_DIAMETERS[2:],
    "ISO 10511": WORKSHOP_DIAMETERS[2:],
    "ISO 7089": WORKSHOP_DIAMETERS,
    "ISO 7090": WORKSHOP_DIAMETERS[4:],
    "ISO 7092": WORKSHOP_DIAMETERS,
    "ISO 7093-1": WORKSHOP_DIAMETERS[2:],
}


@pytest.mark.parametrize(("standard_id", "sizes"), EXPECTED_COVERAGE.items())
def test_registered_rows_are_exactly_the_corroborated_coverage(standard_id, sizes):
    rows = resolve_standard(standard_id, None).profile.rows
    assert set(rows) == {metric_size(Decimal(size)) for size in sizes}


def test_catalogue_registers_every_standard_once():
    # ASME inch standards are covered by tests/test_asme.py.
    metric_standards = {key for key in PRODUCT_STANDARDS if not key.startswith("ASME")}
    assert metric_standards == set(EXPECTED_COVERAGE)


@pytest.mark.parametrize("standard_id", EXPECTED_COVERAGE)
def test_every_standard_dimension_has_a_source_and_meaning(standard_id):
    for row in resolve_standard(standard_id, None).profile.rows.values():
        for name in row.__slots__:
            item = getattr(row, name)
            if item is not None:
                assert item.source.citation and item.source.limitation
                assert isinstance(item.meaning, dimension_meaning_t)


def test_uncorroborated_reference_thread_lengths_are_not_encoded():
    for standard_id in ("ISO 7380", "ISO 7380-2", "ISO 10642", "ISO 4017"):
        profile = resolve_standard(standard_id, None).profile
        assert all(row.thread_length is None for row in profile.rows.values())
    rows = resolve_standard("ISO 7380-1", None).profile.rows
    b = rows[metric_size(Decimal("8"))].thread_length
    assert b is not None and b.value_mm == Decimal("28")


def test_button_head_parts_share_k_s_t_but_not_head_diameter():
    one = resolve_standard("ISO 7380-1", None).profile.rows[metric_size(Decimal("6"))]
    two = resolve_standard("ISO 7380-2", None).profile.rows[metric_size(Decimal("6"))]
    assert one.head_height == two.head_height
    assert one.socket_size == two.socket_size
    assert one.head_diameter.value_mm == Decimal("10.5")
    assert two.head_diameter.value_mm == Decimal("10")
    assert two.flange_diameter.value_mm == Decimal("13.6")
    assert two.flange_thickness.meaning is dimension_meaning_t.MAXIMUM


def test_hexagon_head_bolt_and_screw_share_one_head_table():
    bolt = resolve_standard("ISO 4014", None).profile
    screw = resolve_standard("ISO 4017", None).profile
    assert bolt.form.head is screw.form.head is head_shape_t.HEXAGON
    for size, row in bolt.rows.items():
        other = screw.rows[size]
        assert row.head_height == other.head_height
        assert row.across_flats == other.across_flats
        assert row.across_corners == other.across_corners
    m10 = screw.rows[metric_size(Decimal("10"))]
    assert m10.across_flats.value_mm == Decimal("16")  # ISO, not DIN 933's 17
    assert m10.across_corners.meaning is dimension_meaning_t.MINIMUM


@pytest.mark.parametrize(
    ("length", "span"),
    [(125, 30), (126, 36), (200, 36), (201, 49)],
)
def test_iso_4014_reference_b_bands_seed_the_drawn_grip(length, span):
    geometry = _decode(
        "hex_bolt", thread="M12", length=f"{length} mm", standard={"id": "ISO 4014"}
    ).spec.screw
    assert geometry.threaded_length.value_mm == span
    assert geometry.threaded_length.provenance is provenance_t.ILLUSTRATIVE
    drawing = compose_screw(
        geometry,
        UNSPECIFIED,
        rect_t(0, 0, 500, 60),
        load_font_family(),
        reportlab_font_metrics_t(),
    )
    grip = next(item for item in drawing.primitives if isinstance(item, rectangle_t))
    assert grip.bounds.width / (drawing.scale * POINTS_PER_MM) == pytest.approx(
        length - span
    )


def test_as1110_1_preserves_explicit_thread_length():
    geometry = _decode(
        "hex_bolt",
        thread="M8",
        length="50 mm",
        standard={"id": "AS 1110.1", "edition": "2015"},
        thread_length="19 mm",
    ).spec.screw
    assert geometry.threaded_length.value_mm == 19
    assert geometry.threaded_length.provenance is provenance_t.EXPLICIT


@pytest.mark.parametrize(
    ("adoption", "adopted", "edition"),
    [("AS 1110.1", "ISO 4014", "2011"), ("AS 1110.2", "ISO 4017", "2014")],
)
def test_australian_adoptions_share_the_profile_and_keep_their_identity(
    adoption, adopted, edition
):
    standard = resolve_standard(adoption, None)
    assert standard.identity.edition == "2015"
    assert standard.profile is resolve_standard(adopted, None).profile
    assert standard.equivalence is not None
    assert standard.equivalence.adopts.designation == adopted
    assert standard.equivalence.adopts.edition == edition
    assert standard.equivalence.evidence


def test_editions_follow_the_corroborated_tables():
    editions = {
        key: value[-1].identity.edition for key, value in PRODUCT_STANDARDS.items()
    }
    assert editions["ISO 7380-1"] == editions["ISO 7380-2"] == "2022"
    assert editions["ISO 10642"] == "2004"
    assert editions["ISO 4014"] == "2011"
    assert editions["ISO 4017"] == "2014"


def test_diameters_outside_a_standard_scope_are_rejected_not_invented():
    _rejects(
        "button_head_screw",
        "no registered row",
        thread="M2",
        standard={"id": "ISO 7380-1"},
    )
    _rejects(
        "hex_bolt", "no registered row", thread="M2.5", standard={"id": "ISO 4014"}
    )
    # The same diameter as a generic part is legitimate.
    assert _decode("hex_bolt", thread="M2.5").spec.standard is None


def test_standard_must_cover_the_subtype():
    _rejects("hex_bolt", "does not cover", standard={"id": "ISO 4017"})
    _rejects("button_head_screw", "does not cover", standard={"id": "ISO 7380-2"})


# Property classes ------------------------------------------------------------


@pytest.mark.parametrize(
    ("subtype", "standard_id"),
    [("flanged_button_head_screw", "ISO 7380-2"), ("countersunk_screw", "ISO 10642")],
)
def test_classes_outside_a_corroborated_standard_list_are_rejected(
    subtype, standard_id
):
    _rejects(
        subtype, "is not listed", standard={"id": standard_id}, property_class="A2-70"
    )
    spec = _decode(subtype, standard={"id": standard_id}, property_class="10.9").spec
    assert spec.property_class is not None


def test_uncorroborated_class_lists_are_not_checked():
    spec = _decode(
        "button_head_screw", standard={"id": "ISO 7380-1"}, property_class="A2-70"
    ).spec
    assert spec.property_class is not None and spec.property_class.value == "A2-70"


# Length conventions and thread coverage ---------------------------------------


def test_countersunk_nominal_length_includes_the_head():
    geometry = _decode(
        "countersunk_screw", standard={"id": "ISO 10642"}, length="30 mm"
    ).spec.geometry
    assert geometry.length_convention is length_convention_t.OVERALL
    assert geometry.length.value_mm == 30.0
    assert geometry.head.height.value_mm == 3.72
    assert geometry.overall_length_mm == pytest.approx(30.0)
    assert geometry.shank_length_mm == pytest.approx(30.0 - 3.72)


def test_under_head_forms_add_the_head_to_the_drawn_length():
    for subtype in ("button_head_screw", "flanged_button_head_screw", "hex_bolt"):
        geometry = _decode(subtype, length="20 mm").spec.geometry
        assert geometry.length_convention is length_convention_t.UNDER_HEAD
        assert geometry.shank_length_mm == 20.0
        assert geometry.overall_length_mm == pytest.approx(
            20.0 + geometry.head.height.value_mm
        )


def test_countersunk_full_thread_is_the_under_head_length():
    geometry = _decode(
        "countersunk_screw",
        standard={"id": "ISO 10642"},
        length="16 mm",
        thread_coverage="full",
    ).spec.geometry
    assert geometry.threaded_length.value_mm == pytest.approx(16.0 - 3.72)
    assert geometry.threaded_length.provenance is provenance_t.CALCULATED
    assert "l - k" in (geometry.threaded_length.basis or "")


def test_countersunk_thread_length_is_bounded_by_the_under_head_length():
    _rejects(
        "countersunk_screw",
        "under-head length",
        standard={"id": "ISO 10642"},
        length="16 mm",
        thread_length="14 mm",
    )
    spec = _decode(
        "countersunk_screw",
        standard={"id": "ISO 10642"},
        length="16 mm",
        thread_length="10 mm",
    ).spec
    assert "Thread Length = 10 mm" in present_fastener(None, spec).specification_lines


def test_countersunk_head_must_be_shorter_than_the_overall_length():
    _rejects(
        "countersunk_screw",
        "includes the countersunk head",
        length="3 mm",
        dimensions={"head_height": "3 mm"},
    )
    # An illustrative head yields instead of rejecting a short screw.
    geometry = _decode("countersunk_screw", thread="M6", length="3 mm").spec.geometry
    assert geometry.head.height.provenance is provenance_t.ILLUSTRATIVE
    assert 0.0 < geometry.shank_length_mm < 3.0


def test_hexagon_bolt_is_partially_threaded_and_screw_fully_threaded():
    bolt = _decode("hex_bolt", standard={"id": "ISO 4014"}, length="50 mm").spec
    screw = _decode("hex_screw", standard={"id": "ISO 4017"}, length="20 mm").spec
    assert bolt.geometry.coverage.value == "partial"
    assert screw.geometry.coverage.value == "full"
    assert bolt.geometry.threaded_length.provenance is provenance_t.ILLUSTRATIVE
    assert screw.geometry.threaded_length.value_mm == 20.0
    # Coverage that follows from the subtype is not repeated on the label.
    assert bolt.geometry.coverage_inherent and screw.geometry.coverage_inherent
    assert "Partially threaded" not in present_fastener(None, bolt).specification_lines
    assert "Fully threaded" not in present_fastener(None, screw).specification_lines


def test_contradicting_the_form_coverage_names_the_other_subtype():
    _rejects("hex_bolt", "use subtype hex_screw", thread_coverage="full")
    _rejects("hex_screw", "use subtype hex_bolt", thread_coverage="partial")


def test_preferred_lengths_are_not_constraints():
    # Unusual but legitimate lengths decode under every standard.
    for subtype, standard_id in (
        ("button_head_screw", "ISO 7380-1"),
        ("countersunk_screw", "ISO 10642"),
        ("hex_bolt", "ISO 4014"),
        ("hex_screw", "ISO 4017"),
    ):
        _decode(subtype, standard={"id": standard_id}, length="17.5 mm")


# Dimensions and provenance -----------------------------------------------------


def test_hexagon_across_corners_is_calculated_from_across_flats():
    head = _decode("hex_screw", standard={"id": "ISO 4017"}).spec.geometry.head
    assert head.across_flats.value_mm == 10.0
    assert head.across_flats.provenance is provenance_t.STANDARD_DERIVED
    assert head.across_corners.value_mm == pytest.approx(hexagon_corner_diameter(10.0))
    assert head.across_corners.provenance is provenance_t.CALCULATED
    assert head.across_corners.sources == head.across_flats.sources
    assert head.diameter is None


def test_explicit_across_flats_is_a_legitimate_non_iso_hexagon():
    head = _decode(
        "hex_bolt", thread="M10", length="80 mm", dimensions={"across_flats": "17 mm"}
    ).spec.geometry.head
    assert head.across_flats.provenance is provenance_t.EXPLICIT
    assert head.across_flats.value_mm == 17.0


def test_standard_limits_still_reject_contradictions():
    _rejects(
        "hex_screw",
        "exceeds the standard maximum",
        standard={"id": "ISO 4017"},
        thread="M10",
        dimensions={"across_flats": "17 mm"},
    )


@pytest.mark.parametrize(
    ("subtype", "name"),
    [
        ("socket_cap_screw", "across_flats"),
        ("hex_bolt", "socket_size"),
        ("button_head_screw", "flange_diameter"),
    ],
)
def test_overrides_must_apply_to_the_form(subtype, name):
    _rejects(subtype, "does not apply", dimensions={name: "5 mm"})


def test_flange_must_be_wider_than_the_dome_and_thinner_than_the_head():
    _rejects(
        "flanged_button_head_screw",
        "flange_diameter must exceed head_diameter",
        dimensions={"head_diameter": "10 mm", "flange_diameter": "9 mm"},
    )
    _rejects(
        "flanged_button_head_screw",
        "flange_thickness must be smaller",
        dimensions={"head_height": "3 mm", "flange_thickness": "3 mm"},
    )
    # An illustrative flange yields to an explicit wide dome.
    head = _decode(
        "flanged_button_head_screw", dimensions={"head_diameter": "20 mm"}
    ).spec.geometry.head
    assert head.flange_diameter.provenance is provenance_t.ILLUSTRATIVE
    assert head.flange_diameter.value_mm > 20.0


def test_standard_derived_button_flange_and_socket_provenance():
    geometry = _decode(
        "flanged_button_head_screw", standard={"id": "ISO 7380-2"}, thread="M8"
    ).spec.geometry
    assert geometry.drive is not None
    for item in (
        geometry.head.diameter,
        geometry.head.height,
        geometry.head.flange_diameter,
        geometry.head.flange_thickness,
        geometry.drive.size,
        geometry.drive.depth,
    ):
        assert item is not None and item.provenance is provenance_t.STANDARD_DERIVED
        assert item.sources[0].source_id == "iso7380-2022-catalogues"


# Presentation -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subtype", "standard_id", "designation"),
    [
        ("button_head_screw", "ISO 7380-1", "ISO 7380-1 Button Head Socket Screw"),
        (
            "flanged_button_head_screw",
            "ISO 7380-2",
            "ISO 7380-2 Flanged Button Head Socket Screw",
        ),
        ("countersunk_screw", "ISO 10642", "ISO 10642 Countersunk Head Socket Screw"),
        ("hex_bolt", "ISO 4014", "ISO 4014 Hex Head Bolt"),
        ("hex_screw", "ISO 4017", "ISO 4017 Hex Head Screw"),
        ("hex_bolt", "AS 1110.1", "AS 1110.1 Hex Head Bolt"),
    ],
)
def test_secondary_designation_is_standard_prefixed(subtype, standard_id, designation):
    spec = _decode(subtype, standard={"id": standard_id}, length="30 mm").spec
    assert present_fastener(None, spec).secondary_text == designation


def test_without_a_standard_only_the_component_designation_prints():
    for subtype, form in SCREW_FORMS.items():
        spec = _decode(subtype).spec
        assert present_fastener(None, spec).secondary_text == form.designation


def test_part_number_precedence_is_unchanged_for_new_forms():
    spec = _decode("hex_bolt", supplier_part_number="SPN-1").spec
    assert present_fastener("MPN-1", spec).title == "MPN-1"
    assert present_fastener(None, spec).title == "SPN-1"


# Drawing -----------------------------------------------------------------------------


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


ROOMY = rect_t(0.0, 0.0, 400.0, 80.0)


@pytest.mark.parametrize("subtype", sorted(SCREW_FORMS))
def test_every_form_draws_at_nominal_scale_on_the_tip_datum(subtype):
    geometry, profile = _compose(subtype, ROOMY, thread="M5", length="16 mm")
    assert profile.scale == pytest.approx(NOMINAL_SCALE)
    assert profile.end_view
    boxes = [primitive_bounds(item) for item in profile.primitives]
    right = max(box.right for box in boxes)
    assert right == pytest.approx(ROOMY.right - 0.5, abs=0.4)
    scale = NOMINAL_SCALE * POINTS_PER_MM
    height = max(box.top for box in boxes) - min(box.bottom for box in boxes)
    assert height == pytest.approx(geometry.envelope_diameter_mm * scale, abs=0.5)


@pytest.mark.parametrize("subtype", sorted(SCREW_FORMS))
def test_drawn_side_profile_length_follows_the_length_convention(subtype):
    geometry, profile = _compose(subtype, ROOMY, thread="M6", length="30 mm")
    scale = NOMINAL_SCALE * POINTS_PER_MM
    datum = ROOMY.right - 0.5
    end_view_width = geometry.envelope_diameter_mm * scale
    side = [
        primitive_bounds(item)
        for item in profile.primitives
        if primitive_bounds(item).left > datum - geometry.overall_length_mm * scale - 1
    ]
    left = min(box.left for box in side)
    assert datum - left == pytest.approx(geometry.overall_length_mm * scale, abs=0.3)
    assert left - end_view_width > 0.0
    if subtype == "countersunk_screw":
        assert datum - left == pytest.approx(30.0 * scale, abs=0.3)


def test_button_heads_share_the_dome_and_the_flange_adds_a_collar():
    _, plain = _compose("button_head_screw", ROOMY)
    _, flanged = _compose("flanged_button_head_screw", ROOMY)

    def domes(profile):
        return [
            item
            for item in profile.primitives
            if isinstance(item, path_t)
            and any(isinstance(command, curve_to_t) for command in item.commands)
        ]

    assert len(domes(plain)) == len(domes(flanged)) == 1
    assert len(flanged.primitives) == len(plain.primitives) + 2  # collar, dome ring


@pytest.mark.parametrize("layout", sorted(get_paper_layouts()))
def test_metric_example_plans_within_bounds_on_every_layout(layout):
    from dataclasses import replace

    job = load_job_config(
        Path(__file__).resolve().parents[1]
        / "config"
        / "examples"
        / "fasteners_metric.json"
    )
    plan = preflight_job(replace(job, layout=layout))
    assert plan.pages
    assert all(not warning.startswith("W_PACKAGE") for warning in plan.warnings)


def test_long_bolts_reduce_uniformly_with_a_percentage_mark():
    _, profile = _compose(
        "hex_bolt", rect_t(0.0, 0.0, 120.0, 30.0), thread="M12", length="60 mm"
    )
    assert profile.scale < NOMINAL_SCALE
    marks = [item for item in profile.primitives if hasattr(item, "text")]
    assert marks and marks[0].text == f"{math.floor(profile.scale * 100)}%"


# Regression manifest -----------------------------------------------------------


def test_fastener_gallery_covers_every_example_job():
    assert [path.name for path in FASTENER_JOBS] == [
        "fasteners_iso4762.json",
        "fasteners_metric.json",
        "fasteners_set_screws.json",
        "fasteners_nuts.json",
        "fasteners_washers.json",
        "fasteners_imperial.json",
        "fasteners_asme.json",
        "fasteners_asme_nuts.json",
        "fasteners_asme_washers.json",
    ]


def test_deep_socket_fits_inside_short_generic_countersunk_screw():
    geometry = _decode(
        "countersunk_screw",
        thread="M6",
        length="6 mm",
        dimensions={"socket_depth": "5 mm"},
    ).spec.geometry
    assert geometry.drive is not None
    assert geometry.drive.depth.value_mm == 5.0
    assert geometry.drive.depth.provenance is provenance_t.EXPLICIT
    assert geometry.head.height.provenance is provenance_t.ILLUSTRATIVE
    assert 5.0 < geometry.head.height.value_mm < 6.0
    assert 0.0 < geometry.threaded_length.value_mm <= geometry.shank_length_mm


@pytest.mark.parametrize(
    ("dimensions", "extra", "error"),
    [
        (
            {"socket_depth": "6 mm"},
            {},
            "socket_depth must be smaller than the overall length",
        ),
        (
            {"head_height": "5 mm", "socket_depth": "5 mm"},
            {},
            "socket_depth must be smaller than head_height",
        ),
        (
            {"socket_depth": "5 mm"},
            {"thread_length": "1 mm"},
            "socket_depth and thread_length",
        ),
    ],
)
def test_impossible_countersunk_dimensions_fail(dimensions, extra, error):
    _rejects(
        "countersunk_screw",
        error,
        thread="M6",
        length="6 mm",
        dimensions=dimensions,
        **extra,
    )


def test_explicit_countersunk_thread_length_can_shrink_an_illustrative_head():
    geometry = _decode(
        "countersunk_screw",
        thread="M6",
        length="6 mm",
        thread_length="5 mm",
        dimensions={"socket_depth": "0.5 mm"},
    ).spec.geometry
    assert geometry.head.height.value_mm == 1.0
    assert geometry.threaded_length.value_mm == geometry.shank_length_mm == 5.0
    assert geometry.threaded_length.provenance is provenance_t.EXPLICIT


def test_explicit_flange_keeps_dimensions_when_the_illustrative_dome_yields():
    geometry = _decode(
        "flanged_button_head_screw",
        dimensions={"flange_diameter": "8 mm", "flange_thickness": "4 mm"},
    ).spec.geometry
    head = geometry.head
    assert head.diameter is not None and head.flange_diameter is not None
    assert head.flange_thickness is not None and geometry.drive is not None
    assert head.flange_diameter.provenance is provenance_t.EXPLICIT
    assert head.flange_thickness.provenance is provenance_t.EXPLICIT
    assert geometry.drive.corner_diameter_mm < head.diameter.value_mm < 8.0
    assert head.height.value_mm > 4.0
