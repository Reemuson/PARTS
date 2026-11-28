"""Calibration sheets share production sheet, cell, and outline geometry."""

import math
import re
from pathlib import Path
from types import MappingProxyType

import pytest
from reportlab.lib.units import mm

from src.config.models import job_t
from src.drawing.primitives import (
    line_t,
    primitive_bounds,
    rounded_rectangle_t,
    text_run_t,
)
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from tools.generate_calibration_sheets import (
    HORIZONTAL_REFERENCE_LENGTH,
    OUTPUT_NAMES,
    VERTICAL_REFERENCE_LENGTH,
    build_calibration_plan,
    generate,
)


def _blank_production_job(layout_name: str) -> job_t:
    layout = get_paper_layouts()[layout_name]
    capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
    return job_t(
        schema_version=1,
        title=f"Calibration {layout_name}",
        layout=layout_name,
        labels=(None,) * capacity,
        options=MappingProxyType({"draw_outlines": True}),
    )


@pytest.mark.parametrize("layout_name", sorted(get_paper_layouts()))
def test_calibration_plan_matches_production_page_and_cell_geometry(layout_name):
    layout = get_paper_layouts()[layout_name]
    expected = preflight_job(_blank_production_job(layout_name), font_name="Helvetica")
    actual = build_calibration_plan(layout_name)
    page = actual.pages[0]
    expected_page = expected.pages[0]

    assert (page.width, page.height) == layout.pagesize
    assert len(page.labels) == (
        layout.num_stickers_horizontal * layout.num_stickers_vertical
    )
    assert tuple(label.cell for label in page.labels) == tuple(
        label.cell for label in expected_page.labels
    )
    for offset, label in enumerate(page.labels):
        outlines = [
            item
            for item in label.primitives
            if isinstance(item, rounded_rectangle_t)
        ]
        lines = [item for item in label.primitives if isinstance(item, line_t)]
        assert len(outlines) == 1
        assert len(lines) == (8 if offset == 0 else 2)
        assert all(
            label.clip.contains(primitive_bounds(item)) for item in label.primitives
        )

    first_text = [
        item.text for item in page.labels[0].primitives if isinstance(item, text_run_t)
    ]
    last_text = [
        item.text for item in page.labels[-1].primitives if isinstance(item, text_run_t)
    ]
    assert first_text == ["R01 C01", "H 25 mm", "V 15 mm"]
    assert last_text == [
        f"R{layout.num_stickers_vertical:02d} C{layout.num_stickers_horizontal:02d}"
    ]

    lengths = tuple(
        math.hypot(line.end.x - line.start.x, line.end.y - line.start.y)
        for line in page.labels[0].primitives
        if isinstance(line, line_t)
    )
    assert any(
        length == pytest.approx(HORIZONTAL_REFERENCE_LENGTH, abs=1e-9)
        for length in lengths
    )
    assert any(
        length == pytest.approx(VERTICAL_REFERENCE_LENGTH, abs=1e-9)
        for length in lengths
    )
    vertical_reference = next(
        line
        for line in page.labels[0].primitives
        if isinstance(line, line_t)
        and math.hypot(line.end.x - line.start.x, line.end.y - line.start.y)
        == pytest.approx(VERTICAL_REFERENCE_LENGTH, abs=1e-9)
    )
    assert vertical_reference.start.x == pytest.approx(
        page.labels[0].cell.right - 4.0 * mm
    )

    calibration_text = [
        item
        for item in page.labels[0].primitives
        if isinstance(item, text_run_t)
    ]
    for index, first in enumerate(calibration_text):
        for second in calibration_text[index + 1 :]:
            assert not (
                first.bounds.left < second.bounds.right
                and second.bounds.left < first.bounds.right
                and first.bounds.bottom < second.bounds.top
                and second.bounds.bottom < first.bounds.top
            )


def test_all_calibration_pdfs_have_the_layout_page_size(tmp_path: Path):
    paths = generate(tmp_path)

    assert {path.name for path in paths} == set(OUTPUT_NAMES.values())
    for layout_name, filename in OUTPUT_NAMES.items():
        data = (tmp_path / filename).read_bytes()
        assert data.startswith(b"%PDF-")
        media_box = re.search(rb"/MediaBox\s*\[\s*([^]]+)\]", data)
        assert media_box is not None
        values = tuple(float(value) for value in media_box.group(1).split())
        expected_size = (0.0, 0.0, *get_paper_layouts()[layout_name].pagesize)
        assert values == pytest.approx(expected_size)


def test_unknown_calibration_layout_is_rejected():
    with pytest.raises(ValueError, match="unsupported paper layout"):
        build_calibration_plan("CUSTOM")
