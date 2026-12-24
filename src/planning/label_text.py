"""Label text composition: legacy hierarchy, centring and bounded fitting.

docs/visual-design.md §2. Nominal sizes are used on every label; a role is
reduced only when its row would overflow the text column, and the whole
block is reduced uniformly only when it would overflow the cell height. Each
reduction is reported so preflight can warn. Nothing is truncated: text that
cannot fit at the readable minimum raises.
"""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass
from functools import lru_cache
from typing import cast

from src.drawing.primitives import line_t, primitive_t, rectangle_t, text_run_t
from src.drawing.styles import colour_t, fill_t, stroke_t, text_style_t
from src.planning.geometry import point_t, rect_t
from src.presentation.text_markup import (
    KNOCKOUT_OPEN,
    parse_text_markup,
    text_position_t,
    text_segment_t,
)
from src.planning.text_metrics import font_metrics_t
from src.planning.text_policy import FONT_ROLE_MINIMUM_SIZES

BLACK = colour_t(0.0, 0.0, 0.0)
WHITE = colour_t(1.0, 1.0, 1.0)

# Legacy nominal sizes at layout scale 1 (L7144), in points.
TITLE_SIZE = 9.0
DESIGNATION_SIZE = 5.4
SPECIFICATION_SIZE = 5.4
VALUE_SIZE = 13.5
# Legacy advances (multiples of each row's own size).
TITLE_ADVANCE = 1.2
DESIGNATION_ADVANCE = 1.5
DIVIDER_TO_SPEC = 1.2
SPECIFICATION_ADVANCE = 1.25
# Legacy centring formula weights.
_CENTRE_TITLE = 0.9
_CENTRE_DESIGNATION = 1.1
_CENTRE_SPECIFICATION = 1.5
DIVIDER_WIDTH = 0.6
DIVIDER_LENGTH_FRACTION = 0.75
SUBSCRIPT_SCALE = 0.72
_SUBSCRIPT_DROP = 0.17
_SUPERSCRIPT_RISE = 0.26
# Legacy knockout tag padding (multiples of the tag's size).
_TAG_PAD_X = 0.22
_TAG_PAD_Y = 0.14
_TAG_OPTICAL_LIFT = 0.07
_TITLE_KNOCKOUT_SCALE = 0.60
_VALUE_CAP_CENTRE = 0.35
# Added above a specification row that holds a tag, as a multiple of its size.
_TAGGED_ROW_LEADING = 0.2


class text_fit_error_t(ValueError):
    """Text that does not fit at a readable size.

    ``line`` is the specification line that is too wide on its own, or
    ``None`` when the block as a whole is too tall or another row is too wide.
    """

    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message)
        self.line = line


@dataclass(frozen=True, slots=True)
class text_block_t:
    primitives: tuple[primitive_t, ...]
    reductions: tuple[str, ...]
    ink_bottom: float | None = None  # lowest ink edge of a top-aligned block
    specification_size: float | None = None  # as set, in points
    heading_sizes: tuple[float, ...] = ()  # title and secondary, as set


@dataclass(frozen=True, slots=True)
class _row_t:
    text: str
    role: str
    markup: bool


def compose_detailed_text(
    title: str,
    designation: str | None,
    specifications: tuple[str, ...],
    column: rect_t,
    clearance: float,
    scale: float,
    font: str,
    metrics: font_metrics_t,
    top_aligned: bool = False,
) -> text_block_t:
    """Title, designation, divider and specification lines.

    Block-centred by default (legacy). ``top_aligned`` instead places the ink
    top one clearance below the column top and reports ``ink_bottom``, so a
    stacked layout can give the remaining height to its illustration.
    """
    rows = [_row_t(title, "title", "[[" in title)]
    if designation:
        rows.append(_row_t(designation, "secondary", True))
    rows.extend(_row_t(line, "specification", True) for line in specifications)
    _check_glyphs(rows, font, metrics)
    if "[[" in title:
        rows[0] = _fit_tag_gap(rows[0], column.width, scale, font, metrics)
    nominal = {
        "title": TITLE_SIZE * scale,
        "secondary": DESIGNATION_SIZE * scale,
        "specification": SPECIFICATION_SIZE * scale,
    }
    sizes = dict(nominal)
    for role in sizes:
        widest = max(
            (
                _row_width(row, sizes[role], font, metrics)
                for row in rows
                if row.role == role
            ),
            default=0.0,
        )
        if widest > column.width:
            sizes[role] *= column.width / widest
    if specifications and (
        sizes["specification"] < FONT_ROLE_MINIMUM_SIZES["specification"] - 1e-6
    ):
        widths = [
            _row_width(row, nominal["specification"], font, metrics)
            for row in rows
            if row.role == "specification"
        ]
        raise text_fit_error_t(_unreadable("specification"), widths.index(max(widths)))
    available = column.height - 2.0 * clearance
    needed = _block_height(rows, sizes, font, metrics)
    if needed > available:
        factor = available / needed
        sizes = {role: size * factor for role, size in sizes.items()}
    reductions = tuple(
        f"{role} {nominal[role]:.2f}->{sizes[role]:.2f} pt"
        for role in ("title", "secondary", "specification")
        if any(row.role == role for row in rows) and sizes[role] < nominal[role] - 1e-6
    )
    for role, size in sizes.items():
        if any(row.role == role for row in rows) and (
            size < FONT_ROLE_MINIMUM_SIZES[role] - 1e-6
        ):
            raise text_fit_error_t(_unreadable(role))
    primitives, ink_bottom = _place_rows(
        rows, sizes, column, font, metrics, scale, clearance if top_aligned else None
    )
    return text_block_t(
        tuple(primitives),
        reductions,
        ink_bottom if top_aligned else None,
        sizes["specification"],
    )


