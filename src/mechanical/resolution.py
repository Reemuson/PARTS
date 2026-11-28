"""Dimensional resolution with provenance (docs/mechanical-fasteners.md §5.3).

Order per dimension: explicit override, selected standard (or its verified
equivalent), calculation, illustrative proportion. Only explicit,
standard-derived and calculated values may be printed; a value calculated
from an illustrative input stays illustrative.

Each resolved dimension keeps its source references and meaning. A calculated
value takes the weakest provenance of its inputs and the union of their
sources, so an illustrative input never yields a printable result.

Contradictions of verified standard limits (maximum, minimum, permitted
thread series) are rejected. Nominal and reference values are not limits.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, fields
from decimal import Decimal
from enum import Enum
from typing import Callable

from src.mechanical.sources import dimension_meaning_t, dimensional_source_t
from src.mechanical.forms import (
    component_form_t,
    coverage_rule_t,
    drive_t,
    head_shape_t,
    length_convention_t,
)
from src.mechanical.standards import (
    dimension_row_t,
    product_standard_t,
    standard_dimension_t,
)
from src.mechanical.threads import (
    THREAD_SOURCE,
    thread_designation_t,
    thread_geometry,
    thread_role_t,
)


class provenance_t(Enum):
    EXPLICIT = "explicit"
    STANDARD_DERIVED = "standard_derived"
    CALCULATED = "calculated"
    ILLUSTRATIVE = "illustrative"
    UNKNOWN = "unknown"


PRINTABLE = frozenset(
    {provenance_t.EXPLICIT, provenance_t.STANDARD_DERIVED, provenance_t.CALCULATED}
)


class thread_coverage_t(Enum):
    FULL = "full"
    PARTIAL = "partial"
    UNSPECIFIED = "unspecified"


@dataclass(frozen=True, slots=True)
class resolved_dimension_t:
    """A value with its provenance, meaning, source references and basis.

    ``sources`` are the references the value derives from, kept even when the
    value is illustrative (a drawing guess seeded from a reference value).
    ``basis`` names a calculation in words.
    """

    value_mm: float
    provenance: provenance_t
    meaning: dimension_meaning_t | None = None
    sources: tuple[dimensional_source_t, ...] = ()
    basis: str | None = None

    @property
    def printable(self) -> bool:
        return self.provenance in PRINTABLE


def calculated_dimension(
    value_mm: float,
    meaning: dimension_meaning_t | None,
    basis: str,
    *inputs: resolved_dimension_t,
) -> resolved_dimension_t:
    """A derived value: weakest input provenance, union of input sources."""
    provenance = provenance_t.CALCULATED
    for item in inputs:
        if item.provenance is provenance_t.UNKNOWN:
            provenance = provenance_t.UNKNOWN
        elif (
            item.provenance is provenance_t.ILLUSTRATIVE
            and provenance is not provenance_t.UNKNOWN
        ):
            provenance = provenance_t.ILLUSTRATIVE
    sources = tuple(dict.fromkeys(src for item in inputs for src in item.sources))
    return resolved_dimension_t(value_mm, provenance, meaning, sources, basis)


@dataclass(frozen=True, slots=True)
class dimension_overrides_t:
    """Explicit job dimensions; each applies only to forms that have it."""

    head_diameter: Decimal | None = None
    head_height: Decimal | None = None
    socket_size: Decimal | None = None
    socket_depth: Decimal | None = None
    flange_diameter: Decimal | None = None
    flange_thickness: Decimal | None = None
    across_flats: Decimal | None = None

    def given(self) -> tuple[str, ...]:
        return tuple(
            item.name for item in fields(self) if getattr(self, item.name) is not None
        )


@dataclass(frozen=True, slots=True)
class screw_request_t:
    form: component_form_t
    thread: thread_designation_t
    length: Decimal
    standard: product_standard_t | None = None
    coverage: thread_coverage_t = thread_coverage_t.UNSPECIFIED
    thread_length: Decimal | None = None
    overrides: dimension_overrides_t = dimension_overrides_t()


@dataclass(frozen=True, slots=True)
class head_geometry_t:
    """Resolved head. Fields a head shape does not have are ``None``.

    ``diameter`` is dk (cylindrical and button diameter, countersunk top
    diameter). A hexagon head has ``across_flats`` s and the calculated
    regular-hexagon ``across_corners`` 2s/sqrt(3) instead.
    """

    shape: head_shape_t
    height: resolved_dimension_t  # k
    diameter: resolved_dimension_t | None = None
    flange_diameter: resolved_dimension_t | None = None  # dc
    flange_thickness: resolved_dimension_t | None = None  # c
    across_flats: resolved_dimension_t | None = None
    across_corners: resolved_dimension_t | None = None

    @property
    def envelope_diameter_mm(self) -> float:
        """Largest diameter across the axis: the side-profile height."""
        return max(
            item.value_mm
            for item in (self.diameter, self.flange_diameter, self.across_corners)
            if item is not None
        )


@dataclass(frozen=True, slots=True)
class drive_geometry_t:
    kind: drive_t
    size: resolved_dimension_t  # s, across flats
    depth: resolved_dimension_t  # t

    @property
    def corner_diameter_mm(self) -> float:
        return hexagon_corner_diameter(self.size.value_mm)


@dataclass(frozen=True, slots=True)
class screw_geometry_t:
    """The single resolved geometry of one decoded screw or bolt.

    ``standard`` is the one authoritative selected identity (with its
    equivalence record); ``profile_id`` names the geometry profile it
    resolved to, which equivalent standards share. ``length`` is the nominal
    length l under ``length_convention``; ``shank_length_mm`` is always the
    under-head part (l, or l - k for a countersunk head).
    """

    form: component_form_t
    thread: thread_designation_t
    standard: product_standard_t | None
    major_diameter: resolved_dimension_t
    external_minor_diameter: resolved_dimension_t  # d3, design profile
    pitch: resolved_dimension_t
    length: resolved_dimension_t
    length_convention: length_convention_t
    head: head_geometry_t
    drive: drive_geometry_t | None
    threaded_length: resolved_dimension_t
    coverage: thread_coverage_t

    @property
    def profile_id(self) -> str | None:
        return None if self.standard is None else self.standard.profile.profile_id

    @property
    def shank_length_mm(self) -> float:
        length = self.length.value_mm
        if self.length_convention is length_convention_t.OVERALL:
            return length - self.head.height.value_mm
        return length

    @property
    def overall_length_mm(self) -> float:
        """Drawn length from the top of the head to the tip."""
        return self.shank_length_mm + self.head.height.value_mm


# Drawing-only fit ratios (never printed).
_ILLUSTRATIVE_PARTIAL_THREAD = 0.6
_ILLUSTRATIVE_SOCKET_FIT = 0.6  # across flats / head diameter, when yielding
_ILLUSTRATIVE_CORNER_WALL = 0.7  # corner diameter / head diameter, when growing
_ILLUSTRATIVE_DEPTH_WALL = 0.5  # socket depth / head height
_ILLUSTRATIVE_FLANGE_RIM = 1.15  # flange diameter / head diameter, when growing
_ILLUSTRATIVE_FLANGE_SHARE = 0.4  # flange thickness / head height, at most
_ILLUSTRATIVE_COUNTERSUNK_SHARE = 0.5  # head height / overall length, at most


def hexagon_corner_diameter(across_flats: float) -> float:
    """Regular hexagon across corners: 2 s / sqrt(3)."""
    return 2.0 * across_flats / math.sqrt(3.0)


def resolve_screw(request: screw_request_t) -> screw_geometry_t:
    thread = thread_geometry(request.thread)
    d = thread.major_diameter_mm
    length = float(request.length)
    if length <= 0.0:
        raise ValueError("length must be positive")
    form = request.form
    standard = request.standard
    row: dimension_row_t | None = None
    if standard is not None:
        name = standard.identity.designation
        if standard.profile.form is not form:
            raise ValueError(f"{name} does not cover {form.subtype}")
        if request.thread.series not in standard.profile.thread_series:
            raise ValueError(
                f"{name} specifies coarse-pitch threads; {request.thread.text} is "
                "fine pitch. Use the coarse designation or remove the standard"
            )
        row = standard.profile.rows.get(request.thread.nominal_size)
        if row is None:
            raise ValueError(f"{name} has no registered row for {request.thread.text}")
    for given in request.overrides.given():
        if given not in form.overrides:
            raise ValueError(f"{given} does not apply to a {form.designation}")

    def dimension(name: str) -> resolved_dimension_t:
        return _resolve(
            getattr(request.overrides, name),
            None if row is None else getattr(row, name),
            form.illustrative[name] * d,
            name,
        )

    head, drive = _resolve_head(form, d, length, dimension)
    major = resolved_dimension_t(
        d, provenance_t.EXPLICIT, dimension_meaning_t.NOMINAL, (THREAD_SOURCE,)
    )
    pitch = resolved_dimension_t(
        thread.pitch_mm,
        provenance_t.EXPLICIT,
        dimension_meaning_t.NOMINAL,
        (THREAD_SOURCE,),
    )
    explicit_length = resolved_dimension_t(
        length, provenance_t.EXPLICIT, dimension_meaning_t.NOMINAL
    )
    coverage = _coverage(form, request.coverage)
    return screw_geometry_t(
        form=form,
        thread=request.thread,
        standard=standard,
        major_diameter=major,
        external_minor_diameter=calculated_dimension(
            thread.minor_diameter_mm(thread_role_t.EXTERNAL),
            dimension_meaning_t.REFERENCE,
            "ISO 724 design-profile d3 = d - 1.226869 P",
            major,
            pitch,
        ),
        pitch=pitch,
        length=explicit_length,
        length_convention=form.length_convention,
        head=head,
        drive=drive,
        threaded_length=_threaded_length(
            request, coverage, explicit_length, head.height, row
        ),
        coverage=coverage,
    )


def _resolve_head(
    form: component_form_t,
    d: float,
    length: float,
    dimension: Callable[[str], resolved_dimension_t],
) -> tuple[head_geometry_t, drive_geometry_t | None]:
    """Resolve the head and drive of ``form`` and fit them to each other."""
    shape = form.head
    height = dimension("head_height")
    if shape is head_shape_t.HEXAGON:
        across_flats = dimension("across_flats")
        if across_flats.value_mm <= d:
            if across_flats.printable:
                raise ValueError("across_flats must exceed the thread major diameter")
            across_flats = _illustrative(
                form.illustrative["across_flats"] * d, across_flats
            )
        across_corners = calculated_dimension(
            hexagon_corner_diameter(across_flats.value_mm),
            dimension_meaning_t.REFERENCE,
            "regular hexagon e = 2 s / sqrt(3)",
            across_flats,
        )
        head = head_geometry_t(
            shape, height, across_flats=across_flats, across_corners=across_corners
        )
        return head, None
    diameter = dimension("head_diameter")
    if shape is head_shape_t.COUNTERSUNK:
        height = _fit_countersunk(length, height)
    diameter, height, size, depth = _fit_socket(
        d, diameter, height, dimension("socket_size"), dimension("socket_depth")
    )
    flange_diameter = flange_thickness = None
    if shape is head_shape_t.FLANGED_BUTTON:
        flange_diameter, flange_thickness = _fit_flange(
            diameter,
            height,
            dimension("flange_diameter"),
            dimension("flange_thickness"),
        )
    head = head_geometry_t(
        shape,
        height,
        diameter=diameter,
        flange_diameter=flange_diameter,
        flange_thickness=flange_thickness,
    )
    return head, drive_geometry_t(form.drive, size, depth)


def _fit_countersunk(
    length: float, height: resolved_dimension_t
) -> resolved_dimension_t:
    """The overall nominal length l includes the head, so k < l."""
    if height.value_mm < length:
        return height
    if height.printable:
        raise ValueError(
            f"head_height {height.value_mm:g} mm must be smaller than the "
            f"overall length {length:g} mm, which includes the countersunk head"
        )
    return _illustrative(length * _ILLUSTRATIVE_COUNTERSUNK_SHARE, height)


def _fit_flange(
    head_diameter: resolved_dimension_t,
    head_height: resolved_dimension_t,
    flange_diameter: resolved_dimension_t,
    flange_thickness: resolved_dimension_t,
) -> tuple[resolved_dimension_t, resolved_dimension_t]:
    """The flange must be wider than the dome and thinner than the head.

    Two printable values that contradict are rejected; an illustrative value
    yields, as for the socket.
    """
    if flange_diameter.value_mm <= head_diameter.value_mm:
        if flange_diameter.printable and head_diameter.printable:
            raise ValueError("flange_diameter must exceed head_diameter")
        flange_diameter = _illustrative(
            head_diameter.value_mm * _ILLUSTRATIVE_FLANGE_RIM, flange_diameter
        )
    if flange_thickness.value_mm >= head_height.value_mm:
        if flange_thickness.printable and head_height.printable:
            raise ValueError("flange_thickness must be smaller than head_height")
        flange_thickness = _illustrative(
            head_height.value_mm * _ILLUSTRATIVE_FLANGE_SHARE, flange_thickness
        )
    return flange_diameter, flange_thickness


def _coverage(
    form: component_form_t, requested: thread_coverage_t
) -> thread_coverage_t:
    """Apply the form's own coverage definition (hexagon bolt versus screw)."""
    if form.coverage is coverage_rule_t.ANY:
        return requested
    full = form.coverage is coverage_rule_t.FULL
    required = thread_coverage_t.FULL if full else thread_coverage_t.PARTIAL
    if requested is thread_coverage_t.UNSPECIFIED:
        return required
    if requested is not required:
        other = "hex_bolt" if full else "hex_screw"
        raise ValueError(
            f"a {form.designation} is {required.value}y threaded by definition; "
            f"use subtype {other} for a {requested.value}y threaded part"
        )
    return requested


