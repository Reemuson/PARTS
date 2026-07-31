import pytest
from reportlab.pdfbase import pdfmetrics

from src.core.fonts import FONT_FAMILY, load_font_family


@pytest.mark.parametrize(
    ("text", "expected_width"),
    [
        ("R 10k", 32.021484375),
        ("RC5300 4.7 nF", 82.037109375),
        ("Ωµλθ±", 36.568359375),
    ],
)
def test_bundled_font_metrics_are_deterministic(text, expected_width):
    load_font_family()
    assert pdfmetrics.stringWidth(text, FONT_FAMILY, 12) == pytest.approx(
        expected_width
    )
