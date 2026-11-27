"""Closed immutable primitive set with final device-space coordinates."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import TypeAlias

from src.drawing.styles import colour_t, fill_t, stroke_t, text_style_t
from src.planning.geometry import expand_rect, point_t, rect_t


@dataclass(frozen=True, slots=True)
class move_to_t:
    point: point_t


@dataclass(frozen=True, slots=True)
class line_to_t:
    point: point_t


@dataclass(frozen=True, slots=True)
class curve_to_t:
    control_1: point_t
    control_2: point_t
    end: point_t


@dataclass(frozen=True, slots=True)
class arc_to_t:
    bounds: rect_t
    start_angle: float
    extent: float

    def __post_init__(self) -> None:
        if not isfinite(self.start_angle) or not isfinite(self.extent):
            raise ValueError("arc angles must be finite")


@dataclass(frozen=True, slots=True)
class close_path_t:
    pass


path_command_t: TypeAlias = move_to_t | line_to_t | curve_to_t | arc_to_t | close_path_t


@dataclass(frozen=True, slots=True)
class line_t:
    start: point_t
    end: point_t
    stroke: stroke_t


@dataclass(frozen=True, slots=True)
class polyline_t:
    points: tuple[point_t, ...]
    stroke: stroke_t

    def __post_init__(self) -> None:
        if len(self.points) < 2:
            raise ValueError("a polyline needs at least two points")


@dataclass(frozen=True, slots=True)
class rectangle_t:
    bounds: rect_t
    stroke: stroke_t | None = None
    fill: fill_t | None = None

    def __post_init__(self) -> None:
        _require_paint(self.stroke, self.fill)


@dataclass(frozen=True, slots=True)
class rounded_rectangle_t:
    bounds: rect_t
    radius: float
    stroke: stroke_t | None = None
    fill: fill_t | None = None

    def __post_init__(self) -> None:
        _require_paint(self.stroke, self.fill)
        _require_corner_radius(self.bounds, self.radius)


@dataclass(frozen=True, slots=True)
class circle_t:
    centre: point_t
    radius: float
    stroke: stroke_t | None = None
    fill: fill_t | None = None

    def __post_init__(self) -> None:
        _require_paint(self.stroke, self.fill)
        if not isfinite(self.radius) or self.radius <= 0.0:
            raise ValueError("circle radius must be finite and positive")


@dataclass(frozen=True, slots=True)
class ellipse_t:
    bounds: rect_t
    stroke: stroke_t | None = None
    fill: fill_t | None = None

    def __post_init__(self) -> None:
        _require_paint(self.stroke, self.fill)


@dataclass(frozen=True, slots=True)
class path_t:
    commands: tuple[path_command_t, ...]
    stroke: stroke_t | None = None
    fill: fill_t | None = None

    def __post_init__(self) -> None:
        _require_paint(self.stroke, self.fill)
        if not self.commands or not isinstance(self.commands[0], move_to_t):
            raise ValueError("a path must begin with move_to_t")


@dataclass(frozen=True, slots=True)
class gradient_stop_t:
    position: float
    colour: colour_t

    def __post_init__(self) -> None:
        if not isfinite(self.position) or not 0.0 <= self.position <= 1.0:
            raise ValueError("gradient stop must be between zero and one")


@dataclass(frozen=True, slots=True)
class linear_gradient_t:
    bounds: rect_t
    start: point_t
    end: point_t
    stops: tuple[gradient_stop_t, ...]

    def __post_init__(self) -> None:
        if len(self.stops) < 2:
            raise ValueError("a gradient needs at least two stops")
        positions = tuple(stop.position for stop in self.stops)
        if positions != tuple(sorted(positions)):
            raise ValueError("gradient stops must be ordered")


@dataclass(frozen=True, slots=True)
class rounded_rectangle_clip_t:
    """Rounded clipping boundary without paint semantics."""

    bounds: rect_t
    radius: float

    def __post_init__(self) -> None:
        _require_corner_radius(self.bounds, self.radius)


clip_shape_t: TypeAlias = rect_t | rounded_rectangle_clip_t


@dataclass(frozen=True, slots=True)
class text_run_t:
    text: str
    origin: point_t
    bounds: rect_t
    style: text_style_t

    def __post_init__(self) -> None:
        if not self.text:
            raise ValueError("text run cannot be empty")


@dataclass(frozen=True, slots=True)
class clip_group_t:
    clip: clip_shape_t
    primitives: tuple[primitive_t, ...]

    def __post_init__(self) -> None:
        validate_primitive_bounds(self.primitives, _clip_bounds(self.clip))


primitive_t: TypeAlias = (
    line_t
    | polyline_t
    | rectangle_t
    | rounded_rectangle_t
    | circle_t
    | ellipse_t
    | path_t
    | linear_gradient_t
    | text_run_t
    | clip_group_t
)


def _require_paint(stroke: stroke_t | None, fill: fill_t | None) -> None:
    if stroke is None and fill is None:
        raise ValueError("a shape needs a stroke or fill")


def _require_corner_radius(bounds: rect_t, radius: float) -> None:
    if not isfinite(radius) or radius <= 0.0:
        raise ValueError("corner radius must be finite and positive")
    if radius > min(bounds.width, bounds.height) / 2.0:
        raise ValueError("corner radius does not fit the rectangle")


def _clip_bounds(clip: clip_shape_t) -> rect_t:
    return clip if isinstance(clip, rect_t) else clip.bounds


def primitive_bounds(primitive: primitive_t) -> rect_t:
    if isinstance(primitive, (rectangle_t, rounded_rectangle_t, ellipse_t)):
        return _stroke_bounds(primitive.bounds, primitive.stroke)
    if isinstance(primitive, circle_t):
        bounds = rect_t(
            primitive.centre.x - primitive.radius,
            primitive.centre.y - primitive.radius,
            primitive.radius * 2.0,
            primitive.radius * 2.0,
        )
        return _stroke_bounds(bounds, primitive.stroke)
    if isinstance(primitive, line_t):
        return _point_bounds(
            (primitive.start, primitive.end), primitive.stroke.width / 2.0
        )
    if isinstance(primitive, polyline_t):
        return _point_bounds(primitive.points, primitive.stroke.width / 2.0)
    if isinstance(primitive, path_t):
        points: list[point_t] = []
        arc_bounds: list[rect_t] = []
        for command in primitive.commands:
            if isinstance(command, (move_to_t, line_to_t)):
                points.append(command.point)
            elif isinstance(command, curve_to_t):
                points.extend((command.control_1, command.control_2, command.end))
            elif isinstance(command, arc_to_t):
                arc_bounds.append(command.bounds)
        bounds = _combined_bounds(points, arc_bounds)
        return _stroke_bounds(bounds, primitive.stroke)
    if isinstance(primitive, (linear_gradient_t, text_run_t)):
        return primitive.bounds
    if isinstance(primitive, clip_group_t):
        return _clip_bounds(primitive.clip)
    raise TypeError(f"unsupported primitive: {type(primitive)!r}")


def validate_primitive_bounds(
    primitives: tuple[primitive_t, ...], container: rect_t
) -> None:
    for index, primitive in enumerate(primitives):
        bounds = primitive_bounds(primitive)
        if not container.contains(bounds):
            raise ValueError(f"primitive {index} exceeds its planned bounds")


def _stroke_bounds(bounds: rect_t, stroke: stroke_t | None) -> rect_t:
    return bounds if stroke is None else expand_rect(bounds, stroke.width / 2.0)


def _point_bounds(points: tuple[point_t, ...], padding: float) -> rect_t:
    left = min(point.x for point in points) - padding
    right = max(point.x for point in points) + padding
    bottom = min(point.y for point in points) - padding
    top = max(point.y for point in points) + padding
    width = right - left
    height = top - bottom
    if width <= 0.0:
        width = max(2.0 * padding, 1e-9)
    if height <= 0.0:
        height = max(2.0 * padding, 1e-9)
    return rect_t(left, bottom, width, height)


def _combined_bounds(points: list[point_t], rectangles: list[rect_t]) -> rect_t:
    if not points and not rectangles:
        raise ValueError("path has no drawable coordinates")
    lefts = [point.x for point in points] + [rect.left for rect in rectangles]
    rights = [point.x for point in points] + [rect.right for rect in rectangles]
    bottoms = [point.y for point in points] + [rect.bottom for rect in rectangles]
    tops = [point.y for point in points] + [rect.top for rect in rectangles]
    left, right = min(lefts), max(rights)
    bottom, top = min(bottoms), max(tops)
    return rect_t(left, bottom, max(right - left, 1e-9), max(top - bottom, 1e-9))