def _fit_socket(
    d: float,
    head_diameter: resolved_dimension_t,
    head_height: resolved_dimension_t,
    socket_size: resolved_dimension_t,
    socket_depth: resolved_dimension_t,
) -> tuple[
    resolved_dimension_t,
    resolved_dimension_t,
    resolved_dimension_t,
    resolved_dimension_t,
]:
    """Validate the hexagonal socket against the head envelope.

    The socket is a hexagon of across-flats s, so its corner diameter 2s/sqrt(3)
    must lie inside the head diameter and its depth inside the head height.
    Printable values are checked against each other and may be rejected; an
    illustrative value always yields to a printable one, so a drawing guess
    never rejects input.
    """
    if head_diameter.printable and head_diameter.value_mm <= d:
        raise ValueError("head_diameter must exceed the thread major diameter")
    corner = hexagon_corner_diameter(socket_size.value_mm)
    outside = corner >= head_diameter.value_mm
    if socket_size.printable and head_diameter.printable and outside:
        raise ValueError(
            f"socket_size {socket_size.value_mm:g} mm has a corner diameter "
            f"{corner:.4g} mm (2s/√3), which must be smaller than head_diameter "
            f"{head_diameter.value_mm:g} mm"
        )
    too_deep = socket_depth.value_mm >= head_height.value_mm
    if socket_depth.printable and head_height.printable and too_deep:
        raise ValueError("socket_depth must be smaller than head_height")
    if outside and socket_size.printable:
        head_diameter = _illustrative(corner / _ILLUSTRATIVE_CORNER_WALL, head_diameter)
    elif outside:
        socket_size = _illustrative(
            head_diameter.value_mm * _ILLUSTRATIVE_SOCKET_FIT, socket_size
        )
    if too_deep and socket_depth.printable:
        head_height = _illustrative(
            socket_depth.value_mm / _ILLUSTRATIVE_DEPTH_WALL, head_height
        )
    elif too_deep:
        socket_depth = _illustrative(
            head_height.value_mm * _ILLUSTRATIVE_DEPTH_WALL, socket_depth
        )
    return head_diameter, head_height, socket_size, socket_depth


