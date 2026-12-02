"""Nut dimensional resolution (docs/mechanical-fasteners.md §15).

A nut has no nominal length and no head: it is a hexagon body of across-flats
s and overall height (m, or h with an insert collar) around an internal
thread. Resolution follows ``resolution.py``: explicit override, selected
standard, calculation, illustrative proportion, each with provenance. The
internal thread uses the basic internal minor diameter D1 of its family
(``threads.py``), never the external d3.

A nylon insert nut adds a collar of height ``insert_height`` above the
wrenching hexagon. Its collar and insert diameters are drawing proportions
only and are never printed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal

from src.mechanical.forms import locking_t, nut_form_t
from src.mechanical.resolution import (
    calculated_dimension,
    dimension_overrides_t,
    effective_thread,
    hexagon_corner_diameter,
    illustrative_dimension,
    provenance_t,
    resolve_dimension,
    resolved_dimension_t,
    standard_row,
)
from src.mechanical.sources import dimension_meaning_t
from src.mechanical.standard_types import (
    nut_dimension_row_t,
    product_standard_t,
    standard_dimension_t,
)
from src.mechanical.threads import (
    thread_designation_t,
    thread_geometry,
    thread_role_t,
)

# Drawing-only proportions (never printed).
_ILLUSTRATIVE_BEARING = 0.9  # bearing face circle dw / s, without a standard
_ILLUSTRATIVE_COLLAR = 0.9  # insert collar diameter / s
_ILLUSTRATIVE_INSERT_SHARE = 0.3  # insert collar height / overall height
_ILLUSTRATIVE_MAX_INSERT_SHARE = 0.5  # the collar never exceeds half the nut


@dataclass(frozen=True, slots=True)
class nut_request_t:
    form: nut_form_t
    thread: thread_designation_t
    standard: product_standard_t | None = None
    overrides: dimension_overrides_t = dimension_overrides_t()


@dataclass(frozen=True, slots=True)
class insert_geometry_t:
    """Non-metallic (nylon) insert collar on top of the wrenching hexagon.

    ``height`` is the collar height (h less the hexagon height). The collar
    and insert ring diameters are illustrative drawing proportions.
    """

    height: resolved_dimension_t
    collar_diameter_mm: float
    ring_diameter_mm: float


@dataclass(frozen=True, slots=True)
class nut_geometry_t:
    """The single resolved geometry of one decoded nut.

    ``height`` is the overall height (m for a plain nut, h for an insert
    nut). ``bearing_diameter`` is the chamfer circle on each hexagon face.
    """

    form: nut_form_t
    thread: thread_designation_t
    effective_thread: thread_designation_t
    standard: product_standard_t | None
    major_diameter: resolved_dimension_t  # D
    internal_minor_diameter: resolved_dimension_t  # D1, basic
    pitch: resolved_dimension_t
    across_flats: resolved_dimension_t  # s
    across_corners: resolved_dimension_t  # e, regular hexagon from s
    height: resolved_dimension_t
    bearing_diameter: resolved_dimension_t  # dw
    insert: insert_geometry_t | None = None

    @property
    def profile_id(self) -> str | None:
        return None if self.standard is None else self.standard.profile.profile_id

    @property
    def envelope_diameter_mm(self) -> float:
        """Across corners: the face view and side-profile height."""
        return self.across_corners.value_mm

    @property
    def hexagon_height_mm(self) -> float:
        """Height of the wrenching hexagon below any insert collar."""
        if self.insert is None:
            return self.height.value_mm
        return self.height.value_mm - self.insert.height.value_mm


def resolve_nut(request: nut_request_t) -> nut_geometry_t:
    thread = thread_geometry(request.thread)
    d = thread.major_diameter_mm
    form = request.form
    standard = request.standard
    row: nut_dimension_row_t | None = None
    if standard is not None:
        selected_row = standard_row(standard, form, request.thread.size, request.thread)
        assert isinstance(selected_row, nut_dimension_row_t)
        row = selected_row
    for given in request.overrides.given():
        if given not in form.overrides:
            raise ValueError(f"{given} does not apply to a {form.designation}")

    def dimension(name: str, illustrative: float) -> resolved_dimension_t:
        explicit = getattr(request.overrides, name)
        if row is not None and explicit is not None:
            limits = {
                "across_flats": (row.across_flats_min, row.across_flats_max),
                "nut_height": (row.nut_height_min,),
            }
            for limit in limits[name]:
                if limit is not None:
                    resolve_dimension(explicit, limit, illustrative, name)
        return resolve_dimension(
            explicit,
            None if row is None else getattr(row, name),
            illustrative,
            name,
        )

    major = resolved_dimension_t(
        d, provenance_t.EXPLICIT, dimension_meaning_t.NOMINAL, (thread.source,)
    )
    pitch = resolved_dimension_t(
        thread.pitch_mm,
        provenance_t.EXPLICIT,
        dimension_meaning_t.NOMINAL,
        (thread.source,),
    )
    minor = calculated_dimension(
        thread.minor_diameter_mm(thread_role_t.INTERNAL),
        dimension_meaning_t.REFERENCE,
        thread.internal_basis,
        major,
        pitch,
    )
    across_flats = dimension("across_flats", form.illustrative["across_flats"] * d)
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
    height = dimension("nut_height", form.illustrative["nut_height"] * d)
    bearing = _bearing(row, across_flats, minor)
    insert = None
    if form.locking is locking_t.NYLON_INSERT:
        height, insert = _insert(
            request.overrides.insert_height,
            height,
            across_flats,
            d,
            None if row is None else row.hex_body_height_min,
            illustrative_body=standard is not None
            and standard.profile.illustrate_insert_collar,
        )
    if not 0.0 < minor.value_mm < d < across_flats.value_mm < math.inf:
        raise ValueError("the nut bore must fit inside across_flats")
    if not minor.value_mm < bearing.value_mm <= across_flats.value_mm:
        raise ValueError(
            "the bearing face must surround the nut bore and fit inside across_flats"
        )
    if not 0.0 < height.value_mm < math.inf:
        raise ValueError("nut_height must be finite and positive")
    if insert is not None:
        if not 0.0 < insert.height.value_mm < height.value_mm:
            raise ValueError("insert_height must be smaller than nut_height")
        if (
            not d
            < insert.ring_diameter_mm
            < insert.collar_diameter_mm
            <= across_flats.value_mm
        ):
            raise ValueError(
                "the insert collar must surround the thread and fit inside across_flats"
            )
    return nut_geometry_t(
        form=form,
        thread=request.thread,
        effective_thread=effective_thread(request.thread, standard),
        standard=standard,
        major_diameter=major,
        internal_minor_diameter=minor,
        pitch=pitch,
        across_flats=across_flats,
        across_corners=across_corners,
        height=height,
        bearing_diameter=bearing,
        insert=insert,
    )


def _bearing(
    row: nut_dimension_row_t | None,
    across_flats: resolved_dimension_t,
    minor: resolved_dimension_t,
) -> resolved_dimension_t:
    """Bearing face (chamfer) circle dw: the standard minimum when it fits
    inside s and outside the bore, else a drawing proportion of s."""
    s = across_flats.value_mm
    if row is not None and row.bearing_diameter is not None:
        value = float(row.bearing_diameter.value_mm)
        if minor.value_mm < value <= s:
            return resolved_dimension_t(
                value,
                provenance_t.STANDARD_DERIVED,
                row.bearing_diameter.meaning,
                (row.bearing_diameter.source,),
            )
    value = _ILLUSTRATIVE_BEARING * s
    if value <= minor.value_mm:
        value = (s + minor.value_mm) / 2.0
    return resolved_dimension_t(
        value,
        provenance_t.ILLUSTRATIVE,
        sources=across_flats.sources,
        basis="drawing proportion of s",
    )


def _insert(
    explicit: Decimal | None,
    height: resolved_dimension_t,
    across_flats: resolved_dimension_t,
    d: float,
    hex_body_height_min: standard_dimension_t | None,
    *,
    illustrative_body: bool,
) -> tuple[resolved_dimension_t, insert_geometry_t]:
    """The collar must be shorter than the nut. A printable contradiction is
    rejected; an illustrative height or collar yields."""
    total = height.value_mm
    if hex_body_height_min is not None:
        body = resolve_dimension(None, hex_body_height_min, 0.0, "hex body height")
        allowance = Decimal(str(total)) - hex_body_height_min.value_mm
        if allowance <= 0 or (explicit is not None and explicit > allowance):
            raise ValueError("insert_height must leave the minimum hex body height")
    if explicit is not None:
        value = float(explicit)
        if not math.isfinite(value) or value <= 0.0:
            raise ValueError("insert_height must be finite and positive")
        if value >= total:
            if height.printable:
                raise ValueError(
                    f"insert_height {value:g} mm must be smaller than the nut "
                    f"height {total:g} mm"
                )
            total = value / _ILLUSTRATIVE_MAX_INSERT_SHARE
            height = illustrative_dimension(total, height)
        collar = resolved_dimension_t(value, provenance_t.EXPLICIT)
    elif hex_body_height_min is not None:
        collar = calculated_dimension(
            float(allowance),
            dimension_meaning_t.REFERENCE,
            "overall height minus minimum hex body height",
            height,
            body,
        )
        if illustrative_body:
            collar = illustrative_dimension(collar.value_mm, collar)
    else:
        collar = resolved_dimension_t(
            _ILLUSTRATIVE_INSERT_SHARE * total,
            provenance_t.ILLUSTRATIVE,
            basis="drawing proportion of the nut height",
        )
    if (
        not collar.printable
        and collar.value_mm > _ILLUSTRATIVE_MAX_INSERT_SHARE * total
    ):
        collar = illustrative_dimension(_ILLUSTRATIVE_MAX_INSERT_SHARE * total, collar)
    collar_diameter = _ILLUSTRATIVE_COLLAR * across_flats.value_mm
    if collar_diameter <= d:
        collar_diameter = (d + across_flats.value_mm) / 2.0
    ring = d + 0.5 * (collar_diameter - d)
    return height, insert_geometry_t(collar, collar_diameter, ring)


__all__ = (
    "insert_geometry_t",
    "nut_geometry_t",
    "nut_request_t",
    "resolve_nut",
)
