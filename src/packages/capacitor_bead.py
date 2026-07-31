# file: src/packages/capacitor_bead.py

"""
@brief	Radial monolithic capacitor (bead / dipped MLCC) package drawing.

Qualifiers:
- @p2.5, @p5, @p7.5 ...	Lead pitch in mm
- @l4, @l5.5 ...	Body length in mm (lead-to-lead axis)
- @w2, @w3 ...		Body width in mm
- @blue, @yellow ...	Body colour (yellow default)
"""

from typing import Optional
from math import atan2, sqrt

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics

from src.core.geometry import simple_rect, scale_physical
from src.core.markup import draw_markup
from src.core.capacitor_value import capacitor_value_t, tolerance_to_letter
from src.packages.model import resolved_package_t


_DEFAULT_PITCH_MM = 5.0
_DEFAULT_BODY_LENGTH_MM = 4.0
_DEFAULT_BODY_WIDTH_MM = 2.5
_DEFAULT_LEAD_DIAMETER_MM = 0.6
_DEFAULT_COLOUR = "yellow"

_YELLOW_BODY = HexColor("#e2ad58")
_YELLOW_INK = HexColor("#c27f49")

_BLUE_BODY = HexColor("#00afd5")
_BLUE_INK = HexColor("#28638c")

_COLOUR_MAP = {
    "yellow": (_YELLOW_BODY, _YELLOW_INK),
    "blue": (_BLUE_BODY, _BLUE_INK),
}


def draw_capacitor_bead(
    canvas: Canvas,
    rect: simple_rect,
    pkg: resolved_package_t,
    spec: Optional[object],
) -> None:
    """
    @brief		Draw a radial monolithic capacitor bead package.

    @param canvas	ReportLab canvas.
    @param rect		Target rectangle.
    @param pkg		Resolved package.
    @param spec		Optional capacitor spec.
    @return		None.
    """
    pitch_mm = _DEFAULT_PITCH_MM
    colour_name = _DEFAULT_COLOUR

    override_length_mm: Optional[float] = None
    override_width_mm: Optional[float] = None

    for qualifier in pkg.qualifiers:
        if qualifier.startswith("p"):
            try:
                pitch_mm = float(qualifier[1:])
            except ValueError:
                pass
        elif qualifier.startswith("l"):
            try:
                override_length_mm = float(qualifier[1:])
            except ValueError:
                pass
        elif qualifier.startswith("w"):
            try:
                override_width_mm = float(qualifier[1:])
            except ValueError:
                pass
        elif qualifier in _COLOUR_MAP:
            colour_name = qualifier

    body_length_mm = float(
        override_length_mm
        if override_length_mm is not None
        else pkg.params.get("body_length_mm", _DEFAULT_BODY_LENGTH_MM)
    )
    body_width_mm = float(
        override_width_mm
        if override_width_mm is not None
        else pkg.params.get("body_width_mm", _DEFAULT_BODY_WIDTH_MM)
    )
    lead_d_mm = float(pkg.params.get("lead_diameter_mm", _DEFAULT_LEAD_DIAMETER_MM))

    if body_length_mm <= 0.0 or body_width_mm <= 0.0:
        return

    body_col, ink_col = _COLOUR_MAP.get(
        colour_name,
        _COLOUR_MAP[_DEFAULT_COLOUR],
    )

    body_w, body_h = scale_physical(rect, body_length_mm, body_width_mm, 2.0)

    scale_x = body_w / body_length_mm
    pitch = pitch_mm * scale_x

    lead_w = max(0.8, lead_d_mm * scale_x)

    cx = rect.left + (rect.width * 0.50)
    cy = rect.bottom + (rect.height * 0.66)

    lead_bottom = rect.bottom + (rect.height * 0.08)
    lead_extension = rect.height * 0.04
    lead_end = max(lead_bottom - lead_extension, rect.bottom)

    lx = cx - (pitch / 2.0)
    rx = cx + (pitch / 2.0)

    body_x = cx - (body_w * 0.5)
    body_y = cy - (body_h * 0.5)

    body_r = min(body_w, body_h) * 0.18

    exit_dx = (body_w * 0.5) * 0.55
    l_exit_x = cx - exit_dx
    r_exit_x = cx + exit_dx

    min_vertical_room = rect.height * 0.10

    required_kink_drop = max(
        abs(lx - l_exit_x),
        abs(rx - r_exit_x),
    )

    min_cy_for_kink = (
        lead_bottom + min_vertical_room + required_kink_drop + (body_h * 0.5)
    )

    max_cy = rect.bottom + rect.height - (body_h * 0.10)
    if cy < min_cy_for_kink:
        cy = min(min_cy_for_kink, max_cy)

    body_y = cy - (body_h * 0.5)
    exit_y = body_y

    l_dx = abs(lx - l_exit_x)
    r_dx = abs(rx - r_exit_x)

    l_kink_end_x = lx
    r_kink_end_x = rx

    l_kink_end_y = exit_y - l_dx
    r_kink_end_y = exit_y - r_dx

    canvas.saveState()

    canvas.setStrokeColorRGB(0.80, 0.80, 0.80)
    canvas.setLineWidth(lead_w)

    _draw_kinked_lead(
        canvas,
        x0=l_exit_x,
        y0=exit_y,
        x1=l_kink_end_x,
        y1=l_kink_end_y,
        x2=lx,
        y2=lead_end,
    )

    _draw_kinked_lead(
        canvas,
        x0=r_exit_x,
        y0=exit_y,
        x1=r_kink_end_x,
        y1=r_kink_end_y,
        x2=rx,
        y2=lead_end,
    )

    _draw_kink_sleeve_half(
        canvas,
        x0=l_exit_x,
        y0=exit_y,
        x1=l_kink_end_x,
        y1=l_kink_end_y,
        fill_col=ink_col,
        body_h=body_h,
        lead_w=lead_w,
    )

    _draw_kink_sleeve_half(
        canvas,
        x0=r_exit_x,
        y0=exit_y,
        x1=r_kink_end_x,
        y1=r_kink_end_y,
        fill_col=ink_col,
        body_h=body_h,
        lead_w=lead_w,
    )

    canvas.setFillColor(body_col)
    canvas.setStrokeColor(ink_col)
    canvas.setLineWidth(1.0)
    canvas.roundRect(body_x, body_y, body_w, body_h, body_r, stroke=1, fill=1)

    mark = _build_bead_marking(spec)
    if mark:
        font = "Helvetica-Bold"
        font_size = min(body_h * 0.60, rect.height * 0.15)

        ascent = (pdfmetrics.getAscent(font) * font_size) / 1000.0
        descent = (abs(pdfmetrics.getDescent(font)) * font_size) / 1000.0
        text_w = canvas.stringWidth(mark, font, font_size)

        x0 = cx - (text_w / 2.0)
        y0 = cy - ((ascent - descent) / 2.0)

        canvas.setFillColorRGB(0.3, 0.3, 0.3)
        draw_markup(canvas, x0, y0, mark, font, font_size)

    canvas.restoreState()