def _illustrative(value: float, replaced: resolved_dimension_t) -> resolved_dimension_t:
    return resolved_dimension_t(
        value, provenance_t.ILLUSTRATIVE, sources=replaced.sources
    )


def _resolve(
    explicit: Decimal | None,
    standard: standard_dimension_t | None,
    illustrative: float,
    name: str,
) -> resolved_dimension_t:
    if explicit is not None:
        value = float(explicit)
        if value <= 0.0:
            raise ValueError(f"{name} must be positive")
        if standard is not None:
            limit = float(standard.value_mm)
            if standard.meaning is dimension_meaning_t.MAXIMUM and value > limit:
                raise ValueError(
                    f"{name} {_mm(explicit)} exceeds the standard maximum "
                    f"{_mm(standard.value_mm)}; remove the standard for a "
                    "non-standard part"
                )
            if standard.meaning is dimension_meaning_t.MINIMUM and value < limit:
                raise ValueError(
                    f"{name} {_mm(explicit)} is below the standard minimum "
                    f"{_mm(standard.value_mm)}; remove the standard for a "
                    "non-standard part"
                )
        return resolved_dimension_t(value, provenance_t.EXPLICIT)
    if standard is not None:
        return resolved_dimension_t(
            float(standard.value_mm),
            provenance_t.STANDARD_DERIVED,
            standard.meaning,
            (standard.source,),
        )
    return resolved_dimension_t(illustrative, provenance_t.ILLUSTRATIVE)


