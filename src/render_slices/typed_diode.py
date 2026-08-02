"""The isolated, renderer-complete typed diode proof slice.

This module deliberately covers one established fixture only.  It is not part
of the default command-line rendering route.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from reportlab.lib.colors import black
from reportlab.lib.units import inch
from reportlab.pdfgen.canvas import Canvas

from src.config.models import diode_label_t, quantity_t
from src.core.drawing_utils import draw_cathode_bar, tri_path
from src.core.errors import render_error_t
from src.core.geometry import rect_centre_scale, scale_physical, simple_rect
from src.core.markup import draw_markup
from src.layout.label_layout import compute_label_layout
from src.layout.paper_layouts import paper_config_t


@dataclass(frozen=True)
class validated_rect_t:
    left: float
    bottom: float
    width: float
    height: float

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise render_error_t(
                "Invalid drawing region", detail="rectangle dimensions must be positive"
            )

    def simple(self) -> simple_rect:
        return simple_rect(self.left, self.bottom, self.width, self.height)


@dataclass(frozen=True)
class typed_axial_package_t:
    canonical_id: str
    body_length_mm: float
    body_diameter_mm: float
    material: str
    mount_style: str


@dataclass(frozen=True)
class typed_diode_symbol_t:
    symbol_id: str
    variant: str


@dataclass(frozen=True)
class text_instruction_t:
    text: str
    x: float
    baseline: float
    font_size: float
    role: str


@dataclass(frozen=True)
class divider_instruction_t:
    x1: float
    x2: float
    y: float
    line_width: float


@dataclass(frozen=True)
class typed_diode_plan_t:
    position: int
    row: int
    column: int
    cell: validated_rect_t
    text: tuple[text_instruction_t, ...]
    divider: divider_instruction_t
    symbol_rect: validated_rect_t
    package_rect: validated_rect_t
    symbol: typed_diode_symbol_t
    package: typed_axial_package_t
    symbol_drawer: Callable[[Canvas, validated_rect_t, typed_diode_symbol_t], None]
    package_drawer: Callable[[Canvas, validated_rect_t, typed_axial_package_t], None]


def present_typed_diode(label: diode_label_t) -> tuple[str, str, tuple[str, ...]]:
    """Produce the established UF4003-style visible strings."""
    if label.part_number != "UF4003" or label.subtype != "fast_recovery":
        raise render_error_t("Unsupported proof-slice diode", detail=label.part_number)
    values = label.spec.values
    lines: list[str] = []
    captions = (
        ("reverse_voltage", "V_R"),
        ("forward_current", "I_F"),
        ("forward_voltage", "V_F"),
        ("reverse_recovery_time", "T_rr"),
        ("zener_voltage", "V_Z"),
        ("zener_test_current", "I_ZT"),
        ("power_dissipation", "P_D"),
        ("breakdown_voltage", "V_BR"),
        ("stand_off_voltage", "V_WM"),
        ("clamp_voltage", "V_C"),
        ("peak_current", "I_pk"),
        ("peak_power", "P_pk"),
        ("luminous_intensity", "I_V"),
        ("wavelength", "λ"),
        ("viewing_angle", "θ"),
    )
    for field, caption in captions:
        value = values.get(field)
        if value is not None:
            lines.append(f"{caption} = {_quantity_text(value)}")
    if len(lines) > 6:
        raise render_error_t("Too many specification lines", detail="maximum is 6")
    return (
        label.part_number,
        label.package.printable_id if label.package else "",
        tuple(lines),
    )


def _quantity_text(value: object) -> str:
    if not isinstance(value, quantity_t):
        raise render_error_t("Invalid diode quantity", detail="typed quantity required")
    return f"{value.magnitude:f} {value.unit}"


def _cell(layout: paper_config_t, row: int, column: int) -> validated_rect_t:
    return validated_rect_t(
        float(layout.left_margin) + float(layout.horizontal_stride) * column,
        float(layout.pagesize[1])
        - (
            float(layout.sticker_height)
            + float(layout.top_margin)
            + float(layout.vertical_stride) * row
        ),
        float(layout.sticker_width),
        float(layout.sticker_height),
    )


def build_typed_diode_plan(
    label: diode_label_t, layout: paper_config_t, position: int = 0
) -> typed_diode_plan_t:
    """Resolve all draw-time decisions for the selected diode fixture."""
    title, package_text, lines = present_typed_diode(label)
    row = position // int(layout.num_stickers_horizontal)
    column = position % int(layout.num_stickers_horizontal)
    cell = _cell(layout, row, column)

    # These are the established diode renderer's two margin applications.
    outer = simple_rect(
        cell.left + 0.05 * inch, cell.bottom, cell.width - 0.10 * inch, cell.height
    )
    info = compute_label_layout(outer, symbol_fraction=0.33)
    text_rect = info.text
    symbol_rect = info.symbol
    big_symbol = validated_rect_t(
        symbol_rect.left,
        symbol_rect.bottom + symbol_rect.height * 0.40,
        symbol_rect.width,
        symbol_rect.height * 0.60,
    )
    package_rect = validated_rect_t(
        symbol_rect.left + symbol_rect.width * 0.05,
        symbol_rect.bottom + symbol_rect.height * 0.05,
        symbol_rect.width * 0.90,
        symbol_rect.height * 0.32,
    )

    title_fs = 0.125 * inch
    package_fs = 0.075 * inch
    spec_fs = 0.075 * inch
    total_h = title_fs * 1.1 + package_fs * 1.1 + len(lines) * spec_fs * 1.5
    cursor_y = text_rect.bottom + (text_rect.height + total_h) / 2.0
    cursor_x = text_rect.left
    text: list[text_instruction_t] = [
        text_instruction_t(title, cursor_x, cursor_y - title_fs, title_fs, "title")
    ]
    cursor_y -= title_fs * 1.4
    text.append(
        text_instruction_t(
            package_text, cursor_x, cursor_y - package_fs, package_fs, "package"
        )
    )
    cursor_y -= package_fs * 1.5
    divider = divider_instruction_t(
        cursor_x, cursor_x + text_rect.width * 0.75, cursor_y, 0.6
    )
    cursor_y -= spec_fs * 1.2
    for line in lines:
        text.append(
            text_instruction_t(line, cursor_x, cursor_y, spec_fs, "specification")
        )
        cursor_y -= spec_fs * 1.25

    if label.package is None or label.package.canonical_id != "DO-204-AL":
        raise render_error_t(
            "Unsupported proof-slice package", detail="DO-204-AL required"
        )
    package = typed_axial_package_t("DO-204-AL", 4.7, 2.7, "epoxy", "tht")
    symbol = typed_diode_symbol_t("diode.fast_recovery", "standard")
    return typed_diode_plan_t(
        position,
        row,
        column,
        cell,
        tuple(text),
        divider,
        big_symbol,
        package_rect,
        symbol,
        package,
        draw_typed_diode_symbol,
        draw_typed_axial_package,
    )


def draw_typed_diode(
    canvas: Canvas, plan: typed_diode_plan_t, font_family: str
) -> None:
    """Draw only the renderer-complete plan."""
    canvas.saveState()
    try:
        path = canvas.beginPath()
        path.rect(plan.cell.left, plan.cell.bottom, plan.cell.width, plan.cell.height)
        canvas.clipPath(path, stroke=0, fill=0)
        plan.symbol_drawer(canvas, plan.symbol_rect, plan.symbol)
        plan.package_drawer(canvas, plan.package_rect, plan.package)
        for item in plan.text:
            canvas.setFont(font_family, item.font_size)
            if item.role == "specification":
                draw_markup(
                    canvas,
                    item.x,
                    item.baseline,
                    item.text,
                    font_family,
                    item.font_size,
                )
            else:
                canvas.drawString(item.x, item.baseline, item.text)
        canvas.setLineWidth(plan.divider.line_width)
        canvas.line(plan.divider.x1, plan.divider.y, plan.divider.x2, plan.divider.y)
    finally:
        canvas.restoreState()


def draw_typed_diode_symbol(
    canvas: Canvas, rect: validated_rect_t, symbol: typed_diode_symbol_t
) -> None:
    if symbol.symbol_id != "diode.fast_recovery" or symbol.variant != "standard":
        raise render_error_t("Unsupported typed diode symbol", detail=symbol.symbol_id)
    raw = rect.simple()
    cx, cy, s = rect_centre_scale(raw)
    lead = 2.5 * s
    canvas.setLineWidth(1.4)
    canvas.setStrokeColor(black)
    canvas.line(cx - lead, cy, cx - s, cy)
    canvas.line(cx + s, cy, cx + lead, cy)
    canvas.setLineCap(0)
    canvas.setLineJoin(0)
    tri = tri_path(canvas, cx, cy, s, False)
    canvas.drawPath(tri, stroke=0, fill=1)
    draw_cathode_bar(canvas, cx, cy, s, False)


def draw_typed_axial_package(
    canvas: Canvas, rect: validated_rect_t, package: typed_axial_package_t
) -> None:
    if package.canonical_id != "DO-204-AL" or package.mount_style != "tht":
        raise render_error_t(
            "Unsupported typed axial package", detail=package.canonical_id
        )
    raw = rect.simple()
    body_w, body_h = scale_physical(
        raw, package.body_length_mm, package.body_diameter_mm, 2.0
    )
    cx = raw.left + raw.width * 0.5
    cy = raw.bottom + raw.height * 0.5
    body_x = cx - body_w * 0.5
    body_y = cy - body_h * 0.5
    lead_len = raw.width * 0.18
    canvas.setStrokeColor(black)
    canvas.setLineWidth(1.0)
    canvas.line(cx - body_w * 0.5 - lead_len, cy, cx - body_w * 0.5, cy)
    canvas.line(cx + body_w * 0.5, cy, cx + body_w * 0.5 + lead_len, cy)
    top_col = (0.45, 0.45, 0.45)
    mid_col = (0.30, 0.30, 0.30)
    bot_col = (0.06, 0.06, 0.06)
    canvas.saveState()
    path = canvas.beginPath()
    path.rect(body_x, body_y + body_h * 0.5, body_w, body_h * 0.5)
    canvas.clipPath(path, stroke=0)
    canvas.linearGradient(
        body_x + body_w * 0.5,
        body_y + body_h,
        body_x + body_w * 0.5,
        body_y + body_h * 0.5,
        (top_col, mid_col),
    )
    canvas.restoreState()
    canvas.saveState()
    path = canvas.beginPath()
    path.rect(body_x, body_y, body_w, body_h * 0.5)
    canvas.clipPath(path, stroke=0)
    canvas.linearGradient(
        body_x + body_w * 0.5,
        body_y + body_h * 0.5,
        body_x + body_w * 0.5,
        body_y,
        (mid_col, bot_col),
    )
    canvas.restoreState()
    band_w = body_w * 0.16
    canvas.setFillColorRGB(0.75, 0.75, 0.75)
    canvas.rect(body_x + body_w - band_w, body_y, band_w, body_h, fill=1, stroke=0)
    fs = raw.height * 0.25
    canvas.setFillColor(black)
    canvas.setFont("Helvetica", fs)
    for text, x in (
        ("A", body_x - raw.width * 0.18 * 0.5),
        ("K", body_x + body_w + raw.width * 0.18 * 0.5),
    ):
        width = canvas.stringWidth(text, "Helvetica", fs)
        canvas.drawString(x - width * 0.5, cy + fs * 0.35, text)
    canvas.setFillColor(black)
    canvas.setStrokeColor(black)
