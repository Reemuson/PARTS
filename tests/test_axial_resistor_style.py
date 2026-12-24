"""Regression tests for rounded, gradient-filled axial resistor illustrations."""

from pathlib import Path

import pytest

from src.drawing.primitives import (
    line_t,
    clip_group_t,
    linear_gradient_t,
    rectangle_t,
    rounded_rectangle_clip_t,
    rounded_rectangle_t,
    text_run_t,
    primitive_bounds,
)
from src.drawing.replay import render_pdf
from src.planning.geometry import rect_t
from src.planning.models import job_plan_t, label_plan_t, page_plan_t
from src.packages.materials import TIN_LEAD
from src.families.resistor.composer import (
    compose_resistor_illustration,
    prepared_resistor_illustration_t,
)
from src.config.models import decode_schema_v1
from src.families.resistor.handler import RESISTOR_FAMILY
from src.planning.text_metrics import reportlab_font_metrics_t
from src.families.resistor.models import (
    five_band_encoding_t,
    four_band_encoding_t,
    resistor_colour_t,
    resistor_illustration_content_t,
)


def _prepared() -> prepared_resistor_illustration_t:
    four_band = four_band_encoding_t(
        (resistor_colour_t.BROWN, resistor_colour_t.BLACK),
        resistor_colour_t.RED,
        resistor_colour_t.GOLD,
    )
    five_band = five_band_encoding_t(
        (
            resistor_colour_t.BROWN,
            resistor_colour_t.BLACK,
            resistor_colour_t.BLACK,
        ),
        resistor_colour_t.RED,
        resistor_colour_t.SILVER,
    )
    content = resistor_illustration_content_t((four_band, five_band), ())
    return prepared_resistor_illustration_t(content, ())


def test_axial_bodies_use_rounded_gradient_clips_and_final_outlines() -> None:
    plan = compose_resistor_illustration(_prepared(), rect_t(0.0, 0.0, 120.0, 80.0))

    assert len(plan.primitives) == 6
    first, second = plan.primitives[1], plan.primitives[4]
    assert first.clip.bounds.bottom > second.clip.bounds.top
    assert first.clip.bounds.left == pytest.approx(second.clip.bounds.left)
    for offset in (1, 4):
        group = plan.primitives[offset]
        outline = plan.primitives[offset + 1]
        lead = plan.primitives[offset - 1]
        assert isinstance(lead, line_t)
        assert lead.stroke.colour == TIN_LEAD
        assert (
            lead.start.x < group.clip.bounds.left < group.clip.bounds.right < lead.end.x
        )
        assert isinstance(group, clip_group_t)
        assert isinstance(group.clip, rounded_rectangle_clip_t)
        assert isinstance(group.primitives[0], linear_gradient_t)
        assert isinstance(outline, rounded_rectangle_t)
        assert outline.fill is None
        inset = outline.stroke.width / 2.0
        assert outline.bounds.left == pytest.approx(group.clip.bounds.left + inset)
        assert outline.bounds.bottom == pytest.approx(group.clip.bounds.bottom + inset)
        assert outline.bounds.width == pytest.approx(
            group.clip.bounds.width - 2 * inset
        )
        assert outline.bounds.height == pytest.approx(
            group.clip.bounds.height - 2 * inset
        )
        assert outline.radius == pytest.approx(group.clip.radius - inset)


def test_four_and_five_band_bodies_have_soft_coating_palettes() -> None:
    plan = compose_resistor_illustration(_prepared(), rect_t(0.0, 0.0, 120.0, 80.0))

    four_gradient = plan.primitives[1].primitives[0]
    five_gradient = plan.primitives[4].primitives[0]
    assert isinstance(four_gradient, linear_gradient_t)
    assert isinstance(five_gradient, linear_gradient_t)
    for gradient in (four_gradient, five_gradient):
        top, middle, bottom = (stop.colour for stop in gradient.stops)
        assert bottom.red < top.red < middle.red
        assert middle.red - bottom.red < 0.17
    cream = four_gradient.stops[1].colour
    blue = five_gradient.stops[1].colour
    assert cream.red > cream.green > cream.blue
    assert blue.blue > blue.green > blue.red


