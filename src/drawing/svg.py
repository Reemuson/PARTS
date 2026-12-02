"""SVG replay for the immutable drawing primitives."""

from base64 import b64encode
from functools import lru_cache
from pathlib import Path
import re
from xml.etree.ElementTree import Element, SubElement, tostring

from reportlab.pdfgen.pdfgeom import bezierArc

from src.core.fonts import (
    FONT_FAMILY,
    FONT_FILENAME,
    REGULAR_FONT,
    REGULAR_FONT_FILENAME,
)
from src.drawing.primitives import (
    arc_to_t,
    circle_t,
    clip_group_t,
    close_path_t,
    curve_to_t,
    ellipse_t,
    line_t,
    line_to_t,
    linear_gradient_t,
    move_to_t,
    path_t,
    polyline_t,
    primitive_t,
    rectangle_t,
    rounded_rectangle_clip_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.drawing.styles import colour_t, fill_t, stroke_t
from src.planning.geometry import point_t, rect_t

_FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
_FONT_FILES = {FONT_FAMILY: FONT_FILENAME, REGULAR_FONT: REGULAR_FONT_FILENAME}
_INVALID_XML_TEXT = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


class svg_text_error_t(ValueError):
    """An annotation contains characters XML 1.0 cannot represent."""


def render_svg(
    primitives: tuple[primitive_t, ...],
    bounds: rect_t,
    width: float,
    height: float,
    unit: str,
) -> str:
    root = Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "width": f"{_number(width)}{unit}",
            "height": f"{_number(height)}{unit}",
            "viewBox": _numbers(bounds.left, -bounds.top, bounds.width, bounds.height),
            "preserveAspectRatio": "xMidYMid meet",
        },
    )
    definitions = SubElement(root, "defs")
    group = SubElement(root, "g", transform="scale(1 -1)")
    fonts: set[str] = set()
    for primitive in primitives:
        _draw(group, definitions, fonts, primitive)
    if fonts:
        SubElement(root, "metadata").text = (_FONT_DIR / "OFL.txt").read_text(
            encoding="utf-8"
        )
        SubElement(definitions, "style").text = "".join(
            _font_css(name) for name in sorted(fonts)
        )
    return tostring(root, encoding="unicode")


def _number(value: float) -> str:
    return format(0.0 if value == 0 else value, ".12g")


def _numbers(*values: float) -> str:
    return " ".join(_number(value) for value in values)


def _point(point: point_t) -> str:
    return _numbers(point.x, point.y)


def _rect(bounds: rect_t) -> dict[str, str]:
    return {
        "x": _number(bounds.left),
        "y": _number(bounds.bottom),
        "width": _number(bounds.width),
        "height": _number(bounds.height),
    }


def _colour(colour: colour_t) -> str:
    values = (colour.red, colour.green, colour.blue)
    return "rgb(" + ",".join(f"{channel * 100:.8g}%" for channel in values) + ")"


def _paint(stroke: stroke_t | None, fill: fill_t | None) -> dict[str, str]:
    result = (
        {"fill": "none"}
        if fill is None
        else {
            "fill": _colour(fill.colour),
            "fill-opacity": _number(fill.colour.alpha),
            "fill-rule": "evenodd",
        }
    )
    if stroke is not None:
        result.update(
            {
                "stroke": _colour(stroke.colour),
                "stroke-opacity": _number(stroke.colour.alpha),
                "stroke-width": _number(stroke.width),
                "stroke-linecap": ("butt", "round", "square")[stroke.line_cap],
                "stroke-linejoin": ("miter", "round", "bevel")[stroke.line_join],
                "stroke-miterlimit": "10",
            }
        )
    return result


def _path(path: path_t) -> str:
    commands: list[str] = []
    for command in path.commands:
        if isinstance(command, move_to_t):
            commands.append("M " + _point(command.point))
        elif isinstance(command, line_to_t):
            commands.append("L " + _point(command.point))
        elif isinstance(command, curve_to_t):
            commands.append(
                "C "
                + " ".join(
                    map(_point, (command.control_1, command.control_2, command.end))
                )
            )
        elif isinstance(command, arc_to_t):
            bounds = command.bounds
            arcs = bezierArc(
                bounds.left,
                bounds.bottom,
                bounds.right,
                bounds.top,
                command.start_angle,
                command.extent,
            )
            if arcs:
                commands.append("L " + _numbers(*arcs[0][:2]))
                commands.extend("C " + _numbers(*arc[2:]) for arc in arcs)
        elif isinstance(command, close_path_t):
            commands.append("Z")
    return " ".join(commands)


