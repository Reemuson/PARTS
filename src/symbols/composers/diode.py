"""Pure diode-family symbol composition.

Every diode symbol is built from one horizontal element: a filled triangle
from anode base to cathode tip plus a cathode-side bar whose shape encodes
the junction (plain, Zener, Schottky or tunnel). Single, dual and
bidirectional symbols place that element; they never redraw it ad hoc.

Proportions follow the legacy renderer: half-height ``s`` = 0.42 of the
half-frame (legacy 0.20 x min(rect)), leads to the frame edge, cathode bars
at ``CATHODE`` weight, Zener wings 0.5 s back and 0.3 s out, Schottky and
tunnel hooks 0.6 s (docs/visual-design.md section 5).
"""

from dataclasses import dataclass
from enum import Enum

from src.drawing.primitives import line_t, line_to_t, move_to_t, path_t, primitive_t
from src.planning.geometry import point_t, rect_t
from src.symbols.composers.common import (
    CATHODE,
    FILL,
    STROKE,
    arrow,
    frame,
    plan,
)
from src.symbols.models import (
    diode_junction_t,
    diode_symbol_parameters_t,
    directionality_t,
    dual_diode_symbol_parameters_t,
    dual_diode_topology_t,
    symbol_parameters_t,
)

_HALF_HEIGHT = 0.42
_ZENER_WING_BACK = 0.50
_ZENER_WING_OUT = 0.30
_HOOK = 0.60
_SCHOTTKY_DROP = 0.30
_VARACTOR_PLATE_OFFSET = 0.50

_DUAL_HALF_HEIGHT = 0.28
_DUAL_CENTRE_GAP = 0.22
_DUAL_TAP_HEIGHT = 0.72
# Dual Schottky elements keep the legacy 0.6 s hook (shorter hooks read as
# blobs at 1.6 pt) on smaller elements; the shared node widens by the hook
# plus a clearance so the centre tap stays distinct from both inner hooks.
_DUAL_SCHOTTKY_HOOK = 0.60
_DUAL_SCHOTTKY_CLEARANCE = 0.06
_DUAL_SCHOTTKY_HALF_HEIGHT = 0.20


class bar_t(Enum):
    """Cathode-side bar shape of one diode element."""

    NONE = "none"
    PLAIN = "plain"
    ZENER = "zener"
    SCHOTTKY = "schottky"
    TUNNEL = "tunnel"


@dataclass(frozen=True, slots=True)
class diode_element_t:
    """One horizontal diode element.

    ``base_x`` is the anode side, ``tip_x`` the cathode side; the element
    points left when ``tip_x < base_x``. The bar is drawn at ``tip_x``.
    """

    base_x: float
    tip_x: float
    cy: float
    half_height: float
    bar: bar_t = bar_t.PLAIN
    hook: float = 0.60


def element_primitives(element: diode_element_t) -> list[primitive_t]:
    """Return the triangle and cathode bar for one element."""
    if element.base_x == element.tip_x or element.half_height <= 0.0:
        raise ValueError("diode element requires positive width and height")
    s = element.half_height
    x = element.tip_x
    cy = element.cy
    primitives: list[primitive_t] = [
        path_t(
            (
                move_to_t(point_t(element.base_x, cy - s)),
                line_to_t(point_t(element.base_x, cy + s)),
                line_to_t(point_t(x, cy)),
            ),
            fill=FILL,
        )
    ]
    # ``sign`` is +1 for a right-pointing element and mirrors every
    # asymmetric bar so a left-pointing element is an exact reflection.
    sign = 1.0 if x > element.base_x else -1.0
    points: tuple[point_t, ...]
    if element.bar is bar_t.NONE:
        return primitives
    if element.bar is bar_t.PLAIN:
        points = (point_t(x, cy - s), point_t(x, cy + s))
    elif element.bar is bar_t.ZENER:
        back, out = s * _ZENER_WING_BACK, s * _ZENER_WING_OUT
        points = (
            point_t(x - sign * back, cy + s + out),
            point_t(x, cy + s),
            point_t(x, cy - s),
            point_t(x + sign * back, cy - s - out),
        )
    elif element.bar is bar_t.SCHOTTKY:
        hook, drop = s * element.hook, s * _SCHOTTKY_DROP
        points = (
            point_t(x + sign * hook, cy + s - drop),
            point_t(x + sign * hook, cy + s),
            point_t(x, cy + s),
            point_t(x, cy - s),
            point_t(x - sign * hook, cy - s),
            point_t(x - sign * hook, cy - s + drop),
        )
    else:
        hook = s * element.hook
        points = (
            point_t(x - sign * hook, cy + s),
            point_t(x, cy + s),
            point_t(x, cy - s),
            point_t(x - sign * hook, cy - s),
        )
    primitives.append(_polyline(points, CATHODE))
    return primitives


