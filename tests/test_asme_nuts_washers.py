"""Imperial nut and washer styles through production decoding and planning."""

from decimal import Decimal
from math import ceil

import pytest

from src.core.fonts import load_font_family
from src.core.units import POINTS_PER_MM
from src.drawing.primitives import line_to_t, move_to_t, path_t
from src.families.fastener.decode import decode_fastener_spec
from src.families.fastener.presentation import present_fastener
from src.mechanical.resolution import provenance_t
from src.mechanical.asme_nuts_washers import ASME_NUT_WASHER_STANDARDS
from src.mechanical.appearance import UNSPECIFIED
from src.mechanical.forms import washer_form_t
from src.mechanical.nut_drawing import compose_nut
from src.mechanical.sources import dimension_meaning_t
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.text_metrics import reportlab_font_metrics_t
from tools.generate_review_galleries import asme_nut_washer_gallery


def _nut(style, thread="1/4-20 UNC", subtype="hex_nut", **spec):
    return decode_fastener_spec(
        subtype,
        {"standard": {"id": "ASME B18.2.2", "style": style}, "thread": thread, **spec},
        "spec",
    )


def _lock(style, subtype="nylon_insert_lock_nut", thread="1/4-20 UNC", **spec):
    return decode_fastener_spec(
        subtype,
        {"standard": {"id": "ASME B18.16.6", "style": style}, "thread": thread, **spec},
        "spec",
    )


def _washer(style, nominal_size="1/4 in", **spec):
    return decode_fastener_spec(
        "plain_washer",
        {
            "standard": {"id": "ASME B18.21.1", "style": style},
            "nominal_size": nominal_size,
            **spec,
        },
        "spec",
    )


def test_asme_nut_geometry_and_supplied_thread():
    regular = _nut("hex").nut
    heavy = _nut("heavy_hex").nut
    jam = _nut("hex_jam", subtype="thin_hex_nut").nut
    assert regular.standard.identity.edition == "2015"
    assert regular.across_flats.provenance is provenance_t.STANDARD_DERIVED
    assert regular.across_flats.meaning is dimension_meaning_t.BASIC
    assert regular.across_flats.value_mm == pytest.approx(25.4 * 7 / 16)
    assert heavy.across_flats.value_mm == pytest.approx(25.4 / 2)
    assert jam.height.value_mm < regular.height.value_mm
    assert regular.internal_minor_diameter.value_mm < regular.major_diameter.value_mm
    assert regular.thread.pitch_text == "UNC"
    assert regular.effective_thread.pitch_text == "UNC-2B"
    assert _nut("hex", "1/4-20 UNC-3B").nut.effective_thread.pitch_text == "UNC-3B"


def test_machine_screw_basic_dimension_and_override_limits():
    spec = _nut("machine_screw_hex", "#6-32 UNC")
    assert spec.grade is None
    assert "s = 5/16″" in present_fastener(None, spec).specification_lines
    measured = _nut(
        "machine_screw_hex", "#6-32 UNC", dimensions={"across_flats": "0.312 in"}
    )
    assert measured.nut.across_flats.provenance is provenance_t.EXPLICIT
    with pytest.raises(ValueError, match="exceeds the standard maximum"):
        _nut("machine_screw_hex", "#6-32 UNC", dimensions={"across_flats": "5/16 in"})
    with pytest.raises(ValueError, match="below the standard minimum"):
        _nut("hex", dimensions={"nut_height": "0.2 in"})


def test_style_and_grade_applicability():
    with pytest.raises(ValueError, match="applicable standard.style"):
        _nut(None)
    with pytest.raises(ValueError, match="does not cover high_hex_nut"):
        _nut("heavy_hex", subtype="high_hex_nut")
    with pytest.raises(ValueError, match="2022.*not registered"):
        _nut("hex", standard={"id": "ASME B18.2.2", "edition": "2022", "style": "hex"})
    with pytest.raises(ValueError, match="no registered row"):
        _nut("heavy_hex", "#6-32 UNC")
    with pytest.raises(ValueError, match="does not apply"):
        _nut("machine_screw_hex", "#6-32 UNC", grade="SAE J995 Grade 5")
    assert _nut("hex_jam", subtype="thin_hex_nut", grade="SAE J995 Grade 5").grade
    with pytest.raises(ValueError, match="requires thread class 2B"):
        _lock("NE", thread="1/4-20 UNC-3B")
    with pytest.raises(ValueError, match="does not apply"):
        _lock("NE", grade="SAE J995 Grade 5")
    with pytest.raises(ValueError, match="does not apply to material alloy_steel"):
        _lock("NE", grade="ASME B18.16.6 Grade N5", material="alloy_steel")
    lock = _lock(
        "NTM", "thin_nylon_insert_lock_nut", "#8-36 UNF", grade="ASME B18.16.6 Grade N5"
    )
    assert lock.nut.insert is not None
    assert lock.nut.insert.height.provenance is provenance_t.ILLUSTRATIVE
    label = present_fastener(None, lock)
    assert label.secondary_text == "ASME B18.16.6 NTM Nylon Insert Locknut"
    assert label.specification_lines == ("UNF · Grade N5", "Steel")
    assert _lock("NE").grade is None