def _unreadable(role: str) -> str:
    return f"required {role} text does not fit at a readable size"


def markup_width(text: str, size: float, font: str, metrics: font_metrics_t) -> float:
    """Printed width of one marked-up specification or designation text."""
    return _row_width(_row_t(text, "specification", True), size, font, metrics)


def compose_grid_text(
    title: str,
    beside_title: str,
    designation: str,
    rows: list[list[tuple[float, str]]],
    column: rect_t,
    clearances: tuple[float, float],
    sizes: tuple[float, float, float],
    nominal_sizes: tuple[float, float, float],
    scale: float,
    font: str,
    metrics: font_metrics_t,
) -> text_block_t | None:
    """Top-aligned block whose specification rows are cells at column offsets.

    ``sizes`` are title, designation and specification sizes; a size below the
    one in ``nominal_sizes`` is reported as reduced. ``clearances`` are the top
    and bottom margins, and each cell is ``(offset, text)``. The caller has
    checked the widths. ``beside_title`` shares the title baseline at the
    designation size. Returns ``None`` when the rows are too tall.
    """
    title_size, name_size, size = sizes
    nominal = dict(
        zip(("title", "secondary", "specification"), nominal_sizes, strict=True)
    )
    used = {"title": title_size, "secondary": name_size, "specification": size}
    heading = [_row_t(title, "title", False), _row_t(designation, "secondary", True)]
    lines = [_row_t(row[0][1], "specification", True) for row in rows]
    cells = [_row_t(text, "specification", True) for row in rows for _, text in row]
    _check_glyphs(heading + cells, font, metrics)
    _, baselines, divider = _baselines(heading + lines, used)
    ascent, _ = metrics.ascent_descent(font, title_size)
    _, descent = metrics.ascent_descent(font, size if rows else used["secondary"])
    # A reversed tag reaches above its row: give it room below the subscripts.
    extra = 0.0
    for index, placed in enumerate(rows):
        if any(KNOCKOUT_OPEN in text for _, text in placed):
            extra -= _TAGGED_ROW_LEADING * size
        baselines[len(heading) + index] += extra
    top = column.top - clearances[0] - baselines[0] - ascent
    if top + baselines[-1] + descent < column.bottom + clearances[1]:
        return None
    result: list[primitive_t] = []
    for row, baseline in zip(heading, baselines):
        result.extend(
            _row_primitives(
                row, used[row.role], column.left, top + baseline, font, metrics
            )
        )
    if beside_title:
        row = _row_t(beside_title, "secondary", True)
        left = column.left + _row_width(heading[0], title_size, font, metrics)
        result.extend(
            _row_primitives(
                row,
                name_size,
                left + 0.55 * name_size,
                top + baselines[0],
                font,
                metrics,
            )
        )
    if divider is not None:
        result.append(
            line_t(
                point_t(column.left, top + divider),
                point_t(
                    column.left + column.width * DIVIDER_LENGTH_FRACTION, top + divider
                ),
                stroke_t(BLACK, DIVIDER_WIDTH * scale),
            )
        )
    for placed, baseline in zip(rows, baselines[len(heading) :], strict=True):
        for offset, text in placed:
            cell = _row_t(text, "specification", True)
            result.extend(
                _row_primitives(
                    cell, size, column.left + offset, top + baseline, font, metrics
                )
            )
    reductions = tuple(
        f"{role} {nominal[role]:.2f}->{used[role]:.2f} pt"
        for role in ("title", "secondary", "specification")
        if used[role] < nominal[role] - 1e-6
    )
    return text_block_t(
        tuple(result),
        reductions,
        top + baselines[-1] + descent,
        size,
        (title_size, name_size),
    )