def _polyline(points: tuple[point_t, ...], stroke=STROKE) -> path_t:
    """Return one continuous, mitred open path."""
    return path_t(
        (move_to_t(points[0]), *(line_to_t(point) for point in points[1:])),
        stroke=stroke,
    )


def _single(
    bounds: rect_t, bar: bar_t, *, right_lead: bool = True
) -> tuple[list[primitive_t], float, float, float, float]:
    """Compose a single right-pointing element with its leads."""
    _, cx, cy, radius = frame(bounds)
    s = radius * _HALF_HEIGHT
    primitives: list[primitive_t] = [
        line_t(point_t(cx - radius, cy), point_t(cx - s, cy), STROKE),
        *element_primitives(diode_element_t(cx - s, cx + s, cy, s, bar)),
    ]
    if right_lead:
        primitives.append(line_t(point_t(cx + s, cy), point_t(cx + radius, cy), STROKE))
    return primitives, cx, cy, s, radius


def _parameters(parameters: symbol_parameters_t) -> diode_symbol_parameters_t:
    if not isinstance(parameters, diode_symbol_parameters_t):
        raise TypeError("diode composer requires diode parameters")
    return parameters


def compose_standard(parameters: symbol_parameters_t, bounds: rect_t):
    _parameters(parameters)
    return plan(_single(bounds, bar_t.PLAIN)[0], bounds)


