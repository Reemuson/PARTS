"""Standard bases and validated custom base definitions, seen from below.

Positions are stored relative to the outline half-size, with the key at the
bottom. A base whose drawing gives no dimensions is ``schematic`` and its label
says so.
"""

from __future__ import annotations

from dataclasses import replace
from math import asin, cos, degrees, hypot, inf, isfinite, radians, sin
from typing import Any, Mapping, NoReturn, Sequence

from src.core.terminal_map import external_kind_t, external_terminal_t, outline_t
from src.families.vacuum_tube.models import (
    base_key_t,
    base_pin_t,
    numbering_basis_t,
    pin_position_t,
    termination_t,
    tube_base_t,
)

CIRCLE_POSITIONS = (3, 40)
XY_PINS = (2, 40)
MAXIMUM_TOP_CAPS = 8
MAXIMUM_DESIGNATION = 60
PIN_RADIUS = 0.66  # pin circle radius relative to the outline
MINIMUM_PIN_DISTANCE = 0.1  # of the outline half-size
_FULL_TURN = 360.0


def _angle_position(clockwise_degrees: float) -> tuple[float, float]:
    """Point on the pin circle, measured clockwise from the bottom."""
    angle = radians(270.0 - clockwise_degrees)
    return PIN_RADIUS * cos(angle), PIN_RADIUS * sin(angle)


def _circle(
    designation: str,
    identifiers: Sequence[str | None],
    key: base_key_t,
    first_angle: float,
    *,
    clockwise: bool = True,
    pin_circle_mm: float | None = None,
    termination: termination_t = termination_t.PINS,
) -> tube_base_t:
    step = _FULL_TURN / len(identifiers) * (1.0 if clockwise else -1.0)
    pins = tuple(
        base_pin_t(name, *_angle_position(first_angle + step * index))
        for index, name in enumerate(identifiers)
        if name is not None
    )
    return tube_base_t(
        designation,
        pins,
        pin_position_t.SCHEMATIC
        if pin_circle_mm is None
        else pin_position_t.DIMENSIONED,
        key,
        termination,
        pin_circle_mm=pin_circle_mm,
    )


def _at_angles(
    designation: str,
    angles: Sequence[float],
    key: base_key_t,
    pin_circle_mm: float,
    *,
    end_size: float = 1.0,
) -> tube_base_t:
    """Pins numbered from 1 at the stated angles; ``end_size`` is first and last."""
    ends = (1, len(angles))
    pins = tuple(
        base_pin_t(
            str(number), *_angle_position(angle), end_size if number in ends else 1.0
        )
        for number, angle in enumerate(angles, 1)
    )
    return tube_base_t(
        designation,
        pins,
        pin_position_t.DIMENSIONED,
        key,
        pin_circle_mm=pin_circle_mm,
    )


def _top_cap(name: str, requires: str | None = None) -> external_terminal_t:
    return external_terminal_t(name, external_kind_t.TOP_CAP, "top cap", requires)


# A tube on a standard base may have these; its pinout takes one by naming it.
_OPTIONAL_TOP_CAPS = (_top_cap("cap"), _top_cap("cap2", requires="cap"))


def _numbered(count: int, *, gap: bool = False) -> tuple[str | None, ...]:
    return (*(str(n + 1) for n in range(count)), *((None,) if gap else ()))


