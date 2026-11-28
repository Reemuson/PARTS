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
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from src.mechanical.sources import dimension_meaning_t, dimensional_source_t
from src.mechanical.standards import (
    length_convention_t,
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
class socket_cap_overrides_t:
    head_diameter: Decimal | None = None
    head_height: Decimal | None = None
    socket_size: Decimal | None = None
    socket_depth: Decimal | None = None


@dataclass(frozen=True, slots=True)
class socket_cap_request_t:
    thread: thread_designation_t
    length: Decimal
    standard: product_standard_t | None = None
    coverage: thread_coverage_t = thread_coverage_t.UNSPECIFIED
    thread_length: Decimal | None = None
    overrides: socket_cap_overrides_t = socket_cap_overrides_t()


@dataclass(frozen=True, slots=True)
class socket_cap_geometry_t:
    """The single resolved geometry of one decoded socket cap screw.

    ``standard`` is the one authoritative selected identity (with its
    equivalence record); ``profile_id`` names the geometry profile it
    resolved to, which equivalent standards share.
    """

    thread: thread_designation_t
    standard: product_standard_t | None
    major_diameter: resolved_dimension_t
    external_minor_diameter: resolved_dimension_t  # d3, design profile
    pitch: resolved_dimension_t
    length: resolved_dimension_t
    length_convention: length_convention_t
    head_diameter: resolved_dimension_t
    head_height: resolved_dimension_t
    socket_size: resolved_dimension_t
    socket_depth: resolved_dimension_t
    threaded_length: resolved_dimension_t
    coverage: thread_coverage_t

    @property
    def profile_id(self) -> str | None:
        return None if self.standard is None else self.standard.profile.profile_id

    @property
    def socket_corner_diameter_mm(self) -> float:
        return hexagon_corner_diameter(self.socket_size.value_mm)


# Illustrative proportions of nominal diameter d (drawing only, never printed).
_ILLUSTRATIVE_HEAD_DIAMETER = 1.5
_ILLUSTRATIVE_HEAD_HEIGHT = 1.0
_ILLUSTRATIVE_SOCKET_SIZE = 0.8
_ILLUSTRATIVE_SOCKET_DEPTH = 0.5
_ILLUSTRATIVE_PARTIAL_THREAD = 0.6
_ILLUSTRATIVE_SOCKET_FIT = 0.6  # across flats / head diameter, when yielding
_ILLUSTRATIVE_CORNER_WALL = 0.7  # corner diameter / head diameter, when growing
_ILLUSTRATIVE_DEPTH_WALL = 0.5  # socket depth / head height


def hexagon_corner_diameter(across_flats: float) -> float:
    """Regular hexagon across corners: 2 s / sqrt(3)."""
    return 2.0 * across_flats / math.sqrt(3.0)


def resolve_socket_cap(request: socket_cap_request_t) -> socket_cap_geometry_t:
    thread = thread_geometry(request.thread)
    d = thread.major_diameter_mm
    length = float(request.length)
    if length <= 0.0:
        raise ValueError("length must be positive")
    row = None
    standard = request.standard
    if standard is not None:
        name = standard.identity.designation
        if request.thread.series not in standard.profile.thread_series:
            raise ValueError(
                f"{name} specifies coarse-pitch threads; {request.thread.text} is "
                "fine pitch. Use the coarse designation or remove the standard"
            )
        row = standard.profile.rows.get(request.thread.nominal_size)
        if row is None:
            raise ValueError(f"{name} has no registered row for {request.thread.text}")
    overrides = request.overrides
    head_diameter = _resolve(
        overrides.head_diameter,
        None if row is None else row.head_diameter,
        _ILLUSTRATIVE_HEAD_DIAMETER * d,
        "head_diameter",
    )
    head_height = _resolve(
        overrides.head_height,
        None if row is None else row.head_height,
        _ILLUSTRATIVE_HEAD_HEIGHT * d,
        "head_height",
    )
    socket_size = _resolve(
        overrides.socket_size,
        None if row is None else row.socket_size,
        _ILLUSTRATIVE_SOCKET_SIZE * d,
        "socket_size",
    )
    socket_depth = _resolve(
        overrides.socket_depth,
        None if row is None else row.socket_depth,
        _ILLUSTRATIVE_SOCKET_DEPTH * d,
        "socket_depth",
    )
    head_diameter, head_height, socket_size, socket_depth = _fit_socket(
        d, head_diameter, head_height, socket_size, socket_depth
    )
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
    return socket_cap_geometry_t(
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
        length_convention=(
            length_convention_t.UNDER_HEAD
            if standard is None
            else standard.profile.length_convention
        ),
        head_diameter=head_diameter,
        head_height=head_height,
        socket_size=socket_size,
        socket_depth=socket_depth,
        threaded_length=_threaded_length(request, explicit_length, row),
        coverage=request.coverage,
    )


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
    request: socket_cap_request_t, length: resolved_dimension_t, row
) -> resolved_dimension_t:
    """Actual threaded length; a standard's reference b is never actual."""
    coverage = request.coverage
    total = length.value_mm
    if request.thread_length is not None:
        value = float(request.thread_length)
        if not 0.0 < value <= total:
            raise ValueError("thread_length must be positive and not exceed length")
        if coverage is thread_coverage_t.FULL and value != total:
            raise ValueError("a fully threaded screw has thread_length equal to length")
        if coverage is thread_coverage_t.PARTIAL and value == total:
            raise ValueError("a partially threaded screw needs thread_length < length")
        return resolved_dimension_t(value, provenance_t.EXPLICIT)
    if coverage is thread_coverage_t.FULL:
        return calculated_dimension(
            total, None, "fully threaded: thread length equals length", length
        )
    reference = None if row is None else float(row.thread_length.value_mm)
    sources = () if row is None else (row.thread_length.source,)
    if coverage is thread_coverage_t.PARTIAL:
        guess = _ILLUSTRATIVE_PARTIAL_THREAD * total
        if reference is not None and reference < total:
            guess = reference
        return resolved_dimension_t(
            guess,
            provenance_t.ILLUSTRATIVE,
            sources=sources,
            basis="drawing guess seeded from reference b" if sources else None,
        )
    value = total if reference is None else min(total, reference)
    return resolved_dimension_t(
        value,
        provenance_t.ILLUSTRATIVE,
        sources=sources,
        basis="drawing guess seeded from reference b" if sources else None,
    )


def _mm(value: Decimal) -> str:
    return f"{format(value.normalize(), 'f')} mm"


__all__ = (
    "calculated_dimension",
    "hexagon_corner_diameter",
    "provenance_t",
    "resolve_socket_cap",
    "resolved_dimension_t",
    "socket_cap_geometry_t",
    "socket_cap_overrides_t",
    "socket_cap_request_t",
    "thread_coverage_t",
)
