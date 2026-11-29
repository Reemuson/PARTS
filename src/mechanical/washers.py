"""Plain washer dimensional resolution (docs/mechanical-fasteners.md §16).

A plain washer is an annulus: inner diameter d1, outer diameter d2 and
thickness h. It has no thread and no pitch. Its *nominal size* names the
compatible fastener (M6) and is kept separate from the actual hole d1, which
is larger. Resolution follows ``resolution.py``: explicit override, selected
standard, illustrative proportion of the nominal size, each with provenance.

The standard tables give nominal d1, d2 and h with tolerance limits (d1 max,
d2 min, h max and min). The nominal values are what is resolved and printed;
the limits only bound explicit job values. A chamfer (ISO 7090) is a drawing
detail whose size is illustrative and never printed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from src.mechanical.forms import washer_edge_t, washer_form_t
from src.mechanical.resolution import (
    dimension_overrides_t,
    illustrative_dimension,
    provenance_t,
    resolve_dimension,
    resolved_dimension_t,
)
from src.mechanical.sources import dimension_meaning_t
from src.mechanical.standard_types import washer_dimension_row_t
from src.mechanical.standards import (
    product_standard_t,
    standard_row,
)
from src.mechanical.threads import nominal_size_t

_CHAMFER_SHARE = 0.4  # chamfer width and depth / thickness (drawing only)
_CHAMFER_MAX_SHARE = 0.25  # chamfer width never exceeds this of the annulus


@dataclass(frozen=True, slots=True)
class washer_request_t:
    form: washer_form_t
    nominal_size: nominal_size_t
    standard: product_standard_t | None = None
    overrides: dimension_overrides_t = dimension_overrides_t()


@dataclass(frozen=True, slots=True)
class washer_geometry_t:
    """The single resolved geometry of one decoded washer.

    ``nominal_size`` is the compatible fastener's nominal diameter, not a hole.
    ``chamfer`` is the outside-diameter chamfer width and depth (``None`` for
    a plain edge); it is always illustrative.
    """

    form: washer_form_t
    standard: product_standard_t | None
    size: nominal_size_t
    nominal_size: resolved_dimension_t
    inner_diameter: resolved_dimension_t  # d1
    outer_diameter: resolved_dimension_t  # d2
    thickness: resolved_dimension_t  # h
    chamfer: resolved_dimension_t | None = None

    @property
    def profile_id(self) -> str | None:
        return None if self.standard is None else self.standard.profile.profile_id

    @property
    def size_text(self) -> str:
        """``M6``, ``#10`` or ``1/4″``."""
        return self.size.text

    @property
    def envelope_diameter_mm(self) -> float:
        return self.outer_diameter.value_mm


