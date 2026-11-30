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
from dataclasses import dataclass, fields, replace
from decimal import Decimal
from enum import Enum
from typing import Callable

from src.core.units import MM_PER_INCH
from src.mechanical import points
from src.mechanical.forms import (
    component_form_t,
    coverage_rule_t,
    drive_t,
    head_shape_t,
    length_convention_t,
    nut_form_t,
    point_shape_t,
    washer_form_t,
)
from src.mechanical.sources import dimension_meaning_t, dimensional_source_t
from src.mechanical.standard_types import (
    dimension_row_t,
    headed_dimension_row_t,
    product_standard_t,
    screw_dimension_row_t,
    set_screw_dimension_row_t,
    standard_dimension_t,
    thread_rule_t,
)
from src.mechanical.threads import (
    nominal_size_t,
    thread_designation_t,
    thread_form_t,
    thread_geometry,
    thread_role_t,
    thread_series_t,
    unified_pitches,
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
    point_diameter: Decimal | None = None
    point_length: Decimal | None = None
    nut_height: Decimal | None = None
    insert_height: Decimal | None = None
    inner_diameter: Decimal | None = None
    outer_diameter: Decimal | None = None
    thickness: Decimal | None = None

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
    # Countersunk included angle the selected standard states (ISO 10642 90°,
    # ASME B18.3 82°); ``None`` for a generic head, drawn from dk and k.
    included_angle_deg: float | None = None

    @property
    def envelope_diameter_mm(self) -> float:
        """Largest diameter across the axis: the side-profile height."""
        return max(
            (
                item.value_mm
                for item in (self.diameter, self.flange_diameter, self.across_corners)
                if item is not None
            ),
            default=0.0,  # headless: the body is the envelope
        )


@dataclass(frozen=True, slots=True)
class point_geometry_t:
    """Resolved point of a set screw (``points.py``).

    ``diameter`` is the tip diameter: dp (flat, dog), dt (cone) or dz (cup).
    ``length`` is the dog length z; ``included_angle_deg`` the cone angle.
    ``extent_mm`` is the axial length from tip to the thread crest.
    """

    shape: point_shape_t
    diameter: resolved_dimension_t
    length: resolved_dimension_t | None
    included_angle_deg: float | None
    half_profile_mm: tuple[tuple[float, float], ...]

    @property
    def extent_mm(self) -> float:
        return self.half_profile_mm[-1][0]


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
    effective_thread: thread_designation_t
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
    # Coverage that follows from the form itself (hexagon screw, set screw)
    # and was not supplied by the job, so presentation need not repeat it.
    coverage_inherent: bool = False
    point: point_geometry_t | None = None

    @property
    def envelope_diameter_mm(self) -> float:
        """Largest diameter across the axis: the side-profile height."""
        return max(self.head.envelope_diameter_mm, self.major_diameter.value_mm)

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


def standard_row(
    standard: product_standard_t,
    form: component_form_t | nut_form_t | washer_form_t,
    size: nominal_size_t,
    thread: thread_designation_t | None = None,
) -> dimension_row_t:
    """The selected standard's row for ``size``, after checking that the
    standard covers the form, the thread family and (when threaded) series."""
    name = standard.identity.designation
    profile = standard.profile
    if profile.form is not form:
        raise ValueError(f"{name} does not cover {form.subtype}")
    label = size.text if thread is None else thread.text
    if size.family is not profile.thread_family:
        raise ValueError(
            f"{name} specifies {profile.thread_family.title} sizes; {label} is "
            f"{size.family.title}. Remove the standard for a generic part"
        )
    if thread is not None and thread.series not in profile.thread_series:
        raise ValueError(
            f"{name} specifies coarse-pitch threads; {thread.text} is "
            "fine pitch. Use the coarse designation or remove the standard"
        )
    if thread is not None:
        required_class = profile.thread_class
        supplied_class = thread.thread_class
        if (
            required_class is not None
            and not profile.thread_class_default
            and supplied_class is not None
            and supplied_class is not required_class
        ):
            raise ValueError(
                f"{name}:{standard.identity.edition} requires thread class "
                f"{required_class.value}; {thread.text} supplies {supplied_class.value}"
            )
        if (
            profile.thread_form is thread_form_t.UN
            and thread.thread_form is thread_form_t.UNR
        ):
            raise ValueError(
                f"{name}:{standard.identity.edition} requires UNC or UNF for "
                f"{profile.title or form.designation}; {thread.text} supplies UNR"
            )
    row = profile.rows.get(size)
    if row is None:
        scope = "" if profile.scope_note is None else f" ({profile.scope_note})"
        raise ValueError(f"{name} has no registered row for {label}{scope}")
    return row


def effective_thread(
    supplied: thread_designation_t, standard: product_standard_t | None
) -> thread_designation_t:
    """Fill verified standard requirements after the supplied thread is checked."""
    if standard is None:
        return supplied
    profile = standard.profile
    return replace(
        supplied,
        thread_form=profile.thread_form or supplied.thread_form,
        thread_class=supplied.thread_class or profile.thread_class,
    )


def resolve_screw(request: screw_request_t) -> screw_geometry_t:
    length = float(request.length)
    if not math.isfinite(length) or length <= 0.0:
        raise ValueError("length must be finite and positive")
    form = request.form
    standard = request.standard
    row: screw_dimension_row_t | None = None
    if standard is not None:
        selected_row = standard_row(standard, form, request.thread.size, request.thread)
        assert isinstance(selected_row, screw_dimension_row_t)
        row = selected_row
    effective = effective_thread(request.thread, standard)
    thread = thread_geometry(effective)
    d = thread.major_diameter_mm
    for given in request.overrides.given():
        if given not in form.overrides:
            raise ValueError(f"{given} does not apply to a {form.designation}")

    point_row = row if isinstance(row, set_screw_dimension_row_t) else None
    length_cases = None if standard is None else standard.profile.set_screw_length_cases
    short_set_screw = None
    if length_cases is not None:
        cases = length_cases[request.thread.size]
        if request.length in cases.shaded:
            short_set_screw = True
        elif request.length in cases.longer:
            short_set_screw = False

    def dimension(name: str) -> resolved_dimension_t:
        table = None if row is None else getattr(row, name)
        explicit = getattr(request.overrides, name)
        if name == "socket_depth":
            if short_set_screw is False:
                assert point_row is not None
                table = point_row.socket_depth_long
            elif not _depth_applies(row, length):
                table = None  # ASME engagement applies from tabulated length B
        if name == "point_length" and length_cases is not None:
            table = None  # the ISO z range seeds the illustration
        resolved = resolve_dimension(explicit, table, form.illustrative[name] * d, name)
        if (
            name == "socket_depth"
            and length_cases is not None
            and explicit is None
            and short_set_screw is None
        ):
            return illustrative_dimension(resolved.value_mm, resolved)
        return resolved

    head, drive = _resolve_head(form, d, length, dimension, request.thread_length)
    if standard is not None and head.shape is head_shape_t.COUNTERSUNK:
        head = replace(head, included_angle_deg=standard.profile.head_angle_deg)
    point = _resolve_point(
        form, d, length, dimension, point_row, standard, short_set_screw
    )
    shank = (
        length - head.height.value_mm
        if form.length_convention is length_convention_t.OVERALL
        else length
    )
    _validate_screw_envelope(head, drive, point, d, shank)
    major = resolved_dimension_t(
        d, provenance_t.EXPLICIT, dimension_meaning_t.NOMINAL, (thread.source,)
    )
    pitch = resolved_dimension_t(
        thread.pitch_mm,
        provenance_t.EXPLICIT,
        dimension_meaning_t.NOMINAL,
        (thread.source,),
    )
    explicit_length = resolved_dimension_t(
        length, provenance_t.EXPLICIT, dimension_meaning_t.NOMINAL
    )
    rule = None if standard is None else standard.profile.thread_rule
    reference = None
    if isinstance(row, headed_dimension_row_t):
        reference = row.thread_length
        if row.thread_length_over_200 is not None:
            if request.length > 200:
                reference = row.thread_length_over_200
            elif request.length > 125:
                reference = row.thread_length_long
    if rule is None:
        coverage = _coverage(form, request.coverage)
        inherent = (
            form.coverage is not coverage_rule_t.ANY
            and request.coverage is thread_coverage_t.UNSPECIFIED
        )
    else:
        assert standard is not None and isinstance(row, headed_dimension_row_t)
        coverage, reference = _rule_coverage(rule, request, row, length, shank)
        inherent = request.coverage is thread_coverage_t.UNSPECIFIED
    minor = calculated_dimension(
        thread.minor_diameter_mm(thread_role_t.EXTERNAL),
        dimension_meaning_t.REFERENCE,
        thread.external_basis,
        major,
        pitch,
    )
    if standard is not None and request.thread.thread_form is not effective.thread_form:
        source = standard.profile.thread_source
        assert source is not None
        minor = replace(minor, sources=(*minor.sources, source))
    short_cap_gap = 0.0
    cap_full_to = None
    if rule is thread_rule_t.ISO_CAP:
        assert (
            isinstance(row, headed_dimension_row_t)
            and row.full_thread_length is not None
        )
        cap_full_to = row.full_thread_length
        if request.length <= cap_full_to.value_mm:
            short_cap_gap = 3 * pitch.value_mm
    threaded = _threaded_length(
        request, coverage, explicit_length, head.height, reference, short_cap_gap
    )
    if not 0.0 < threaded.value_mm <= shank:
        raise ValueError(
            "thread_length must be positive and fit within the available shank"
        )
    if (
        rule is not None
        and request.thread_length is None
        and (inherent or rule is thread_rule_t.ISO_CAP)
    ):
        if cap_full_to is not None:
            source = cap_full_to.source
            threaded = replace(
                threaded,
                sources=tuple(dict.fromkeys((*threaded.sources, source))),
                basis="ISO 4762 Table 1 preferred-length illustration",
            )
        threaded = replace(threaded, provenance=provenance_t.ILLUSTRATIVE)
    return screw_geometry_t(
        form=form,
        thread=request.thread,
        effective_thread=effective,
        standard=standard,
        major_diameter=major,
        external_minor_diameter=minor,
        pitch=pitch,
        length=explicit_length,
        length_convention=form.length_convention,
        head=head,
        drive=drive,
        threaded_length=threaded,
        coverage=coverage,
        coverage_inherent=inherent,
        point=point,
    )


def _validate_screw_envelope(
    head: head_geometry_t,
    drive: drive_geometry_t | None,
    point: point_geometry_t | None,
    diameter: float,
    shank: float,
) -> None:
    if not math.isfinite(shank) or shank <= 0.0:
        raise ValueError("head_height must leave a positive available shank length")
    if (
        head.shape is not head_shape_t.HEADLESS
        and not 0.0 < head.height.value_mm < math.inf
    ):
        raise ValueError("head_height must be finite and positive")
    if head.shape is head_shape_t.HEXAGON:
        assert head.across_flats is not None
        if not diameter < head.across_flats.value_mm < math.inf:
            raise ValueError("across_flats must exceed the thread major diameter")
    if head.diameter is not None and not diameter < head.diameter.value_mm < math.inf:
        raise ValueError("head_diameter must exceed the thread major diameter")
    if head.flange_diameter is not None:
        assert head.diameter is not None and head.flange_thickness is not None
        if not head.diameter.value_mm < head.flange_diameter.value_mm < math.inf:
            raise ValueError("flange_diameter must exceed head_diameter")
        if not 0.0 < head.flange_thickness.value_mm < head.height.value_mm:
            raise ValueError("flange_thickness must be smaller than head_height")
    if drive is not None:
        width = diameter if head.diameter is None else head.diameter.value_mm
        depth = shank if head.shape is head_shape_t.HEADLESS else head.height.value_mm
        if not 0.0 < drive.corner_diameter_mm < width:
            raise ValueError("socket_size must fit within the head or thread body")
        if not 0.0 < drive.depth.value_mm < depth:
            raise ValueError("socket_depth must fit within the head or thread body")
    if point is not None:
        if not 0.0 < point.diameter.value_mm < diameter:
            raise ValueError(
                "point_diameter must be smaller than the thread major diameter"
            )
        if not 0.0 < point.extent_mm < shank:
            raise ValueError("the point must fit within the available shank length")


def _resolve_head(
    form: component_form_t,
    d: float,
    length: float,
    dimension: Callable[[str], resolved_dimension_t],
    thread_length: Decimal | None,
) -> tuple[head_geometry_t, drive_geometry_t | None]:
    """Resolve the head and drive of ``form`` and fit them to each other."""
    shape = form.head
    if shape is head_shape_t.HEADLESS:
        size, depth = _fit_set_screw_socket(
            d, length, dimension("socket_size"), dimension("socket_depth")
        )
        height = resolved_dimension_t(
            0.0, provenance_t.CALCULATED, basis="headless: no head height"
        )
        return head_geometry_t(shape, height), drive_geometry_t(form.drive, size, depth)
    height = dimension("head_height")
    if shape is head_shape_t.HEXAGON:
        across_flats = dimension("across_flats")
        if across_flats.value_mm <= d:
            if across_flats.printable:
                raise ValueError("across_flats must exceed the thread major diameter")
            across_flats = illustrative_dimension(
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
    overall_length = length if shape is head_shape_t.COUNTERSUNK else None
    head_limit = None
    if overall_length is not None:
        height = _fit_countersunk(length, height)
        if thread_length is not None and not height.printable:
            head_limit = length - float(thread_length)
            if head_limit <= 0.0:
                raise ValueError(
                    "thread_length must leave room for the countersunk head"
                )
            if height.value_mm > head_limit:
                height = illustrative_dimension(head_limit, height)
    diameter, height, size, depth = _fit_socket(
        d,
        diameter,
        height,
        dimension("socket_size"),
        dimension("socket_depth"),
        overall_length=overall_length,
        head_limit=head_limit,
    )
    flange_diameter = flange_thickness = None
    if shape is head_shape_t.FLANGED_BUTTON:
        flange_diameter = dimension("flange_diameter")
        flange_thickness = dimension("flange_thickness")
        if flange_diameter.value_mm <= diameter.value_mm:
            if flange_diameter.printable:
                minimum = (
                    max(d, hexagon_corner_diameter(size.value_mm))
                    if size.printable
                    else d
                )
                limit = flange_diameter.value_mm
                if diameter.printable or limit <= minimum:
                    raise ValueError(
                        "flange_diameter must exceed head_diameter "
                        "and leave room for the socket"
                    )
                diameter = illustrative_dimension(
                    minimum + (limit - minimum) / 2.0, diameter
                )
                if hexagon_corner_diameter(size.value_mm) >= diameter.value_mm:
                    size = illustrative_dimension(
                        diameter.value_mm * _ILLUSTRATIVE_SOCKET_FIT, size
                    )
            else:
                flange_diameter = illustrative_dimension(
                    diameter.value_mm * _ILLUSTRATIVE_FLANGE_RIM, flange_diameter
                )
        if flange_thickness.value_mm >= height.value_mm:
            if flange_thickness.printable:
                if height.printable:
                    raise ValueError(
                        "flange_thickness must be smaller than head_height"
                    )
                height = illustrative_dimension(
                    flange_thickness.value_mm / _ILLUSTRATIVE_FLANGE_SHARE, height
                )
            else:
                flange_thickness = illustrative_dimension(
                    height.value_mm * _ILLUSTRATIVE_FLANGE_SHARE, flange_thickness
                )
    head = head_geometry_t(
        shape,
        height,
        diameter=diameter,
        flange_diameter=flange_diameter,
        flange_thickness=flange_thickness,
    )
    return head, drive_geometry_t(form.drive, size, depth)


def _fit_set_screw_socket(
    d: float,
    length: float,
    socket_size: resolved_dimension_t,
    socket_depth: resolved_dimension_t,
) -> tuple[resolved_dimension_t, resolved_dimension_t]:
    """The socket lies inside the thread body and is shorter than the screw.

    A printable value that cannot hold is rejected; an illustrative one
    yields, as for headed screws.
    """
    corner = hexagon_corner_diameter(socket_size.value_mm)
    if corner >= d:
        if socket_size.printable:
            raise ValueError(
                f"socket_size {socket_size.value_mm:g} mm has a corner diameter "
                f"{corner:.4g} mm (2s/√3), which must be smaller than the thread "
                f"major diameter {d:g} mm"
            )
        socket_size = illustrative_dimension(d * _ILLUSTRATIVE_SOCKET_FIT, socket_size)
    if socket_depth.value_mm >= length:
        if socket_depth.printable:
            raise ValueError(
                f"socket_depth {socket_depth.value_mm:g} mm must be smaller than "
                f"the length {length:g} mm"
            )
        socket_depth = illustrative_dimension(
            length * _ILLUSTRATIVE_DEPTH_WALL, socket_depth
        )
    return socket_size, socket_depth


def _resolve_point(
    form: component_form_t,
    d: float,
    length: float,
    dimension: Callable[[str], resolved_dimension_t],
    row: set_screw_dimension_row_t | None,
    standard: product_standard_t | None = None,
    short_set_screw: bool | None = None,
) -> point_geometry_t | None:
    """Resolve a set screw point and fit it inside the screw length.

    Printable values that leave a point longer than the screw are rejected;
    an illustrative tip or dog length yields. Socket and point defaults share
    the resolved ISO 4027 and 4028 length case.
    """
    shape = form.point
    if shape is point_shape_t.CHAMFER:
        return None
    radius = d / 2.0
    tip = dimension("point_diameter")
    if tip.value_mm >= d:
        if tip.printable:
            raise ValueError(
                "point_diameter must be smaller than the thread major diameter"
            )
        tip = illustrative_dimension(d * 0.5, tip)
    dog = None
    angle = points.CHAMFER_HALF_ANGLE * 2.0
    if shape is point_shape_t.DOG:
        dog = _dog_length(form, d, length, tip, dimension, row, short_set_screw)
    elif shape is point_shape_t.CONE:
        stated = _standard_cone_angle(standard, row, length, short_set_screw)
        angle = (
            points.cone_angle(radius, tip.value_mm / 2.0, length)
            if stated is None
            else stated
        )
    dog_mm = 0.0 if dog is None else dog.value_mm
    profile = points.profile(shape, radius, tip.value_mm / 2.0, dog_mm, angle)
    extent = profile[-1][0]
    if extent >= length and dog is not None and not dog.printable:
        chamfer_run = extent - dog_mm
        if chamfer_run < length:
            dog = illustrative_dimension((length - chamfer_run) / 2.0, dog)
            dog_mm = dog.value_mm
            profile = points.profile(shape, radius, tip.value_mm / 2.0, dog_mm, angle)
            extent = profile[-1][0]
        elif not tip.printable:
            dog = illustrative_dimension(length / 4.0, dog)
            dog_mm = dog.value_mm
    if extent >= length:
        if tip.printable or dog_mm >= length:
            raise ValueError(
                f"the {shape.value} point is {extent:.3g} mm long, which must be "
                f"shorter than the length {length:g} mm"
            )
        # An illustrative tip grows until the point fits in half the length.
        run = points.SHORT_POINT_SHARE * length - dog_mm
        if run <= 0.0:
            run = (length - dog_mm) / 2.0
        tip_radius = radius - run * math.tan(math.radians(angle / 2.0))
        tip = illustrative_dimension(2.0 * tip_radius, tip)
        profile = points.profile(shape, radius, tip_radius, dog_mm, angle)
    return point_geometry_t(
        shape, tip, dog, angle if shape is point_shape_t.CONE else None, profile
    )


def _dog_length(
    form: component_form_t,
    d: float,
    length: float,
    tip: resolved_dimension_t,
    dimension: Callable[[str], resolved_dimension_t],
    row: set_screw_dimension_row_t | None,
    short_set_screw: bool | None,
) -> resolved_dimension_t:
    """Use explicit z, an illustration within the known range, or a fitted seed."""
    explicit = dimension("point_length")
    if row is not None and row.point_length_min is not None:
        # A standard that tabulates the dog length limits (ASME B18.3 Q).
        minimum = float(row.point_length_min.value_mm)
        if explicit.value_mm < minimum:
            raise ValueError(
                f"point_length {explicit.value_mm:g} mm is below the standard "
                f"minimum {minimum:g} mm"
            )
        return explicit
    if explicit.provenance is provenance_t.EXPLICIT:
        return explicit
    if row is not None and short_set_screw is not None:
        lower = row.point_length_short if short_set_screw else row.point_length
        upper = (
            row.point_length_short_max if short_set_screw else row.point_length_long_max
        )
        assert lower is not None and upper is not None
        return resolved_dimension_t(
            float((lower.value_mm + upper.value_mm) / 2),
            provenance_t.ILLUSTRATIVE,
            sources=(lower.source,),
            basis="midpoint of the Table 1 dog length limits",
        )
    room = points.SHORT_POINT_SHARE * length - (d - tip.value_mm) / 2.0
    candidates: list[tuple[float, tuple[dimensional_source_t, ...]]] = []
    if row is not None:
        for field in (row.point_length, row.point_length_short):
            if field is not None:
                candidates.append((float(field.value_mm), (field.source,)))
    basis = "seeded from the ISO table; long or short dog chosen to fit"
    for value, sources in candidates:
        if value <= room:
            return resolved_dimension_t(
                value, provenance_t.ILLUSTRATIVE, sources=sources, basis=basis
            )
    sources = candidates[-1][1] if candidates else ()
    seed = candidates[-1][0] if candidates else form.illustrative["point_length"] * d
    return resolved_dimension_t(
        min(seed, max(room, 0.1 * d)),
        provenance_t.ILLUSTRATIVE,
        sources=sources,
        basis=basis if candidates else None,
    )


def _depth_applies(row: screw_dimension_row_t | None, length: float) -> bool:
    """The tabulated key engagement T of a set screw applies from length B."""
    if (
        not isinstance(row, set_screw_dimension_row_t)
        or row.socket_depth_min_length is None
    ):
        return True
    return length >= float(row.socket_depth_min_length.value_mm) - 1e-9


def _standard_cone_angle(
    standard: product_standard_t | None,
    row: set_screw_dimension_row_t | None,
    length: float,
    short_set_screw: bool | None,
) -> float | None:
    """Select the ISO length case or the ASME transition length Y."""
    if standard is None or row is None:
        return None
    angles = standard.profile.cone_angles
    if angles is None:
        return None
    long_angle, short_angle = angles
    if short_set_screw is not None:
        return short_angle if short_set_screw else long_angle
    if row.cone_angle_length is None:
        return None
    if length >= float(row.cone_angle_length.value_mm) - 1e-9:
        return long_angle
    return short_angle


def _rule_coverage(
    rule: thread_rule_t,
    request: screw_request_t,
    row: headed_dimension_row_t,
    length: float,
    shank: float,
) -> tuple[thread_coverage_t, standard_dimension_t]:
    """Choose a drawing default, and validate measured complete thread length
    only where the edition's applicable minimum is known.
    """
    inch = float(MM_PER_INCH)
    minimum = None
    reference: standard_dimension_t | None
    if rule is thread_rule_t.ISO_CAP:
        assert row.thread_length is not None and row.first_partial_length is not None
        if request.coverage is not thread_coverage_t.UNSPECIFIED:
            return request.coverage, row.thread_length
        # Extend the short illustration to the first preferred partial length.
        full = (
            request.length < row.first_partial_length.value_mm
            if request.thread_length is None
            else request.thread_length == request.length
        )
        return (
            thread_coverage_t.FULL if full else thread_coverage_t.PARTIAL
        ), row.thread_length
    if rule is thread_rule_t.TABLE_LT:
        assert row.thread_length_min is not None
        full_to = float(row.thread_length_min.value_mm)
        reference = row.thread_length_min
        assert row.grip_table_end is not None
        if length > float(row.grip_table_end.value_mm):
            minimum = full_to
    elif rule is thread_rule_t.BUTTON:
        assert row.full_thread_length is not None and row.thread_length_min is not None
        full_to = float(row.full_thread_length.value_mm)
        minimum = (
            float(row.thread_length_min.value_mm)
            if length > full_to
            else shank - _button_full_gap(request.thread, length)
        )
        reference = row.thread_length_min
    else:
        reference = row.thread_length if length <= 6 * inch else row.thread_length_long
        assert reference is not None
        full_to = float(reference.value_mm)
        assert request.standard is not None
        allowance = request.standard.profile.hex_grip_allowance_pitches
        if allowance:
            # The standard uses different pitch bases in different regimes.
            coarse = unified_pitches(request.thread.size)[thread_series_t.COARSE]
            full_to += allowance * inch / coarse

    given = None if request.thread_length is None else float(request.thread_length)
    if given is not None and minimum is not None and given < minimum - 1e-9:
        assert request.standard is not None
        raise ValueError(
            f"thread_length {given / inch:.4g} in is below the "
            f"{request.standard.identity.designation} "
            f"minimum thread length {minimum / inch:.4g} in"
        )
    if request.coverage is not thread_coverage_t.UNSPECIFIED:
        return request.coverage, reference
    full = length <= full_to + 1e-9 if given is None else abs(given - shank) <= 1e-9
    return (thread_coverage_t.FULL if full else thread_coverage_t.PARTIAL), reference


def _button_full_gap(thread: thread_designation_t, nominal_length: float) -> float:
    """Maximum nominal gap for B18.3-2012 Table 11 notes 3 and 4."""
    if nominal_length <= float(MM_PER_INCH):
        undersize_in = 0.03
    else:
        undersize_in = (
            0.04 if thread.size.major_diameter_mm <= Decimal("9.525") else 0.06
        )
    return 2 * float(thread.pitch_mm) + undersize_in * float(MM_PER_INCH)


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
    return illustrative_dimension(length * _ILLUSTRATIVE_COUNTERSUNK_SHARE, height)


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
        if form.head is head_shape_t.HEADLESS:
            raise ValueError(
                f"a {form.designation} is fully threaded by definition; "
                "omit thread_coverage or use full"
            )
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
    *,
    overall_length: float | None = None,
    head_limit: float | None = None,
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
        head_diameter = illustrative_dimension(
            corner / _ILLUSTRATIVE_CORNER_WALL, head_diameter
        )
    elif outside:
        socket_size = illustrative_dimension(
            head_diameter.value_mm * _ILLUSTRATIVE_SOCKET_FIT, socket_size
        )
    if too_deep and socket_depth.printable:
        depth = socket_depth.value_mm
        preferred_height = depth / _ILLUSTRATIVE_DEPTH_WALL
        if overall_length is not None and preferred_height >= overall_length:
            if depth >= overall_length:
                raise ValueError(
                    "socket_depth must be smaller than the overall length "
                    "to leave room for the head and shank"
                )
            preferred_height = depth + (overall_length - depth) / 2.0
        if head_limit is not None:
            if depth >= head_limit:
                raise ValueError(
                    "socket_depth and thread_length must leave room "
                    "for the countersunk head"
                )
            preferred_height = min(preferred_height, head_limit)
        head_height = illustrative_dimension(preferred_height, head_height)
    elif too_deep:
        socket_depth = illustrative_dimension(
            head_height.value_mm * _ILLUSTRATIVE_DEPTH_WALL, socket_depth
        )
    return head_diameter, head_height, socket_size, socket_depth


def illustrative_dimension(
    value: float, replaced: resolved_dimension_t
) -> resolved_dimension_t:
    return resolved_dimension_t(
        value, provenance_t.ILLUSTRATIVE, sources=replaced.sources
    )


def resolve_dimension(
    explicit: Decimal | None,
    standard: standard_dimension_t | None,
    illustrative: float,
    name: str,
) -> resolved_dimension_t:
    if explicit is not None:
        value = float(explicit)
        if not math.isfinite(value) or value <= 0.0:
            raise ValueError(f"{name} must be finite and positive")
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
    reference_dimension: standard_dimension_t | None,
    short_cap_gap: float,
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
        # Overall-length subtraction can round an equal shank down slightly.
        if overall and total < value and value - total <= math.ulp(length.value_mm):
            value = total
        if not 0.0 < value <= total:
            raise ValueError(f"thread_length must be positive and not exceed {bound}")
        rule = (
            None if request.standard is None else request.standard.profile.thread_rule
        )
        full_gap = 0.0
        full_error = f"a fully threaded screw has thread_length equal to {bound}"
        if rule is thread_rule_t.BUTTON:
            full_gap = _button_full_gap(request.thread, total)
            full_error = (
                "a fully threaded button screw needs thread_length within two "
                f"pitches of {bound}, allowing for its nominal length tolerance"
            )
        elif short_cap_gap:
            full_gap = short_cap_gap
            full_error = (
                "a fully threaded socket cap screw needs thread_length "
                f"within three pitches of {bound}"
            )
        if coverage is thread_coverage_t.FULL and total - value > full_gap + 1e-9:
            raise ValueError(full_error)
        if coverage is thread_coverage_t.PARTIAL and abs(value - total) <= 1e-9:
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
    if reference_dimension is not None:
        reference = float(reference_dimension.value_mm)
        sources = (reference_dimension.source,)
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
    "illustrative_dimension",
    "point_geometry_t",
    "provenance_t",
    "resolve_dimension",
    "resolve_screw",
    "resolved_dimension_t",
    "screw_geometry_t",
    "screw_request_t",
    "thread_coverage_t",
)
