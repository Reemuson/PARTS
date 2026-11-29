"""Validate jobs and build complete immutable drawing plans."""

from __future__ import annotations

from src.core.units import MM_PER_INCH, POINTS_PER_INCH

from src.core.errors import config_error_t
from src.config.models import job_t
from src.core.fonts import load_font_family
from src.drawing.primitives import (
    rounded_rectangle_t,
)
from src.drawing.styles import colour_t, stroke_t
from src.families.registry import FAMILY_HANDLERS
from src.packages.models import text_only_package_t
from src.planning.geometry import rect_t
from src.planning.models import job_plan_t, label_plan_t, page_plan_t
from src.planning.paper_layouts import get_paper_layouts, paper_config_t
from src.planning.text_metrics import (
    font_metrics_t,
    reportlab_font_metrics_t,
)
from src.families.api import text_mode_t
from src.planning.label_text import compose_detailed_text, compose_value_text

BLACK = colour_t(0.0, 0.0, 0.0)
# Legacy optional cell outline: 0.1 pt black at 50 % alpha.
OUTLINE_STROKE = stroke_t(colour_t(0.0, 0.0, 0.0, 0.5), 0.1)
OUTLINE_INSET = 0.05


def preflight_job(
    job: job_t,
    *,
    metrics: font_metrics_t | None = None,
    font_name: str | None = None,
) -> job_plan_t:
    """Build one complete immutable plan or reject the job before rendering."""
    if not isinstance(job, job_t):
        raise config_error_t(
            "Invalid job", detail="job must be a decoded schema-v1 job"
        )
    layout = get_paper_layouts().get(job.layout)
    if layout is None:
        raise config_error_t("Unsupported paper layout", detail=job.layout)
    if not job.labels:
        raise config_error_t(
            "Invalid job", detail="labels must contain at least one cell"
        )
    resolved_font = font_name or load_font_family()
    resolved_metrics = metrics or reportlab_font_metrics_t()
    capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
    scale = layout_scale(layout)
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    draw_outlines = job.options.get("draw_outlines", False)
    for index, label in enumerate(job.labels):
        if label is None:
            continue
        try:
            FAMILY_HANDLERS.resolve(label)
        except ValueError as error:
            raise config_error_t(
                "Unsupported component family", detail=f"labels[{index}]: {error}"
            ) from error
        if isinstance(label.package_instance, text_only_package_t):
            designation = label.package_instance.printable_designation.value
            warnings.append(
                f"W_PACKAGE_TEXT_ONLY labels[{index}].package: {designation}"
            )
    for page_start in range(0, len(job.labels), capacity):
        plans: list[label_plan_t] = []
        page_labels = job.labels[page_start : page_start + capacity]
        page_length = capacity if draw_outlines else len(page_labels)
        for offset in range(page_length):
            label = page_labels[offset] if offset < len(page_labels) else None
            cell = _cell(layout, offset)
            try:
                if label is None:
                    plan = label_plan_t(cell, cell)
                else:
                    plan, reductions = _plan_label(
                        label, cell, resolved_font, resolved_metrics, scale
                    )
                    label_index = page_start + offset
                    if reductions:
                        warnings.append(
                            f"W_TEXT_REDUCED labels[{label_index}]: "
                            + ", ".join(reductions)
                        )
            except config_error_t:
                raise
            except (TypeError, ValueError) as error:
                label_index = page_start + offset
                raise config_error_t(
                    "Invalid job content", detail=f"labels[{label_index}]: {error}"
                ) from error
            plans.append(_with_outline(plan, layout) if draw_outlines else plan)
        pages.append(
            page_plan_t(
                float(layout.pagesize[0]), float(layout.pagesize[1]), tuple(plans)
            )
        )
    return job_plan_t(job.title, tuple(pages), tuple(warnings))


