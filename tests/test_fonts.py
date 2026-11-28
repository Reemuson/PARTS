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


def test_regular_and_bold_faces_are_the_pinned_upstream_pair():
    """WP-04d: both weights come from Arimo commit 4a6255f (PROVENANCE.md)."""
    from hashlib import sha256
    from pathlib import Path

    from src.core.fonts import REGULAR_FONT, load_regular_font

    fonts = Path(__file__).resolve().parents[1] / "assets" / "fonts"
    expected = {
        "Arimo-Bold.ttf": (
            "d7a8b187cf8444d4cfee102e8eae9e3043682fd5106d5d33ed677fe268a0e2ba"
        ),
        "Arimo-Regular.ttf": (
            "41b22bc8f0b51f932825d37bc55b5eb6ba67dfe599a626e4aff2b43b624f9f8c"
        ),
    }
    for name, digest in expected.items():
        assert sha256((fonts / name).read_bytes()).hexdigest() == digest
    assert (fonts / "OFL.txt").is_file()
    assert load_regular_font() == REGULAR_FONT
    assert pdfmetrics.getFont(REGULAR_FONT).face.name == b"Arimo-Regular"


def test_pin_captions_use_the_regular_face():
    from src.core.fonts import REGULAR_FONT
    from src.families.captions import PIN_CAPTION_SIZE, prepare_pin_caption
    from src.planning.text_metrics import reportlab_font_metrics_t

    caption = prepare_pin_caption("E", load_font_family(), reportlab_font_metrics_t())
    assert caption.style.font_name == REGULAR_FONT
    assert caption.style.font_size == PIN_CAPTION_SIZE


def test_rendered_pdf_references_no_unembedded_base_font(tmp_path):
    from src.config.config_loader import load_job_config
    from src.drawing.replay import render_pdf
    from src.planning.preflight import preflight_job

    job = load_job_config("config/workshop/transistors.json")
    output = tmp_path / "fonts.pdf"
    render_pdf(output, preflight_job(job))
    data = output.read_bytes()
    assert b"/BaseFont /Helvetica" not in data
    assert b"Arimo-Bold" in data and b"Arimo-Regular" in data