def resolve_washer(request: washer_request_t) -> washer_geometry_t:
    form = request.form
    standard = request.standard
    size = request.nominal_size
    name = size.text
    d = float(size.major_diameter_mm)
    row: washer_dimension_row_t | None = None
    if standard is not None:
        selected_row = standard_row(standard, form, size)
        assert isinstance(selected_row, washer_dimension_row_t)
        row = selected_row
    for given in request.overrides.given():
        if given not in form.overrides:
            raise ValueError(f"{given} does not apply to a {form.designation}")
    _check_bands(request.overrides, row, name)

    def dimension(field: str) -> resolved_dimension_t:
        return resolve_dimension(
            getattr(request.overrides, field),
            None if row is None else getattr(row, field),
            form.illustrative[field] * d,
            field,
        )

    nominal = resolved_dimension_t(
        d,
        provenance_t.EXPLICIT,
        dimension_meaning_t.NOMINAL,
        basis="nominal size of the compatible fastener, not a hole diameter",
    )
    inner, outer = _annulus(
        form, name, d, dimension("inner_diameter"), dimension("outer_diameter")
    )
    thickness = dimension("thickness")
    if thickness.value_mm >= outer.value_mm:
        if thickness.printable and outer.printable:
            raise ValueError(
                f"thickness {thickness.value_mm:g} mm must be smaller than the "
                f"outer diameter {outer.value_mm:g} mm"
            )
        if thickness.printable:
            outer = illustrative_dimension(2.0 * thickness.value_mm, outer)
        else:
            thickness = illustrative_dimension(
                form.illustrative["thickness"] * outer.value_mm / 2.0, thickness
            )
    if not 0.0 < d <= inner.value_mm < outer.value_mm < math.inf:
        raise ValueError(
            "washer inner_diameter must pass the nominal fastener "
            "and fit within outer_diameter"
        )
    if not 0.0 < thickness.value_mm < outer.value_mm:
        raise ValueError(
            "washer thickness must be positive and smaller than outer_diameter"
        )
    chamfer = None
    if form.edge is washer_edge_t.CHAMFERED:
        width = min(
            _CHAMFER_SHARE * thickness.value_mm,
            _CHAMFER_MAX_SHARE * (outer.value_mm - inner.value_mm) / 2.0,
        )
        chamfer = resolved_dimension_t(
            width,
            provenance_t.ILLUSTRATIVE,
            basis="drawing proportion of the thickness",
        )
    return washer_geometry_t(
        form=form,
        standard=standard,
        size=size,
        nominal_size=nominal,
        inner_diameter=inner,
        outer_diameter=outer,
        thickness=thickness,
        chamfer=chamfer,
    )


def _annulus(
    form: washer_form_t,
    name: str,
    d: float,
    inner: resolved_dimension_t,
    outer: resolved_dimension_t,
) -> tuple[resolved_dimension_t, resolved_dimension_t]:
    """The hole must pass the fastener and lie inside the outside diameter.
    A printable contradiction is rejected; an illustrative value yields."""
    if inner.printable and inner.value_mm < d:
        raise ValueError(
            f"inner_diameter {inner.value_mm:g} mm is smaller than the nominal "
            f"size {name}; the washer could not pass the fastener"
        )
    if outer.printable and outer.value_mm <= d:
        raise ValueError(
            f"outer_diameter {outer.value_mm:g} mm must exceed the nominal size {name}"
        )
    if inner.value_mm < outer.value_mm:
        return inner, outer
    if inner.printable and outer.printable:
        raise ValueError(
            f"inner_diameter {inner.value_mm:g} mm must be smaller than the "
            f"outer diameter {outer.value_mm:g} mm"
        )
    if outer.printable:
        value = min(form.illustrative["inner_diameter"] * d, (d + outer.value_mm) / 2)
        return illustrative_dimension(value, inner), outer
    ratio = form.illustrative["outer_diameter"] / form.illustrative["inner_diameter"]
    return inner, illustrative_dimension(ratio * inner.value_mm, outer)


def _check_bands(
    overrides: dimension_overrides_t, row: washer_dimension_row_t | None, name: str
) -> None:
    """Explicit values must lie within the standard's tolerance limits."""
    if row is None:
        return
    bands = (
        (
            "inner_diameter",
            row.inner_diameter_min or row.inner_diameter,
            row.inner_diameter_max,
        ),
        (
            "outer_diameter",
            row.outer_diameter_min,
            row.outer_diameter_max or row.outer_diameter,
        ),
        ("thickness", row.thickness_min, row.thickness_max),
    )
    for field, low, high in bands:
        value = getattr(overrides, field)
        if value is None or low is None or high is None:
            continue
        if not low.value_mm <= value <= high.value_mm:
            raise ValueError(
                f"{field} {value.normalize():f} mm is outside the standard "
                f"limits {low.value_mm.normalize():f} to "
                f"{high.value_mm.normalize():f} mm for {name}; remove the "
                "standard for a non-standard part"
            )


__all__ = ("resolve_washer", "washer_geometry_t", "washer_request_t")
