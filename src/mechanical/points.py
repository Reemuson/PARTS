"""Point (tip) geometry foundation (docs/mechanical-fasteners.md §14).

One reusable description of how a threaded body ends, shared by every point
form instead of a renderer per standard. A point is a half-profile of
``(x, r)`` vertices measured from the tip: ``x`` is the axial distance back
from the tip plane and ``r`` the radius. The profile ends where it meets the
thread crest, so ``extent`` is the axial length the point occupies.

- flat: tip face of radius dp/2, then a 45° chamfer out to the crest;
- cone: tip of radius dt/2, then a cone of the included angle to the crest;
- dog: a plain cylinder dp wide and z long, then a 45° chamfer to the crest;
- cup: drawn as flat on dz (the cup is a recess in the end face, shown by
  ``cup_recess``).

The standards (ISO 4026–4029 Figure 1) state the 45° chamfer and the cone
angle (90°, or 120° for short screws) below the thread root; the incomplete
thread above it is not drawn, so the same angle is continued to the crest.
"""

from __future__ import annotations

import math

from src.mechanical.forms import point_shape_t

CONE_ANGLE = 90.0  # included angle, degrees
SHORT_CONE_ANGLE = 120.0  # ISO 4027 for short screws
CHAMFER_HALF_ANGLE = 45.0
# A cone point drawn at 90° that would take more than this share of the screw
# length is drawn at 120° instead (ISO 4027 specifies 120° for short screws;
# its shaded length table is graphical and not encoded).
SHORT_POINT_SHARE = 0.5
# Cup recess drawn as a cutaway: depth as a fraction of its diameter.
CUP_DEPTH_SHARE = 0.3


def cone_angle(major_radius: float, tip_radius: float, length: float) -> float:
    """Included cone angle: 90°, or 120° when 90° would not leave the body."""
    extent = (major_radius - tip_radius) / math.tan(math.radians(CONE_ANGLE / 2.0))
    return SHORT_CONE_ANGLE if extent > SHORT_POINT_SHARE * length else CONE_ANGLE


def profile(
    shape: point_shape_t,
    major_radius: float,
    tip_radius: float,
    dog_length: float = 0.0,
    included_angle: float = CHAMFER_HALF_ANGLE * 2.0,
) -> tuple[tuple[float, float], ...]:
    """Half-profile from the tip (x = 0) to the thread crest radius."""
    if shape is point_shape_t.CHAMFER:
        raise ValueError("a chamfer point is drawn by the shank, not a profile")
    rise = major_radius - tip_radius
    if rise <= 0.0:
        raise ValueError("point tip radius must be smaller than the major radius")
    half = math.radians(included_angle / 2.0)
    run = rise / math.tan(half)
    if shape is point_shape_t.DOG:
        return (
            (0.0, tip_radius),
            (dog_length, tip_radius),
            (dog_length + run, major_radius),
        )
    return ((0.0, tip_radius), (run, major_radius))


def extent(
    shape: point_shape_t,
    major_radius: float,
    tip_radius: float,
    dog_length: float = 0.0,
    included_angle: float = CHAMFER_HALF_ANGLE * 2.0,
) -> float:
    """Axial length the point occupies, tip to thread crest."""
    return profile(shape, major_radius, tip_radius, dog_length, included_angle)[-1][0]


def cup_recess(tip_radius: float) -> tuple[tuple[float, float], ...]:
    """Cup recess half-outline from the tip face: ``(x, r)``, apex last."""
    return ((0.0, tip_radius), (CUP_DEPTH_SHARE * 2.0 * tip_radius, 0.0))
