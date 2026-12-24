"""WP-04d Stage 4 typography and composition regressions."""

from math import isclose

import pytest

from src.api import analyze_label
from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.core.fonts import load_font_family
from src.drawing.primitives import (
    line_t,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.families.api import (
    PACKAGE_HEIGHT_FRACTION,
    SYMBOL_HEIGHT_FRACTION,
    illustration_regions,
    scale_strokes,
)
from src.planning.geometry import rect_t
from src.planning.label_text import (
    DESIGNATION_SIZE,
    DIVIDER_LENGTH_FRACTION,
    DIVIDER_WIDTH,
    SPECIFICATION_SIZE,
    TITLE_SIZE,
    compose_detailed_text,
    compose_value_text,
)
from src.planning.models import symbol_primitive_plan_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import OUTLINE_STROKE, layout_scale, preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t

FONT = load_font_family()
METRICS = reportlab_font_metrics_t()
COLUMN = rect_t(0.0, 0.0, 67.5, 60.0)


def _job(label: dict, layout: str = "AVERY_L7144", outlines: bool = False):
    return decode_schema_v1(
        {
            "schema_version": 1,
            "title": "composition",
            "layout": layout,
            "options": {"draw_outlines": outlines},
            "labels": [label],
        }
    )


DIODE = {
    "kind": "diode",
    "subtype": "schottky",
    "part_number": "1N5819",
    "package": {"id": "DO-204-AL"},
    "spec": {"reverse_voltage": "40 V", "forward_current": "1 A"},
}


@pytest.mark.parametrize(
    ("layout", "expected"),
    [
        ("AVERY_L7144", 1.0),
        ("AVERY_L7157", 24.3 / 21.2),
        ("EJ_RANGE_24", 1.35),
    ],
)
def test_layout_scale_follows_the_approved_bounded_rule(layout, expected):
    assert isclose(layout_scale(get_paper_layouts()[layout]), expected, rel_tol=1e-6)


def test_every_layout_scale_is_bounded():
    for layout in get_paper_layouts().values():
        assert 0.0 < layout_scale(layout) <= 1.35


def test_detailed_text_uses_legacy_nominal_sizes_and_divider():
    block = compose_detailed_text(
        "1N5819",
        "DO-204-AL",
        ("V_R = 40 V", "I_F = 1 A"),
        COLUMN,
        1.5,
        1.0,
        FONT,
        METRICS,
    )
    assert block.reductions == ()
    runs = [item for item in block.primitives if isinstance(item, text_run_t)]
    sizes = {run.text: run.style.font_size for run in runs}
    assert sizes["1N5819"] == TITLE_SIZE == 9.0
    assert sizes["DO-204-AL"] == DESIGNATION_SIZE == 5.4
    assert sizes["V"] == SPECIFICATION_SIZE == 5.4
    (divider,) = [item for item in block.primitives if isinstance(item, line_t)]
    assert divider.stroke.width == DIVIDER_WIDTH == 0.6
    assert divider.stroke.colour.red == divider.stroke.colour.alpha - 1.0 == 0.0
    assert isclose(divider.end.x - divider.start.x, COLUMN.width * 0.75)
    assert DIVIDER_LENGTH_FRACTION == 0.75
    # The divider sits between the designation and the first specification.
    title = next(run for run in runs if run.text == "1N5819")
    designation = next(run for run in runs if run.text == "DO-204-AL")
    first_spec = next(run for run in runs if run.text == "V")
    assert designation.origin.y > divider.start.y > first_spec.origin.y
    assert title.origin.y > designation.origin.y


def test_title_knockout_uses_a_smaller_tag_size():
    block = compose_detailed_text(
        "1 µF [[±10 %]]",
        None,
        (),
        COLUMN,
        1.5,
        1.0,
        FONT,
        METRICS,
    )
    runs = {
        item.text: item for item in block.primitives if isinstance(item, text_run_t)
    }
    assert runs["1 µF "].style.font_size == TITLE_SIZE
    assert runs["±10 %"].style.font_size == pytest.approx(TITLE_SIZE * 0.6)


def test_generic_resistor_value_knockout_is_smaller_than_value():
    block = compose_value_text(
        "4.7 kΩ [[±1 %]]",
        COLUMN,
        1.5,
        1.0,
        FONT,
        METRICS,
    )
    runs = {
        item.text: item for item in block.primitives if isinstance(item, text_run_t)
    }
    value_size = runs["4.7 kΩ "].style.font_size
    assert value_size <= 13.5
    assert runs["±1 %"].style.font_size == pytest.approx(value_size * 0.6)


def test_detailed_text_block_is_vertically_centred():
    block = compose_detailed_text(
        "BC547", "TO-92", ("V_CEO = 45 V",), COLUMN, 1.5, 1.0, FONT, METRICS
    )
    runs = [item for item in block.primitives if isinstance(item, text_run_t)]
    top = max(run.origin.y + run.style.font_size * 0.72 for run in runs)
    bottom = min(run.origin.y - run.style.font_size * 0.21 for run in runs)
    assert abs((top + bottom) / 2.0 - COLUMN.height / 2.0) < 4.0


def test_nominal_sizes_scale_with_the_layout_scale():
    block = compose_detailed_text(
        "1N5819",
        "DO-204-AL",
        ("V_R = 40 V",),
        rect_t(0, 0, 100, 80),
        2.0,
        1.2,
        FONT,
        METRICS,
    )
    title = next(
        item
        for item in block.primitives
        if isinstance(item, text_run_t) and item.text == "1N5819"
    )
    assert isclose(title.style.font_size, TITLE_SIZE * 1.2)
    divider = next(item for item in block.primitives if isinstance(item, line_t))
    assert isclose(divider.stroke.width, DIVIDER_WIDTH * 1.2)


def test_only_an_overflowing_role_shrinks_and_it_is_reported():
    block = compose_detailed_text(
        "MBR20100CTXXXX", "TO-220-AB", ("V_R = 100 V",), COLUMN, 1.5, 1.0, FONT, METRICS
    )
    sizes = {
        run.text: run.style.font_size
        for run in block.primitives
        if isinstance(run, text_run_t)
    }
    assert sizes["MBR20100CTXXXX"] < TITLE_SIZE
    assert sizes["TO-220-AB"] == DESIGNATION_SIZE
    assert block.reductions and block.reductions[0].startswith("title 9.00->")


def test_text_that_cannot_fit_readably_fails_instead_of_truncating():
    with pytest.raises(ValueError, match="readable"):
        compose_detailed_text("X" * 60, None, (), COLUMN, 1.5, 1.0, FONT, METRICS)


def test_knockout_tags_are_white_on_black_boxes_around_their_text():
    block = compose_detailed_text(
        "RC5300",
        "Ceramic  [[C0G]]",
        ("C = 1 pF [[±0.25 pF]]",),
        COLUMN,
        1.5,
        1.0,
        FONT,
        METRICS,
    )
    boxes = [item for item in block.primitives if isinstance(item, rectangle_t)]
    assert len(boxes) == 2
    for text in ("C0G", "±0.25 pF"):
        run = next(
            item
            for item in block.primitives
            if isinstance(item, text_run_t) and item.text == text
        )
        assert run.style.fill.colour.red == 1.0
        box = next(
            item
            for item in boxes
            if item.bounds.left <= run.origin.x <= item.bounds.right
            and item.bounds.bottom <= run.origin.y <= item.bounds.top
        )
        assert box.fill.colour.red == 0.0
        assert box.bounds.right >= run.origin.x + run.bounds.width


def test_illustration_regions_follow_the_legacy_split():
    bounds = rect_t(10.0, 0.0, 30.0, 56.0)
    symbol, package = illustration_regions(bounds)
    assert isclose(symbol.height, 56.0 * SYMBOL_HEIGHT_FRACTION)
    assert isclose(symbol.top, bounds.top)
    assert isclose(package.height, 56.0 * PACKAGE_HEIGHT_FRACTION)
    assert isclose(package.width, 27.0)
    assert package.top < symbol.bottom


def test_symbol_strokes_scale_with_the_layout_scale():
    plan = symbol_primitive_plan_t((line_t(_p(1, 1), _p(9, 9), OUTLINE_STROKE),))
    scaled = scale_strokes(plan, 1.25, rect_t(0, 0, 10, 10))
    assert isclose(scaled.primitives[0].stroke.width, OUTLINE_STROKE.width * 1.25)


def _p(x, y):
    from src.planning.geometry import point_t

    return point_t(x, y)


def test_text_column_is_67_percent_and_outline_is_legacy_hairline():
    plan = preflight_job(_job(DIODE, outlines=True))
    label = plan.pages[0].labels[0]
    outline = label.primitives[0]
    assert isinstance(outline, rounded_rectangle_t)
    assert outline.stroke.width == 0.1
    assert outline.stroke.colour.alpha == 0.5
    divider = next(item for item in label.primitives if isinstance(item, line_t))
    usable = label.cell.width - 2 * 3.6
    assert isclose(divider.end.x - divider.start.x, usable * 0.67 * 0.75, rel_tol=1e-6)
    symbol = label.illustrations[0]
    assert all(
        item_left >= label.cell.left + 3.6 + usable * 0.67 - 1e-6
        for item_left in (_left(item) for item in symbol.primitives)
    )


def _left(primitive) -> float:
    from src.drawing.primitives import primitive_bounds

    return primitive_bounds(primitive).left


def test_generic_resistor_shows_one_large_centred_value():
    job = load_job_config("config/fixtures/resistors_e12.json")
    plan = preflight_job(job)
    label = plan.pages[0].labels[5]
    values = [item for item in label.primitives if isinstance(item, text_run_t)]
    assert len(values) == 1
    assert values[0].style.font_size >= 12.0
    cx = values[0].bounds.left + values[0].bounds.width / 2.0
    usable_left = label.cell.left + 3.6
    usable = label.cell.width - 7.2
    assert isclose(cx, usable_left + usable * 0.25, abs_tol=0.5)


def test_six_line_labels_record_their_uniform_reduction():
    plan = preflight_job(load_job_config("config/fixtures/transistors.json"))
    reduced = [item for item in plan.warnings if item.startswith("W_TEXT_REDUCED")]
    assert reduced
    assert all("specification" in item for item in reduced)


def test_a_title_closes_its_tag_gap_before_becoming_unreadable():
    """470 mΩ ±10 % beside a MELF on L7144 is 2.8 % too wide with a space."""
    result = analyze_label(
        {
            "kind": "resistor",
            "subtype": "fixed",
            "package": {"id": "MELF-0102"},
            "spec": {"resistance": "470 mΩ", "tolerance": "10 %"},
        },
        layout="AVERY_L7144",
    )
    assert result.plan is not None, result.report.errors