# UX4, UX6 and UX7 have two larger pins: 0.156 in against 0.125 in for the others.
_LARGE_PIN = 0.156 / 0.125
# B7G, B9A and octal pins are numbered clockwise from the gap or key, seen from
# below, by convention; Magnoval, Decal, E8-10, Rimlock, Neo Eightar and Duodecal
# are numbered in the same way.
# For B13B, UX4, UX5, UX6, UX7 and Duodecar that order is read from sheets that
# do not state their view, so it is an inference.
# The UX4 gauge spaces the larger pins 1 and 4 by 0.468 in and pins 2 and 3 by
# 0.437 in on a 0.640 in circle: about 47 and 43 degrees either side of the axis.
_UX4_LARGE = degrees(asin(0.468 / 0.640))
_UX4_SMALL = degrees(asin(0.437 / 0.640))
_STANDARD_PINS: dict[str, tube_base_t] = {
    "B7G": _circle(
        "B7G", _numbered(7, gap=True), base_key_t.GAP, 45.0, pin_circle_mm=9.53
    ),
    "B9A": _circle(
        "B9A", _numbered(9, gap=True), base_key_t.GAP, 36.0, pin_circle_mm=11.89
    ),
    "OCTAL": _circle(
        "Octal", _numbered(8), base_key_t.SPIGOT, 22.5, pin_circle_mm=17.45
    ),
    # A nib on the side of the envelope, between pins 8 and 1, turns the tube.
    "B8A": _circle("Rimlock", _numbered(8), base_key_t.NIB, 22.5, pin_circle_mm=11.5),
    "NEO-EIGHTAR": _circle(
        "Neo Eightar", _numbered(8), base_key_t.SPIGOT, 22.5, pin_circle_mm=15.24
    ),
    "DUODECAL": _circle(
        "Duodecal", _numbered(12), base_key_t.SPIGOT, 15.0, pin_circle_mm=27.0
    ),
    "B13B": replace(
        _circle(
            "B13B",
            _numbered(13, gap=True),
            base_key_t.GAP,
            _FULL_TURN / 14.0,
            pin_circle_mm=16.65,
        ),
        numbering=numbering_basis_t.INFERRED,
    ),
    "UX4": replace(
        _at_angles(
            "UX4",
            (_UX4_LARGE, 180.0 - _UX4_SMALL, 180.0 + _UX4_SMALL, 360.0 - _UX4_LARGE),
            base_key_t.NONE,
            16.26,
            end_size=_LARGE_PIN,
        ),
        numbering=numbering_basis_t.INFERRED,
    ),
    # Twelve places of 30 degrees; the small 5-pin base uses five of them.
    "UX5": replace(
        _circle(
            "UX5",
            ("1", None, "2", None, None, "3", None, None, "4", None, "5", None),
            base_key_t.NONE,
            30.0,
            pin_circle_mm=19.05,
        ),
        numbering=numbering_basis_t.INFERRED,
    ),
    "UX6": replace(
        _at_angles(
            "UX6", range(30, 360, 60), base_key_t.NONE, 19.05, end_size=_LARGE_PIN
        ),
        numbering=numbering_basis_t.INFERRED,
    ),
    "UX7": replace(
        _at_angles(
            "UX7",
            (26, 78, 129, 180, 231, 282, 334),
            base_key_t.NONE,
            19.05,
            end_size=_LARGE_PIN,
        ),
        numbering=numbering_basis_t.INFERRED,
    ),
    "MAGNOVAL": _circle(
        "Magnoval",
        _numbered(9, gap=True),
        base_key_t.GAP,
        36.0,
        pin_circle_mm=17.45,
    ),
    # Steps of 34 degrees, which leaves 54 degrees at the gap.
    "DECAL": _at_angles("Decal", range(27, 334, 34), base_key_t.GAP, 11.89),
    "DUODECAR": replace(
        _circle(
            "Duodecar",
            _numbered(12, gap=True),
            base_key_t.GAP,
            _FULL_TURN / 13.0,
            pin_circle_mm=19.05,
        ),
        numbering=numbering_basis_t.INFERRED,
    ),
    "E8-10": _circle(
        "E8-10",
        _numbered(8, gap=True),
        base_key_t.GAP,
        40.0,
        pin_circle_mm=5.97,
        termination=termination_t.FLYING_LEADS,
    ),
}
STANDARD_BASES: dict[str, tube_base_t] = {
    name: replace(base, optional_external=_OPTIONAL_TOP_CAPS)
    for name, base in _STANDARD_PINS.items()
}
# Added after 0.6.0, when a job could already have a base of its own by this name.
# That base is kept. Add the name of every later standard base here.
ADDED_BASES = frozenset(("B8A", "NEO-EIGHTAR", "DUODECAL"))


def _fail(case: str, message: str) -> NoReturn:
    raise ValueError(f"{case}: {message}")


def decode_base_definition(raw: Mapping[str, Any]) -> tube_base_t:
    """Validate one custom base. Each invalid case has its own name."""
    if raw.get("view") != "bottom":
        _fail("view-not-bottom", "state view 'bottom'; other views are not accepted")
    if len(raw.get("designation", "")) > MAXIMUM_DESIGNATION:
        _fail("designation-too-long", f"at most {MAXIMUM_DESIGNATION} characters")
    termination = _choice(raw, "termination", termination_t, termination_t.PINS)
    top_caps = tuple(raw.get("top_caps", ()))
    if len(top_caps) > MAXIMUM_TOP_CAPS:
        _fail("top-cap-count", f"at most {MAXIMUM_TOP_CAPS} top caps")
    layout = raw.get("layout")
    if layout == "circle":
        base = _decode_circle(raw, termination)
    elif layout == "xy":
        base = _decode_xy(raw, termination)
    else:
        _fail("unknown-layout", "layout must be 'circle' or 'xy'")
    names = [*(pin.terminal for pin in base.pins), *top_caps]
    for name in names:
        if names.count(name) > 1:
            _fail("duplicate-pin", f"pin {name!r} is defined twice")
    default = numbering_basis_t.NOT_STATED
    basis = _choice(raw, "numbering_basis", numbering_basis_t, default)
    external = tuple(_top_cap(name) for name in top_caps)
    return replace(base, numbering=basis, external=external)


def _choice(raw: Mapping[str, Any], field: str, kind: Any, default: Any) -> Any:
    try:
        return kind(raw[field]) if field in raw else default
    except ValueError:
        values = ", ".join(repr(item.value) for item in kind)
        _fail(f"unknown-{field}", f"{field} must be one of {values}")


def _positions(raw: Mapping[str, Any]) -> pin_position_t:
    if "positions_from" not in raw:
        _fail("positions-not-stated", "positions_from must be 'mm' or 'schematic'")
    return _choice(raw, "positions_from", pin_position_t, None)


