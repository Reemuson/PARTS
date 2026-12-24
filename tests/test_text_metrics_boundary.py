import pytest

from src.core.fonts import load_font_family
from src.planning.text_metrics import fit_font_size, reportlab_font_metrics_t


class proportional_metrics_t:
    def text_width(self, text, font_name, font_size):
        return len(text) * font_size

    def ascent_descent(self, font_name, font_size):
        return font_size * 0.8, -font_size * 0.2

    def cap_height(self, font_name, font_size):
        return font_size * 0.7

    def has_glyph(self, character, font_name):
        return character != "?"


def test_font_metric_boundary_fits_without_drawing():
    metrics = proportional_metrics_t()
    assert fit_font_size(metrics, "four", "planned", 32.0, 10.0, 6.0) == 8.0
    with pytest.raises(ValueError, match="does not fit"):
        fit_font_size(metrics, "long", "planned", 5.0, 10.0, 6.0)


def test_reportlab_metric_adapter_reads_registered_font_metrics():
    metrics = reportlab_font_metrics_t()
    font_name = load_font_family()
    assert metrics.text_width("PARTS", font_name, 10.0) > 0.0
    assert metrics.has_glyph("P", font_name)
