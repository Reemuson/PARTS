"""Fastener presentation policy (docs/mechanical-fasteners.md §1.2, §4).

Title precedence: MPN, SPN, intrinsic identity. The identity row is the
component designation, prefixed by the selected standard identifier when one
is given (edition omitted, D9). When a part number occupies the title, the
intrinsic identity heads the specification block. Pitch is always shown
(for Unified threads as the series, since the TPI is in the identity).
Only printable (explicit, standard-derived, calculated) dimensions appear.
Dimensions of an inch part print in inches (``lengths.inch_text``), of a
metric part in millimetres (§17.4).
"""

from __future__ import annotations

from decimal import Decimal

from src.families.fastener.models import fastener_spec_t
from src.mechanical.properties import finish_t, material_t
from src.mechanical.lengths import inch_text
from src.mechanical.nuts import nut_geometry_t
from src.mechanical.resolution import (
    screw_geometry_t,
    provenance_t,
    resolved_dimension_t,
    thread_coverage_t,
)
from src.mechanical.sources import dimension_meaning_t
from src.mechanical.washers import washer_geometry_t
from src.presentation.formatting import format_decimal
from src.presentation.models import label_content_t

_MATERIALS = {
    material_t.STEEL: "Steel",
    material_t.ALLOY_STEEL: "Alloy steel",
    material_t.STAINLESS_A2: "Stainless A2",
    material_t.STAINLESS_A4: "Stainless A4",
    material_t.BRASS: "Brass",
    material_t.NYLON: "Nylon",
}
_FINISHES = {
    finish_t.PLAIN: "Plain",
    finish_t.BLACK_OXIDE: "Black Oxide",
    finish_t.ZINC_PLATED: "Zinc-plated",
    finish_t.ZINC_CLEAR: "Clear Zinc",
    finish_t.ZINC_YELLOW: "Yellow Zinc",
}
SEPARATOR = " · "


def intrinsic_identity(spec: fastener_spec_t) -> str:
    """``M4 × 12`` or ``#6-32 × 1/2″`` for a screw; the thread alone (``M6``,
    ``M8 × 1``, ``1/4-20``) for a nut; the nominal size of the compatible
    fastener (``M6``, ``1/4″``) for a washer."""
    if isinstance(spec.geometry, washer_geometry_t):
        return spec.geometry.size_text
    if isinstance(spec.geometry, nut_geometry_t):
        return spec.geometry.thread.identity_text
    thread = spec.geometry.thread
    value = spec.geometry.length.value_mm
    length = inch_text(value) if thread.size.imperial else _mm_number(value)
    return f"{thread.identity_text} × {length}"


def _imperial(spec: fastener_spec_t) -> bool:
    geometry = spec.geometry
    if isinstance(geometry, washer_geometry_t):
        return geometry.size.imperial
    return geometry.thread.size.imperial


def _length(value_mm: float, imperial: bool) -> str:
    """``12 mm`` or ``1/2″``."""
    return inch_text(value_mm) if imperial else f"{_mm_number(value_mm)} mm"


def _mm_number(value_mm: float) -> str:
    return format_decimal(Decimal(repr(value_mm)))


def present_fastener(part_number: str | None, spec: fastener_spec_t) -> label_content_t:
    identity = intrinsic_identity(spec)
    title = part_number or spec.supplier_part_number or identity
    designation = spec.subtype.designation
    if spec.standard is not None:
        # A standard may name the product differently (ASME hex cap screw).
        name = spec.standard.profile.title or designation
        designation = f"{spec.standard.identity.designation} {name}"
    elif spec.declared_standard is not None:
        designation = f"{spec.declared_standard} {designation}"
    if isinstance(spec.geometry, washer_geometry_t):
        return _present_washer(
            part_number, spec, spec.geometry, title, identity, designation
        )
    first = [spec.geometry.thread.pitch_text]
    if title != identity:
        first.insert(0, identity)
    geometry = spec.geometry
    nut = isinstance(geometry, nut_geometry_t)
    if spec.property_class is not None:
        # A bare nut class (8, 04) is ambiguous on its own, so it is labelled.
        value = spec.property_class.value
        first.append(f"Class {value}" if nut else value)
    if spec.grade is not None:
        first.append(spec.grade.text)
    imperial = _imperial(spec)
    lines = [SEPARATOR.join(first)]
    finish = [
        text
        for text in (
            None if spec.material is None else _MATERIALS[spec.material],
            None if spec.finish is None else _FINISHES[spec.finish],
        )
        if text
    ]
    if finish:
        lines.append(SEPARATOR.join(finish))
    thread = (
        _nut_line(geometry, imperial)
        if isinstance(geometry, nut_geometry_t)
        else _thread_line(spec, imperial)
    )
    if thread:
        lines.append(thread)
    source = _source_line(part_number, spec)
    if source:
        lines.append(source)
    return label_content_t(
        title=title,
        component_classification=spec.subtype.designation,
        badges=(),
        printable_package_designation=None,
        specification_lines=tuple(lines),
        symbol=None,
        package_instance=None,
        secondary_text=designation,
    )


