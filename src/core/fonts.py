# file: fonts.py
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


FONT_FAMILY = "PARTS-Arimo-Bold"
FONT_FILENAME = "Arimo-Bold.ttf"


def load_font_family() -> str:
    """
    @brief Load the bundled bold font and return its PARTS family name.
    """
    font_path = (
        Path(__file__).resolve().parents[2] / "assets" / "fonts" / FONT_FILENAME
    )
    _register_font(font_path, FONT_FAMILY)
    return FONT_FAMILY


def _register_font(font_path: Path, family_name: str) -> None:
    """@brief Register a TrueType font with ReportLab."""
    pdfmetrics.registerFont(TTFont(family_name, str(font_path)))
