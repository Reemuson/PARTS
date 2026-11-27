"""Production preflight, layout placement, and draw-outline acceptance."""

import pytest

from src.config.models import decode_schema_v1
from src.core.errors import config_error_t
from src.drawing.primitives import rounded_rectangle_t
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job


def _job(*labels, layout="AVERY_L7144", draw_outlines=False):
    return decode_schema_v1(
        {
            "schema_version": 1,
            "title": "preflight",
            "layout": layout,
            "options": {"draw_outlines": draw_outlines},
            "labels": list(labels),
        }
    )


def _resistor(**extra):
    value = {"kind": "resistor", "subtype": "fixed", "spec": {"resistance": "1 kΩ"}}
    value.update(extra)
    return value


@pytest.mark.parametrize("layout_name", sorted(get_paper_layouts()))
def test_every_supported_layout_produces_cells_inside_the_page(layout_name):
    layout = get_paper_layouts()[layout_name]
    capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
    job = _job(_resistor(), *([None] * (capacity - 1)), layout=layout_name)
    plan = preflight_job(job)
    page = plan.pages[0]
    page_bounds = rect_t(0.0, 0.0, *layout.pagesize)

    assert (page.width, page.height) == layout.pagesize
    assert len(page.labels) == capacity
    assert all(page_bounds.contains(label.cell) for label in page.labels)


@pytest.mark.parametrize("layout_name", sorted(get_paper_layouts()))
def test_draw_outlines_covers_every_sticker_on_the_rendered_sheet(layout_name):
    layout = get_paper_layouts()[layout_name]
    capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
    plan = preflight_job(
        _job(_resistor(), None, layout=layout_name, draw_outlines=True)
    )
    outlines = [
        [item for item in label.primitives if isinstance(item, rounded_rectangle_t)]
        for label in plan.pages[0].labels
    ]

    assert len(plan.pages[0].labels) == capacity
    assert len(outlines) == capacity
    assert all(len(cell_outlines) == 1 for cell_outlines in outlines)


def test_draw_outlines_can_be_disabled():
    plan = preflight_job(_job(_resistor(), None))
    reserved = plan.pages[0].labels[1]
    assert reserved.primitives == ()
    assert reserved.illustrations == ()


@pytest.mark.parametrize("layout_name", sorted(get_paper_layouts()))
def test_page_capacity_rolls_to_a_second_sheet(layout_name):
    layout = get_paper_layouts()[layout_name]
    capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
    plan = preflight_job(
        _job(_resistor(), *([None] * capacity), layout=layout_name)
    )

    assert [len(page.labels) for page in plan.pages] == [capacity, 1]


def test_text_only_package_is_printed_with_a_stable_warning():
    plan = preflight_job(_job(_resistor(package={"id": "DO-200"})))

    assert plan.warnings == ("W_PACKAGE_TEXT_ONLY labels[0].package: DO-200",)


def test_unknown_package_is_rejected_during_decode():
    with pytest.raises(config_error_t, match="Invalid schema-v1 semantic data"):
        _job(_resistor(package={"id": "UNKNOWN-PACKAGE"}))


def test_unsupported_component_family_is_rejected_explicitly():
    with pytest.raises(config_error_t, match="Unsupported component family"):
        _job(
            {
                "kind": "integrated_circuit",
                "subtype": "logic",
                "part_number": "74HC00",
            }
        )


def test_unsupported_layout_is_rejected_explicitly():
    with pytest.raises(config_error_t, match="Invalid schema-v1 configuration"):
        _job(_resistor(), layout="CUSTOM")