def test_nu_quarter_inch_dimensions_and_fitted_drawing():
    nut = _lock("NU").nut
    assert nut.standard.identity.edition == "2017"
    row = nut.standard.profile.rows[nut.thread.size]
    for dimension, inches, meaning in (
        (row.across_flats_min, "0.489", dimension_meaning_t.MINIMUM),
        (row.across_flats, "0.506", dimension_meaning_t.MAXIMUM),
        (row.across_corners, "0.556", dimension_meaning_t.MINIMUM),
        (row.nut_height_min, "0.360", dimension_meaning_t.MINIMUM),
        (row.nut_height, "0.390", dimension_meaning_t.MAXIMUM),
        (row.hex_body_height_min, "0.290", dimension_meaning_t.MINIMUM),
    ):
        assert dimension.value_mm == Decimal(inches) * Decimal("25.4")
        assert dimension.meaning is meaning
        assert "Table 5" in dimension.source.citation
        assert "third-party mirror" in dimension.source.limitation
    assert row.wrenching_height_min is None
    assert nut.height.value_mm == pytest.approx(0.390 * 25.4)
    assert nut.across_flats.value_mm == pytest.approx(0.506 * 25.4)
    assert nut.hexagon_height_mm == pytest.approx(0.290 * 25.4)
    assert nut.insert.height.value_mm == pytest.approx(0.100 * 25.4)
    assert nut.insert.height.meaning is dimension_meaning_t.REFERENCE
    assert row.hex_body_height_min.source in nut.insert.height.sources

    drawing = compose_nut(
        nut,
        UNSPECIFIED,
        rect_t(0.0, 0.0, 100.0, 18.0),
        load_font_family(),
        reportlab_font_metrics_t(),
    )
    assert drawing.scale < 0.5
    assert drawing.side_view
    body, _, _, collar = drawing.primitives[:4]
    assert isinstance(body, path_t) and isinstance(collar, path_t)

    def axial_span(profile):
        positions = [
            item.point.x
            for item in profile.commands
            if isinstance(item, (line_to_t, move_to_t))
        ]
        return (max(positions) - min(positions)) / (drawing.scale * POINTS_PER_MM)

    assert axial_span(body) == pytest.approx(0.290 * 25.4)
    assert axial_span(collar) == pytest.approx(0.100 * 25.4)


def test_nu_hex_height_bounds_explicit_dimensions_only_for_the_declared_standard():
    nut = _lock(
        "NU", dimensions={"nut_height": "0.360 in", "insert_height": "0.070 in"}
    ).nut
    assert nut.height.provenance is provenance_t.EXPLICIT
    assert nut.insert.height.provenance is provenance_t.EXPLICIT
    assert nut.hexagon_height_mm == pytest.approx(0.290 * 25.4)

    dimensions = {"nut_height": "0.360 in", "insert_height": "0.071 in"}
    with pytest.raises(ValueError, match="leave the minimum hex body height"):
        _lock("NU", dimensions=dimensions)

    generic = decode_fastener_spec(
        "nylon_insert_lock_nut",
        {"thread": "1/4-20 UNC", "dimensions": dimensions},
        "spec",
    ).nut
    assert generic.standard is None
    assert generic.insert.height.value_mm == pytest.approx(0.071 * 25.4)


@pytest.mark.parametrize(
    ("style", "subtype", "thread", "flats", "height"),
    [
        ("NU", "nylon_insert_lock_nut", "3/8-16 UNC", 0.691, 0.562),
        ("NE", "nylon_insert_lock_nut", "1/4-20 UNC", 0.439, 0.328),
        ("NTE", "thin_nylon_insert_lock_nut", "1/4-20 UNC", 0.439, 0.218),
    ],
)
def test_nu_completion_preserves_neighbouring_locknut_records(
    style, subtype, thread, flats, height
):
    nut = _lock(style, subtype, thread).nut
    assert nut.across_flats.value_mm == pytest.approx(flats * 25.4)
    assert nut.height.value_mm == pytest.approx(height * 25.4)
    assert nut.insert.height.value_mm == pytest.approx(height * 25.4 * 0.30)
    assert nut.standard.profile.rows[nut.thread.size].hex_body_height_min is None


def test_washer_nominal_size_and_bands_are_independent_of_bore():
    narrow = _washer("type_a_narrow", dimensions={"inner_diameter": "0.278 in"})
    wide = _washer("type_a_wide")
    assert narrow.washer.nominal_size == wide.washer.nominal_size
    assert narrow.washer.inner_diameter.value_mm == pytest.approx(0.278 * 25.4)
    assert wide.washer.inner_diameter.meaning is dimension_meaning_t.BASIC
    assert wide.washer.inner_diameter.value_mm == pytest.approx(0.312 * 25.4)
    label = present_fastener(None, wide)
    assert label.title == "1/4″"
    assert label.secondary_text == "ASME B18.21.1 Type A Wide Plain Washer"
    assert label.specification_lines[0] == "ID = 0.312″ · OD = 0.734″"
    with pytest.raises(ValueError, match="outside the standard limits"):
        _washer("type_b_regular", dimensions={"outer_diameter": "0.75 in"})
    with pytest.raises(ValueError, match="no registered row"):
        _washer("type_a_wide", "#6")
    with pytest.raises(ValueError, match="nominal_size, not a thread"):
        _washer("type_b_regular", thread="1/4-20 UNC")
    with pytest.raises(ValueError, match="does not list 200 HV"):
        _washer("type_b_regular", hardness_class="200 HV")


@pytest.mark.parametrize("is_washer", [False, True])
def test_comparison_galleries_preflight_on_every_layout(is_washer):
    gallery = asme_nut_washer_gallery(is_washer)
    rows = sum(
        len(item.profile.rows)
        for standards in ASME_NUT_WASHER_STANDARDS.values()
        for item in standards
        if isinstance(item.profile.form, washer_form_t) == is_washer
    )
    layouts = get_paper_layouts()
    assert len(gallery.pages) == sum(
        ceil(rows / (layout.num_stickers_horizontal * layout.num_stickers_vertical))
        for layout in layouts.values()
    )
    assert sum(len(page.labels) for page in gallery.pages) == rows * len(layouts)
    assert all(
        warning.startswith("AVERY_L7144 W_TEXT_REDUCED") for warning in gallery.warnings
    )
