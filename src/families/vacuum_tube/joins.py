"""Join the strokes of a tube symbol where they meet.

Works on a finished symbol, after ``check_symbol``, and only for drawing it: the
symbol keeps its own wires, with their electrodes. Strokes of one weight that meet
end to end become one path with a mitre join, as in the transistor symbols. Where
the weights differ, both strokes keep their weight and the open outer corner is
filled up to the mitre point.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import atan2, cos, hypot, pi, sin

from src.families.vacuum_tube.symbol_models import point, wire_t

_CONTACT = 1e-6
_MITRE_LIMIT = 10.0  # as both replays draw it


@dataclass(frozen=True, slots=True)
class arm_t:
    """One stroke that leaves a meeting point."""

    angle: float
    weight: float
    wire: int
    is_end: bool  # the stroke ends here; otherwise it passes through


@dataclass(frozen=True, slots=True)
class corner_t:
    """An open outer corner between two arms at ``at``."""

    at: point
    first: arm_t
    second: arm_t


@lru_cache(maxsize=64)
def join_strokes(
    wires: tuple[wire_t, ...],
) -> tuple[tuple[wire_t, ...], tuple[corner_t, ...]]:
    """The strokes to draw for ``wires``, and the corners to fill between them."""
    joined = _merge_wires(wires)
    return joined, tuple(_open_corners(joined))


def _arms_at(wires: tuple[wire_t, ...], at: point) -> list[arm_t]:
    """Every stroke that leaves ``at``, by angle."""
    arms = []
    for index, wire in enumerate(wires):
        last = len(wire.points) - 1
        for place, here in enumerate(wire.points):
            if _same(here, at):
                is_end = place in (0, last)
                for other in (place - 1, place + 1):
                    if 0 <= other <= last:
                        angle = _angle(at, wire.points[other])
                        arms.append(arm_t(angle, wire.weight, index, is_end))
        for start, end in zip(wire.points, wire.points[1:]):
            if _is_inside(at, start, end):
                for other_end in (start, end):
                    angle = _angle(at, other_end)
                    arms.append(arm_t(angle, wire.weight, index, False))
    return sorted(arms, key=lambda arm: arm.angle)


def _end_points(wires: tuple[wire_t, ...]) -> list[point]:
    """Every place where a stroke ends, once each."""
    found: list[point] = []
    for wire in wires:
        for at in (wire.points[0], wire.points[-1]):
            if not any(_same(at, other) for other in found):
                found.append(at)
    return found


def _merge_wires(wires: tuple[wire_t, ...]) -> tuple[wire_t, ...]:
    """One path for strokes of one weight that meet end to end, and only there."""
    result = list(wires)
    for at in _end_points(wires):
        arms = _arms_at(tuple(result), at)
        if (
            len(arms) != 2
            or arms[0].wire == arms[1].wire
            or not all(arm.is_end for arm in arms)
            or arms[0].weight != arms[1].weight
        ):
            continue
        low, high = sorted(arm.wire for arm in arms)
        first, second = result[low].points, result[high].points
        if not _same(first[-1], at):
            first = first[::-1]
        if not _same(second[0], at):
            second = second[::-1]
        points = _straightened((*first, *second[1:]))
        result[low] = wire_t(points, weight=result[low].weight)
        del result[high]
    return tuple(result)


def _open_corners(wires: tuple[wire_t, ...]) -> list[corner_t]:
    """Corners that butt ends leave open: a gap of more than half a turn."""
    corners = []
    for at in _end_points(wires):
        arms = _arms_at(wires, at)
        meetings = [arms]
        if len(arms) > 2:
            # A thin tie does not cover the corner of the heavier strokes behind it.
            thinnest = min(arm.weight for arm in arms)
            meetings.append([arm for arm in arms if arm.weight > thinnest])
        for group in meetings:
            if len(group) < 2 or not any(arm.is_end for arm in group):
                continue
            for first, second in zip(group, (*group[1:], group[0])):
                gap = (second.angle - first.angle) % (2.0 * pi)
                if gap > pi + 1e-6 and first.wire != second.wire:
                    corners.append(corner_t(at, first, second))
    return corners


def corner_patch(corner: corner_t, width: float, overlap: float) -> tuple[point, ...]:
    """The outer corner as a polygon, in the units of ``width`` (weight 1).

    It runs ``overlap`` back inside both strokes, so that no seam shows, and adds
    ink only between the butt ends and the mitre point.
    """
    first, second = corner.first, corner.second
    d1 = (cos(first.angle), sin(first.angle))
    d2 = (cos(second.angle), sin(second.angle))
    w1, w2 = first.weight * width / 2.0, second.weight * width / 2.0
    # The open side lies anticlockwise of the first arm, clockwise of the second.
    n1, n2 = (-d1[1], d1[0]), (d2[1], -d2[0])
    e1, e2 = (n1[0] * w1, n1[1] * w1), (n2[0] * w2, n2[1] * w2)
    cross = d1[0] * d2[1] - d1[1] * d2[0]
    along = ((e2[0] - e1[0]) * d2[1] - (e2[1] - e1[1]) * d2[0]) / cross
    tip = (e1[0] + along * d1[0], e1[1] + along * d1[1])
    is_sharp = hypot(*tip) > _MITRE_LIMIT * max(w1, w2)
    tips: tuple[point, ...] = () if is_sharp else (tip,)
    return (
        *tips,
        (e2[0] + overlap * d2[0], e2[1] + overlap * d2[1]),
        (overlap * d2[0], overlap * d2[1]),
        (0.0, 0.0),
        (overlap * d1[0], overlap * d1[1]),
        (e1[0] + overlap * d1[0], e1[1] + overlap * d1[1]),
    )


def _straightened(points: tuple[point, ...]) -> tuple[point, ...]:
    """Leave out points in the middle of a straight run."""
    kept = [points[0]]
    for at, after in zip(points[1:], points[2:]):
        if not _is_inside(at, kept[-1], after):
            kept.append(at)
    return (*kept, points[-1])


def _same(first: point, second: point) -> bool:
    return hypot(first[0] - second[0], first[1] - second[1]) < _CONTACT


def _angle(start: point, end: point) -> float:
    return atan2(end[1] - start[1], end[0] - start[0]) % (2.0 * pi)


def _is_inside(at: point, start: point, end: point) -> bool:
    if _same(at, start) or _same(at, end):
        return False
    run = hypot(end[0] - start[0], end[1] - start[1])
    parts = (
        hypot(at[0] - start[0], at[1] - start[1]),
        hypot(at[0] - end[0], at[1] - end[1]),
    )
    return abs(sum(parts) - run) < 1e-9