def _draw_kinked_lead(
    canvas: Canvas,
    *,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
) -> None:
    """
    @brief		Draw a lead with a single kink using a path.

    @param canvas	ReportLab canvas.
    @param x0		Start x (body exit).
    @param y0		Start y (body exit).
    @param x1		Kink end x.
    @param y1		Kink end y.
    @param x2		Vertical end x.
    @param y2		Vertical end y.
    @return		None.
    """
    path = canvas.beginPath()
    path.moveTo(x0, y0)
    path.lineTo(x1, y1)
    path.lineTo(x2, y2)
    canvas.drawPath(path, stroke=1, fill=0)


def _draw_kink_sleeve_half(
    canvas: Canvas,
    *,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    fill_col: object,
    body_h: float,
    lead_w: float,
) -> None:
    """
    @brief		Draw a sleeve covering the first 50% of the kink segment.

    @param canvas	ReportLab canvas.
    @param x0		Start x of kink (body exit).
    @param y0		Start y of kink (body exit).
    @param x1		End x of kink.
    @param y1		End y of kink.
    @param fill_col	Sleeve colour.
    @param body_h	Body height for scale.
    @param lead_w	Lead width for sleeve width.
    @return		None.
    """
    dx = x1 - x0
    dy = y1 - y0
    seg_len = sqrt((dx * dx) + (dy * dy))
    if seg_len <= 0.0:
        return

    ux = dx / seg_len
    uy = dy / seg_len

    overlap = body_h * 0.12
    sx0 = x0 - (ux * overlap)
    sy0 = y0 - (uy * overlap)

    cover_len = (seg_len * 0.50) + overlap

    ccx = sx0 + (ux * (cover_len * 0.50))
    ccy = sy0 + (uy * (cover_len * 0.50))

    angle_deg = atan2(dy, dx) * 180.0 / 3.14

    w = min(body_h * 1.20, cover_len)
    h = lead_w * 1.25
    r = h * 0.35

    canvas.saveState()
    canvas.translate(ccx, ccy)
    canvas.rotate(angle_deg)
    canvas.setFillColor(fill_col)
    canvas.setStrokeColor(fill_col)
    canvas.setLineWidth(0.6)
    canvas.roundRect(-w * 0.5, -h * 0.5, w, h, r, stroke=1, fill=1)
    canvas.restoreState()


def _build_bead_marking(spec: Optional[object]) -> str:
    """
    @brief	Build printed marking for a bead capacitor.

    @param spec	Capacitor spec object.
    @return	Marking string or empty string.
    """
    if spec is None:
        return ""

    c_value = getattr(spec, "c", None)
    if c_value is None:
        c_value = getattr(spec, "capacitance", None)

    tol = getattr(spec, "tol", None)
    if tol is None:
        tol = getattr(spec, "tolerance", None)

    cv = capacitor_value_t(str(c_value or ""))
    code = cv.get_eia_code()
    if not code:
        return ""

    tol_code = tolerance_to_letter(tol)
    return f"{code}{tol_code}" if tol_code else code
