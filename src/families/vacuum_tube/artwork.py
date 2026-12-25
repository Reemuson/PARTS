"""Fit tube symbols and captioned base views into label rectangles.

Both functions choose the largest legible drawing and raise ``unfit_error_t``
when there is none; they never shrink captions below ``CAPTION_FLOOR``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from math import hypot, inf
from statistics import fmean

from src.core.fonts import load_regular_font
from src.core.terminal_map import (
    map_mark_t,
    map_outline_t,
    map_terminal_t,
    mark_t,
    outline_t,
    position_basis_t,
    terminal_map_t,
    view_t,
)
from src.drawing.primitives import (
    arc_to_t,
    circle_t,
    close_path_t,
    line_t,
    line_to_t,
    move_to_t,
    path_t,
    polyline_t,
    primitive_bounds,
    primitive_t,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.drawing.styles import (
    colour_t,
    fill_t,
    line_cap_t,
    line_join_t,
    stroke_t,
    text_style_t,
)
from src.families.vacuum_tube.bases import PIN_RADIUS
from src.families.vacuum_tube.joins import corner_patch, corner_t, join_strokes
from src.families.vacuum_tube.models import (
    base_key_t,
    heater_pins_t,
    pin_position_t,
    termination_t,
    tube_base_t,
    tube_pin_t,
)
from src.families.vacuum_tube.symbol import GRID_PITCH, tube_symbol_t
from src.families.vacuum_tube.symbol_models import terminal_t
from src.families.vacuum_tube.topology import HEATING, UNCONNECTED, pin_caption
from src.planning.geometry import point_t, rect_t
from src.planning.models import package_primitive_plan_t, symbol_primitive_plan_t
from src.planning.text_metrics import font_metrics_t

# Nominal sizes at layout scale 1, so that one layout draws every tube alike.
CAPTION_SIZE = 4.2
CAPTION_FLOOR = 4.0
MAXIMUM_CAPTION_SIZE = 5.6
BASE_RADIUS = 11.0
# Shorter names for the base drawing only; the pin table keeps the full ones.
BASE_CAPTIONS = {"jumper": "jmp"}
ENVELOPE_STROKE = 0.65
# The outline may shrink this far before captions do.
_RADIUS_GIVE = 0.75
_SIZE_STEP = 0.2
# Closest parallel lines that stay separate in print.
MINIMUM_LINE_PITCH = 2.0
MINIMUM_UNIT = MINIMUM_LINE_PITCH / GRID_PITCH
_CAP_HEIGHT = 0.72
# Numerals of a numeric indicator, in symbol units.
_NUMERAL_SIZE = 0.5
# Pin numbers: the gap to the lead end, the least gaps between two of them (in a
# row as a share of their size, so that "4" and "5" do not read as "45"), and the
# furthest that one may move from its lead.
_NUMBER_LEAD_GAP = 0.7
_NUMBER_SIDE_LEAD_GAP = 0.8
_NUMBER_GAP = 0.6
_NUMBER_ROW_GAP = 0.25
_NUMBER_SHIFT = 2.2
# A number is read with the lead that points at it. Every lead must end within the
# span of its own number, to a tolerance in points that cannot be seen (a quarter of
# a dot at 203 dpi), and any other number must be this many times as far from it.
_NUMBER_SPAN_TOLERANCE = 0.1
_NUMBER_OTHER_DISTANCE = 1.5
# Orientation marks, as heights relative to the outline half-size.
_DOT_Y = -0.86
_RIB_Y = -0.265
# The Rimlock nib projects at most 1.6 mm from a body of about 22 mm diameter.
_NIB_RADIUS = 0.145
# A top-cap row, in caption sizes: its mark from the left edge of the view, and
# the space that keeps pin captions from reading as further rows.
_CAP_MARK_X = 0.9
_CAP_MARK_RADIUS = 0.55
_CAP_CLEARANCE = 0.35
_BLACK = colour_t(0.0, 0.0, 0.0)
_WHITE = colour_t(1.0, 1.0, 1.0)
# The heater colour of the Label Designer's pin picker, #945622: dark enough to read
# as a filled pin without colour.
HEATER_COLOUR = colour_t(0x94 / 255, 0x56 / 255, 0x22 / 255)
_HEATER_ELECTRODES = frozenset(
    name for item in HEATING.values() for name in (item.end, item.tap)
)


class unfit_error_t(ValueError):
    """The requested illustration cannot be drawn legibly in its area."""


@dataclass(frozen=True, slots=True)
class _box_t:
    """Ink box of one caption."""

    text: str
    left: float
    bottom: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.left + self.width

    @property
    def top(self) -> float:
        return self.bottom + self.height

    def overlaps(self, other: _box_t, gap: float, side_gap: float) -> bool:
        return (
            self.left < other.right + side_gap
            and other.left < self.right + side_gap
            and self.bottom < other.top + gap
            and other.bottom < self.top + gap
        )

    def inside(self, area: rect_t) -> bool:
        return (
            self.left >= area.left
            and self.right <= area.right
            and self.bottom >= area.bottom
            and self.top <= area.top
        )

    def gap_to(self, other: _box_t) -> float:
        """Shortest distance to another box; 0 where they meet."""
        return hypot(
            max(self.left - other.right, other.left - self.right, 0.0),
            max(self.bottom - other.top, other.bottom - self.top, 0.0),
        )

    def moved(self, x: float, y: float) -> _box_t:
        return replace(self, left=self.left + x, bottom=self.bottom + y)

    def distance(self, x: float, y: float) -> float:
        dx = max(self.left - x, 0.0, x - self.right)
        dy = max(self.bottom - y, 0.0, y - self.top)
        return hypot(dx, dy)


def _ink(item: primitive_t) -> _box_t:
    bounds = primitive_bounds(item)
    # The bounds of text reach below its baseline, where a caption has no ink.
    bottom = item.origin.y if isinstance(item, text_run_t) else bounds.bottom
    return _box_t("", bounds.left, bottom, bounds.width, bounds.height)


def _run(box: _box_t, size: float, font: str) -> text_run_t:
    return text_run_t(
        box.text,
        point_t(box.left, box.bottom),
        rect_t(box.left, box.bottom - 0.05 * size, box.width, box.height),
        text_style_t(font, size, fill_t(_BLACK)),
    )


def _sizes(scale: float) -> tuple[float, ...]:
    """Caption sizes from nominal down to the floor."""
    nominal = min(CAPTION_SIZE * scale, MAXIMUM_CAPTION_SIZE)
    size, result = max(CAPTION_FLOOR, nominal), []
    while size > CAPTION_FLOOR + 1e-9:
        result.append(size)
        size -= _SIZE_STEP
    return (*result, CAPTION_FLOOR)


# ----------------------------------------------------------------- symbol


def fit_symbol(
    symbol: tube_symbol_t,
    area: rect_t,
    metrics: font_metrics_t,
    *,
    pin_numbers: bool,
    scale: float = 1.0,
    envelope_height: float = inf,
) -> symbol_primitive_plan_t:
    """Draw the symbol; with ``pin_numbers`` every lead carries its pins."""
    font = load_regular_font()
    size = CAPTION_FLOOR + 0.4 if pin_numbers else 0.0
    side_room = 0.0
    for terminal in symbol.terminals if pin_numbers else ():
        if terminal.side in ("left", "right"):
            width = metrics.text_width(",".join(terminal.pins), font, size)
            side_room = max(side_room, width + 1.0)
    end_room = size * _CAP_HEIGHT + 1.0 if pin_numbers else 0.5
    reach = symbol.half_width + 0.22
    low, high = symbol.bottom - 0.22, symbol.top + 0.22
    unit = min(
        (area.width - 2.0 * side_room - 1.0) / (2.0 * reach),
        (area.height - 2.0 * end_room) / (high - low),
    )
    # The envelope is as tall as the layout's base outline, where the box allows.
    matched = envelope_height / (symbol.top - symbol.bottom)
    if not pin_numbers:
        unit = min(unit, max(matched, MINIMUM_UNIT))
    if unit < MINIMUM_UNIT - 1e-9:
        raise unfit_error_t(
            f"symbol lines would be closer than {MINIMUM_LINE_PITCH:g} pt"
        )
    centre_x = area.left + area.width / 2.0
    centre_y = area.bottom + area.height / 2.0 - unit * (low + high) / 2.0
    numbers: list[_box_t] = []
    if pin_numbers:
        ends = [
            point_t(centre_x + unit * item.at[0], centre_y + unit * item.at[1])
            for item in symbol.terminals
        ]
        for item, place in zip(symbol.terminals, ends):
            numbers.append(_number_box(item, place, size, font, metrics))
        if (
            not all(box.inside(area) for box in numbers)
            or _collide(numbers)
            or not _point_at_own(symbol.terminals, ends, numbers)
        ):
            raise unfit_error_t("pin numbers would collide on the symbol")
    runs = [_run(box, size, font) for box in numbers]
    return _draw_symbol(symbol, centre_x, centre_y, unit, scale, metrics, runs)


@dataclass(frozen=True, slots=True)
class numbered_symbol_t:
    """A symbol of one size with its pin numbers, not yet placed on the label.

    Extents and number boxes are measured from the centre of the envelope.
    """

    symbol: tube_symbol_t
    unit: float
    number_size: float
    numbers: tuple[_box_t, ...]

    @property
    def half_width(self) -> float:
        return self.unit * (self.symbol.half_width + 0.22)

    @property
    def half_height(self) -> float:
        return self.unit * ((self.symbol.top - self.symbol.bottom) / 2.0 + 0.22)

    @property
    def left(self) -> float:
        return min(-self.half_width, *(box.left for box in self.numbers))

    @property
    def right(self) -> float:
        return max(self.half_width, self.number_right)

    @property
    def top(self) -> float:
        return max(self.half_height, *(box.top for box in self.numbers))

    @property
    def bottom(self) -> float:
        return min(-self.half_height, *(box.bottom for box in self.numbers))

    @property
    def number_right(self) -> float:
        return max(box.right for box in self.numbers)

    def clears(
        self,
        x: float,
        y: float,
        base: tuple[primitive_t, ...],
        caption_gap: float,
        gap: float,
    ) -> bool:
        """Whether the drawing centred at ``x``, ``y`` stands clear of ``base``.

        Numbers keep ``caption_gap`` from its captions; everything else keeps
        ``gap``. A lead ends at its own number.
        """
        unit, symbol = self.unit, self.symbol
        half_width = unit * symbol.half_width
        height = unit * (symbol.top - symbol.bottom)
        envelope = _box_t(
            "", x - half_width, y - height / 2.0, 2.0 * half_width, height
        )
        numbers = [box.moved(x, y) for box in self.numbers]
        for item in base:
            is_caption = isinstance(item, text_run_t)
            other = _ink(item)
            if envelope.gap_to(other) < gap - 1e-9 or any(
                box.gap_to(other) < (caption_gap if is_caption else gap) - 1e-9
                for box in numbers
            ):
                return False
        return True

    def draw(
        self, x: float, y: float, scale: float, metrics: font_metrics_t
    ) -> symbol_primitive_plan_t:
        """The symbol with the centre of its envelope at ``x``, ``y``."""
        font = load_regular_font()
        runs = [_run(box.moved(x, y), self.number_size, font) for box in self.numbers]
        origin = y - self.unit * (self.symbol.top + self.symbol.bottom) / 2.0
        return _draw_symbol(self.symbol, x, origin, self.unit, scale, metrics, runs)


def minimum_symbol_height(symbol: tube_symbol_t) -> float:
    """The least envelope height with lines and numerals that print."""
    least = MINIMUM_UNIT
    if symbol.glyphs:
        least = max(least, CAPTION_FLOOR / _NUMERAL_SIZE)
    return least * (symbol.top - symbol.bottom)


def number_symbol(
    symbol: tube_symbol_t, height: float, scale: float, metrics: font_metrics_t
) -> numbered_symbol_t:
    """The symbol with an envelope of ``height`` and the largest numbers that fit.

    Numbers that would touch part along the edge of the symbol, up to
    ``_NUMBER_SHIFT`` from their leads.
    """
    unit = height / (symbol.top - symbol.bottom)
    if unit < MINIMUM_UNIT - 1e-9:
        raise unfit_error_t(
            f"symbol lines would be closer than {MINIMUM_LINE_PITCH:g} pt"
        )
    for size in _sizes(scale):
        boxes = _spread_numbers(symbol, unit, size, metrics)
        if boxes is not None:
            return numbered_symbol_t(symbol, unit, size, boxes)
    raise unfit_error_t("there is no room for each number at its own lead")


def fit_spread_symbol(
    symbol: tube_symbol_t, area: rect_t, scale: float, metrics: font_metrics_t
) -> symbol_primitive_plan_t:
    """The largest symbol that fits, with numbers that may move from their leads."""
    height = area.height
    while True:
        drawn = number_symbol(symbol, height, scale, metrics)
        x = area.left + (area.width - drawn.right - drawn.left) / 2.0
        y = area.bottom + (area.height - drawn.top - drawn.bottom) / 2.0
        if (
            drawn.right - drawn.left <= area.width
            and drawn.top - drawn.bottom <= area.height
        ):
            return drawn.draw(x, y, scale, metrics)
        height -= 0.5


def _draw_symbol(
    symbol: tube_symbol_t,
    centre_x: float,
    centre_y: float,
    unit: float,
    scale: float,
    metrics: font_metrics_t,
    numbers: list[text_run_t],
) -> symbol_primitive_plan_t:
    """The symbol with its origin at the centre given, and its pin numbers."""

    def at(place: tuple[float, float]) -> point_t:
        return point_t(centre_x + unit * place[0], centre_y + unit * place[1])

    base_width = min(ENVELOPE_STROKE * scale, 0.09 * unit)
    items: list[primitive_t] = []
    envelope = rect_t(
        centre_x - unit * symbol.half_width,
        centre_y + unit * symbol.bottom,
        2.0 * unit * symbol.half_width,
        unit * (symbol.top - symbol.bottom),
    )
    items.append(
        rounded_rectangle_t(
            envelope,
            0.98 * min(envelope.width, envelope.height) / 2.0,
            stroke_t(_BLACK, base_width),
        )
    )
    strokes, corners = join_strokes(symbol.wires)
    for wire in strokes:
        stroke = stroke_t(
            _BLACK,
            base_width * wire.weight,
            line_cap_t.BUTT,
            line_join_t.MITRE,
        )
        places = tuple(at(place) for place in wire.points)
        items.append(
            line_t(places[0], places[1], stroke)
            if len(places) == 2
            else polyline_t(places, stroke)
        )
    items.extend(_corner_fill(corner, at(corner.at), base_width) for corner in corners)
    for dot in symbol.dots:
        items.append(
            circle_t(
                at(dot.centre),
                unit * dot.radius,
                None if dot.filled else stroke_t(_BLACK, base_width),
                fill_t(_BLACK) if dot.filled else None,
            )
        )
    items.extend(_glyphs(symbol, at, unit, load_regular_font(), metrics))
    items.extend(numbers)
    return symbol_primitive_plan_t(tuple(items))


def _corner_fill(corner: corner_t, centre: point_t, width: float) -> path_t:
    """Close the outer corner between strokes of different weights."""
    patch = corner_patch(corner, width, 0.5 * width)
    first, *rest = (point_t(centre.x + x, centre.y + y) for x, y in patch)
    sides = (line_to_t(place) for place in rest)
    return path_t((move_to_t(first), *sides, close_path_t()), None, fill_t(_BLACK))


def _glyphs(symbol, at, unit, font, metrics) -> list[primitive_t]:
    """Numerals of a numeric indicator, drawn as its cathodes."""
    items: list[primitive_t] = []
    size = unit * _NUMERAL_SIZE
    if symbol.glyphs and size < CAPTION_FLOOR - 1e-9:
        raise unfit_error_t(f"numerals would print below {CAPTION_FLOOR:g} pt")
    for glyph in symbol.glyphs:
        place = at(glyph.centre)
        width = metrics.text_width(glyph.text, font, size)
        box = _box_t(
            glyph.text,
            place.x - width / 2.0,
            place.y - size * _CAP_HEIGHT / 2.0,
            width,
            size * _CAP_HEIGHT,
        )
        items.append(_run(box, size, font))
    return items


def _number_box(
    terminal: terminal_t,
    place: point_t,
    size: float,
    font: str,
    metrics: font_metrics_t,
) -> _box_t:
    """The pins of one lead beside its end."""
    text = ",".join(terminal.pins)
    width, height = metrics.text_width(text, font, size), size * _CAP_HEIGHT
    left, bottom = {
        "top": (place.x - width / 2.0, place.y + _NUMBER_LEAD_GAP),
        "bottom": (
            place.x - width / 2.0,
            place.y - _NUMBER_LEAD_GAP - height,
        ),
        "left": (
            place.x - _NUMBER_SIDE_LEAD_GAP - width,
            place.y - height / 2.0,
        ),
        "right": (place.x + _NUMBER_SIDE_LEAD_GAP, place.y - height / 2.0),
    }[terminal.side]
    return _box_t(text, left, bottom, width, height)


def _collide(boxes: list[_box_t]) -> bool:
    return any(
        box.overlaps(other, 0.5, 0.5)
        for index, box in enumerate(boxes)
        for other in boxes[index + 1 :]
    )


def _point_at_own(
    terminals: Sequence[terminal_t], ends: list[point_t], boxes: list[_box_t]
) -> bool:
    """Whether each lead ends at its own number and clearly nearer to no other."""
    for index, (terminal, end) in enumerate(zip(terminals, ends)):
        own = boxes[index]
        low, high, place = own.left, own.right, end.x
        if terminal.side in ("left", "right"):
            low, high, place = own.bottom, own.top, end.y
        reach = _NUMBER_SPAN_TOLERANCE
        if not low - reach <= place <= high + reach:
            return False
        least = _NUMBER_OTHER_DISTANCE * own.distance(end.x, end.y)
        if any(
            box.distance(end.x, end.y) < least
            for other, box in enumerate(boxes)
            if other != index
        ):
            return False
    return True


def _spread_numbers(
    symbol: tube_symbol_t, unit: float, size: float, metrics: font_metrics_t
) -> tuple[_box_t, ...] | None:
    """Number boxes about the centre of the envelope.

    ``None`` if they collide, or if one would be read with another's lead.
    """
    font = load_regular_font()
    middle = (symbol.top + symbol.bottom) / 2.0
    boxes: list[_box_t] = []
    terminals: list[terminal_t] = []
    places: list[point_t] = []
    for side in ("top", "bottom", "left", "right"):
        is_row = side in ("top", "bottom")
        ends = [
            (point_t(unit * item.at[0], unit * (item.at[1] - middle)), item)
            for item in symbol.terminals
            if item.side == side
        ]
        ends.sort(key=lambda end: end[0].x if is_row else end[0].y)
        beside = [_number_box(item, place, size, font, metrics) for place, item in ends]
        places.extend(place for place, _ in ends)
        terminals.extend(item for _, item in ends)
        leads = [place.x if is_row else place.y for place, _ in ends]
        spans = [box.width if is_row else box.height for box in beside]
        gap = max(_NUMBER_GAP, _NUMBER_ROW_GAP * size) if is_row else _NUMBER_GAP
        for box, lead, centre in zip(beside, leads, _parted(leads, spans, gap)):
            shift = centre - lead
            if abs(shift) > _NUMBER_SHIFT:
                return None
            boxes.append(box.moved(shift, 0.0) if is_row else box.moved(0.0, shift))
    if _collide(boxes) or not _point_at_own(terminals, places, boxes):
        return None
    return tuple(boxes)


def _parted(leads: list[float], spans: list[float], gap: float) -> list[float]:
    """Centres at least ``gap`` apart, in the order of ``leads`` and as near to
    them as possible: numbers that would touch part about their common middle."""
    offsets = [0.0]
    for before, span in zip(spans, spans[1:]):
        offsets.append(offsets[-1] + (before + span) / 2.0 + gap)
    groups: list[list[float]] = []
    for lead, offset in zip(leads, offsets):
        groups.append([lead - offset])
        while len(groups) > 1 and fmean(groups[-2]) > fmean(groups[-1]):
            last = groups.pop()
            groups[-1].extend(last)
    starts = [fmean(group) for group in groups for _ in group]
    return [start + offset for start, offset in zip(starts, offsets)]


# ------------------------------------------------------------------- base


def fit_base_view(
    base: tube_base_t,
    pins: tuple[tube_pin_t, ...],
    area: rect_t,
    scale: float,
    metrics: font_metrics_t,
    nominal_radius: float = BASE_RADIUS,
    heater_pins: heater_pins_t = heater_pins_t.COLOUR,
) -> package_primitive_plan_t:
    """The base view at the layout's caption size and outline, then smaller."""
    view = _base_view_t(base, pins, load_regular_font(), metrics, heater_pins)
    widest = min(area.height, area.width / max(1.0, base.aspect)) / 2.0
    wanted = min(widest, nominal_radius * scale)
    for size in _sizes(scale):
        for radius in _radii(wanted, widest, max(8.0, 1.6 * size)):
            placed = view.place(area, radius, size)
            if placed is not None:
                return package_primitive_plan_t(view.draw(area, radius, size, placed))
    raise unfit_error_t(
        f"base view does not fit with captions of at least {CAPTION_FLOOR:g} pt"
    )


