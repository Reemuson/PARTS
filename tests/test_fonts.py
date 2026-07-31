from reportlab.pdfbase import pdfmetrics
import pytest

from src.core.cli_args import build_argument_parser
from src.core.errors import cli_usage_error_t
from src.core.fonts import FONT_FAMILY, load_font_family


def test_bundled_font_registers_under_parts_name():
    assert load_font_family() == FONT_FAMILY
    assert pdfmetrics.getFont(FONT_FAMILY).face.name == b"Arimo-Bold"


def test_bundled_font_contains_required_glyphs():
    load_font_family()
    font = pdfmetrics.getFont(FONT_FAMILY)
    required = "".join(map(chr, [0x03A9, 0x00B5, 0x03BB, 0x03B8, 0x00B1]))

    assert all(ord(character) in font.face.charWidths for character in required)


def test_roboto_option_is_not_supported():
    with pytest.raises(cli_usage_error_t):
        build_argument_parser().parse_args(["--roboto"])
