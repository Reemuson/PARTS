"""Arrange a tube label's cells in aligned columns below its designation."""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass
from functools import lru_cache
from typing import cast

from src.families.vacuum_tube.presentation import cell_t
from src.planning.geometry import rect_t
from src.planning.label_text import (
    DESIGNATION_SIZE,
    TITLE_SIZE,
    compose_grid_text,
    markup_width,
    text_block_t,
)
from src.planning.text_metrics import font_metrics_t
from src.planning.text_policy import FONT_ROLE_MINIMUM_SIZES
from src.presentation.text_markup import knockout

_COLUMN_GAP = 3.0
_TOP_CLEARANCE = 3.0
# As far from the edge as the closest row of the other families.
BOTTOM_CLEARANCE = 2.2
# For a text-only label whose required text does not fit otherwise.
TIGHT_BOTTOM_CLEARANCE = 1.0
_SIZE_STEP = 0.1
# Widest cell, as a share of the column, that sits beside another; the next
# share is tried when the columns would not fit, so more cells stand alone.
_WIDE_SHARES = (0.6, 0.55, 0.5, 0.46, 0.42)
_PIN_HEADING = "Pins"

placed_row_t = list[tuple[float, str]]

# A label tries many arrangements of the same few cells.
_cell_width = lru_cache(maxsize=4096)(markup_width)


@dataclass(frozen=True, slots=True)
class heading_t:
    """The rows above the divider, and the sizes that the layout asks for.

    ``specification_size`` is in points; the others are at layout scale 1.
    """

    title: str
    equivalents: str
    designation: str
    specification_size: float
    designation_size: float = DESIGNATION_SIZE
    title_size: float = TITLE_SIZE
    tag: str = ""
    # Width of the title row where the drawing leaves it clear; 0 for the column.
    title_row_width: float = 0.0
    bottom_clearance: float = BOTTOM_CLEARANCE


class _grid_t:
    """Rows of one label at one specification size."""

    def __init__(
        self, width: float, size: float, font: str, metrics: font_metrics_t
    ) -> None:
        self.available = width
        self.size = size
        self.font = font
        self.metrics = metrics
        self.gap = _COLUMN_GAP * size / 5.4

    def width(self, text: str, size: float | None = None) -> float:
        metrics = cast(Hashable, self.metrics)  # the cache key
        return _cell_width(text, size or self.size, self.font, metrics)

    def wrapped(self, text: str, available: float) -> list[str] | None:
        """Break at spaces; ``None`` when one word alone is too wide."""
        lines = [""]
        for word in _words(text):
            longer = f"{lines[-1]} {word}".strip()
            if not lines[-1] or self.width(longer) <= available:
                lines[-1] = longer
            else:
                lines.append(word)
        if any(self.width(line) > available for line in lines):
            return None
        return lines

    def table(
        self, groups: list[list[cell_t]], columns: int, available: float
    ) -> list[placed_row_t] | None:
        """Rows in at most ``columns`` columns that all groups share.

        Each group starts a new row. A cell wider than a column's share has a
        row of its own.
        """
        for count in range(columns, 0, -1):
            for wide in _WIDE_SHARES if count > 1 else (1.0,):
                rows = self.columns(groups, count, wide * available, available)
                if rows is not None:
                    return rows
        return None

    def columns(
        self, groups: list[list[cell_t]], count: int, share: float, available: float
    ) -> list[placed_row_t] | None:
        runs: list[list[str]] = []
        for cells in groups:
            open_row: list[str] | None = None
            for cell in cells:
                text = cell.full_text
                if count > 1 and self.width(text) <= share:
                    if open_row is None or len(open_row) == count:
                        open_row = []
                        runs.append(open_row)
                    open_row.append(text)
                    continue
                lines = self.lines(cell, available)
                if lines is None:
                    return None
                runs.extend([line] for line in lines)
                open_row = None
        shared = [run for run in runs if len(run) > 1]
        stops = [
            max((self.width(run[i]) for run in shared if len(run) > i), default=0.0)
            for i in range(count)
        ]
        used = [stop for stop in stops if stop]
        if used and sum(used) + self.gap * (len(used) - 1) > available:
            return None
        lefts = [sum(stops[:i]) + self.gap * i for i in range(count)]
        return [list(zip(lefts, run)) for run in runs]

    def packed(
        self, groups: list[list[cell_t]], available: float, most: int
    ) -> list[placed_row_t] | None:
        """Up to ``most`` cells to a row by their own widths, in order.

        Rows do not share columns, except that the second cells of pairs share
        one position wherever their row allows it.
        """
        runs: list[list[str]] = []
        for cells in groups:
            open_row: list[str] | None = None
            for cell in cells:
                text = cell.full_text
                if open_row is not None and len(open_row) < most:
                    if self._run_width([*open_row, text]) <= available:
                        open_row.append(text)
                        continue
                lines = self.lines(cell, available)
                if lines is None:
                    return None
                runs.extend([line] for line in lines)
                open_row = runs[-1] if len(lines) == 1 else None
        pairs = [
            (self.width(run[0]) + self.gap, available - self.width(run[1]))
            for run in runs
            if len(run) == 2
        ]
        # The furthest position that every row whose cells are short can use.
        stop = max((first for first, last in pairs if first <= last), default=0.0)
        stop = min([stop, *(last for _, last in pairs)], default=0.0)
        rows: list[placed_row_t] = []
        for run in runs:
            left = 0.0
            row: placed_row_t = []
            for index, text in enumerate(run):
                if index == 1 and len(run) == 2:
                    left = max(stop, left)
                row.append((left, text))
                left += self.width(text) + self.gap
            rows.append(row)
        return rows

    def _run_width(self, run: list[str]) -> float:
        return sum(self.width(text) for text in run) + self.gap * (len(run) - 1)

    def lines(self, cell: cell_t, available: float) -> list[str] | None:
        """A cell on its own: break before its condition first."""
        if self.width(cell.full_text) <= available:
            return [cell.full_text]
        parts = [cell.text, cell.condition] if cell.condition else [cell.text]
        wrapped = [self.wrapped(part, available) for part in parts]
        if any(lines is None for lines in wrapped):
            return None
        return [line for lines in wrapped for line in lines or ()]


