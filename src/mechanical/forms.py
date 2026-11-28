"""Declarative component forms (docs/mechanical-fasteners.md §13).

A form is what a screw *is*, independent of any product standard: head shape,
drive, length convention, thread-coverage rule, the dimension overrides that
apply to it, and drawing-only proportions used when no printable value exists.
A product standard selects a form and supplies dimensional rows; a generic
non-standard component uses the form alone.

Forms share geometry foundations: the two hexagon-head forms share one head,
and the two button forms share one dome.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping


class length_convention_t(Enum):
    UNDER_HEAD = "under_head"  # bearing face to tip
    OVERALL = "overall"  # top of head to tip (countersunk)


class head_shape_t(Enum):
    CYLINDRICAL = "cylindrical"
    BUTTON = "button"
    FLANGED_BUTTON = "flanged_button"
    COUNTERSUNK = "countersunk"
    HEXAGON = "hexagon"


class drive_t(Enum):
    NONE = "none"
    HEX_SOCKET = "hex_socket"


class coverage_rule_t(Enum):
    """What the form's own definition says about thread coverage."""

    ANY = "any"
    FULL = "full"  # e.g. hexagon head screw, threaded to the head
    PARTIAL = "partial"  # e.g. hexagon head bolt, with a plain shank


# Dimension override names (schema ``spec.dimensions``) by head shape.
_SOCKET = ("socket_size", "socket_depth")
_HEAD = ("head_diameter", "head_height")


@dataclass(frozen=True, slots=True)
class component_form_t:
    subtype: str
    designation: str
    head: head_shape_t
    drive: drive_t
    length_convention: length_convention_t
    coverage: coverage_rule_t
    overrides: frozenset[str]
    # Drawing-only proportions of the nominal diameter d, never printed.
    illustrative: Mapping[str, float]


def _form(
    subtype: str,
    designation: str,
    head: head_shape_t,
    drive: drive_t,
    convention: length_convention_t,
    coverage: coverage_rule_t,
    overrides: tuple[str, ...],
    **illustrative: float,
) -> component_form_t:
    return component_form_t(
        subtype,
        designation,
        head,
        drive,
        convention,
        coverage,
        frozenset(overrides),
        MappingProxyType(illustrative),
    )


SOCKET_CAP_SCREW = _form(
    "socket_cap_screw",
    "Socket Head Cap Screw",
    head_shape_t.CYLINDRICAL,
    drive_t.HEX_SOCKET,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.ANY,
    _HEAD + _SOCKET,
    head_diameter=1.5,
    head_height=1.0,
    socket_size=0.8,
    socket_depth=0.5,
)
BUTTON_HEAD_SCREW = _form(
    "button_head_screw",
    "Button Head Socket Screw",
    head_shape_t.BUTTON,
    drive_t.HEX_SOCKET,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.ANY,
    _HEAD + _SOCKET,
    head_diameter=1.8,
    head_height=0.55,
    socket_size=0.6,
    socket_depth=0.33,
)
FLANGED_BUTTON_HEAD_SCREW = _form(
    "flanged_button_head_screw",
    "Flanged Button Head Socket Screw",
    head_shape_t.FLANGED_BUTTON,
    drive_t.HEX_SOCKET,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.ANY,
    _HEAD + _SOCKET + ("flange_diameter", "flange_thickness"),
    head_diameter=1.8,
    head_height=0.55,
    socket_size=0.6,
    socket_depth=0.33,
    flange_diameter=2.2,
    flange_thickness=0.2,
)
COUNTERSUNK_SCREW = _form(
    "countersunk_screw",
    "Countersunk Head Socket Screw",
    head_shape_t.COUNTERSUNK,
    drive_t.HEX_SOCKET,
    length_convention_t.OVERALL,
    coverage_rule_t.ANY,
    _HEAD + _SOCKET,
    head_diameter=2.2,
    head_height=0.6,
    socket_size=0.6,
    socket_depth=0.35,
)
HEX_BOLT = _form(
    "hex_bolt",
    "Hex Head Bolt",
    head_shape_t.HEXAGON,
    drive_t.NONE,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.PARTIAL,
    ("across_flats", "head_height"),
    across_flats=1.6,
    head_height=0.65,
)
HEX_SCREW = _form(
    "hex_screw",
    "Hex Head Screw",
    head_shape_t.HEXAGON,
    drive_t.NONE,
    length_convention_t.UNDER_HEAD,
    coverage_rule_t.FULL,
    ("across_flats", "head_height"),
    across_flats=1.6,
    head_height=0.65,
)

FORMS: Mapping[str, component_form_t] = MappingProxyType(
    {
        form.subtype: form
        for form in (
            SOCKET_CAP_SCREW,
            BUTTON_HEAD_SCREW,
            FLANGED_BUTTON_HEAD_SCREW,
            COUNTERSUNK_SCREW,
            HEX_BOLT,
            HEX_SCREW,
        )
    }
)