def compose_value_text(
    value: str,
    column: rect_t,
    clearance: float,
    scale: float,
    font: str,
    metrics: font_metrics_t,
) -> text_block_t:
    """One large value centred in its column (legacy generic resistor)."""
    row = _row_t(value, "title", "[[" in value)
    _check_glyphs([row], font, metrics)
    nominal = VALUE_SIZE * scale
    width = _row_width(row, nominal, font, metrics)
    size = nominal * min(1.0, (column.width - 2.0 * clearance) / width)
    size = min(size, column.height - 2.0 * clearance)
    if size < FONT_ROLE_MINIMUM_SIZES["title"]:
        raise ValueError("resistor value does not fit at a readable size")
    text_width = _row_width(row, size, font, metrics)
    left = column.left + (column.width - text_width) / 2.0
    baseline = column.bottom + column.height / 2.0 - size * _VALUE_CAP_CENTRE
    reductions = (
        () if size >= nominal - 1e-6 else (f"value {nominal:.2f}->{size:.2f} pt",)
    )
    return text_block_t(
        tuple(_row_primitives(row, size, left, baseline, font, metrics)), reductions
    )


def _fit_tag_gap(
    row: _row_t, width: float, scale: float, font: str, metrics: font_metrics_t
) -> _row_t:
    """Close the space before a title's tag if only that keeps it readable."""
    nominal = TITLE_SIZE * scale
    widest = _row_width(row, nominal, font, metrics)
    if nominal * width / widest >= FONT_ROLE_MINIMUM_SIZES["title"]:
        return row
    # A hair space keeps the tag apart from the value.
    return _row_t(row.text.replace(" [[", "\u200a[["), row.role, row.markup)


def _segments(row: _row_t) -> tuple[text_segment_t, ...]:
    if row.markup:
        return parse_text_markup(row.text)
    return (text_segment_t(row.text),)


def _segment_size(segment: text_segment_t, size: float, role: str) -> float:
    if role == "title" and segment.knockout:
        size *= _TITLE_KNOCKOUT_SCALE
    if segment.position is text_position_t.BASELINE:
        return size
    return size * SUBSCRIPT_SCALE


def _segment_width(
    segment: text_segment_t,
    size: float,
    role: str,
    font: str,
    metrics: font_metrics_t,
) -> float:
    segment_size = _segment_size(segment, size, role)
    width = metrics.text_width(segment.text, font, segment_size)
    if segment.knockout:
        width += 2.0 * _TAG_PAD_X * segment_size
    return width


def _row_width(row: _row_t, size: float, font: str, metrics: font_metrics_t) -> float:
    return sum(
        _segment_width(item, size, row.role, font, metrics) for item in _segments(row)
    )


def _block_height(rows, sizes, font, metrics) -> float:
    """Ink extent from the title ascent to the last row's descent."""
    _, baselines, _ = _baselines(rows, sizes)
    ascent, _ = metrics.ascent_descent(font, sizes["title"])
    _, descent = metrics.ascent_descent(font, sizes[rows[-1].role])
    return (baselines[0] + ascent) - (baselines[-1] + descent)


def _check_glyphs(rows, font, metrics) -> None:
    for row in rows:
        for segment in _segments(row):
            missing = _missing_glyph(segment.text, font, cast(Hashable, metrics))
            if missing is not None:
                raise ValueError(f"required glyph is unavailable: {missing!r}")


# A label tries many arrangements of the same few texts.
@lru_cache(maxsize=4096)
def _missing_glyph(text: str, font: str, metrics: Hashable) -> str | None:
    lookup = cast(font_metrics_t, metrics)
    return next((item for item in text if not lookup.has_glyph(item, font)), None)


