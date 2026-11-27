"""Isolated v0.2 preflight for complete resistor and diode jobs."""

from __future__ import annotations

from src.config.models import job_t
from src.core.fonts import load_font_family
from src.drawing.primitives import line_t, primitive_t, text_run_t
from src.drawing.styles import colour_t, fill_t, stroke_t, text_style_t
from src.layout.paper_layouts import get_paper_layouts, paper_config_t
from src.families.registry import FAMILY_HANDLERS
from src.planning.geometry import point_t, rect_t
from src.planning.models import job_plan_t, label_plan_t, page_plan_t
from src.planning.text_metrics import (
    font_metrics_t,
    fit_font_size,
    reportlab_font_metrics_t,
)
from src.planning.text_markup import parse_text_markup, text_position_t, text_segment_t
from src.render_policy import FONT_ROLE_INITIAL_SIZES, FONT_ROLE_MINIMUM_SIZES

BLACK = colour_t(0.0, 0.0, 0.0)
SECONDARY_TEXT = colour_t(0.38, 0.38, 0.38)
MINIMUM_ROW_SLOTS = 4
DIVIDER = stroke_t(colour_t(0.68, 0.68, 0.68), 0.45)
IDENTITY_DIVIDER_GAP = 0.5


def preflight_v02_job(
    job: job_t,
    *,
    metrics: font_metrics_t | None = None,
    font_name: str | None = None,
) -> job_plan_t:
    """Build one complete immutable plan or fail before returning any plan."""
    for index, label in enumerate(job.labels):
        if label is None:
            continue
        try:
            FAMILY_HANDLERS.resolve(label)
        except ValueError as error:
            raise ValueError(f"labels[{index}]: {error}") from error
    layout = get_paper_layouts().get(job.layout)
    if layout is None:
        raise ValueError(f"unsupported layout: {job.layout}")
    resolved_font = font_name or load_font_family()
    resolved_metrics = metrics or reportlab_font_metrics_t()
    capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
    pages: list[page_plan_t] = []
    for page_start in range(0, len(job.labels), capacity):
        plans: list[label_plan_t] = []
        for offset, label in enumerate(job.labels[page_start : page_start + capacity]):
            cell = _cell(layout, offset)
            plans.append(
                label_plan_t(cell, cell)
                if label is None
                else _plan_label(label, cell, resolved_font, resolved_metrics)
            )
        pages.append(
            page_plan_t(
                float(layout.pagesize[0]), float(layout.pagesize[1]), tuple(plans)
            )
        )
    return job_plan_t(job.title, tuple(pages))


def _plan_label(
    label, cell: rect_t, font: str, metrics: font_metrics_t
) -> label_plan_t:
    handler = FAMILY_HANDLERS.resolve(label)
    content = handler.present(label)
    margin = 4.0
    usable = rect_t(
        cell.left + margin,
        cell.bottom + margin,
        cell.width - 2 * margin,
        cell.height - 2 * margin,
    )
    text_width = usable.width * handler.layout.text_width_fraction
    text_bounds = rect_t(usable.left, usable.bottom, text_width, usable.height)
    drawing = rect_t(
        usable.left + text_width + 3.0,
        usable.bottom,
        usable.width - text_width - 3.0,
        usable.height,
    )
    primitives = _text_primitives(content, text_bounds, font, metrics)
    illustrations = handler.compose_illustrations(label, drawing, font, metrics)
    return label_plan_t(cell, cell, tuple(primitives), illustrations)