def base_terminal_map(base: tube_base_t) -> terminal_map_t:
    """The geometry that the base view draws; top caps have no position in it.

    ``external`` lists what a standard base offers, or a custom base declares.
    """
    mark = map_mark_t(mark_t.NONE)
    if base.key is base_key_t.GAP:
        mark = map_mark_t(mark_t.GAP, 0.0, -PIN_RADIUS)
    elif base.key is base_key_t.SPIGOT:
        mark = map_mark_t(mark_t.SPIGOT, 0.0, _RIB_Y)
    elif base.key is base_key_t.DOT:
        mark = map_mark_t(mark_t.DOT, 0.0, _DOT_Y)
    elif base.key is base_key_t.NIB:
        mark = map_mark_t(mark_t.NIB, 0.0, -min(1.0, 1.0 / base.aspect))
    # Only a pin circle gives a scale: a base keeps no other millimetre size.
    scale = None
    if base.positions is pin_position_t.DIMENSIONED and base.pin_circle_mm:
        scale = base.pin_circle_mm / 2.0 / PIN_RADIUS
    return terminal_map_t(
        view_t.BOTTOM,
        position_basis_t.SCHEMATIC if scale is None else position_basis_t.DIMENSIONED,
        map_outline_t(
            base.outline,
            2.0 * min(1.0, base.aspect),
            2.0 * min(1.0, 1.0 / base.aspect),
        ),
        mark,
        tuple(
            map_terminal_t(pin.terminal, pin.x, pin.y, pin.size) for pin in base.pins
        ),
        None if scale is None else "mm",
        scale,
        base.optional_external or base.external,
    )