def _baselines(rows, sizes) -> tuple[float, list[float], float | None]:
    """Baselines relative to the block top (0, downward negative).

    Returns (top, baselines, divider_y)."""
    cursor = 0.0
    baselines: list[float] = []
    divider: float | None = None
    for index, row in enumerate(rows):
        size = sizes[row.role]
        if row.role == "specification" and divider is None:
            divider = cursor
            cursor -= DIVIDER_TO_SPEC * size
            baselines.append(cursor)
            cursor -= SPECIFICATION_ADVANCE * size
            continue
        if row.role == "title":
            baselines.append(cursor - size)
            cursor -= TITLE_ADVANCE * size
        elif row.role == "secondary":
            baselines.append(cursor - size)
            cursor -= DESIGNATION_ADVANCE * size
        else:
            baselines.append(cursor)
            cursor -= SPECIFICATION_ADVANCE * size
    return 0.0, baselines, divider


def _legacy_total(rows, sizes) -> float:
    total = _CENTRE_TITLE * sizes["title"]
    if any(row.role == "secondary" for row in rows):
        total += _CENTRE_DESIGNATION * sizes["secondary"]
    count = sum(row.role == "specification" for row in rows)
    return total + count * _CENTRE_SPECIFICATION * sizes["specification"]


def _place_rows(
    rows, sizes, column, font, metrics, scale, top_clearance=None
) -> tuple[list[primitive_t], float]:
    _, baselines, divider = _baselines(rows, sizes)
    # Legacy centring: the block top sits half the legacy total above centre.
    top = column.bottom + (column.height + _legacy_total(rows, sizes)) / 2.0
    ascent_title, _ = metrics.ascent_descent(font, sizes["title"])
    last_size = sizes[rows[-1].role]
    _, last_descent = metrics.ascent_descent(font, last_size)
    # Keep the real ink extent inside the column (legacy could overflow).
    ink_top = top + baselines[0] + ascent_title
    ink_bottom = top + baselines[-1] + last_descent
    if top_clearance is not None:
        top -= ink_top - (column.top - top_clearance)
    elif ink_top > column.top:
        top -= ink_top - column.top
    elif ink_bottom < column.bottom:
        top += column.bottom - ink_bottom
    result: list[primitive_t] = []
    divider_line = (
        None
        if divider is None
        else line_t(
            point_t(column.left, top + divider),
            point_t(
                column.left + column.width * DIVIDER_LENGTH_FRACTION, top + divider
            ),
            stroke_t(BLACK, DIVIDER_WIDTH * scale),
        )
    )
    for row, baseline in zip(rows, baselines, strict=True):
        if row.role == "specification" and divider_line is not None:
            result.append(divider_line)
            divider_line = None
        result.extend(
            _row_primitives(
                row, sizes[row.role], column.left, top + baseline, font, metrics
            )
        )
    return result, top + baselines[-1] + last_descent


def _row_primitives(row, size, left, baseline, font, metrics) -> list[primitive_t]:
    result: list[primitive_t] = []
    x = left
    for segment in _segments(row):
        segment_size = _segment_size(segment, size, row.role)
        width = metrics.text_width(segment.text, font, segment_size)
        if segment.knockout:
            ascent, descent = metrics.ascent_descent(font, segment_size)
            pad_x, pad_y = _TAG_PAD_X * segment_size, _TAG_PAD_Y * segment_size
            box = rect_t(
                x,
                baseline + descent - pad_y + _TAG_OPTICAL_LIFT * segment_size,
                width + 2.0 * pad_x,
                ascent - descent + 2.0 * pad_y,
            )
            result.append(rectangle_t(box, fill=fill_t(BLACK)))
            result.append(
                _run(
                    segment.text,
                    x + pad_x,
                    baseline,
                    segment_size,
                    WHITE,
                    font,
                    width,
                )
            )
            x += box.width
            continue
        shift = 0.0
        if segment.position is text_position_t.SUBSCRIPT:
            shift = -_SUBSCRIPT_DROP * size
        elif segment.position is text_position_t.SUPERSCRIPT:
            shift = _SUPERSCRIPT_RISE * size
        result.append(
            _run(
                segment.text,
                x,
                baseline + shift,
                segment_size,
                BLACK,
                font,
                width,
                size,
                baseline,
            )
        )
        x += width
    return result


def _run(
    text, left, baseline, size, colour, font, width, row_size=None, row_baseline=None
) -> text_run_t:
    """A text run whose bounds are its row box (shared by every segment)."""
    box_size = size if row_size is None else row_size
    box_baseline = baseline if row_baseline is None else row_baseline
    return text_run_t(
        text,
        point_t(left, baseline),
        rect_t(left, box_baseline - 0.22 * box_size, max(width, 1e-9), box_size),
        text_style_t(font, size, fill_t(colour)),
    )