def _words(text: str) -> list[str]:
    """Words of a cell. A value, its sign and its unit never part."""
    words: list[str] = []
    for word in text.split(" "):
        is_value = words and (
            words[-1].endswith(("=", "≥", "≤", "/", "[[DES", "[[ABS"))
            or word == "rms"
            or word[:1] in "=≥≤/"
            or (words[-1][-1:].isdigit() and _is_unit(word))
        )
        if is_value:
            words[-1] = f"{words[-1]} {word}"
        else:
            words.append(word)
    return words


def _is_unit(word: str) -> bool:
    return word in {"V", "mV", "kV", "A", "mA", "µA", "W", "mW", "s", "ms", "µs", "mm"}


def _rows(
    grid: _grid_t,
    groups: tuple[tuple[cell_t, ...], ...],
    pins: tuple[cell_t, ...],
    columns: int,
    arrangement: str,
) -> list[placed_row_t] | None:
    cells = [list(group) for group in groups]
    if arrangement == "table":
        rows = grid.table(cells, columns, grid.available)
    else:
        if arrangement == "flow":
            cells = [[cell for group in cells for cell in group]]
        rows = grid.packed(cells, grid.available, columns)
    if rows is None:
        return None
    if pins:
        indent = grid.width(_PIN_HEADING) + grid.gap
        # The widest table that fits: every pin cell is short.
        table = grid.table([list(pins)], len(pins), grid.available - indent)
        if table is None:
            return None
        shifted = [[(indent + left, text) for left, text in row] for row in table]
        shifted[0].insert(0, (0.0, _PIN_HEADING))
        rows = [*rows, *shifted]
    return rows


def compose_cells(
    heading: heading_t,
    groups: tuple[tuple[cell_t, ...], ...],
    pins: tuple[cell_t, ...],
    column: rect_t,
    sizes: tuple[float, float],
    columns: int,
    scale: float,
    font: str,
    metrics: font_metrics_t,
) -> tuple[text_block_t, str] | None:
    """The block at the largest specification size of ``sizes`` that fits.

    ``sizes`` is the size wanted and the smallest one to try. At each size the
    cells are tried in one column, then in up to ``columns`` shared columns,
    then in rows packed by width, and last in rows that also run on from group
    to group. The second result is the equivalents when there was no room for
    them beside the title or in the designation line.
    """
    size, smallest = sizes
    choices = [(count, "table") for count in range(1, columns + 1)]
    for arrangement in ("packed", "flow"):
        choices.extend((count, arrangement) for count in range(2, columns + 1))
    while size >= smallest - 1e-9:
        grid = _grid_t(column.width, size, font, metrics)
        for count, arrangement in choices:
            rows = _rows(grid, groups, pins, count, arrangement)
            if rows is None:
                continue
            block = _block(grid, heading, rows, column, scale)
            if block is not None:
                return block
        if size <= smallest:
            break
        size = max(smallest, round(size - _SIZE_STEP, 3))
    return None


def _block(
    grid: _grid_t,
    heading: heading_t,
    rows: list[placed_row_t],
    column: rect_t,
    scale: float,
) -> tuple[text_block_t, str] | None:
    title_size = heading.title_size * scale
    name_size = heading.designation_size * scale
    row_width = max(heading.title_row_width, column.width)
    title_width = grid.width(heading.title, title_size)
    if title_width > row_width:
        title_size *= row_width / title_width
        title_width = row_width
    start = title_width + 0.55 * name_size
    tag = knockout(heading.tag) if heading.tag else ""
    name, beside, left_off = heading.designation, "", heading.equivalents

    def fits_title(text: str) -> bool:
        return start + grid.width(text, name_size) <= row_width

    if left_off and fits_title(left_off):
        beside, left_off = left_off, ""
    elif left_off and grid.width(f"{name} ({left_off})", name_size) <= column.width:
        name, left_off = f"{name} ({left_off})", ""
    # The tag follows the title; failing that the designation, then a row.
    if tag and fits_title(f"{beside} {tag}".strip()):
        beside = f"{beside} {tag}".strip()
    elif tag and grid.width(f"{name} {tag}", name_size) <= column.width:
        name = f"{name} {tag}"
    elif tag:
        rows = [[(0.0, tag)], *rows]
    name_width = grid.width(name, name_size)
    if name_width > column.width:
        name_size *= column.width / name_width
    if (
        title_size < FONT_ROLE_MINIMUM_SIZES["title"]
        or name_size < FONT_ROLE_MINIMUM_SIZES["secondary"]
    ):
        return None
    block = compose_grid_text(
        heading.title,
        beside,
        name,
        rows,
        column,
        (_TOP_CLEARANCE * scale, heading.bottom_clearance * scale),
        (title_size, name_size, grid.size),
        (
            TITLE_SIZE * scale,
            heading.designation_size * scale,
            heading.specification_size,
        ),
        scale,
        grid.font,
        grid.metrics,
    )
    return None if block is None else (block, left_off)
