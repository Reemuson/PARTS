"""Vacuum-tube family handler: choose, lay out and report one label.

The family plans its whole label because its text depends on the illustration:
a base view replaces the printed pin list, and text-only labels need it.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from src.core.diagnostics import (
    E_ILLUSTRATION_UNFIT,
    I_DETAIL_NOT_PRINTED,
    I_ILLUSTRATION_RESOLVED,
    I_PINS_OMITTED,
    SEVERITY_INFO,
    SEVERITY_WARNING,
    W_FIELD_NOT_PRINTED,
    W_ILLUSTRATION_TEXT_ONLY,
)
from src.families.api import (
    DETAILED_LAYOUT,
    family_label_t,
    family_layout_t,
    label_plan_error_t,
    plan_finding_t,
    planned_label_t,
)
from src.families.vacuum_tube.artwork import (
    BASE_RADIUS,
    fit_base_view,
    fit_spread_symbol,
    fit_symbol,
    minimum_symbol_height,
    number_symbol,
    numbered_symbol_t,
    unfit_error_t,
)
from src.families.vacuum_tube.layout import (
    TIGHT_BOTTOM_CLEARANCE,
    compose_cells,
    heading_t,
)
from src.families.vacuum_tube.models import (
    illustration_t,
    on_unfit_t,
    tube_topology_t,
    vacuum_tube_label_t,
)
from src.families.vacuum_tube.presentation import (
    TYPICAL_ORDER,
    cell_groups,
    cell_t,
    classification,
    designation,
    equivalents,
    notes,
    pin_cells,
    rating_tag,
)
from src.families.vacuum_tube.symbol import (
    compose_tube_symbol,
    tube_symbol_t,
)
from src.core.fonts import load_regular_font
from src.drawing.primitives import (
    circle_t,
    primitive_bounds,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.planning.geometry import rect_t
from src.planning.label_text import (
    DESIGNATION_SIZE,
    SPECIFICATION_SIZE,
    text_block_t,
)
from src.planning.models import (
    package_primitive_plan_t,
    illustration_plan_t,
    label_plan_t,
)
from src.planning.text_metrics import font_metrics_t
from src.planning.text_policy import FONT_ROLE_MINIMUM_SIZES
from src.presentation.models import label_content_t
from src.symbols.models import approved_no_symbol_t

ILLUSTRATION_FIELD = "illustration"
# Narrower labels take a base view or text, never a symbol (owner decision).
MINIMUM_SYMBOL_CELL_WIDTH = 55.0 * 72.0 / 25.4
_INSET = 3.6
_CLEARANCE = 1.5
_COLUMN_GAP = 3.0
# The size wanted on a narrow label; wider labels use the nominal size.
_NARROW_SPECIFICATION_SIZE = 5.4
# Drawing columns as shares of the usable width. A tall label puts the symbol
# above the base view, as a semiconductor label puts its symbol above its
# package; a short one puts them side by side. The shares are fixed for a layout,
# so that drawings line up from label to label; the steps are tried only when a
# base view does not fit, or the text is smaller than wanted.
_STACKED_CELL_HEIGHT = 80.0
_BASE_SHARE = 0.32
_SYMBOL_SHARE = 0.23
# A numeric indicator has a lead for every cathode and needs a wider column.
_NUMERIC_SYMBOL_SHARE = 0.30
_NARROW_BASE_SHARE = 0.40
_STACKED_SHARE = 0.34
_SYMBOL_ONLY_SHARE = 0.38
# Between the stacked drawings, and above the symbol as above the title.
_STACK_GAP = 1.5
_LEAD_ALLOWANCE = 1.22
# Base outline radius at layout scale 1 where the symbol stands beside it: the
# size at which most captions of that column width fit. Other layouts use
# BASE_RADIUS.
_SIDE_RADIUS = 12.5
_TOP_MARGIN = 3.0
# From the cell top to the foot of the title row and its tag.
_TITLE_ROW_DEPTH = 12.5
_SHARE_STEPS = (0.0, 0.04, -0.04, 0.08, -0.08, 0.13)
_TEXT_ONLY_COLUMNS = 4
_DRAWN_COLUMNS = 3
# Specification text is reduced this far before a value is left off.
_SIZE_FLOOR = 0.85
_EQUIVALENT_ORDER = 1
_COMPACT_TITLE_SIZE = 7.0
# Pin numbers on a symbol beside a base view repeat what the base view says. They
# may take this much of the symbol's height and of the specification size (points),
# no value, and nothing of the base view. A number and a base caption stand this
# many word spaces apart, so that "4" and "3 a" do not read as one caption.
MINIMUM_NUMBERED_HEIGHT = 0.75
_NUMBER_TEXT_GIVE = 0.3
_NUMBER_CLEAR_SPACES = 2.0
# Heights compared between the full one and the least.
_NUMBER_HEIGHTS = 10


@dataclass(frozen=True, slots=True)
class _drawing_t:
    text: text_block_t
    illustrations: tuple[illustration_plan_t, ...]
    dropped: tuple[cell_t, ...]
    # Why the symbol beside a base view has no pin numbers.
    unnumbered: str = ""


class vacuum_tube_family_handler_t:
    family_id = "vacuum_tube"
    layout = DETAILED_LAYOUT
    captions_pins = False

    def present(self, label: family_label_t) -> label_content_t:
        """Family-neutral content; ``plan_label`` decides what is printed."""
        tube = _tube(label)
        return label_content_t(
            tube.part_number or tube.subtype,
            classification(tube),
            (),
            None,
            (),
            approved_no_symbol_t("drawn from the pinout by the family"),
            None,
            classification(tube),
        )

    def layout_for(
        self, label: family_label_t, content: label_content_t
    ) -> family_layout_t:
        return self.layout

    def compose_illustrations(
        self,
        label: family_label_t,
        bounds: rect_t,
        font_name: str,
        metrics: font_metrics_t,
        layout_scale: float = 1.0,
    ) -> tuple[illustration_plan_t, ...]:
        """The captioned base view alone, for callers that lay out themselves."""
        tube = _tube(label)
        assert tube.base is not None
        view = fit_base_view(
            tube.base,
            tube.pins,
            bounds,
            layout_scale,
            metrics,
            heater_pins=tube.choice.heater_pins,
        )
        return (view,)

    def plan_label(
        self,
        label: family_label_t,
        cell: rect_t,
        font_name: str,
        metrics: font_metrics_t,
        layout_scale: float,
    ) -> planned_label_t:
        tube = _tube(label)
        planner = _planner_t(tube, cell, font_name, metrics, layout_scale)
        choice = tube.choice
        reasons: list[str] = []
        for mode in _candidates(choice.illustration):
            try:
                drawing = planner.draw(mode)
            except ValueError as error:
                reasons.append(f"{mode.value}: {error}")
                continue
            findings = _resolved_findings(tube, mode, reasons)
            if drawing.unnumbered:
                text = f"the symbol has no pin numbers: {drawing.unnumbered}"
                findings.append(
                    plan_finding_t(
                        I_DETAIL_NOT_PRINTED, SEVERITY_INFO, ILLUSTRATION_FIELD, text
                    )
                )
            return _planned(cell, tube, drawing, findings)
        why = "; ".join(reasons)
        if choice.illustration is illustration_t.TEXT_ONLY or (
            choice.on_unfit is on_unfit_t.ERROR
        ):
            raise label_plan_error_t(E_ILLUSTRATION_UNFIT, ILLUSTRATION_FIELD, why)
        try:
            drawing = planner.draw(illustration_t.TEXT_ONLY)
        except ValueError as error:
            raise label_plan_error_t(
                E_ILLUSTRATION_UNFIT, ILLUSTRATION_FIELD, f"{why}; text_only: {error}"
            ) from error
        return _planned(
            cell,
            tube,
            drawing,
            _resolved_findings(tube, illustration_t.TEXT_ONLY, reasons),
        )


def _left_bottom(plans: Sequence[illustration_plan_t]) -> tuple[float, float]:
    """The furthest left and lowest points of the drawings."""
    bounds = [primitive_bounds(item) for plan in plans for item in plan.primitives]
    return min(item.left for item in bounds), min(item.bottom for item in bounds)


def _envelope(drawing: _drawing_t) -> rect_t:
    """The envelope of the symbol, the first thing that it draws."""
    envelope = drawing.illustrations[0].primitives[0]
    assert isinstance(envelope, rounded_rectangle_t)
    return envelope.bounds


def _tag(text: text_block_t) -> rect_t | None:
    """The reversed tag of the rating system."""
    return next(
        (item.bounds for item in text.primitives if isinstance(item, rectangle_t)),
        None,
    )


def _width(plan: illustration_plan_t) -> float:
    bounds = [primitive_bounds(item) for item in plan.primitives]
    return max(item.right for item in bounds) - min(item.left for item in bounds)


def _tube(label: family_label_t) -> vacuum_tube_label_t:
    if not isinstance(label, vacuum_tube_label_t):
        raise TypeError("vacuum-tube handler requires a vacuum-tube label")
    return label


def _candidates(choice: illustration_t) -> tuple[illustration_t, ...]:
    """``auto`` prefers symbol and base view, then the base view alone."""
    if choice is illustration_t.AUTO:
        return (illustration_t.SYMBOL_BASE, illustration_t.BASE)
    return (choice,)


def _resolved_findings(
    tube: vacuum_tube_label_t, mode: illustration_t, reasons: list[str]
) -> list[plan_finding_t]:
    choice = tube.choice
    asked = f"{choice.illustration.value} ({choice.illustration_source.value})"
    text = f"requested {asked}, drawn {mode.value}"
    if reasons:
        text += f"; {'; '.join(reasons)}"
    findings = [
        plan_finding_t(I_ILLUSTRATION_RESOLVED, SEVERITY_INFO, ILLUSTRATION_FIELD, text)
    ]
    findings.extend(_omitted_pins(tube))
    if mode is illustration_t.TEXT_ONLY:
        findings.append(
            plan_finding_t(
                W_ILLUSTRATION_TEXT_ONLY, SEVERITY_WARNING, ILLUSTRATION_FIELD, text
            )
        )
    return findings


def _omitted_pins(tube: vacuum_tube_label_t) -> list[plan_finding_t]:
    """Say which terminals of the base the pinout leaves out: none is drawn."""
    assert tube.base is not None
    used = {pin.terminal for pin in tube.pins}
    pins = [p.terminal for p in tube.base.pins if p.terminal not in used]
    caps = [item.id for item in tube.base.external if item.id not in used]
    parts = [
        f"{name} {', '.join(items)}"
        for name, items in (("pin", pins), ("top cap", caps))
        if items
    ]
    if not parts:
        return []
    text = f"the base has {' and '.join(parts)}; the pinout does not, so not drawn"
    return [plan_finding_t(I_PINS_OMITTED, SEVERITY_INFO, "pinout", text)]


def _planned(
    cell: rect_t,
    tube: vacuum_tube_label_t,
    drawing: _drawing_t,
    findings: list[plan_finding_t],
) -> planned_label_t:
    dropped: dict[str, list[str]] = {}
    for item in drawing.dropped:
        if item.path:
            dropped.setdefault(item.path, []).append(repr(item.text))
    findings.extend(
        plan_finding_t(
            W_FIELD_NOT_PRINTED,
            SEVERITY_WARNING,
            path,
            f"no room to print {', '.join(texts)}",
        )
        for path, texts in dropped.items()
    )
    findings.extend(
        plan_finding_t(I_DETAIL_NOT_PRINTED, SEVERITY_INFO, note.path, note.text)
        for note in notes(tube)
    )
    plan = label_plan_t(cell, cell, drawing.text.primitives, drawing.illustrations)
    return planned_label_t(plan, drawing.text.reductions, tuple(findings))


class _planner_t:
    """Lay one label out in one cell."""

    def __init__(
        self,
        tube: vacuum_tube_label_t,
        cell: rect_t,
        font: str,
        metrics: font_metrics_t,
        scale: float,
    ) -> None:
        self.tube = tube
        self.cell = cell
        self.font = font
        self.metrics = metrics
        self.scale = scale
        inset = _INSET * scale
        self.usable = rect_t(
            cell.left + inset, cell.bottom, cell.width - 2.0 * inset, cell.height
        )
        self.is_narrow = cell.width < MINIMUM_SYMBOL_CELL_WIDTH
        self.is_stacked = not self.is_narrow and cell.height >= _STACKED_CELL_HEIGHT

    def draw(self, mode: illustration_t) -> _drawing_t:
        if mode is illustration_t.TEXT_ONLY:
            text, dropped = self.text(
                cell_groups(self.tube, pins="none"),
                pin_cells(self.tube),
                self.usable,
                _TEXT_ONLY_COLUMNS,
                self.usable.width,
            )
            return _drawing_t(text, (), dropped)
        symbol = None
        if mode is not illustration_t.BASE:
            if self.is_narrow:
                raise unfit_error_t("this label size takes a base view or text only")
            if self.tube.subtype == "numeric_indicator" and (
                mode is illustration_t.SYMBOL_BASE
                and self.tube.choice.illustration is illustration_t.AUTO
            ):
                raise unfit_error_t("a numeric indicator's base view names every pin")
            symbol = compose_tube_symbol(self.topology)
        failure: ValueError | None = None
        best: _drawing_t | None = None
        # The layout's fixed columns first, then the symbol closed up to the
        # base view, then other column shares: each only if it does better.
        usual, *others = _SHARE_STEPS
        variants = [(False, usual), (True, usual)]
        variants.extend((tight, step) for step in others for tight in (False, True))
        for is_tight, step in variants:
            try:
                drawing = self.illustrated(mode, symbol, step, is_tight)
            except ValueError as error:
                failure = failure or error
                continue
            if best is None or self.rank(drawing) < self.rank(best):
                best = drawing
            if self.rank(best) <= (0, False, -round(self.wanted_size, 3)):
                break
        if best is None:
            assert failure is not None
            if mode is illustration_t.SYMBOL:
                assert symbol is not None
                return self.spread(symbol, failure)
            raise failure
        if mode is illustration_t.SYMBOL_BASE:
            assert symbol is not None
            return self.numbered(symbol, best)
        return best

    def spread(self, symbol: tube_symbol_t, failure: ValueError) -> _drawing_t:
        """The symbol alone, with numbers moved from leads that are too close.

        Only if it prints every value that the text-only label would print;
        otherwise ``failure`` is raised.
        """
        try:
            allowed = self.draw(illustration_t.TEXT_ONLY).dropped
        except unfit_error_t:
            allowed = ()
        for step in _SHARE_STEPS:
            area = self.column(_SYMBOL_ONLY_SHARE + step)
            try:
                plan = fit_spread_symbol(symbol, area, self.scale, self.metrics)
                drawing = self.beside_text((plan,), pins="undrawn")
            except unfit_error_t:
                continue
            if all(item in allowed for item in drawing.dropped):
                return drawing
        raise failure

    def numbered(self, symbol: tube_symbol_t, plain: _drawing_t) -> _drawing_t:
        """``plain`` with pin numbers on its symbol, or with the reason for none.

        The base view stays as it is. A height fixes the room that the numbered
        symbol needs, so the heights with clear space are found by calculation, and
        text is laid out for a few of them only: the tallest that still prints it.
        """
        height = _envelope(plain).height
        least = max(MINIMUM_NUMBERED_HEIGHT * height, minimum_symbol_height(symbol))
        step = max(0.0, height - least) / _NUMBER_HEIGHTS
        places: list[tuple[numbered_symbol_t, float, float]] = []
        failure: unfit_error_t | None = None
        for index in range(_NUMBER_HEIGHTS + 1 if step else 1):
            try:
                places.append(self.number_place(symbol, plain, height - index * step))
            except unfit_error_t as error:
                failure = failure or error
        best: _drawing_t | None = None
        # The tallest, then the smallest, then halves of what lies between them.
        too_tall, fits, trial = -1, len(places), 0
        while too_tall < trial < fits:
            try:
                best, fits = self.numbered_text(plain, *places[trial]), trial
            except unfit_error_t as error:
                if trial == len(places) - 1:
                    return replace(plain, unnumbered=str(error))
                too_tall, failure = trial, error
            trial = (too_tall + fits) // 2 if best else len(places) - 1
        return best or replace(plain, unnumbered=str(failure))

    def number_place(
        self, symbol: tube_symbol_t, plain: _drawing_t, height: float
    ) -> tuple[numbered_symbol_t, float, float]:
        """A numbered symbol of ``height`` and the centre of its envelope."""
        base = plain.illustrations[1].primitives
        drawn = number_symbol(symbol, height, self.scale, self.metrics)
        captions = [item for item in base if isinstance(item, text_run_t)]
        size = max(drawn.number_size, *(i.style.font_size for i in captions))
        word_space = self.metrics.text_width(" ", load_regular_font(), size)
        clear, close = _NUMBER_CLEAR_SPACES * word_space, _STACK_GAP * self.scale
        envelope = _envelope(plain)
        x = envelope.left + envelope.width / 2.0
        y = envelope.bottom + envelope.height / 2.0
        if self.is_stacked:
            y = self.cell.top - _TOP_MARGIN * self.scale - drawn.top
        else:
            edge = _left_bottom(plain.illustrations[1:])[0]
            x = edge - max(drawn.number_right + clear, drawn.half_width + close)
        margin = _CLEARANCE * self.scale
        is_clear = (
            x + drawn.right <= self.right
            and y + drawn.top <= self.cell.top - margin
            and y + drawn.bottom >= self.cell.bottom + margin
            and drawn.clears(x, y, base, clear, close)
        )
        if not is_clear:
            raise unfit_error_t("there is no clear space for them beside the base view")
        return drawn, x, y

    def numbered_text(
        self, plain: _drawing_t, drawn: numbered_symbol_t, x: float, y: float
    ) -> _drawing_t:
        """``plain`` with a numbered symbol, if it costs no value and little size."""
        plan = drawn.draw(x, y, self.scale, self.metrics)
        # Only the values of the plain label are set, all of them.
        drawing = self.beside_text(
            (plan, plain.illustrations[1]), pins="none", omitted=plain.dropped
        )
        if any(item not in plain.dropped for item in drawing.dropped):
            raise unfit_error_t("a value would be left off to make room for them")
        before = plain.text.specification_size or 0.0
        after = drawing.text.specification_size or 0.0
        if after < before - _NUMBER_TEXT_GIVE - 1e-9:
            raise unfit_error_t("the values would be too small beside them")
        # The heading identifies the tube: it gives nothing.
        headings = zip(
            drawing.text.heading_sizes, plain.text.heading_sizes, strict=True
        )
        if any(new < old - 1e-9 for new, old in headings):
            raise unfit_error_t("the title or designation would be smaller beside them")
        old_tag, new_tag = _tag(plain.text), _tag(drawing.text)
        if old_tag and new_tag and new_tag.top < old_tag.top - old_tag.height / 2.0:
            raise unfit_error_t("the rating tag would leave the title row")
        return drawing

    def rank(self, drawing: _drawing_t) -> tuple[int, bool, float]:
        """Fewest values left off, then a full-size base view, then larger text."""
        outlines = [
            item.radius
            for plan in drawing.illustrations
            for item in plan.primitives
            if isinstance(item, circle_t)
        ]
        is_small = bool(outlines) and max(outlines) < self.radius * self.scale - 0.5
        size = drawing.text.specification_size or 0.0
        return len(drawing.dropped), is_small, -round(size, 3)

    @property
    def wanted_size(self) -> float:
        if self.is_narrow:
            return _NARROW_SPECIFICATION_SIZE
        return SPECIFICATION_SIZE * self.scale

    @property
    def topology(self) -> tube_topology_t:
        assert self.tube.topology is not None
        return self.tube.topology

    def illustrated(
        self,
        mode: illustration_t,
        symbol: tube_symbol_t | None,
        step: float,
        is_tight: bool,
    ) -> _drawing_t:
        usable, right = self.usable, self.right
        clearance = _CLEARANCE * self.scale
        bottom = self.cell.bottom + clearance
        height = self.cell.height - 2.0 * clearance

        def box(share: float, end: float, low: float, tall: float) -> rect_t:
            width = usable.width * share
            return rect_t(end - width, low, width, tall)

        plans: list[illustration_plan_t] = []
        if mode is illustration_t.SYMBOL:
            assert symbol is not None
            share = _SYMBOL_ONLY_SHARE
            area = self.column(share + step)
            plans.append(self.symbol(symbol, area, pin_numbers=True))
        elif symbol is not None and self.is_stacked:
            top = self.cell.top - _TOP_MARGIN * self.scale
            # Room for the envelope, as tall as the base outline, and its leads.
            upper = 2.0 * BASE_RADIUS * self.scale * _LEAD_ALLOWANCE
            share = _STACKED_SHARE + step
            above = box(share, right, top - upper, upper)
            plans.append(self.symbol(symbol, above, pin_numbers=False))
            foot = _left_bottom(plans)[1] if is_tight else top - upper
            below = box(share, right, bottom, foot - _STACK_GAP * self.scale - bottom)
            plans.append(self.base_view(below))
        else:
            share = _NARROW_BASE_SHARE
            if not self.is_narrow:
                share = _STACKED_SHARE if self.is_stacked else _BASE_SHARE
            # A narrow label keeps the title row clear, so that the tag fits there.
            tall = height
            if self.is_narrow and not is_tight:
                tall = self.cell.top - _TITLE_ROW_DEPTH * self.scale - bottom
            area = box(share + step, right, bottom, tall)
            base = self.base_view(area)
            if symbol is not None:
                # Too short to stack: the symbol stands beside the base view.
                end = area.left
                is_numeric = self.tube.subtype == "numeric_indicator"
                share = _NUMERIC_SYMBOL_SHARE if is_numeric else _SYMBOL_SHARE
                beside = box(share, end, bottom, height)
                drawn = self.symbol(symbol, beside, pin_numbers=False)
                if is_tight:
                    # Close up to the base view's own captions.
                    end = _left_bottom([base])[0] - _STACK_GAP * self.scale
                    width = _width(drawn) + 1.0
                    beside = rect_t(end - width, bottom, width, height)
                    drawn = self.symbol(symbol, beside, pin_numbers=False)
                plans.append(drawn)
            plans.append(base)
        pins = "undrawn" if mode is illustration_t.SYMBOL else "none"
        return self.beside_text(tuple(plans), pins=pins)

    def beside_text(
        self,
        plans: tuple[illustration_plan_t, ...],
        *,
        pins: str,
        omitted: tuple[cell_t, ...] = (),
    ) -> _drawing_t:
        """The drawings and the text up to them, not to the drawing's column.

        Cells equal to one of ``omitted`` are left off without a trial.
        """
        usable = self.usable
        left = _left_bottom(plans)[0] - _COLUMN_GAP * self.scale
        if left <= usable.left:
            raise unfit_error_t("the drawings leave no room for the text")
        column = rect_t(usable.left, usable.bottom, left - usable.left, usable.height)
        cells = cell_groups(self.tube, pins=pins)
        groups = tuple(
            tuple(item for item in group if item not in omitted) for group in cells
        )
        # ``omitted`` may hold text that ``self.text`` places or leaves off itself.
        skipped = (item for group in cells for item in group if item in omitted)
        text, dropped = self.text(
            tuple(group for group in groups if group),
            (),
            column,
            _DRAWN_COLUMNS,
            self.title_width(plans, column),
        )
        return _drawing_t(text, plans, (*skipped, *dropped))

    def title_width(
        self, plans: Sequence[illustration_plan_t], column: rect_t
    ) -> float:
        """The title row runs over the drawings when they stay below it."""
        row_bottom = self.cell.top - _TITLE_ROW_DEPTH * self.scale
        highest = max(
            primitive_bounds(item).top for plan in plans for item in plan.primitives
        )
        return self.usable.width if highest <= row_bottom else column.width

    @property
    def right(self) -> float:
        """Right edge of the drawings."""
        return self.usable.right + 0.5 * _INSET * self.scale

    def column(self, share: float) -> rect_t:
        """A full-height drawing column of this share of the usable width."""
        clearance, width = _CLEARANCE * self.scale, self.usable.width * share
        return rect_t(
            self.right - width,
            self.cell.bottom + clearance,
            width,
            self.cell.height - 2.0 * clearance,
        )

    @property
    def radius(self) -> float:
        """Wanted base outline radius at layout scale 1."""
        is_side = not self.is_narrow and not self.is_stacked
        return _SIDE_RADIUS if is_side else BASE_RADIUS

    def symbol(
        self, symbol: tube_symbol_t, area: rect_t, *, pin_numbers: bool
    ) -> illustration_plan_t:
        return fit_symbol(
            symbol,
            area,
            self.metrics,
            pin_numbers=pin_numbers,
            scale=self.scale,
            envelope_height=2.0 * self.radius * self.scale,
        )

    def base_view(self, area: rect_t) -> package_primitive_plan_t:
        assert self.tube.base is not None
        return fit_base_view(
            self.tube.base,
            self.tube.pins,
            area,
            self.scale,
            self.metrics,
            self.radius,
            self.tube.choice.heater_pins,
        )

    def text(
        self,
        groups: tuple[tuple[cell_t, ...], ...],
        pins: tuple[cell_t, ...],
        column: rect_t,
        columns: int,
        title_row_width: float,
    ) -> tuple[text_block_t, tuple[cell_t, ...]]:
        """Print every cell at one size; reduce it modestly before dropping any."""
        name_size = DESIGNATION_SIZE
        if self.is_narrow:
            name_size = _NARROW_SPECIFICATION_SIZE
        heading = heading_t(
            self.tube.part_number or classification(self.tube),
            equivalents(self.tube),
            designation(self.tube),
            self.wanted_size,
            name_size,
            tag=rating_tag(self.tube),
            title_row_width=title_row_width,
        )
        wanted = self.wanted_size
        smallest = FONT_ROLE_MINIMUM_SIZES["specification"]
        floor = max(smallest, round(wanted * _SIZE_FLOOR, 3))
        cells = [item for group in groups for item in group]

        def compose(
            head: heading_t,
            grouped: tuple[tuple[cell_t, ...], ...],
            sizes: tuple[float, float],
            kept: list[cell_t],
        ) -> tuple[text_block_t, str] | None:
            chosen = tuple(
                tuple(i for i in group if any(i is k for k in kept))
                for group in grouped
            )
            return compose_cells(
                head,
                tuple(group for group in chosen if group),
                pins,
                column,
                sizes,
                columns,
                self.scale,
                self.font,
                self.metrics,
            )

        attempts = [(heading, groups, (wanted, floor))]
        attempts.append((heading, groups, (floor, smallest)))
        if pins:
            # Last resorts for a text-only label: a smaller title, and groups that
            # run on in the same order, to save height; then a smaller margin.
            merged = (tuple(item for group in groups for item in group),)
            compact = replace(heading, title_size=_COMPACT_TITLE_SIZE)
            attempts.append((compact, merged, (floor, smallest)))
            tight = replace(compact, bottom_clearance=TIGHT_BOTTOM_CLEARANCE)
            attempts.append((tight, merged, (floor, smallest)))
        for head, grouped, sizes in attempts:
            kept = [item for item in cells if not item.drop_order]
            result = compose(head, grouped, sizes, kept)
            if result is None:
                continue
            # Optional values never take the text below the floor, or below
            # what the required ones already need.
            found = result[0].specification_size or smallest
            sizes = (sizes[0], min(floor, found))
            everything = compose(head, grouped, sizes, cells)
            if everything is not None:
                kept, result = cells, everything
            else:
                # Add the rest in order of importance, each where it still fits.
                is_limit_missing = False
                # Text that a value may not print without, by its path.
                needed_paths = {cell.needs for cell in cells if cell.needs}
                conditions = {c.path: c for c in cells if c.path in needed_paths}
                for item in sorted(cells, key=lambda cell: cell.drop_order):
                    if (
                        not item.drop_order
                        or item.path in conditions
                        or (is_limit_missing and item.drop_order >= TYPICAL_ORDER)
                    ):
                        continue
                    more = [*kept, item]
                    needed = conditions.get(item.needs)
                    if needed is not None and not any(needed is k for k in kept):
                        more.append(needed)
                    wider = compose(head, grouped, sizes, more)
                    if wider is None:
                        is_limit_missing |= item.drop_order < TYPICAL_ORDER
                        continue
                    kept, result = more, wider
            block, left_off = result
            dropped = tuple(i for i in cells if not any(i is k for k in kept))
            if left_off:
                item = cell_t(
                    f"Equiv. {left_off}", _EQUIVALENT_ORDER, "spec.equivalents"
                )
                again = compose(head, ((item,), *grouped), sizes, [item, *kept])
                if again is None:
                    return block, (*dropped, item)
                block = again[0]
            return block, dropped
        raise unfit_error_t("required text does not fit at a readable size")


VACUUM_TUBE_FAMILY = vacuum_tube_family_handler_t()
