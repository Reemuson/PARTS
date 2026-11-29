from io import BytesIO

import pytest
from reportlab.pdfgen.canvas import Canvas

import src.drawing.replay as replay
from src.drawing.primitives import (
    arc_to_t,
    circle_t,
    clip_group_t,
    close_path_t,
    curve_to_t,
    ellipse_t,
    gradient_stop_t,
    line_t,
    line_to_t,
    linear_gradient_t,
    move_to_t,
    path_t,
    polyline_t,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.drawing.styles import colour_t, fill_t, stroke_t, text_style_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import (
    job_plan_t,
    label_plan_t,
    package_primitive_plan_t,
    page_plan_t,
    symbol_primitive_plan_t,
)


def synthetic_plan() -> job_plan_t:
    black = colour_t(0.0, 0.0, 0.0)
    cell = rect_t(10.0, 10.0, 80.0, 40.0)
    text = text_run_t(
        "planned text",
        point_t(20.0, 30.0),
        rect_t(20.0, 25.0, 35.0, 10.0),
        text_style_t("Helvetica", 8.0, fill_t(black)),
    )
    fill = fill_t(black)
    stroke = stroke_t(black)
    primitives = (
        text,
        line_t(point_t(15.0, 15.0), point_t(25.0, 15.0), stroke),
        polyline_t(
            (point_t(15.0, 18.0), point_t(20.0, 22.0), point_t(25.0, 18.0)),
            stroke,
        ),
        rectangle_t(rect_t(30.0, 12.0, 5.0, 5.0), stroke=stroke),
        rounded_rectangle_t(rect_t(38.0, 12.0, 8.0, 5.0), 1.0, stroke=stroke),
        circle_t(point_t(50.0, 15.0), 2.0, stroke=stroke),
        ellipse_t(rect_t(54.0, 12.0, 5.0, 4.0), stroke=stroke),
        path_t(
            (
                move_to_t(point_t(15.0, 40.0)),
                line_to_t(point_t(20.0, 45.0)),
                curve_to_t(
                    point_t(22.0, 47.0),
                    point_t(24.0, 47.0),
                    point_t(26.0, 45.0),
                ),
                arc_to_t(rect_t(18.0, 38.0, 8.0, 8.0), 0.0, 90.0),
                close_path_t(),
            ),
            stroke=stroke,
        ),
        linear_gradient_t(
            rect_t(30.0, 38.0, 10.0, 8.0),
            point_t(30.0, 38.0),
            point_t(40.0, 46.0),
            (
                gradient_stop_t(0.0, black),
                gradient_stop_t(1.0, colour_t(1.0, 1.0, 1.0)),
            ),
        ),
        clip_group_t(
            rect_t(45.0, 38.0, 10.0, 8.0),
            (rectangle_t(rect_t(47.0, 40.0, 5.0, 4.0), fill=fill),),
        ),
    )
    package = package_primitive_plan_t(
        (rectangle_t(rect_t(60.0, 20.0, 20.0, 12.0), fill=fill_t(black)),)
    )
    symbol = symbol_primitive_plan_t(
        (line_t(point_t(60.0, 40.0), point_t(80.0, 40.0), stroke_t(black)),)
    )
    label = label_plan_t(cell, cell, primitives, (package, symbol))
    return job_plan_t("Replay test", (page_plan_t(100.0, 60.0, (label,)),))


def test_synthetic_page_and_cell_plan_renders_to_pdf():
    output = BytesIO()
    canvas = Canvas(output, pagesize=(100.0, 60.0))
    replay.replay_job(canvas, synthetic_plan())
    canvas.save()
    pdf = output.getvalue()
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 500


class recording_path_t:
    def rect(self, *args):
        pass


class recording_canvas_t:
    def __init__(self):
        self.calls = []

    def saveState(self):
        self.calls.append("save")

    def restoreState(self):
        self.calls.append("restore")

    def beginPath(self):
        return recording_path_t()

    def clipPath(self, path, stroke, fill):
        self.calls.append("clip")


def test_label_replay_saves_clips_and_restores_canvas_state(monkeypatch):
    canvas = recording_canvas_t()
    label = synthetic_plan().pages[0].labels[0]
    monkeypatch.setattr(replay, "_replay_primitive", lambda canvas, primitive: None)
    replay._replay_label(canvas, label)
    assert canvas.calls == ["save", "clip", "restore"]


def test_label_replay_restores_canvas_state_after_primitive_failure(monkeypatch):
    canvas = recording_canvas_t()
    label = synthetic_plan().pages[0].labels[0]

    def fail(canvas, primitive):
        raise RuntimeError("drawing failed")

    monkeypatch.setattr(replay, "_replay_primitive", fail)
    with pytest.raises(RuntimeError, match="drawing failed"):
        replay._replay_label(canvas, label)
    assert canvas.calls == ["save", "clip", "restore"]


def test_pdf_content_stream_replays_clip_text_and_illustration_in_order():
    output = BytesIO()
    canvas = Canvas(output, pagesize=(100.0, 60.0), pageCompression=0)
    replay.replay_job(canvas, synthetic_plan())
    canvas.save()
    stream = output.getvalue().split(b"stream\n", 1)[1].split(b"endstream", 1)[0]
    # Check semantic operators in the uncompressed page content, excluding
    # the surrounding PDF serialization and metadata.
    clip = stream.index(b"10 10 80 40 re W* n")
    text = stream.index(b"(planned text) Tj")
    package = stream.index(b"60 20 20 12 re")
    symbol = stream.index(b"60 40 m 80 40 l S")
    assert clip < text < package < symbol
