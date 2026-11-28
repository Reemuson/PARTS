"""Generate one production-geometry calibration PDF for each supported sheet."""

from __future__ import annotations

import argparse
from pathlib import Path
from types import MappingProxyType

from reportlab.lib.units import mm

from src.config.models import job_t
from src.drawing.primitives import (
    line_t,
    primitive_t,
    text_run_t,
    validate_primitive_bounds,
)
from src.drawing.replay import render_pdf
from src.drawing.styles import colour_t, fill_t, stroke_t, text_style_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import job_plan_t, label_plan_t, page_plan_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t

ROOT = Path(__file__).resolve().parents[1]
FONT = "Helvetica"
IDENTIFIER_SIZE = 5.0
REFERENCE_SIZE = 4.0
CALIBRATION_INK = colour_t(0.12, 0.12, 0.12)
CALIBRATION_STROKE = stroke_t(CALIBRATION_INK, 0.45)
CENTRE_HALF_LENGTH = 1.0 * mm
TICK_HALF_LENGTH = 0.8 * mm
HORIZONTAL_REFERENCE_LENGTH = 25.0 * mm
VERTICAL_REFERENCE_LENGTH = 15.0 * mm

OUTPUT_NAMES = {
    "AVERY_5260": "avery_5260_calibration.pdf",
    "AVERY_L7157": "avery_l7157_calibration.pdf",
    "AVERY_L7144": "avery_l7144_calibration.pdf",
    "EJ_RANGE_24": "ej_range_24_calibration.pdf",
}


def build_calibration_plan(layout_name: str) -> job_plan_t:
    """Build calibration marks on the same planned sticker cells as production."""
    layouts = get_paper_layouts()
    if layout_name not in layouts:
        raise ValueError(f"unsupported paper layout: {layout_name}")
    layout = layouts[layout_name]
    capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
    blank_job = job_t(
        schema_version=1,
        title=f"Calibration {layout_name}",
        layout=layout_name,
        labels=(None,) * capacity,
        options=MappingProxyType({"draw_outlines": True}),
    )
    production_geometry = preflight_job(blank_job, font_name=FONT)
    if len(production_geometry.pages) != 1:
        raise ValueError("calibration geometry must fit on one sheet")

    metrics = reportlab_font_metrics_t()
    source_page = production_geometry.pages[0]
    labels = tuple(
        _annotate_cell(label, offset, layout.num_stickers_horizontal, metrics)
        for offset, label in enumerate(source_page.labels)
    )
    page = page_plan_t(source_page.width, source_page.height, labels)
    return job_plan_t(f"PARTS Calibration — {layout_name}", (page,))


def _annotate_cell(
    label: label_plan_t,
    offset: int,
    columns: int,
    metrics: reportlab_font_metrics_t,
) -> label_plan_t:
    row, column = divmod(offset, columns)
    cell = label.cell
    centre_x = cell.left + cell.width / 2.0
    centre_y = cell.bottom + cell.height / 2.0
    primitives: list[primitive_t] = list(label.primitives)
    primitives.extend(
        (
            line_t(
                point_t(centre_x - CENTRE_HALF_LENGTH, centre_y),
                point_t(centre_x + CENTRE_HALF_LENGTH, centre_y),
                CALIBRATION_STROKE,
            ),
            line_t(
                point_t(centre_x, centre_y - CENTRE_HALF_LENGTH),
                point_t(centre_x, centre_y + CENTRE_HALF_LENGTH),
                CALIBRATION_STROKE,
            ),
            _text_run(
                f"R{row + 1:02d} C{column + 1:02d}",
                cell.left + 3.0 * mm,
                cell.top - 8.5,
                IDENTIFIER_SIZE,
                metrics,
            ),
        )
    )
    if offset == 0:
        primitives.extend(_measurement_references(cell, metrics))
    validate_primitive_bounds(tuple(primitives), label.clip)
    return label_plan_t(cell, label.clip, tuple(primitives), label.illustrations)


def _measurement_references(
    cell: rect_t,
    metrics: reportlab_font_metrics_t,
) -> tuple[primitive_t, ...]:
    horizontal_start_x = cell.left + 3.0 * mm
    horizontal_end_x = horizontal_start_x + HORIZONTAL_REFERENCE_LENGTH
    horizontal_y = cell.bottom + 4.0 * mm

    vertical_x = cell.right - 4.0 * mm
    vertical_start_y = cell.bottom + 3.0 * mm
    vertical_end_y = vertical_start_y + VERTICAL_REFERENCE_LENGTH

    primitives: list[primitive_t] = [
        line_t(
            point_t(horizontal_start_x, horizontal_y),
            point_t(horizontal_end_x, horizontal_y),
            CALIBRATION_STROKE,
        ),
        line_t(
            point_t(horizontal_start_x, horizontal_y - TICK_HALF_LENGTH),
            point_t(horizontal_start_x, horizontal_y + TICK_HALF_LENGTH),
            CALIBRATION_STROKE,
        ),
        line_t(
            point_t(horizontal_end_x, horizontal_y - TICK_HALF_LENGTH),
            point_t(horizontal_end_x, horizontal_y + TICK_HALF_LENGTH),
            CALIBRATION_STROKE,
        ),
        line_t(
            point_t(vertical_x, vertical_start_y),
            point_t(vertical_x, vertical_end_y),
            CALIBRATION_STROKE,
        ),
        line_t(
            point_t(vertical_x - TICK_HALF_LENGTH, vertical_start_y),
            point_t(vertical_x + TICK_HALF_LENGTH, vertical_start_y),
            CALIBRATION_STROKE,
        ),
        line_t(
            point_t(vertical_x - TICK_HALF_LENGTH, vertical_end_y),
            point_t(vertical_x + TICK_HALF_LENGTH, vertical_end_y),
            CALIBRATION_STROKE,
        ),
        _text_run(
            "H 25 mm",
            horizontal_start_x,
            horizontal_y + 2.2 * mm,
            REFERENCE_SIZE,
            metrics,
        ),
        _text_run(
            "V 15 mm",
            vertical_x - 17.0 * mm,
            cell.top - 8.5,
            REFERENCE_SIZE,
            metrics,
        ),
    ]
    return tuple(primitives)


def _text_run(
    text: str,
    x: float,
    baseline_y: float,
    size: float,
    metrics: reportlab_font_metrics_t,
) -> text_run_t:
    ascent, descent = metrics.ascent_descent(FONT, size)
    width = metrics.text_width(text, FONT, size)
    return text_run_t(
        text,
        point_t(x, baseline_y),
        rect_t(x, baseline_y + descent, width, ascent - descent),
        text_style_t(FONT, size, fill_t(CALIBRATION_INK)),
    )


def generate(destination: Path) -> tuple[Path, ...]:
    """Write calibration PDFs for all four supported paper layouts."""
    destination.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for layout_name, filename in OUTPUT_NAMES.items():
        output = destination / filename
        render_pdf(output, build_calibration_plan(layout_name))
        outputs.append(output)
    return tuple(outputs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "out" / "calibration",
        help="directory for the four PDF calibration sheets",
    )
    for path in generate(parser.parse_args().output):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