def _threaded_length(
    request: screw_request_t,
    coverage: thread_coverage_t,
    length: resolved_dimension_t,
    head_height: resolved_dimension_t,
    row: dimension_row_t | None,
) -> resolved_dimension_t:
    """Actual threaded length; a standard's reference b is never actual.

    The thread is bounded by the under-head shank, which for a countersunk
    head is the overall nominal length less the head height.
    """
    overall = request.form.length_convention is length_convention_t.OVERALL
    shank = length
    if overall:
        shank = calculated_dimension(
            length.value_mm - head_height.value_mm,
            None,
            "under-head length l - k (l includes the countersunk head)",
            length,
            head_height,
        )
    total = shank.value_mm
    bound = "the under-head length l - k" if overall else "length"
    if request.thread_length is not None:
        value = float(request.thread_length)
        if not 0.0 < value <= total:
            raise ValueError(f"thread_length must be positive and not exceed {bound}")
        if coverage is thread_coverage_t.FULL and value != total:
            raise ValueError(
                f"a fully threaded screw has thread_length equal to {bound}"
            )
        if coverage is thread_coverage_t.PARTIAL and value == total:
            raise ValueError(
                f"a partially threaded screw needs thread_length < {bound}"
            )
        return resolved_dimension_t(value, provenance_t.EXPLICIT)
    if coverage is thread_coverage_t.FULL:
        basis = "fully threaded: thread length equals " + (
            "l - k" if overall else "length"
        )
        return calculated_dimension(total, None, basis, shank)
    reference = None
    sources: tuple[dimensional_source_t, ...] = ()
    if row is not None and row.thread_length is not None:
        reference = float(row.thread_length.value_mm)
        sources = (row.thread_length.source,)
    guess_basis = "drawing guess seeded from reference b" if sources else None
    if coverage is thread_coverage_t.PARTIAL:
        guess = _ILLUSTRATIVE_PARTIAL_THREAD * total
        if reference is not None and reference < total:
            guess = reference
        return resolved_dimension_t(
            guess, provenance_t.ILLUSTRATIVE, sources=sources, basis=guess_basis
        )
    value = total if reference is None else min(total, reference)
    return resolved_dimension_t(
        value, provenance_t.ILLUSTRATIVE, sources=sources, basis=guess_basis
    )


def _mm(value: Decimal) -> str:
    return f"{format(value.normalize(), 'f')} mm"


__all__ = (
    "calculated_dimension",
    "dimension_overrides_t",
    "drive_geometry_t",
    "head_geometry_t",
    "hexagon_corner_diameter",
    "provenance_t",
    "resolve_screw",
    "resolved_dimension_t",
    "screw_geometry_t",
    "screw_request_t",
    "thread_coverage_t",
)