def test_gold_and_silver_bands_are_shaded_across_the_body() -> None:
    plan = compose_resistor_illustration(_prepared(), rect_t(0.0, 0.0, 120.0, 80.0))

    expected_counts = {1: (4, 3), 4: (5, 4)}
    for group_index, (outline_count, fill_count) in expected_counts.items():
        group = plan.primitives[group_index]
        assert isinstance(group, clip_group_t)
        full_height_outlines = [
            primitive
            for primitive in group.primitives
            if isinstance(primitive, rectangle_t)
            and primitive.fill is None
            and primitive.stroke is not None
        ]
        solid_bands = [
            primitive
            for primitive in group.primitives
            if isinstance(primitive, rectangle_t)
            and primitive.fill is not None
            and primitive.stroke is None
        ]
        metallic_bands = [
            primitive
            for primitive in group.primitives
            if isinstance(primitive, linear_gradient_t) and len(primitive.stops) == 4
        ]
        assert len(full_height_outlines) == outline_count
        assert len(solid_bands) == fill_count
        assert len(metallic_bands) == 1


@pytest.mark.parametrize(
    ("chip", "marking", "on_body"),
    [
        ("0805", {"kind": "code", "text": "472"}, True),
        ("0201", {"kind": "code", "text": "ACME-LOT-123"}, False),
        ("0402", {"kind": "unmarked"}, None),
    ],
)
def test_smd_marking_uses_body_or_legible_external_placement(chip, marking, on_body):
    job = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "Chip marking",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "resistor",
                    "subtype": "fixed",
                    "package": {"id": chip},
                    "spec": {"resistance": "4.7 kΩ", "marking": marking},
                }
            ],
        }
    )
    label = job.labels[0]
    assert label is not None
    package, codes = RESISTOR_FAMILY.compose_illustrations(
        label, rect_t(0, 0, 66, 55), "Helvetica", reportlab_font_metrics_t()
    )
    markings = [run for run in package.primitives if isinstance(run, text_run_t)]
    references = {run.text for run in codes.primitives if isinstance(run, text_run_t)}
    assert "4701" in references
    assert ("472" in references) == (marking.get("text") != "472")
    if on_body is None:
        assert not markings
        return
    (run,) = markings
    assert run.text == marking["text"]
    assert run.style.font_size >= 3
    body = package.primitives[2]
    if on_body:
        assert body.bounds.contains(run.bounds)
    else:
        assert run.bounds.bottom - body.bounds.top == pytest.approx(1.5)


@pytest.mark.parametrize("resistance, body_count", [("0 Ω", 1), ("4.7 kΩ", 2)])
def test_generic_resistor_centres_the_bodies_and_reference_codes(
    resistance, body_count
):
    job = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "Resistor",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "resistor",
                    "subtype": "fixed",
                    "spec": {"resistance": resistance},
                }
            ],
        }
    )
    label = job.labels[0]
    assert label is not None
    (plan,) = RESISTOR_FAMILY.compose_illustrations(
        label, rect_t(0, 0, 50, 56), "Helvetica", reportlab_font_metrics_t()
    )
    assert sum(isinstance(item, clip_group_t) for item in plan.primitives) == body_count
    extents = [primitive_bounds(item) for item in plan.primitives]
    assert min(item.bottom for item in extents) + max(
        item.top for item in extents
    ) == pytest.approx(56)


@pytest.mark.parametrize("package", ["RES-AXIAL", "DO-204-AL"])
def test_axial_resistor_uses_a_resistor_designation(package):
    job = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "Resistor",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "resistor",
                    "subtype": "fixed",
                    "package": {"id": package},
                    "spec": {"resistance": "4.7 kΩ", "tolerance": "5 %"},
                }
            ],
        }
    )
    label = job.labels[0]
    assert label is not None
    assert RESISTOR_FAMILY.present(label).printable_package_designation == "Axial"


def test_rounded_clip_rejects_a_radius_larger_than_the_body() -> None:
    with pytest.raises(ValueError, match="does not fit"):
        rounded_rectangle_clip_t(rect_t(0.0, 0.0, 10.0, 4.0), 2.1)


