"""Fastener presentation policy (docs/mechanical-fasteners.md §1.2, §4).

Title precedence: MPN, SPN, intrinsic identity. The identity row is the
component designation, prefixed by the selected standard identifier when one
is given (edition omitted, D9). When a part number occupies the title, the
intrinsic identity heads the specification block. Pitch is always shown.
Only printable (explicit, standard-derived, calculated) dimensions appear.
"""

from __future__ import annotations

from decimal import Decimal

from src.families.fastener.models import fastener_spec_t
from src.mechanical.appearance import finish_t, material_t
from src.mechanical.resolution import thread_coverage_t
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
    finish_t.BLACK_OXIDE: "Black oxide",
    finish_t.ZINC_CLEAR: "Clear zinc",
    finish_t.ZINC_YELLOW: "Yellow zinc",
}
SEPARATOR = " · "


def intrinsic_identity(spec: fastener_spec_t) -> str:
    length = _number(Decimal(repr(spec.geometry.length.value_mm)))
    return f"{spec.geometry.thread.identity_text} × {length}"


def present_fastener(part_number: str | None, spec: fastener_spec_t) -> label_content_t:
    identity = intrinsic_identity(spec)
    title = part_number or spec.supplier_part_number or identity
    designation = spec.subtype.designation
    if spec.standard is not None:
        designation = f"{spec.standard.identity.designation} {designation}"
    first = [spec.geometry.thread.pitch_text]
    if title != identity:
        first.insert(0, identity)
    if spec.property_class is not None:
        first.append(spec.property_class.value)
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
    thread = _thread_line(spec)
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


def _thread_line(spec: fastener_spec_t) -> str | None:
    geometry = spec.geometry
    threaded = geometry.threaded_length
    # Coverage that follows from the component form or standard (hexagon bolt
    # and screw, set screws) is not repeated; an explicit job value is kept.
    if geometry.coverage is thread_coverage_t.FULL:
        return None if geometry.coverage_inherent else "Fully threaded"
    if threaded.printable and threaded.value_mm < geometry.shank_length_mm:
        return f"Thread Length = {_number(Decimal(repr(threaded.value_mm)))} mm"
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


def _number(value: Decimal) -> str:
    return format(value.normalize(), "f")