def _text_primitives(content, bounds: rect_t, font: str, metrics: font_metrics_t):
    identity_rows = [(content.title, False, "title", BLACK)]
    secondary = content.secondary_text or content.printable_package_designation
    if secondary:
        identity_rows.append(
            (
                secondary,
                False,
                "secondary",
                SECONDARY_TEXT,
            )
        )
    specification_rows = [
        (line, True, "specification", BLACK)
        for line in content.specification_lines
    ]
    rows = [*identity_rows, *specification_rows]
    divider_gap = IDENTITY_DIVIDER_GAP if specification_rows else 0.0
    available_height = bounds.height - divider_gap
    if available_height <= 0.0:
        raise ValueError("text bounds are too short for identity hierarchy")
    # Rows stack from the top. Short labels use at least this many row slots
    # so a title and package designation stay together instead of being
    # spread over the full height.
    row_height = available_height / max(len(rows), MINIMUM_ROW_SLOTS)
    sizes = [
        _fitted_row_size(
            text, uses_markup, role, bounds.width, row_height, font, metrics
        )
        for text, uses_markup, role, _ in rows
    ]
    # Specification lines share one size so a long line is not visibly
    # smaller than its neighbours.
    specification_sizes = [
        size for size, row in zip(sizes, rows) if row[2] == "specification"
    ]
    if specification_sizes:
        uniform = min(specification_sizes)
        sizes = [
            uniform if row[2] == "specification" else size
            for size, row in zip(sizes, rows)
        ]
    result: list[primitive_t] = []
    top = bounds.top
    for index, (text, uses_markup, role, colour) in enumerate(rows):
        if index == len(identity_rows) and specification_rows:
            divider_y = top - divider_gap / 2.0
            result.append(
                line_t(
                    point_t(bounds.left, divider_y),
                    point_t(bounds.right, divider_y),
                    DIVIDER,
                )
            )
            top -= divider_gap
        segments = parse_text_markup(text) if uses_markup else ()
        size = sizes[index]
        if not segments:
            segments = (text_segment_t(text),)
        for character in "".join(segment.text for segment in segments):
            if not metrics.has_glyph(character, font):
                raise ValueError(f"required glyph is unavailable: {character!r}")
        bottom = top - row_height
        x = bounds.left
        for segment in segments:
            segment_size = (
                size if segment.position is text_position_t.BASELINE else size * 0.72
            )
            width = metrics.text_width(segment.text, font, segment_size)
            baseline = bottom + size * 0.22
            if segment.position is text_position_t.SUBSCRIPT:
                baseline = bottom + size * 0.05
            elif segment.position is text_position_t.SUPERSCRIPT:
                baseline = bottom + size * 0.48
            result.append(
                text_run_t(
                    segment.text,
                    point_t(x, baseline),
                    rect_t(x, bottom, max(width, 1e-9), row_height),
                    text_style_t(font, segment_size, fill_t(colour)),
                )
            )
            x += width
        top = bottom
    return result


def _fitted_row_size(
    text: str,
    uses_markup: bool,
    role: str,
    width: float,
    row_height: float,
    font: str,
    metrics: font_metrics_t,
) -> float:
    segments = parse_text_markup(text) if uses_markup else ()
    size = (
        _fit_markup_size(metrics, segments, font, width, role)
        if segments
        else fit_font_size(
            metrics,
            text,
            font,
            width,
            FONT_ROLE_INITIAL_SIZES[role],
            FONT_ROLE_MINIMUM_SIZES[role],
        )
    )
    # Keep the established diode-style hierarchy while allowing the
    # contractually valid six-line transistor labels to use their row.
    size = min(size, row_height * 0.90)
    if size < FONT_ROLE_MINIMUM_SIZES[role]:
        raise ValueError("required text does not fit vertically")
    return size


def _fit_markup_size(metrics, segments, font: str, width: float, role: str) -> float:
    size = FONT_ROLE_INITIAL_SIZES[role]
    minimum = FONT_ROLE_MINIMUM_SIZES[role]
    while size >= minimum:
        measured = sum(
            metrics.text_width(
                segment.text,
                font,
                size if segment.position is text_position_t.BASELINE else size * 0.72,
            )
            for segment in segments
        )
        if measured <= width:
            return size
        size -= 0.5
    raise ValueError("required marked-up text does not fit")


def _cell(layout: paper_config_t, offset: int) -> rect_t:
    column = offset % layout.num_stickers_horizontal
    row = offset // layout.num_stickers_horizontal
    return rect_t(
        float(layout.left_margin + layout.horizontal_stride * column),
        float(
            layout.pagesize[1]
            - layout.sticker_height
            - layout.top_margin
            - layout.vertical_stride * row
        ),
        float(layout.sticker_width),
        float(layout.sticker_height),
    )
