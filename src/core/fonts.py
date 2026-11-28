# file: fonts.py
"""Bundled, embedded label fonts with explicit weights.

Both faces are Arimo from the same pinned upstream build (see
``assets/fonts/PROVENANCE.md``). No system font is consulted.
"""

from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_FAMILY = "PARTS-Arimo-Bold"
FONT_FILENAME = "Arimo-Bold.ttf"
REGULAR_FONT = "PARTS-Arimo-Regular"
REGULAR_FONT_FILENAME = "Arimo-Regular.ttf"

_FONT_DIRECTORY = Path(__file__).resolve().parents[2] / "assets" / "fonts"


def load_font_family() -> str:
    """Register the bundled bold face (label text) and return its name."""
    _register_font(_FONT_DIRECTORY / FONT_FILENAME, FONT_FAMILY)
    return FONT_FAMILY


def load_regular_font() -> str:
    """Register the bundled regular face (pin captions) and return its name."""
    _register_font(_FONT_DIRECTORY / REGULAR_FONT_FILENAME, REGULAR_FONT)
    return REGULAR_FONT


def _register_font(font_path: Path, family_name: str) -> None:
    """Register a TrueType font with ReportLab once."""
    if family_name in pdfmetrics.getRegisteredFontNames():
        return
    pdfmetrics.registerFont(TTFont(family_name, str(font_path)))