def _present_washer(
    part_number: str | None,
    spec: fastener_spec_t,
    geometry: washer_geometry_t,
    title: str,
    identity: str,
    designation: str,
) -> label_content_t:
    """Nominal size, then printable d1, d2 and h, then material, finish and
    hardness. A washer has no pitch."""
    lines: list[str] = []
    imperial = geometry.size.imperial
    diameters = [
        f"{label} = {_length(item.value_mm, imperial)}"
        for label, item in (
            ("ID", geometry.inner_diameter),
            ("OD", geometry.outer_diameter),
        )
        if _printable_size(item)
    ]
    if diameters:
        lines.append(SEPARATOR.join(diameters))
    if _printable_size(geometry.thickness):
        lines.append(f"Thickness = {_length(geometry.thickness.value_mm, imperial)}")
    if title != identity:
        # The intrinsic identity heads the block when a part number is the
        # title; it shares the first line to keep the block compact.
        lines[:1] = [SEPARATOR.join([identity, *lines[:1]])]
    finish = [
        text
        for text in (
            None if spec.material is None else _MATERIALS[spec.material],
            None if spec.finish is None else _FINISHES[spec.finish],
            None if spec.hardness is None else spec.hardness.value,
        )
        if text
    ]
    if finish:
        lines.append(SEPARATOR.join(finish))
    source = _source_line(part_number, spec)
    if source:
        lines.append(source)
    return label_content_t(
        title=title,
        component_classification=spec.subtype.designation,
        badges=(),
        printable_package_designation=None,
        specification_lines=tuple(lines),
        symbol=None,
        package_instance=None,
        secondary_text=designation,
    )


def _printable_size(dimension: resolved_dimension_t) -> bool:
    """An explicit, standard basic or nominal value; never a limit, reference value
    or drawing proportion."""
    return dimension.printable and dimension.meaning in (
        None,
        dimension_meaning_t.NOMINAL,
        dimension_meaning_t.BASIC,
    )


def _nut_line(geometry: nut_geometry_t, imperial: bool) -> str | None:
    """Wrench size s when printable; a height only when supplied by the job,
    since a standard height is a limit, not the part's actual dimension."""
    parts: list[str] = []
    if (
        _printable_size(geometry.across_flats)
        if imperial
        else geometry.across_flats.printable
    ):
        parts.append(f"s = {_length(geometry.across_flats.value_mm, imperial)}")
    if geometry.height.provenance is provenance_t.EXPLICIT:
        parts.append(f"m = {_length(geometry.height.value_mm, imperial)}")
    return SEPARATOR.join(parts) if parts else None


def _thread_line(spec: fastener_spec_t, imperial: bool) -> str | None:
    geometry = spec.geometry
    assert isinstance(geometry, screw_geometry_t)
    threaded = geometry.threaded_length
    # Coverage that follows from the component form or standard (hexagon bolt
    # and screw, set screws) is not repeated; an explicit job value is kept.
    if threaded.printable and threaded.value_mm < geometry.shank_length_mm:
        return f"Thread Length = {_length(threaded.value_mm, imperial)}"
    if geometry.coverage is thread_coverage_t.FULL:
        return None if geometry.coverage_inherent else "Fully threaded"
    if (
        geometry.coverage is thread_coverage_t.PARTIAL
        and not geometry.coverage_inherent
    ):
        return "Partially threaded"
    return None


def _source_line(part_number: str | None, spec: fastener_spec_t) -> str | None:
    parts: list[str] = []
    if spec.manufacturer:
        parts.append(spec.manufacturer)
    supplier = spec.supplier or ""
    if part_number and spec.supplier_part_number:
        supplier = f"{supplier} {spec.supplier_part_number}".strip()
    if supplier:
        parts.append(supplier)
    return SEPARATOR.join(parts) if parts else None
