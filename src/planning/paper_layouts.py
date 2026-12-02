"""Supported paper layouts used by job preflight and immutable planning."""

# Paper layout definitions for Avery 5260 and L7157 are adapted from
# ResistorLabels, Copyright (c) 2020 Martin Stumpf (MIT).
# See LICENSES/ResistorLabels-MIT.txt.

from dataclasses import dataclass

from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.units import inch, mm


@dataclass(frozen=True, slots=True)
class paper_config_t:
    """Sticker sheet geometry in PDF points."""

    paper_name: str
    pagesize: tuple[float, float]
    sticker_width: float
    sticker_height: float
    sticker_corner_radius: float
    left_margin: float
    top_margin: float
    horizontal_stride: float
    vertical_stride: float
    num_stickers_horizontal: int
    num_stickers_vertical: int


AVERY_5260 = paper_config_t(
    "AVERY_5260",
    LETTER,
    (2 + 5 / 8) * inch,
    inch,
    0.1 * inch,
    3 / 16 * inch,
    0.5 * inch,
    (2 + 6 / 8) * inch,
    inch,
    3,
    10,
)

AVERY_L7157 = paper_config_t(
    "AVERY_L7157",
    A4,
    64 * mm,
    24.3 * mm,
    3 * mm,
    6.4 * mm,
    14.1 * mm,
    66.552 * mm,
    24.3 * mm,
    3,
    11,
)

AVERY_L7144 = paper_config_t(
    "AVERY_L7144",
    A4,
    38.1 * mm,
    21.2 * mm,
    3 * mm,
    4.4 * mm,
    11.4 * mm,
    40.5 * mm,
    21.2 * mm,
    5,
    13,
)

EJ_RANGE_24 = paper_config_t(
    "EJ_RANGE_24",
    A4,
    63.5 * mm,
    33.9 * mm,
    2 * mm,
    6.5 * mm,
    13.2 * mm,
    66.45 * mm,
    33.9 * mm,
    3,
    8,
)


def get_paper_layouts() -> dict[str, paper_config_t]:
    """Return the supported layouts keyed by their configuration names."""
    layouts = (AVERY_5260, AVERY_L7157, AVERY_L7144, EJ_RANGE_24)
    return {layout.paper_name: layout for layout in layouts}
