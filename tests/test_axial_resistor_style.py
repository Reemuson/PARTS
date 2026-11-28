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
)
from src.drawing.styles import colour_t, stroke_t
from src.drawing.replay import render_pdf
from src.planning.geometry import rect_t
from src.planning.models import job_plan_t, label_plan_t, page_plan_t
from src.packages.helpers.banded_axial import banded_axial_appearance_t
from src.families.resistor.composer import (
    FIVE_BAND_BODY_BOTTOM,
    FIVE_BAND_BODY_TOP,
    FOUR_BAND_BODY_BOTTOM,
    FOUR_BAND_BODY_TOP,
    compose_resistor_illustration,
    prepared_resistor_illustration_t,
)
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

    # WP-04d legacy generic layout: two lead-less bodies side by side.
    assert len(plan.primitives) == 4
    assert not any(isinstance(item, line_t) for item in plan.primitives)
    first, second = plan.primitives[0], plan.primitives[2]
    assert second.clip.bounds.left > first.clip.bounds.right
    assert second.clip.bounds.bottom == pytest.approx(first.clip.bounds.bottom)
    for offset in (0, 2):
        group = plan.primitives[offset]
        outline = plan.primitives[offset + 1]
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


def test_four_and_five_band_bodies_retain_the_approved_palettes() -> None:
    plan = compose_resistor_illustration(_prepared(), rect_t(0.0, 0.0, 120.0, 80.0))

    four_gradient = plan.primitives[0].primitives[0]
    five_gradient = plan.primitives[2].primitives[0]
    assert isinstance(four_gradient, linear_gradient_t)
    assert isinstance(five_gradient, linear_gradient_t)
    assert tuple(stop.colour for stop in four_gradient.stops) == (
        FOUR_BAND_BODY_TOP,
        FOUR_BAND_BODY_BOTTOM,
    )
    assert tuple(stop.colour for stop in five_gradient.stops) == (
        FIVE_BAND_BODY_TOP,
        FIVE_BAND_BODY_BOTTOM,
    )


def test_gold_and_silver_bands_add_six_metallic_rows() -> None:
    plan = compose_resistor_illustration(_prepared(), rect_t(0.0, 0.0, 120.0, 80.0))

    expected_counts = {0: (4, 9), 2: (5, 10)}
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
        metallic_rows = [
            primitive
            for primitive in group.primitives
            if isinstance(primitive, rectangle_t)
            and primitive.fill is not None
            and primitive.stroke is None
        ]
        assert len(full_height_outlines) == outline_count
        assert len(metallic_rows) == fill_count


def test_rounded_clip_rejects_a_radius_larger_than_the_body() -> None:
    with pytest.raises(ValueError, match="does not fit"):
        rounded_rectangle_clip_t(rect_t(0.0, 0.0, 10.0, 4.0), 2.1)


def test_banded_axial_package_construction_rejects_mismatched_positions() -> None:
    with pytest.raises(ValueError, match="equal lengths"):
        banded_axial_appearance_t(
            FOUR_BAND_BODY_TOP,
            FOUR_BAND_BODY_BOTTOM,
            stroke_t(colour_t(0.0, 0.0, 0.0), 1.0),
            stroke_t(colour_t(0.0, 0.0, 0.0), 1.0),
            stroke_t(colour_t(0.0, 0.0, 0.0), 0.3),
            (),
            (0.2,),
        )


def test_banded_axial_package_construction_has_no_family_dependency() -> None:
    source = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "packages"
        / "helpers"
        / "banded_axial.py"
    ).read_text(encoding="utf-8")
    assert "src.families" not in source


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