def _with_outline(plan: label_plan_t, layout: paper_config_t) -> label_plan_t:
    """Add a stock-shaped outline inside every occupied and reserved cell."""
    bounds = rect_t(
        plan.cell.left + OUTLINE_INSET,
        plan.cell.bottom + OUTLINE_INSET,
        plan.cell.width - 2.0 * OUTLINE_INSET,
        plan.cell.height - 2.0 * OUTLINE_INSET,
    )
    radius = min(
        max(0.0, layout.sticker_corner_radius - OUTLINE_INSET),
        bounds.width / 2.0,
        bounds.height / 2.0,
    )
    outline = rounded_rectangle_t(bounds, radius, stroke=OUTLINE_STROKE)
    return label_plan_t(
        plan.cell, plan.clip, (outline, *plan.primitives), plan.illustrations
    )


# Approved layout scale reference: Avery L7144 (docs/visual-design.md §1).
REFERENCE_CELL_WIDTH = 38.1 * POINTS_PER_INCH / float(MM_PER_INCH)
REFERENCE_CELL_HEIGHT = 21.2 * POINTS_PER_INCH / float(MM_PER_INCH)
MAXIMUM_LAYOUT_SCALE = 1.35
# Legacy horizontal inset (0.05 in) and a safe vertical clearance, at k = 1.
HORIZONTAL_INSET = 3.6
TEXT_CLEARANCE = 1.5
ILLUSTRATION_CLEARANCE = 2.0
# Gap between a stacked label's text ink and its illustration region.
STACKED_TEXT_GAP = 1.0


def layout_scale(layout: paper_config_t) -> float:
    """k = min(cell width / 38.1 mm, cell height / 21.2 mm, 1.35)."""
    return min(
        float(layout.sticker_width) / REFERENCE_CELL_WIDTH,
        float(layout.sticker_height) / REFERENCE_CELL_HEIGHT,
        MAXIMUM_LAYOUT_SCALE,
    )


def _plan_label(
    label, cell: rect_t, font: str, metrics: font_metrics_t, scale: float = 1.0
) -> tuple[label_plan_t, tuple[str, ...]]:
    handler = FAMILY_HANDLERS.resolve(label)
    content = handler.present(label)
    family_layout = handler.layout_for(label, content)
    inset = HORIZONTAL_INSET * scale
    usable = rect_t(
        cell.left + inset, cell.bottom, cell.width - 2.0 * inset, cell.height
    )
    clearance = ILLUSTRATION_CLEARANCE * scale
    floor = family_layout.stacked_illustration_floor
    if floor is None:
        text_width = usable.width * family_layout.text_width_fraction
        text_column = rect_t(usable.left, usable.bottom, text_width, usable.height)
        drawing = rect_t(
            usable.left + text_width,
            cell.bottom + clearance,
            usable.width - text_width,
            cell.height - 2.0 * clearance,
        )
    else:
        # Stacked: top-aligned text in at most the cell height less the
        # illustration floor; the illustration takes what the composed text
        # leaves below it (set after the text is composed).
        text_height = cell.height * (1.0 - floor)
        text_column = rect_t(
            usable.left, cell.top - text_height, usable.width, text_height
        )
        drawing = text_column
    if family_layout.text_mode is text_mode_t.VALUE:
        block = compose_value_text(
            content.title,
            text_column,
            TEXT_CLEARANCE * scale,
            scale,
            font,
            metrics,
        )
    else:
        block = compose_detailed_text(
            content.title,
            content.secondary_text or content.printable_package_designation,
            content.specification_lines,
            text_column,
            TEXT_CLEARANCE * scale,
            scale,
            font,
            metrics,
            top_aligned=floor is not None,
        )
    if floor is not None:
        if block.ink_bottom is None:
            raise ValueError("stacked layouts require top-aligned detailed text")
        top = block.ink_bottom - STACKED_TEXT_GAP * scale
        drawing = rect_t(
            usable.left,
            cell.bottom + clearance,
            usable.width,
            top - (cell.bottom + clearance),
        )
    illustrations = handler.compose_illustrations(label, drawing, font, metrics, scale)
    return label_plan_t(cell, cell, block.primitives, illustrations), block.reductions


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
