import pytest

import src.render_engine as render_engine
from src.config.config_loader import render_options_t
from src.layout.paper_layouts import AVERY_L7144
from src.model.devices import resistor_label_t


class RecordingCanvas:
    def __init__(self):
        self.pages = 0

    def setTitle(self, title):
        pass

    def showPage(self):
        self.pages += 1


@pytest.mark.parametrize(
    ("labels", "expected_pages", "expected_count", "expected_positions"),
    [
        ([None] * 65, 1, 0, []),
        (
            [resistor_label_t("resistor", 100)] * 66,
            2,
            66,
            [(0, 0), (0, 0)],
        ),
        (
            [None, resistor_label_t("resistor", 100)]
            + [None] * 64
            + [resistor_label_t("resistor", 200)],
            2,
            2,
            [(0, 1), (0, 1)],
        ),
    ],
)
def test_page_boundaries_and_blank_positions(
    monkeypatch, labels, expected_pages, expected_count, expected_positions
):
    positions = []
    monkeypatch.setattr(
        render_engine,
        "_draw_single_label",
        lambda canvas, layout, row, column, label, options, font: positions.append(
            (row, column)
        ),
    )

    canvas = RecordingCanvas()
    counts = render_engine.render_labels(
        canvas,
        AVERY_L7144,
        labels,
        render_options_t(draw_outlines=False),
        "unused",
    )

    assert counts.pages_rendered == expected_pages
    assert counts.labels_rendered == expected_count
    if expected_count <= len(expected_positions):
        assert positions == expected_positions
    else:
        assert positions[:1] == expected_positions[:1]
        assert positions[-1:] == expected_positions[-1:]
    assert canvas.pages == expected_pages