def compose_zener(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a Zener (or unidirectional TVS) diode symbol."""
    _parameters(parameters)
    return plan(_single(bounds, bar_t.ZENER)[0], bounds)


def compose_schottky(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a Schottky diode symbol."""
    _parameters(parameters)
    return plan(_single(bounds, bar_t.SCHOTTKY)[0], bounds)


def compose_tunnel(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a tunnel diode symbol."""
    _parameters(parameters)
    return plan(_single(bounds, bar_t.TUNNEL)[0], bounds)


def compose_varactor(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a varactor: cathode bar plus a parallel capacitor plate."""
    _parameters(parameters)
    primitives, cx, cy, s, radius = _single(bounds, bar_t.PLAIN, right_lead=False)
    plate_x = cx + s + s * _VARACTOR_PLATE_OFFSET
    primitives.extend(
        (
            line_t(point_t(plate_x, cy - s), point_t(plate_x, cy + s), CATHODE),
            line_t(point_t(plate_x, cy), point_t(cx + radius, cy), STROKE),
        )
    )
    return plan(primitives, bounds)


def _optical(parameters: symbol_parameters_t, bounds: rect_t, incoming: bool):
    _parameters(parameters)
    primitives, cx, cy, s, _ = _single(bounds, bar_t.PLAIN)
    for offset in (-0.35, 0.35):
        low = point_t(cx + offset * s, cy + s * 1.15)
        high = point_t(low.x + s * 0.75, low.y + s * 0.65)
        primitives.extend(
            arrow(high, low, s * 0.3) if incoming else arrow(low, high, s * 0.3)
        )
    return plan(primitives, bounds)


def compose_led(parameters: symbol_parameters_t, bounds: rect_t):
    return _optical(parameters, bounds, False)


def compose_photodiode(parameters: symbol_parameters_t, bounds: rect_t):
    return _optical(parameters, bounds, True)


def compose_bidirectional_tvs(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose a bidirectional TVS: two opposed elements sharing a Zener bar."""
    typed = _parameters(parameters)
    if typed.directionality is not directionality_t.BIDIRECTIONAL:
        raise ValueError("bidirectional TVS composer requires bidirectional parameters")

    _, cx, cy, radius = frame(bounds)
    s = radius * 0.28
    primitives: list[primitive_t] = [
        line_t(point_t(cx - radius, cy), point_t(cx - 2.0 * s, cy), STROKE),
        line_t(point_t(cx + 2.0 * s, cy), point_t(cx + radius, cy), STROKE),
        *element_primitives(diode_element_t(cx - 2.0 * s, cx, cy, s, bar_t.ZENER)),
        *element_primitives(diode_element_t(cx + 2.0 * s, cx, cy, s, bar_t.NONE)),
    ]
    return plan(primitives, bounds)


def compose_dual(parameters: symbol_parameters_t, bounds: rect_t):
    """Compose two diode elements in series, common-cathode or common-anode.

    Terminal positions: left lead, right lead and a centre tap upward. The
    centre tap always leaves the shared node between the two elements:

    * series: anode 1 left, cathode 2 right, tap at cathode 1 / anode 2
    * common cathode: anodes left and right, tap at the joined cathodes
    * common anode: cathodes left and right, tap at the joined anodes
    """
    if not isinstance(parameters, dual_diode_symbol_parameters_t):
        raise TypeError("dual diode composer requires dual diode parameters")
    _, cx, cy, radius = frame(bounds)
    s = radius * _DUAL_HALF_HEIGHT
    width = 2.0 * s
    bar = (
        bar_t.SCHOTTKY
        if parameters.junction is diode_junction_t.SCHOTTKY
        else bar_t.PLAIN
    )
    hook = _DUAL_SCHOTTKY_HOOK
    g = radius * _DUAL_CENTRE_GAP
    if bar is bar_t.SCHOTTKY:
        # Smaller elements keep the outermost hook inside the frame while the
        # widened shared node keeps the tap clear of the inner hooks.
        s = radius * _DUAL_SCHOTTKY_HALF_HEIGHT
        width = 2.0 * s
        g += s * hook + radius * _DUAL_SCHOTTKY_CLEARANCE
    outer_left = cx - g - width
    outer_right = cx + g + width
    topology = parameters.topology
    if topology is dual_diode_topology_t.SERIES:
        elements = (
            diode_element_t(outer_left, cx - g, cy, s, bar, hook),
            diode_element_t(cx + g, outer_right, cy, s, bar, hook),
        )
    elif topology is dual_diode_topology_t.COMMON_CATHODE:
        elements = (
            diode_element_t(outer_left, cx - g, cy, s, bar, hook),
            diode_element_t(outer_right, cx + g, cy, s, bar, hook),
        )
    else:
        elements = (
            diode_element_t(cx - g, outer_left, cy, s, bar, hook),
            diode_element_t(cx + g, outer_right, cy, s, bar, hook),
        )
    primitives: list[primitive_t] = [
        line_t(point_t(cx - radius, cy), point_t(outer_left, cy), STROKE),
        line_t(point_t(outer_right, cy), point_t(cx + radius, cy), STROKE),
        line_t(point_t(cx - g, cy), point_t(cx + g, cy), STROKE),
        line_t(point_t(cx, cy), point_t(cx, cy + radius * _DUAL_TAP_HEIGHT), STROKE),
    ]
    for element in elements:
        primitives.extend(element_primitives(element))
    return plan(primitives, bounds)