def _axial_label(package, resistance, tolerance, band_count=None):
    spec = {"resistance": resistance, "tolerance": tolerance}
    if band_count is not None:
        spec["band_count"] = band_count
    label = {"kind": "resistor", "subtype": "fixed", "spec": spec}
    if package is not None:
        label["package"] = package
    return decode_schema_v1(
        {
            "schema_version": 1,
            "title": "Axial resistor",
            "layout": "AVERY_L7144",
            "labels": [label],
        }
    ).labels[0]


def _axial_groups(label):
    plans = RESISTOR_FAMILY.compose_illustrations(
        label, rect_t(0, 0, 72, 62), "Helvetica", reportlab_font_metrics_t()
    )
    return [
        item
        for plan in plans
        for item in plan.primitives
        if isinstance(item, clip_group_t)
    ]


def test_generic_and_packaged_axial_resistors_share_palette_and_band_geometry():
    generic = _axial_groups(_axial_label(None, "4.7 Ω", "5 %"))
    packaged = _axial_groups(
        _axial_label(
            {"id": "RES-AXIAL", "body_length_mm": 8, "body_diameter_mm": 2},
            "4.7 Ω",
            "5 %",
        )
    )
    assert len(generic) == len(packaged) == 2
    for reference, physical in zip(generic, packaged):
        assert reference.primitives[0].stops == physical.primitives[0].stops
        for group, ratio in ((reference, 6.3 / 2.5), (physical, 4)):
            body = group.clip.bounds
            assert body.width / body.height == pytest.approx(ratio)
            outlines = [
                band
                for band in group.primitives
                if isinstance(band, rectangle_t) and band.stroke is not None
            ]
            centres = [
                (band.bounds.left + band.bounds.width / 2 - body.left) / body.width
                for band in outlines
            ]
            assert centres[-1] - centres[-2] > centres[1] - centres[0]


@pytest.mark.parametrize(
    "count, value, tolerance, material, metal",
    [(4, "4.7 Ω", "5 %", "blue", "GOLD"), (5, "1 Ω", "10 %", "ceramic", "SILVER")],
)
def test_explicit_axial_count_renders_one_body_with_specified_coating_and_metal(
    count, value, tolerance, material, metal
):
    (group,) = _axial_groups(
        _axial_label({"id": "RES-AXIAL", "material": material}, value, tolerance, count)
    )
    coating = group.primitives[0].stops[1].colour
    assert (coating.blue > coating.red) == (material == "blue")
    bands = [band for band in group.primitives if isinstance(band, rectangle_t)]
    assert sum(band.stroke is not None for band in bands) == count
    metallic = [
        item
        for item in group.primitives
        if isinstance(item, linear_gradient_t) and len(item.stops) == 4
    ]
    assert len(metallic) == 2
    for band in metallic:
        for stop in band.stops:
            assert (stop.colour.red > stop.colour.blue) == (metal == "GOLD")


@pytest.mark.parametrize(
    "count, value, tolerance, reason",
    [
        (4, "4.75 kΩ", "5 %", "no exact"),
        (4, "0 Ω", "5 %", "one black band"),
        (5, "1 Ω", "3 %", "no standard colour band"),
    ],
)
def test_explicit_axial_count_rejects_inconsistent_electrical_specs(
    count, value, tolerance, reason
):
    label = _axial_label({"id": "RES-AXIAL"}, value, tolerance, count)
    with pytest.raises(ValueError, match=reason):
        _axial_groups(label)


def test_composed_plan_replays_to_pdf(tmp_path: Path) -> None:
    page_bounds = rect_t(0.0, 0.0, 140.0, 100.0)
    illustration = compose_resistor_illustration(
        _prepared(), rect_t(10.0, 10.0, 120.0, 80.0)
    )
    plan = job_plan_t(
        "Axial resistor style",
        (
            page_plan_t(
                140.0,
                100.0,
                (label_plan_t(page_bounds, page_bounds, (), (illustration,)),),
            ),
        ),
    )
    destination = tmp_path / "axial-resistors.pdf"

    render_pdf(destination, plan)

    assert destination.read_bytes().startswith(b"%PDF-")
    assert destination.stat().st_size > 1_000