@lru_cache(maxsize=2)
def _font_css(name: str) -> str:
    encoded = b64encode((_FONT_DIR / _FONT_FILES[name]).read_bytes()).decode("ascii")
    return f"@font-face{{font-family:{name};src:url(data:font/ttf;base64,{encoded})}}"


def _draw(
    target: Element, definitions: Element, fonts: set[str], item: primitive_t
) -> None:
    if isinstance(item, line_t):
        SubElement(
            target,
            "path",
            _paint(item.stroke, None),
            d=f"M {_point(item.start)} L {_point(item.end)}",
        )
    elif isinstance(item, polyline_t):
        SubElement(
            target,
            "polyline",
            _paint(item.stroke, None),
            points=" ".join(_point(point) for point in item.points),
        )
    elif isinstance(item, (rectangle_t, rounded_rectangle_t)):
        attributes = _rect(item.bounds) | _paint(item.stroke, item.fill)
        if isinstance(item, rounded_rectangle_t):
            attributes["rx"] = _number(item.radius)
        SubElement(target, "rect", attributes)
    elif isinstance(item, circle_t):
        SubElement(
            target,
            "circle",
            _paint(item.stroke, item.fill),
            cx=_number(item.centre.x),
            cy=_number(item.centre.y),
            r=_number(item.radius),
        )
    elif isinstance(item, ellipse_t):
        rx, ry = item.bounds.width / 2, item.bounds.height / 2
        SubElement(
            target,
            "ellipse",
            _paint(item.stroke, item.fill),
            cx=_number(item.bounds.left + rx),
            cy=_number(item.bounds.bottom + ry),
            rx=_number(rx),
            ry=_number(ry),
        )
    elif isinstance(item, path_t):
        SubElement(target, "path", _paint(item.stroke, item.fill), d=_path(item))
    elif isinstance(item, linear_gradient_t):
        identifier = f"parts-gradient-{len(definitions)}"
        gradient = SubElement(
            definitions,
            "linearGradient",
            id=identifier,
            gradientUnits="userSpaceOnUse",
            x1=_number(item.start.x),
            y1=_number(item.start.y),
            x2=_number(item.end.x),
            y2=_number(item.end.y),
        )
        for stop in item.stops:
            SubElement(
                gradient,
                "stop",
                {
                    "offset": _number(stop.position),
                    "stop-color": _colour(stop.colour),
                    "stop-opacity": _number(stop.colour.alpha),
                },
            )
        SubElement(target, "rect", _rect(item.bounds), fill=f"url(#{identifier})")
    elif isinstance(item, clip_group_t):
        identifier = f"parts-clip-{len(definitions)}"
        clip = SubElement(definitions, "clipPath", id=identifier)
        boundary = item.clip
        if isinstance(boundary, rounded_rectangle_clip_t):
            SubElement(
                clip, "rect", _rect(boundary.bounds), rx=_number(boundary.radius)
            )
        else:
            SubElement(clip, "rect", _rect(boundary))
        group = SubElement(target, "g", {"clip-path": f"url(#{identifier})"})
        for child in item.primitives:
            _draw(group, definitions, fonts, child)
    elif isinstance(item, text_run_t):
        if _INVALID_XML_TEXT.search(item.text):
            raise svg_text_error_t("Artwork text contains an invalid XML character")
        fonts.add(item.style.font_name)
        text = SubElement(
            target,
            "text",
            _paint(None, item.style.fill)
            | {
                "x": _number(item.origin.x),
                "y": _number(-item.origin.y),
                "transform": "scale(1 -1)",
                "font-family": item.style.font_name,
                "font-size": _number(item.style.font_size),
                "xml:space": "preserve",
            },
        )
        text.text = item.text
    else:
        raise TypeError(f"unsupported SVG primitive: {type(item)!r}")