def _reject_fields(raw: Mapping[str, Any], layout: str, *fields: str) -> None:
    for field in fields:
        if field in raw:
            _fail("field-not-used", f"{field} does not apply to a {layout} layout")


def _number(value: int | float, case: str, field: str) -> float:
    """A finite float; a large JSON integer can be too big for one."""
    try:
        number = float(value)
    except OverflowError:
        number = inf
    if not isfinite(number):
        _fail(case, f"{field} is too large")
    return number


def _positive(raw: Mapping[str, Any], field: str) -> float:
    if raw.get(field) is None:
        _fail("dimension-missing", f"{field} is required with positions_from 'mm'")
    value = _number(raw[field], "dimension-too-large", field)
    if value <= 0:
        _fail("dimension-not-positive", f"{field} must be greater than zero")
    return value


def _decode_circle(raw: Mapping[str, Any], termination: termination_t) -> tube_base_t:
    _reject_fields(raw, "circle", "pins", "outline", "width_mm", "height_mm")
    count = raw.get("position_count")
    low, high = CIRCLE_POSITIONS
    if not isinstance(count, int) or not low <= count <= high:
        _fail(
            "position-count",
            f"position_count must be a whole number from {low} to {high}, "
            "without a decimal point",
        )
    if raw.get("numbering") not in ("clockwise", "anticlockwise"):
        _fail("numbering-not-stated", "numbering must be clockwise or anticlockwise")
    clockwise = raw["numbering"] == "clockwise"
    key = _choice(raw, "key", base_key_t, base_key_t.NONE)
    is_gap = key is base_key_t.GAP
    identifiers = tuple(raw.get("pin_ids", _numbered(count - is_gap, gap=is_gap)))
    if len(identifiers) != count:
        _fail("pin-ids-count", f"pin_ids needs {count} entries, null for an empty one")
    if all(name is None for name in identifiers):
        _fail("no-pins", "at least one position must have a pin")
    step = _FULL_TURN / count
    default = step if is_gap else step / 2.0
    first = _number(
        raw.get("first_pin_angle_deg", default if clockwise else -default),
        "first-pin-angle",
        "first_pin_angle_deg",
    )
    if not -_FULL_TURN <= first <= _FULL_TURN:
        _fail("first-pin-angle", "first_pin_angle_deg must be within one turn")
    diameter = None
    if _positions(raw) is pin_position_t.DIMENSIONED:
        diameter = _positive(raw, "pin_circle_mm")
    elif "pin_circle_mm" in raw:
        _fail("schematic-with-dimension", "a schematic base cannot state dimensions")
    return _circle(
        raw["designation"],
        identifiers,
        key,
        first,
        clockwise=clockwise,
        pin_circle_mm=diameter,
        termination=termination,
    )


def _decode_xy(raw: Mapping[str, Any], termination: termination_t) -> tube_base_t:
    _reject_fields(
        raw,
        "xy",
        "position_count",
        "numbering",
        "pin_ids",
        "first_pin_angle_deg",
        "pin_circle_mm",
    )
    outline = _choice(raw, "outline", outline_t, outline_t.CIRCLE)
    positions = _positions(raw)
    if positions is pin_position_t.DIMENSIONED:
        width, height = _positive(raw, "width_mm"), _positive(raw, "height_mm")
    else:
        if "width_mm" in raw or "height_mm" in raw:
            _fail("schematic-with-dimension", "schematic pins use -1 to 1 coordinates")
        width = height = 2.0
    if outline is outline_t.CIRCLE and width != height:
        _fail("outline-not-round", "a circle needs equal width_mm and height_mm")
    pins = raw.get("pins", ())
    low, high = XY_PINS
    if not low <= len(pins) <= high:
        _fail("pin-count", f"pins must have {low} to {high} entries")
    half = max(width, height) / 2.0
    result: list[base_pin_t] = []
    for pin in pins:
        x, y, size = (
            _number(pin.get(name, 1.0), "pin-value", f"pin {pin['id']!r} {name}")
            for name in ("x", "y", "size")
        )
        if not 0.5 <= size <= 2:
            _fail("pin-value", f"pin {pin['id']!r} needs a size of 0.5 to 2")
        inside = (
            hypot(x, y) < width / 2.0
            if outline is outline_t.CIRCLE
            else abs(x) < width / 2.0 and abs(y) < height / 2.0
        )
        if not inside:
            _fail("pin-outside-outline", f"pin {pin['id']!r} is outside the outline")
        placed = base_pin_t(pin["id"], x / half, y / half, size)
        for other in result:
            if hypot(placed.x - other.x, placed.y - other.y) < MINIMUM_PIN_DISTANCE:
                _fail(
                    "coincident-pins",
                    f"pins {other.terminal!r} and {placed.terminal!r} coincide",
                )
        result.append(placed)
    return tube_base_t(
        raw["designation"],
        tuple(result),
        positions,
        _choice(raw, "key", base_key_t, base_key_t.NONE),
        termination,
        outline,
        width / height,
        radial=False,
    )
