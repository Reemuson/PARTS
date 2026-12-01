"""Replay renderer for completed immutable primitive plans."""

from __future__ import annotations

from io import BytesIO
from os import PathLike
from typing import BinaryIO, Callable, Iterable

from reportlab.lib.colors import Color
from reportlab.pdfgen.canvas import Canvas

from src.drawing.primitives import (
    arc_to_t,
    circle_t,
    clip_group_t,
    clip_shape_t,
    close_path_t,
    curve_to_t,
    ellipse_t,
    line_t,
    line_to_t,
    linear_gradient_t,
    move_to_t,
    path_t,
    polyline_t,
    primitive_t,
    rectangle_t,
    rounded_rectangle_clip_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.drawing.styles import fill_t, stroke_t
from src.planning.geometry import rect_t
from src.planning.models import job_plan_t, label_plan_t


def render_pdf(
    destination: str | PathLike[str] | BinaryIO,
    plan: job_plan_t,
    *,
    reproducible: bool = False,
    progress: Callable[[str, int, int], None] | None = None,
) -> None:
    """Write ``plan`` as a PDF to a path or a binary file object.

    ``reproducible`` makes the output byte-identical for identical plans by
    fixing the document timestamp and identifiers; it applies to this call
    only and leaves ReportLab's global configuration untouched.
    """
    # Start the canvas on a font the plan already uses so the PDF carries no
    # unembedded base-14 font reference (ReportLab's Helvetica default).
    canvas = Canvas(
        _target(destination),
        pagesize=(plan.pages[0].width, plan.pages[0].height),
        **_canvas_options(reproducible),
        **_initial_font(plan),
    )
    replay_job(canvas, plan, progress=progress)
    canvas.save()


def render_pdf_bytes(
    plan: job_plan_t,
    *,
    reproducible: bool = False,
    progress: Callable[[str, int, int], None] | None = None,
) -> bytes:
    """Return ``plan`` as in-memory PDF bytes."""
    buffer = BytesIO()
    render_pdf(buffer, plan, reproducible=reproducible, progress=progress)
    return buffer.getvalue()


def render_label_pdf_bytes(label: label_plan_t, *, reproducible: bool = False) -> bytes:
    """Return one label as a PDF page of exactly the label's physical size.

    The label replays through the same code as a sheet, translated so its
    cell sits at the page origin.
    """
    buffer = BytesIO()
    cell = label.cell
    canvas = Canvas(
        buffer,
        pagesize=(cell.width, cell.height),
        **_canvas_options(reproducible),
        **_initial_font_for((label,)),
    )
    canvas.setTitle("PARTS label")
    canvas.translate(-cell.left, -cell.bottom)
    _replay_label(canvas, label)
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def _target(destination: str | PathLike[str] | BinaryIO) -> str | BinaryIO:
    return str(destination) if isinstance(destination, (str, PathLike)) else destination


def _canvas_options(reproducible: bool) -> dict[str, int]:
    return {"invariant": 1} if reproducible else {}


def _initial_font(plan: job_plan_t) -> dict[str, str]:
    return _initial_font_for(label for page in plan.pages for label in page.labels)


def _initial_font_for(labels: Iterable[label_plan_t]) -> dict[str, str]:
    for label in labels:
        for primitive in label.primitives:
            if isinstance(primitive, text_run_t):
                return {"initialFontName": primitive.style.font_name}
    return {}


def replay_job(
    canvas: Canvas,
    plan: job_plan_t,
    *,
    progress: Callable[[str, int, int], None] | None = None,
) -> None:
    canvas.setTitle(plan.title)
    total = len(plan.pages)
    for done, page in enumerate(plan.pages, start=1):
        canvas.setPageSize((page.width, page.height))
        for label in page.labels:
            _replay_label(canvas, label)
        canvas.showPage()
        if progress is not None:
            progress("render", done, total)


def _replay_label(canvas: Canvas, label: label_plan_t) -> None:
    canvas.saveState()
    try:
        _clip_shape(canvas, label.clip)
        for primitive in label.primitives:
            _replay_primitive(canvas, primitive)
        for illustration in label.illustrations:
            for primitive in illustration.primitives:
                _replay_primitive(canvas, primitive)
    finally:
        canvas.restoreState()


def _replay_primitive(canvas: Canvas, primitive: primitive_t) -> None:
    if isinstance(primitive, line_t):
        _apply_stroke(canvas, primitive.stroke)
        canvas.line(
            primitive.start.x, primitive.start.y, primitive.end.x, primitive.end.y
        )
    elif isinstance(primitive, polyline_t):
        _apply_stroke(canvas, primitive.stroke)
        path = canvas.beginPath()
        path.moveTo(primitive.points[0].x, primitive.points[0].y)
        for point in primitive.points[1:]:
            path.lineTo(point.x, point.y)
        canvas.drawPath(path, stroke=1, fill=0)
    elif isinstance(primitive, rectangle_t):
        _apply_paint(canvas, primitive.stroke, primitive.fill)
        bounds = primitive.bounds
        canvas.rect(
            bounds.left,
            bounds.bottom,
            bounds.width,
            bounds.height,
            stroke=int(primitive.stroke is not None),
            fill=int(primitive.fill is not None),
        )
    elif isinstance(primitive, rounded_rectangle_t):
        _apply_paint(canvas, primitive.stroke, primitive.fill)
        bounds = primitive.bounds
        canvas.roundRect(
            bounds.left,
            bounds.bottom,
            bounds.width,
            bounds.height,
            primitive.radius,
            stroke=int(primitive.stroke is not None),
            fill=int(primitive.fill is not None),
        )
    elif isinstance(primitive, circle_t):
        _apply_paint(canvas, primitive.stroke, primitive.fill)
        canvas.circle(
            primitive.centre.x,
            primitive.centre.y,
            primitive.radius,
            stroke=int(primitive.stroke is not None),
            fill=int(primitive.fill is not None),
        )
    elif isinstance(primitive, ellipse_t):
        _apply_paint(canvas, primitive.stroke, primitive.fill)
        bounds = primitive.bounds
        canvas.ellipse(
            bounds.left,
            bounds.bottom,
            bounds.right,
            bounds.top,
            stroke=int(primitive.stroke is not None),
            fill=int(primitive.fill is not None),
        )
    elif isinstance(primitive, path_t):
        _replay_path(canvas, primitive)
    elif isinstance(primitive, linear_gradient_t):
        _replay_gradient(canvas, primitive)
    elif isinstance(primitive, text_run_t):
        _apply_fill(canvas, primitive.style.fill)
        canvas.setFont(primitive.style.font_name, primitive.style.font_size)
        canvas.drawString(primitive.origin.x, primitive.origin.y, primitive.text)
    elif isinstance(primitive, clip_group_t):
        canvas.saveState()
        try:
            _clip_shape(canvas, primitive.clip)
            for child in primitive.primitives:
                _replay_primitive(canvas, child)
        finally:
            canvas.restoreState()
    else:
        raise TypeError(f"unsupported primitive: {type(primitive)!r}")


def _replay_path(canvas: Canvas, primitive: path_t) -> None:
    _apply_paint(canvas, primitive.stroke, primitive.fill)
    path = canvas.beginPath()
    for command in primitive.commands:
        if isinstance(command, move_to_t):
            path.moveTo(command.point.x, command.point.y)
        elif isinstance(command, line_to_t):
            path.lineTo(command.point.x, command.point.y)
        elif isinstance(command, curve_to_t):
            path.curveTo(
                command.control_1.x,
                command.control_1.y,
                command.control_2.x,
                command.control_2.y,
                command.end.x,
                command.end.y,
            )
        elif isinstance(command, arc_to_t):
            bounds = command.bounds
            path.arcTo(
                bounds.left,
                bounds.bottom,
                bounds.right,
                bounds.top,
                command.start_angle,
                command.extent,
            )
        elif isinstance(command, close_path_t):
            path.close()
    canvas.drawPath(
        path,
        stroke=int(primitive.stroke is not None),
        fill=int(primitive.fill is not None),
    )


def _replay_gradient(canvas: Canvas, primitive: linear_gradient_t) -> None:
    canvas.saveState()
    try:
        _clip_shape(canvas, primitive.bounds)
        colours = [
            Color(
                stop.colour.red,
                stop.colour.green,
                stop.colour.blue,
                alpha=stop.colour.alpha,
            )
            for stop in primitive.stops
        ]
        canvas.linearGradient(
            primitive.start.x,
            primitive.start.y,
            primitive.end.x,
            primitive.end.y,
            colours,
            positions=[stop.position for stop in primitive.stops],
        )
    finally:
        canvas.restoreState()


def _clip_shape(canvas: Canvas, clip: clip_shape_t) -> None:
    path = canvas.beginPath()
    if isinstance(clip, rect_t):
        path.rect(clip.left, clip.bottom, clip.width, clip.height)
    elif isinstance(clip, rounded_rectangle_clip_t):
        bounds = clip.bounds
        path.roundRect(
            bounds.left,
            bounds.bottom,
            bounds.width,
            bounds.height,
            clip.radius,
        )
    else:
        raise TypeError(f"unsupported clip shape: {type(clip)!r}")
    canvas.clipPath(path, stroke=0, fill=0)


def _apply_paint(canvas: Canvas, stroke: stroke_t | None, fill: fill_t | None) -> None:
    if stroke is not None:
        _apply_stroke(canvas, stroke)
    if fill is not None:
        _apply_fill(canvas, fill)


def _apply_stroke(canvas: Canvas, stroke: stroke_t) -> None:
    colour = stroke.colour
    canvas.setStrokeColorRGB(colour.red, colour.green, colour.blue, alpha=colour.alpha)
    canvas.setLineWidth(stroke.width)
    canvas.setLineCap(int(stroke.line_cap))
    canvas.setLineJoin(int(stroke.line_join))


def _apply_fill(canvas: Canvas, fill: fill_t) -> None:
    colour = fill.colour
    canvas.setFillColorRGB(colour.red, colour.green, colour.blue, alpha=colour.alpha)