def _base_caption(pin: tube_pin_t) -> str:
    text = pin_caption(pin)
    return BASE_CAPTIONS.get(text, text)


def _radii(wanted: float, widest: float, smallest: float) -> list[float]:
    """Outline radii in order of preference, in half-point steps.

    The layout's radius first, then slightly smaller, then larger (which parts
    crowded captions), and only then much smaller.
    """

    def steps(start: float, stop: float, step: float) -> list[float]:
        count = max(0, int((stop - start) / step + 1e-9) + 1)
        return [start + index * step for index in range(count)]

    near = max(smallest, _RADIUS_GIVE * wanted)
    return [
        *steps(wanted, near, -0.5),
        *steps(wanted + 0.5, widest, 0.5),
        *steps(near - 0.5, smallest, -0.5),
    ]


class _base_view_t:
    def __init__(
        self,
        base: tube_base_t,
        pins: tuple[tube_pin_t, ...],
        font: str,
        metrics: font_metrics_t,
        heater_pins: heater_pins_t,
    ) -> None:
        self.base = base
        self.heater_pins = heater_pins
        self.map = base_terminal_map(base)
        self.font = font
        used = {pin.terminal: pin for pin in pins}
        # A pin the tube does not have is not drawn; nc and ic pins are.
        self.positions = [
            (used[item.id], item) for item in self.map.terminals if item.id in used
        ]
        self.caps = [used[item.id] for item in base.external if item.id in used]
        self.captions = {
            pin.terminal: f"{pin.terminal} {_base_caption(pin)}" for pin in pins
        }
        self.unit_widths = {
            terminal: metrics.text_width(text, font, 1.0)
            for terminal, text in self.captions.items()
        }

    def centre(self, area: rect_t, size: float) -> tuple[float, float]:
        shift = 0.6 * size if self.caps else 0.0
        return area.left + area.width / 2.0, area.bottom + area.height / 2.0 - shift

    def box(self, terminal: str, left: float, bottom: float, size: float) -> _box_t:
        return _box_t(
            self.captions[terminal],
            left,
            bottom,
            self.unit_widths[terminal] * size,
            _CAP_HEIGHT * size,
        )

    def place(
        self, area: rect_t, radius: float, size: float
    ) -> dict[str, _box_t] | None:
        """Caption boxes, or ``None`` when the drawing does not fit."""
        # A top cap lowers the centre; flying leads and a nib reach past the outline.
        reach = max(self.lead_reach, self.nib_reach)
        if self.centre(area, size)[1] - radius * reach < area.bottom:
            return None
        placed = (
            self.place_radial(area, radius, size)
            if self.base.radial
            else self.place_columns(area, radius, size)
        )
        if placed is None:
            return None
        for index, cap in enumerate(self.caps):
            bottom = area.top - (index + 1) * 1.25 * size
            placed[cap.terminal] = self.box(
                cap.terminal, area.left + 2.0 * size, bottom, size
            )
        boxes = list(placed.values())
        # Side by side, "4 g" and "5 a" must not read as one caption.
        gap, side_gap = 0.14 * size, 0.45 * size
        for index, box in enumerate(boxes):
            if not box.inside(area):
                return None
            if any(box.overlaps(other, gap, side_gap) for other in boxes[index + 1 :]):
                return None
        x, y = self.centre(area, size)
        pin_boxes = [placed[pin.terminal] for pin, _ in self.positions]
        if self.nib_reach:
            half = _NIB_RADIUS * radius
            nib = _box_t("", x - half, y - self.nib_reach * radius, 2 * half, half)
            if any(nib.overlaps(box, gap, gap) for box in pin_boxes):
                return None
        for cap in self.caps:
            row = self.cap_row(area, placed[cap.terminal], size)
            if row.distance(x, y) < radius + 1.0:
                return None
            clear = _CAP_CLEARANCE * size
            if any(row.overlaps(box, clear, side_gap) for box in pin_boxes):
                return None
        return placed

    def cap_row(self, area: rect_t, caption: _box_t, size: float) -> _box_t:
        """The ink of one top cap: its mark and its caption."""
        radius = _CAP_MARK_RADIUS * size
        left = area.left + _CAP_MARK_X * size - radius
        middle = caption.bottom + caption.height / 2.0
        return _box_t(
            caption.text, left, middle - radius, caption.right - left, 2.0 * radius
        )

    def place_radial(
        self, area: rect_t, radius: float, size: float
    ) -> dict[str, _box_t] | None:
        """Put each caption on its pin's ray, just clear of the outline.

        ``None`` as soon as one leaves the area, as most trial sizes do.
        """
        x, y = self.centre(area, size)
        clear = radius * self.lead_reach + 0.32 * size
        placed = {}
        for pin, position in self.positions:
            length = hypot(position.x, position.y)
            ux, uy = position.x / length, position.y / length
            half_width = self.unit_widths[pin.terminal] * size / 2.0
            half_height = _CAP_HEIGHT * size / 2.0
            low, high = clear, clear + half_width + half_height
            for _ in range(14):
                middle = (low + high) / 2.0
                box = self.box(
                    pin.terminal,
                    x + ux * middle - half_width,
                    y + uy * middle - half_height,
                    size,
                )
                if box.distance(x, y) < clear:
                    low = middle
                else:
                    high = middle
            placed[pin.terminal] = self.box(
                pin.terminal,
                x + ux * high - half_width,
                y + uy * high - half_height,
                size,
            )
            if not placed[pin.terminal].inside(area):
                return None
        return placed

    def place_columns(
        self, area: rect_t, radius: float, size: float
    ) -> dict[str, _box_t]:
        """Put captions in a column each side, in pin order from the top."""
        x, y = self.centre(area, size)
        edge = radius * max(1.0, self.base.aspect) * self.lead_reach + 0.55 * size
        pitch = 0.95 * size
        placed = {}
        for side in (-1, 1):
            column = [
                item for item in self.positions if (1 if item[1].x >= 0 else -1) == side
            ]
            column.sort(key=lambda item: (-round(item[1].y, 2), side * item[1].x))
            heights = [y + item[1].y * radius for item in column]
            heights = _spread(heights, pitch)
            for (pin, _), height in zip(column, heights):
                width = self.unit_widths[pin.terminal] * size
                left = x + edge if side > 0 else x - edge - width
                placed[pin.terminal] = self.box(
                    pin.terminal, left, height - _CAP_HEIGHT * size / 2.0, size
                )
        return placed

    @property
    def lead_reach(self) -> float:
        """Outer end of the drawing relative to the outline."""
        return 1.18 if self.base.termination is termination_t.FLYING_LEADS else 1.0

    @property
    def nib_reach(self) -> float:
        """Lower end of a nib relative to the outline; 0 without one."""
        mark = self.map.mark
        if mark.shape is not mark_t.NIB or mark.y is None:
            return 0.0
        return _NIB_RADIUS - mark.y

    def ink(self, pin: tube_pin_t) -> colour_t:
        """The colour of a connected pin; one electrode of the heater is enough."""
        is_heater = any(item.name in _HEATER_ELECTRODES for item in pin.electrodes)
        in_colour = is_heater and self.heater_pins is heater_pins_t.COLOUR
        return HEATER_COLOUR if in_colour else _BLACK

    def draw(
        self, area: rect_t, radius: float, size: float, placed: dict[str, _box_t]
    ) -> tuple[primitive_t, ...]:
        x, y = self.centre(area, size)
        base = self.base
        width = max(0.5, 0.03 * radius)
        thin = stroke_t(_BLACK, max(0.35, 0.6 * width))
        items: list[primitive_t] = []
        outline = self.map.outline
        if outline.shape is outline_t.CIRCLE:
            items.append(circle_t(point_t(x, y), radius, stroke_t(_BLACK, width)))
        else:
            half_x = radius * outline.width / 2.0
            half_y = radius * outline.height / 2.0
            items.append(
                rounded_rectangle_t(
                    rect_t(x - half_x, y - half_y, 2 * half_x, 2 * half_y),
                    0.15 * min(half_x, half_y),
                    stroke_t(_BLACK, width),
                )
            )
        items.extend(self.draw_key(x, y, radius, width))
        pin_radius = max(0.8, 0.075 * radius)
        for pin, position in self.positions:
            px, py = x + position.x * radius, y + position.y * radius
            if base.termination is termination_t.FLYING_LEADS and base.radial:
                items.append(
                    line_t(
                        point_t(px, py),
                        point_t(
                            x + position.x * radius * 1.18 / 0.66,
                            y + position.y * radius * 1.18 / 0.66,
                        ),
                        stroke_t(_BLACK, 1.4 * width),
                    )
                )
            if not base.radial:
                box = placed[pin.terminal]
                end = box.right + 0.6 if position.x < 0 else box.left - 0.6
                items.append(
                    line_t(
                        point_t(px, py), point_t(end, box.bottom + box.height / 2), thin
                    )
                )
            is_unused = pin.electrodes[0].name in UNCONNECTED
            ink = self.ink(pin)
            items.append(
                circle_t(
                    point_t(px, py),
                    pin_radius * position.size,
                    stroke_t(ink, 0.8 * width),
                    fill_t(_WHITE if is_unused else ink),
                )
            )
        for cap in self.caps:
            box = placed[cap.terminal]
            cap_x = area.left + _CAP_MARK_X * size
            cap_y = box.bottom + box.height / 2.0
            mark = _CAP_MARK_RADIUS * size
            items.append(circle_t(point_t(cap_x, cap_y), mark, stroke_t(_BLACK, width)))
            items.append(
                circle_t(point_t(cap_x, cap_y), 0.22 * size, fill=fill_t(self.ink(cap)))
            )
        items.extend(_run(box, size, self.font) for box in placed.values())
        return tuple(items)

    def draw_key(
        self, x: float, y: float, radius: float, width: float
    ) -> list[primitive_t]:
        """Key at the bottom: spigot with its rib, dot or nib. A gap needs none."""
        stroke = stroke_t(_BLACK, 0.8 * width)
        mark = self.map.mark
        if mark.x is None or mark.y is None:
            return []
        if mark.shape is mark_t.SPIGOT:
            rib = rect_t(
                x - 0.06 * radius,
                y + (mark.y - 0.065) * radius,
                0.12 * radius,
                0.13 * radius,
            )
            return [
                circle_t(point_t(x, y), 0.2 * radius, stroke),
                rectangle_t(rib, None, fill_t(_BLACK)),
            ]
        if mark.shape is mark_t.DOT:
            place = point_t(x + mark.x * radius, y + mark.y * radius)
            return [circle_t(place, 0.07 * radius, None, fill_t(_BLACK))]
        if mark.shape is mark_t.NIB:
            nib, foot = _NIB_RADIUS * radius, y + mark.y * radius
            bounds = rect_t(x - nib, foot - nib, 2 * nib, 2 * nib)
            start = move_to_t(point_t(x - nib, foot))
            return [path_t((start, arc_to_t(bounds, 180.0, 180.0)), stroke)]
        return []


def _spread(heights: list[float], pitch: float) -> list[float]:
    """Separate descending heights by ``pitch`` and keep their mean position."""
    if not heights:
        return []
    result = [heights[0]]
    for height in heights[1:]:
        result.append(min(height, result[-1] - pitch))
    shift = sum(heights) / len(heights) - sum(result) / len(result)
    return [height + shift for height in result]
