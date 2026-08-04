"""Compose IEC-style resistor symbols from reusable geometry."""

from dataclasses import dataclass
from src.drawing.primitives import line_t, polyline_t, primitive_t
from src.planning.geometry import point_t, rect_t
from src.symbols.composers.common import STROKE, arrow, frame, plan
from src.symbols.composers.adjustment import (
    trimmer_adjustment,
    variable_adjustment,
)
from src.symbols.models import fixed_symbol_parameters_t, symbol_parameters_t

_BODY_HALF_WIDTH_RATIO = 0.50
_BODY_HALF_HEIGHT_RATIO = 0.22
_WIPER_ARROW_SIZE_RATIO = 0.16


@dataclass(frozen=True, slots=True)
class _resistor_geometry_t:
    """Resolved geometry shared by every resistor symbol variant."""

    cx: float
    cy: float
    radius: float
    terminal_left: point_t
    body_left: point_t
    body_right: point_t
    terminal_right: point_t
    body_top: float
    body_bottom: float


def _require_fixed_parameters(
    parameters: symbol_parameters_t,
    symbol_name: str,
) -> None:
    """Reject parameter records that do not describe a fixed symbol variant."""
    if not isinstance(parameters, fixed_symbol_parameters_t):
        raise TypeError(f"{symbol_name} composer requires fixed parameters")


def _resistor_geometry(bounds: rect_t) -> _resistor_geometry_t:
    """Resolve the IEC resistor body and its two horizontal terminals."""
    _, cx, cy, radius = frame(bounds)
    if radius <= 0.0:
        raise ValueError("resistor bounds must have a positive radius")

    body_half_width = radius * _BODY_HALF_WIDTH_RATIO
    body_half_height = radius * _BODY_HALF_HEIGHT_RATIO
    return _resistor_geometry_t(
        cx=cx,
        cy=cy,
        radius=radius,
        terminal_left=point_t(cx - radius, cy),
        body_left=point_t(cx - body_half_width, cy),
        body_right=point_t(cx + body_half_width, cy),
        terminal_right=point_t(cx + radius, cy),
        body_top=cy + body_half_height,
        body_bottom=cy - body_half_height,
    )


def _resistive_element(geometry: _resistor_geometry_t) -> list[primitive_t]:
    """Return one IEC rectangular element and its two end conductors."""
    body_top_left = point_t(geometry.body_left.x, geometry.body_top)
    body_top_right = point_t(geometry.body_right.x, geometry.body_top)
    body_bottom_right = point_t(geometry.body_right.x, geometry.body_bottom)
    body_bottom_left = point_t(geometry.body_left.x, geometry.body_bottom)

    return [
        line_t(geometry.terminal_left, geometry.body_left, STROKE),
        polyline_t(
            (
                body_top_left,
                body_top_right,
                body_bottom_right,
                body_bottom_left,
                body_top_left,
            ),
            STROKE,
        ),
        line_t(geometry.body_right, geometry.terminal_right, STROKE),
    ]


def _append_adjustable_modifier(
    primitives: list[primitive_t],
    geometry: _resistor_geometry_t,
) -> None:
    """Append the arrow qualifier for a continuously adjustable resistor."""
    primitives.extend(variable_adjustment(geometry.cx, geometry.cy, geometry.radius))


def _append_preset_modifier(
    primitives: list[primitive_t],
    geometry: _resistor_geometry_t,
) -> None:
    """Append the barred qualifier for an occasionally adjusted resistor."""
    primitives.extend(trimmer_adjustment(geometry.cx, geometry.cy, geometry.radius))


def _append_wiper(
    primitives: list[primitive_t],
    geometry: _resistor_geometry_t,
) -> None:
    """Append an electrical third-terminal wiper below the resistive element."""
    wiper_terminal = point_t(
        geometry.cx,
        geometry.cy - geometry.radius,
    )
    wiper_contact = point_t(geometry.cx, geometry.body_bottom)
    primitives.extend(
        arrow(
            wiper_terminal,
            wiper_contact,
            geometry.radius * _WIPER_ARROW_SIZE_RATIO,
        )
    )


def compose_resistor(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose a two-terminal IEC fixed resistor."""
    _require_fixed_parameters(parameters, "resistor")
    geometry = _resistor_geometry(bounds)
    return plan(_resistive_element(geometry), bounds)


def compose_adjustable_resistor(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose a two-terminal continuously adjustable IEC resistor."""
    _require_fixed_parameters(parameters, "adjustable resistor")
    geometry = _resistor_geometry(bounds)
    primitives = _resistive_element(geometry)
    _append_adjustable_modifier(primitives, geometry)
    return plan(primitives, bounds)


def compose_variable_resistor(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose the two-terminal adjustable resistor used as a rheostat."""
    return compose_adjustable_resistor(parameters, bounds)


def compose_rheostat(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose the two-terminal adjustable resistor used as a rheostat."""
    return compose_adjustable_resistor(parameters, bounds)


def compose_preset_resistor(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose an IEC preset resistor with a barred adjustment qualifier."""
    _require_fixed_parameters(parameters, "preset resistor")
    geometry = _resistor_geometry(bounds)
    primitives = _resistive_element(geometry)
    _append_preset_modifier(primitives, geometry)
    return plan(primitives, bounds)


def compose_trimmer_resistor(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose an IEC preset/trimmer resistor."""
    return compose_preset_resistor(parameters, bounds)


def compose_potentiometer(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose an IEC potentiometer with an electrical third-terminal wiper."""
    _require_fixed_parameters(parameters, "potentiometer")
    geometry = _resistor_geometry(bounds)
    primitives = _resistive_element(geometry)
    _append_wiper(primitives, geometry)
    return plan(primitives, bounds)


def compose_trimmer_potentiometer(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose an IEC potentiometer with a pre-set adjustment qualifier."""
    _require_fixed_parameters(parameters, "trimmer potentiometer")
    geometry = _resistor_geometry(bounds)
    primitives = _resistive_element(geometry)
    _append_wiper(primitives, geometry)
    _append_preset_modifier(primitives, geometry)
    return plan(primitives, bounds)


def compose_trimmer(
    parameters: symbol_parameters_t,
    bounds: rect_t,
):
    """Compose the common three-terminal trimmer potentiometer symbol."""
    return compose_trimmer_potentiometer(parameters, bounds)
