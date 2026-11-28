"""Shared preparation of package pin captions (docs/visual-design.md §6)."""

from src.core.fonts import load_regular_font
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.packages.annotations import prepared_text_t
from src.planning.text_metrics import font_metrics_t

# Approved nominal pin-caption size on L7144 (regular weight).
PIN_CAPTION_SIZE = 3.5
_BLACK = colour_t(0.0, 0.0, 0.0)


def prepare_pin_caption(
    text: str, font: str, metrics: font_metrics_t, size: float = PIN_CAPTION_SIZE
) -> prepared_text_t:
    """Measure one pin caption in the embedded regular face.

    ``font`` is the label (bold) face; captions use the approved regular
    weight instead, explicitly, with no system-font fallback.
    """
    del font
    font = load_regular_font()
    ascent, descent = metrics.ascent_descent(font, size)
    return prepared_text_t(
        text,
        metrics.text_width(text, font, size),
        ascent - descent,
        text_style_t(font, size, fill_t(_BLACK)),
        -descent,
    )
