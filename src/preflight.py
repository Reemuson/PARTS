"""Immutable schema-v1 render preflight."""

from __future__ import annotations

from dataclasses import dataclass
from reportlab.pdfbase import pdfmetrics

from src.config.models import job_t, label_t
from src.core.errors import render_error_t
from src.core.fonts import load_font_family
from src.core.geometry import simple_rect
from src.layout.paper_layouts import get_paper_layouts, paper_config_t
from src.packages.registry import FAMILY_DRAWERS
from src.presentation.presenters import label_content_t, present_label
from src.render_policy import FONT_ROLE_INITIAL_SIZES, FONT_ROLE_MINIMUM_SIZES
from src.symbols.models import symbol_result_t


@dataclass(frozen=True)
class planned_label_t:
    position: int
    row: int
    column: int
    label: label_t | None
    content: label_content_t | None
    region: simple_rect | None
    title_font_size: float | None
    secondary_font_size: float | None
    specification_font_size: float | None
    package_drawer: object | None
    symbol: symbol_result_t | None


@dataclass(frozen=True)
class render_plan_t:
    layout: paper_config_t
    font_family: str
    entries: tuple[planned_label_t, ...]
    warnings: tuple[str, ...]


def preflight_job(
    job: job_t,
    *,
    font_family: str | None = None,
    layout: paper_config_t | None = None,
) -> render_plan_t:
    resolved_layout = layout or get_paper_layouts().get(job.layout)
    if resolved_layout is None:
        raise render_error_t("Unable to resolve page layout", detail=job.layout)
    if resolved_layout.sticker_width <= 0 or resolved_layout.sticker_height <= 0:
        raise render_error_t(
            "Invalid drawing region", detail="sticker dimensions must be positive"
        )
    resolved_font = font_family or load_font_family()
    if not pdfmetrics.getFont(resolved_font):
        raise render_error_t("Unable to resolve font", detail=resolved_font)

    entries: list[planned_label_t] = []
    warnings: list[str] = []
    columns = int(resolved_layout.num_stickers_horizontal)
    rows = int(resolved_layout.num_stickers_vertical)
    for position, label in enumerate(job.labels):
        row = (position // columns) % rows
        column = position % columns
        region = _region(resolved_layout, row, column)
        if label is None:
            entries.append(
                planned_label_t(
                    position,
                    row,
                    column,
                    None,
                    None,
                    region,
                    None,
                    None,
                    None,
                    None,
                    None,
                )
            )
            continue
        content = present_label(label)
        if content.package is not None and content.package.support == "renderable":
            drawer = FAMILY_DRAWERS.get(content.package.family_id)
            if drawer is None:
                raise render_error_t(
                    "Missing package drawer", detail=f"labels[{position}].package"
                )
        else:
            drawer = None
        title_size = _fit(
            content.title,
            resolved_font,
            region.width,
            FONT_ROLE_INITIAL_SIZES["title"],
            FONT_ROLE_MINIMUM_SIZES["title"],
            f"labels[{position}].title",
        )
        secondary_size = _fit(
            content.component_classification,
            resolved_font,
            region.width,
            FONT_ROLE_INITIAL_SIZES["secondary"],
            FONT_ROLE_MINIMUM_SIZES["secondary"],
            f"labels[{position}].classification",
        )
        specification_size = _fit_specs(
            content.specification_lines,
            resolved_font,
            region.width,
            FONT_ROLE_INITIAL_SIZES["specification"],
            FONT_ROLE_MINIMUM_SIZES["specification"],
            f"labels[{position}].specification",
        )
        _check_glyphs(content, resolved_font, position)
        entries.append(
            planned_label_t(
                position,
                row,
                column,
                label,
                content,
                region,
                title_size,
                secondary_size,
                specification_size,
                drawer,
                content.symbol,
            )
        )
        if content.package is not None and content.package.support == "text_only":
            warning = (
                f"W_PACKAGE_TEXT_ONLY labels[{position}].package: "
                f"{content.package.printable_id}"
            )
            if warning not in warnings:
                warnings.append(warning)
    return render_plan_t(
        resolved_layout, resolved_font, tuple(entries), tuple(warnings)
    )


def _region(layout: paper_config_t, row: int, column: int) -> simple_rect:
    region = simple_rect(
        float(layout.left_margin) + float(layout.horizontal_stride) * column,
        float(layout.pagesize[1])
        - (
            float(layout.sticker_height)
            + float(layout.top_margin)
            + float(layout.vertical_stride) * row
        ),
        float(layout.sticker_width),
        float(layout.sticker_height),
    )
    if region.width <= 0 or region.height <= 0:
        raise render_error_t(
            "Invalid drawing region", detail=f"row={row}, column={column}"
        )
    return region


def _fit(
    text: str | None, font: str, width: float, initial: float, minimum: float, path: str
) -> float | None:
    if text is None:
        return None
    size = initial
    while size >= minimum:
        if pdfmetrics.stringWidth(text, font, size) <= width:
            return size
        size -= 0.5
    raise render_error_t("Required text does not fit", detail=path)


def _fit_specs(
    lines: tuple[str, ...],
    font: str,
    width: float,
    initial: float,
    minimum: float,
    path: str,
) -> float | None:
    if not lines:
        return None
    size = initial
    while size >= minimum:
        if all(pdfmetrics.stringWidth(line, font, size) <= width for line in lines):
            return size
        size -= 0.5
    raise render_error_t("Required text does not fit", detail=path)


def _check_glyphs(content: label_content_t, font: str, position: int) -> None:
    texts = [content.title]
    if content.component_classification:
        texts.append(content.component_classification)
    texts.extend(content.specification_lines)
    face = pdfmetrics.getFont(font).face
    glyphs = getattr(face, "charToGlyph", {})
    for text in texts:
        for character in text:
            if ord(character) not in glyphs:
                raise render_error_t(
                    "Required glyph is unavailable",
                    detail=f"labels[{position}]: {character!r}",
                )
