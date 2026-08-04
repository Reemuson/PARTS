from dataclasses import FrozenInstanceError

import pytest

from src.drawing.primitives import line_t
from src.drawing.styles import colour_t, stroke_t
from src.planning.geometry import point_t, rect_t
from src.planning.models import job_plan_t, label_plan_t, page_plan_t


def test_geometry_records_are_immutable_and_validate_dimensions():
    point = point_t(1.0, 2.0)
    with pytest.raises(FrozenInstanceError):
        point.x = 3.0  # type: ignore[misc]
    with pytest.raises(ValueError, match="positive"):
        rect_t(0.0, 0.0, 0.0, 1.0)
    with pytest.raises(ValueError, match="finite"):
        point_t(float("nan"), 0.0)


def test_plan_records_validate_page_cell_and_clip_bounds():
    stroke = stroke_t(colour_t(0.0, 0.0, 0.0))
    cell = rect_t(10.0, 10.0, 30.0, 20.0)
    label = label_plan_t(
        cell,
        cell,
        (line_t(point_t(12.0, 12.0), point_t(38.0, 12.0), stroke),),
    )
    page = page_plan_t(100.0, 100.0, (label,))
    plan = job_plan_t("Synthetic", (page,), ("one warning",))
    assert plan.pages[0].labels[0] is label
    with pytest.raises(FrozenInstanceError):
        plan.title = "changed"  # type: ignore[misc]
    with pytest.raises(ValueError, match="inside its cell"):
        label_plan_t(cell, rect_t(0.0, 0.0, 2.0, 2.0))
    with pytest.raises(ValueError, match="inside its page"):
        page_plan_t(20.0, 20.0, (label,))


def test_job_warnings_are_deterministic_and_unique():
    page = page_plan_t(10.0, 10.0, ())
    with pytest.raises(ValueError, match="unique"):
        job_plan_t("job", (page,), ("duplicate", "duplicate"))
