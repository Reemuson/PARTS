"""Shared metal-can geometry and materials (TO-204/TO-3, TO-205, TO-206).

Recovered from the legacy renderer (docs/visual-design.md §6): a light
nickel can with a slightly darker rim, white mounting holes, and pins drawn as
light cores inside a coloured glass-seal ring. Captions sit radially outside
their pin, directly associated with it, without leaders.
"""

from __future__ import annotations

from math import acos, atan2, cos, hypot, pi, sin

from src.packages.materials import CAN_NICKEL, HOLE, CAN_RIM as MATERIAL_CAN_RIM
from src.drawing.primitives import (
    circle_t,
    close_path_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_t,
    text_run_t,
)
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.packages.annotations import prepared_text_t
from src.packages.helpers.annotations import CAPTION_GAP
from src.packages.helpers.placement import centred_prepared_text
from src.planning.geometry import point_t

CAN_FILL = CAN_NICKEL
CAN_RIM = MATERIAL_CAN_RIM
CAN_RIM_STROKE = stroke_t(CAN_RIM, 1.0)
HOLE_FILL = HOLE
PIN_CORE = colour_t(0.92, 0.92, 0.92)
# Glass-seal rings: TO-204 legacy blue; small cans legacy dark brown.
TO204_SEAL = colour_t(0.10, 0.35, 0.90)
SMALL_CAN_SEAL = colour_t(0.28, 0.24, 0.21)
_ARC_STEPS = 24


def ringed_pin(
    centre: point_t, core_radius: float, ring_scale: float, ring: colour_t
) -> list[primitive_t]:
    """Return a pin core inside a seal ring of ``ring_scale`` x the core."""
    outer = core_radius * ring_scale
    width = outer - core_radius
    return [
        circle_t(centre, core_radius + width / 2.0, stroke=stroke_t(ring, width)),
        circle_t(centre, core_radius, fill=fill_t(PIN_CORE)),
    ]


def radial_caption(
    text: prepared_text_t, can_centre: point_t, pin: point_t, clearance: float
) -> text_run_t:
    """Place a caption radially outward from its pin, clear of the pin ring."""
    dx, dy = pin.x - can_centre.x, pin.y - can_centre.y
    length = hypot(dx, dy)
    ux, uy = (1.0, 0.0) if length <= 1e-9 else (dx / length, dy / length)
    # Distance from the caption centre to its box edge along the direction.
    half_extent = min(
        text.width / 2.0 / max(abs(ux), 1e-9), text.height / 2.0 / max(abs(uy), 1e-9)
    )
    distance = clearance + CAPTION_GAP + half_extent
    return centred_prepared_text(
        text, point_t(pin.x + ux * distance, pin.y + uy * distance)
    )


def to3_outline(
    centre: point_t, tip_half: float, arc_radius: float, fillet_radius: float
) -> path_t:
    """Return the legacy TO-3 flange: a centre circle with tangent sides
    running to filleted tips on the horizontal axis."""
    if not 0.0 < arc_radius < tip_half:
        raise ValueError("TO-3 arc radius must be positive and inside the tips")
    theta = acos(arc_radius / tip_half)  # tangent point angle on the circle
    alpha = pi / 2.0 - theta  # half-angle at each tip
    fillet = max(0.0, min(fillet_radius, (tip_half - arc_radius) * 0.9))
    points: list[point_t] = []

    def arc(cx: float, cy: float, r: float, start: float, stop: float) -> None:
        for step in range(_ARC_STEPS + 1):
            angle = start + (stop - start) * step / _ARC_STEPS
            points.append(point_t(cx + r * cos(angle), cy + r * sin(angle)))

    def tip(side: float) -> None:
        # Fillet centre lies on the axis, set back from the tip.
        if fillet <= 0.0:
            points.append(point_t(centre.x + side * tip_half, centre.y))
            return
        # The side lines' outward normals sit at +/-theta from the axis, so the
        # fillet sweeps base-theta -> base+theta in outline order (right tip
        # bottom-to-top, left tip top-to-bottom).
        fx = centre.x + side * (tip_half - fillet / sin(alpha))
        base = 0.0 if side > 0 else pi
        arc(fx, centre.y, fillet, base - theta, base + theta)

    # Top arc from the right tangent point to the left tangent point.
    arc(centre.x, centre.y, arc_radius, theta, pi - theta)
    tip(-1.0)
    arc(centre.x, centre.y, arc_radius, pi + theta, 2.0 * pi - theta)
    tip(1.0)
    return path_t(
        (
            move_to_t(points[0]),
            *(line_to_t(point) for point in points[1:]),
            close_path_t(),
        ),
        stroke=CAN_RIM_STROKE,
        fill=fill_t(CAN_FILL),
    )


def angle_of(centre: point_t, point: point_t) -> float:
    return atan2(point.y - centre.y, point.x - centre.x)
