from dataclasses import FrozenInstanceError, fields

import pytest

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
    primitive_bounds,
    rectangle_t,
    rounded_rectangle_t,
    text_run_t,
    validate_primitive_bounds,
)
from src.drawing.styles import colour_t, fill_t, stroke_t, text_style_t
from src.planning.geometry import point_t, rect_t


BLACK = colour_t(0.0, 0.0, 0.0)
WHITE = colour_t(1.0, 1.0, 1.0)
STROKE = stroke_t(BLACK, 1.0)
FILL = fill_t(WHITE)
BOX = rect_t(10.0, 10.0, 20.0, 20.0)


@pytest.mark.parametrize(
    "primitive",
    (
        line_t(point_t(12.0, 12.0), point_t(28.0, 28.0), STROKE),
        polyline_t((point_t(12.0, 12.0), point_t(20.0, 28.0)), STROKE),
        rectangle_t(rect_t(12.0, 12.0, 5.0, 5.0), STROKE, FILL),
        rounded_rectangle_t(rect_t(12.0, 12.0, 8.0, 8.0), 2.0, STROKE, FILL),
        circle_t(point_t(20.0, 20.0), 4.0, STROKE, FILL),
        ellipse_t(rect_t(12.0, 12.0, 12.0, 8.0), STROKE, FILL),
        path_t(
            (
                move_to_t(point_t(12.0, 12.0)),
                line_to_t(point_t(15.0, 25.0)),
                curve_to_t(
                    point_t(17.0, 27.0), point_t(20.0, 27.0), point_t(22.0, 25.0)
                ),
                arc_to_t(rect_t(14.0, 14.0, 8.0, 8.0), 0.0, 90.0),
                close_path_t(),
            ),
            STROKE,
            FILL,
        ),
        linear_gradient_t(
            rect_t(12.0, 12.0, 10.0, 10.0),
            point_t(12.0, 12.0),
            point_t(22.0, 22.0),
            (gradient_stop_t(0.0, BLACK), gradient_stop_t(1.0, WHITE)),
        ),
        text_run_t(
            "ready",
            point_t(12.0, 15.0),
            rect_t(12.0, 12.0, 10.0, 5.0),
            text_style_t("Helvetica", 5.0, fill_t(BLACK)),
        ),
    ),
)
def test_each_primitive_is_immutable_and_has_validated_bounds(primitive):
    assert BOX.contains(primitive_bounds(primitive))
    assert all(field.name for field in fields(primitive))
    assert primitive.__dataclass_params__.frozen


def test_clip_group_is_a_validated_immutable_primitive():
    child = rectangle_t(rect_t(12.0, 12.0, 4.0, 4.0), fill=FILL)
    group = clip_group_t(BOX, (child,))
    assert primitive_bounds(group) == BOX
    with pytest.raises(ValueError, match="exceeds"):
        clip_group_t(BOX, (rectangle_t(rect_t(40.0, 40.0, 2.0, 2.0), fill=FILL),))


def test_primitive_bounds_include_stroke_width():
    primitive = rectangle_t(
        rect_t(0.25, 0.25, 9.5, 9.5), stroke=stroke_t(BLACK, 2.0)
    )
    with pytest.raises(ValueError, match="exceeds"):
        validate_primitive_bounds((primitive,), rect_t(0.0, 0.0, 10.0, 10.0))


def test_style_records_are_immutable_and_validate_channels():
    style = text_style_t("Helvetica", 8.0, fill_t(BLACK))
    with pytest.raises(FrozenInstanceError):
        style.font_size = 10.0  # type: ignore[misc]
    with pytest.raises(ValueError, match="between zero and one"):
        colour_t(1.1, 0.0, 0.0)
    with pytest.raises(ValueError, match="positive"):
        stroke_t(BLACK, 0.0)
