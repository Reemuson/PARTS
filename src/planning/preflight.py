"""Validate jobs and build complete immutable drawing plans."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import AbstractSet, Any, Callable, Mapping, Sequence

from src.core.units import MM_PER_INCH, POINTS_PER_INCH

from src.core.diagnostics import (
    SEVERITY_WARNING,
    STAGE_PREFLIGHT,
    W_FIELD_NOT_PRINTED,
    W_PACKAGE_TEXT_ONLY,
    W_TEXT_REDUCED,
    diagnostic_from_error,
    diagnostic_t,
    error_title,
)
from src.core.errors import config_error_t
from src.config.models import job_t
from src.core.fonts import load_font_family
from src.drawing.primitives import (
    rounded_rectangle_t,
)
from src.drawing.styles import colour_t, stroke_t
from src.families.captions import PIN_CAPTION_SIZE, caption_findings
from src.families.registry import FAMILY_HANDLERS
from src.packages.models import text_only_package_t
from src.planning.geometry import rect_t
from src.planning.models import (
    job_plan_t,
    label_plan_t,
    package_primitive_plan_t,
    page_plan_t,
)
from src.planning.paper_layouts import get_paper_layouts, paper_config_t
from src.planning.text_metrics import (
    font_metrics_t,
    reportlab_font_metrics_t,
)
from src.families.api import (
    label_plan_error_t,
    label_planner_t,
    plan_finding_t,
    planned_label_t,
    text_mode_t,
)
from src.planning.label_text import (
    compose_detailed_text,
    compose_value_text,
    text_block_t,
    text_fit_error_t,
)
from src.presentation.models import label_content_t

BLACK = colour_t(0.0, 0.0, 0.0)
# Legacy optional cell outline: 0.1 pt black at 50 % alpha.
OUTLINE_STROKE = stroke_t(colour_t(0.0, 0.0, 0.0, 0.5), 0.1)
OUTLINE_INSET = 0.05


progress_callback_t = Callable[[str, int, int], None]
"""Called as ``callback(stage, done, total)``; ``stage`` is ``"plan"``."""


@dataclass(frozen=True, slots=True)
class plan_context_t:
    """Layout, scale, font and options shared by every label of one plan."""

    layout: paper_config_t
    scale: float
    font: str
    metrics: font_metrics_t
    draw_outlines: bool

    @property
    def capacity(self) -> int:
        return self.layout.num_stickers_horizontal * self.layout.num_stickers_vertical

    def sheet_count(self, label_count: int) -> int:
        return -(-label_count // self.capacity)


def make_plan_context(
    layout_name: str,
    options: Mapping[str, bool],
    *,
    metrics: font_metrics_t | None = None,
    font_name: str | None = None,
) -> plan_context_t:
    """Resolve a layout name and options; reject an unsupported layout."""
    layout = get_paper_layouts().get(layout_name)
    if layout is None:
        raise config_error_t("Unsupported paper layout", detail=layout_name)
    return plan_context_t(
        layout,
        layout_scale(layout),
        font_name or load_font_family(),
        metrics or reportlab_font_metrics_t(),
        bool(options.get("draw_outlines", False)),
    )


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
    if get_paper_layouts().get(job.layout) is None:
        raise config_error_t("Unsupported paper layout", detail=job.layout)
    if not job.labels:
        raise config_error_t(
            "Invalid job", detail="labels must contain at least one cell"
        )
    context = make_plan_context(
        job.layout, job.options, metrics=metrics, font_name=font_name
    )
    plan, _ = plan_labels(job.labels, job.title, context, fail_first=True)
    assert plan is not None
    return plan


def plan_labels(
    labels: Sequence[Any],
    title: str,
    context: plan_context_t,
    *,
    fail_first: bool,
    sheets: Sequence[int] | None = None,
    skip: AbstractSet[int] = frozenset(),
    progress: progress_callback_t | None = None,
) -> tuple[job_plan_t | None, tuple[diagnostic_t, ...]]:
    """Plan decoded labels sheet by sheet.

    ``fail_first`` raises the first ``config_error_t`` exactly as the CLI path
    does. Otherwise every independent failure is collected, a label that fails
    is left out of later steps, and the plan is ``None`` when any error was
    found. ``sheets`` (zero-based) restricts planning to those sheets, and
    ``skip`` names labels that failed an earlier stage and are not planned.
    Warnings concern only the planned labels.
    """
    capacity = context.capacity
    count = context.sheet_count(len(labels))
    selected = range(count) if sheets is None else sorted(set(sheets))
    if not selected:
        raise ValueError("at least one sheet must be selected")
    if selected[0] < 0 or selected[-1] >= count:
        raise ValueError(f"sheet index out of range for {count} sheets")
    found: list[diagnostic_t] = []
    unplannable: set[int] = set(skip)

    def fail(error: config_error_t, index: int) -> None:
        if fail_first:
            raise error
        found.append(
            diagnostic_from_error(error, stage=STAGE_PREFLIGHT, label_index=index)
        )
        unplannable.add(index)

    indices = [
        index
        for page in selected
        for index in range(page * capacity, min((page + 1) * capacity, len(labels)))
    ]
    for index in indices:
        label = labels[index]
        if label is None or index in skip:
            continue
        try:
            FAMILY_HANDLERS.resolve(label)
        except ValueError as error:
            failure = config_error_t(
                "Unsupported component family", detail=f"labels[{index}]: {error}"
            )
            if fail_first:
                raise failure from error
            fail(failure, index)
            continue
        found.extend(_label_warnings(label, index))
    total = sum(
        1 for index in indices if labels[index] is not None and index not in unplannable
    )
    done = 0
    pages: list[page_plan_t] = []
    for page_index in selected:
        page_start = page_index * capacity
        plans: list[label_plan_t] = []
        page_labels = labels[page_start : page_start + capacity]
        page_length = capacity if context.draw_outlines else len(page_labels)
        for offset in range(page_length):
            label = page_labels[offset] if offset < len(page_labels) else None
            index = page_start + offset
            if index in unplannable:
                label = None
            planned = _plan_cell(context, label, index, fail_first, fail)
            found.extend(_planning_diagnostics(index, planned))
            plans.append(planned.plan)
            if label is not None:
                done += 1
                if progress is not None:
                    progress("plan", done, total)
        layout = context.layout
        pages.append(
            page_plan_t(
                float(layout.pagesize[0]), float(layout.pagesize[1]), tuple(plans)
            )
        )
    if any(item.is_error for item in found):
        return None, tuple(found)
    warnings = tuple(
        item.legacy_text for item in found if item.severity == SEVERITY_WARNING
    )
    return job_plan_t(title, tuple(pages), warnings), tuple(found)


def _label_warnings(label: Any, index: int) -> tuple[diagnostic_t, ...]:
    """What is known before planning: a text-only package, contract findings."""
    text_only = _text_only_warning(label, index)
    return (*(() if text_only is None else (text_only,)), *label.findings)


def _omission(field: str) -> plan_finding_t:
    return plan_finding_t(
        W_FIELD_NOT_PRINTED,
        SEVERITY_WARNING,
        f"spec.{field}",
        "not printed: there is no room for it on the label",
    )


def _text_only_warning(label: Any, index: int) -> diagnostic_t | None:
    if not isinstance(label.package_instance, text_only_package_t):
        return None
    return diagnostic_t(
        W_PACKAGE_TEXT_ONLY,
        SEVERITY_WARNING,
        STAGE_PREFLIGHT,
        label.package_instance.printable_designation.value,
        f"labels[{index}].package",
        index,
    )


def _reduction_warning(index: int, reductions: tuple[str, ...]) -> diagnostic_t:
    return diagnostic_t(
        W_TEXT_REDUCED,
        SEVERITY_WARNING,
        STAGE_PREFLIGHT,
        ", ".join(reductions),
        f"labels[{index}]",
        index,
    )


def _plan_cell(
    context: plan_context_t,
    label: Any,
    index: int,
    fail_first: bool,
    fail: Callable[[config_error_t, int], None],
) -> planned_label_t:
    """Plan the cell at ``index``; an empty or failed cell is a blank plan."""
    cell = _cell(context.layout, index % context.capacity)
    blank = planned_label_t(label_plan_t(cell, cell))
    planned = blank
    if label is not None:
        try:
            planned = _plan_label(
                label, cell, context.font, context.metrics, context.scale
            )
        except config_error_t as error:
            fail(error, index)
        except label_plan_error_t as error:
            named = config_error_t(
                error_title(error.code),
                detail=f"labels[{index}].{error.field}: {error}",
            )
            if fail_first:
                raise named from error
            fail(named, index)
        except (TypeError, ValueError) as error:
            wrapped = config_error_t(
                "Invalid job content", detail=f"labels[{index}]: {error}"
            )
            if fail_first:
                raise wrapped from error
            fail(wrapped, index)
    if context.draw_outlines:
        planned = replace(planned, plan=_with_outline(planned.plan, context.layout))
    return planned


def _planning_diagnostics(index: int, planned: planned_label_t) -> list[diagnostic_t]:
    found = [_finding_diagnostic(index, item) for item in planned.findings]
    if planned.reductions:
        found.append(_reduction_warning(index, planned.reductions))
    return found


def _finding_diagnostic(index: int, finding: plan_finding_t) -> diagnostic_t:
    return diagnostic_t(
        finding.code,
        finding.severity,
        STAGE_PREFLIGHT,
        finding.message,
        f"labels[{index}].{finding.field}",
        index,
    )


def plan_label_in_context(
    context: plan_context_t, label: Any, index: int = 0
) -> tuple[label_plan_t | None, tuple[diagnostic_t, ...]]:
    """Plan one decoded label in the cell it would occupy at ``index``.

    Returns ``(None, diagnostics)`` when the label cannot be planned. The label
    plan equals the plan the same label receives inside a full job.
    """
    found: list[diagnostic_t] = []

    def fail(error: config_error_t, label_index: int) -> None:
        found.append(
            diagnostic_from_error(error, stage=STAGE_PREFLIGHT, label_index=label_index)
        )

    try:
        FAMILY_HANDLERS.resolve(label)
    except ValueError as error:
        fail(
            config_error_t(
                "Unsupported component family", detail=f"labels[{index}]: {error}"
            ),
            index,
        )
        return None, tuple(found)
    found.extend(_label_warnings(label, index))
    planned = _plan_cell(context, label, index, False, fail)
    found.extend(_planning_diagnostics(index, planned))
    if any(item.is_error for item in found):
        return None, tuple(found)
    return planned.plan, tuple(found)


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
) -> planned_label_t:
    handler = FAMILY_HANDLERS.resolve(label)
    if isinstance(handler, label_planner_t):
        return handler.plan_label(label, cell, font, metrics, scale)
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
        block, content = _compose_fitting_text(
            content, text_column, scale, font, metrics, top_aligned=floor is not None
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
    reduced: tuple[str, ...] = ()
    findings = tuple(_omission(field) for field in content.omitted_fields)
    pinout = getattr(label, "pinout", ())
    if (
        handler.captions_pins
        and pinout
        and any(isinstance(item, package_primitive_plan_t) for item in illustrations)
    ):
        reduced, unnamed = caption_findings(
            pinout, illustrations, PIN_CAPTION_SIZE * scale
        )
        findings += tuple(
            plan_finding_t(
                W_FIELD_NOT_PRINTED,
                SEVERITY_WARNING,
                f"pinout.{terminal}",
                "not printed: the terminal names are too long for the package drawing",
            )
            for terminal in unnamed
        )
    return planned_label_t(
        label_plan_t(cell, cell, block.primitives, illustrations),
        (*block.reductions, *reduced),
        findings,
    )


def _compose_fitting_text(
    content: label_content_t,
    column: rect_t,
    scale: float,
    font: str,
    metrics: font_metrics_t,
    *,
    top_aligned: bool,
) -> tuple[text_block_t, label_content_t]:
    """Compose the text, leaving off optional lines only if it cannot fit.

    Each attempt drops one line, so the loop ends. When only required text is
    left, the fitting error is raised: required text is never dropped. The
    package alias comes last: it is added when it makes nothing smaller.
    """
    secondary = content.secondary_text or content.printable_package_designation

    def compose(second_row: str | None) -> text_block_t:
        return compose_detailed_text(
            content.title,
            second_row,
            content.specification_lines,
            column,
            TEXT_CLEARANCE * scale,
            scale,
            font,
            metrics,
            top_aligned=top_aligned,
        )

    while True:
        try:
            block = compose(secondary)
            break
        except text_fit_error_t as error:
            shorter = content.without_line(error.line)
            if shorter is None:
                raise
            content = shorter
    if secondary and content.package_alias:
        try:
            named = compose(f"{secondary} ({content.package_alias})")
        except text_fit_error_t:
            return block, content
        if named.reductions == block.reductions:
            return named, content
    return block, content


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
