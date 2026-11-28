"""Typed fastener specification decoded at the configuration boundary."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.mechanical.appearance import finish_t, material_t
from src.mechanical.forms import FORMS, component_form_t
from src.mechanical.resolution import screw_geometry_t
from src.mechanical.standards import product_standard_t


class fastener_subtype_t(Enum):
    SOCKET_CAP_SCREW = "socket_cap_screw"
    BUTTON_HEAD_SCREW = "button_head_screw"
    FLANGED_BUTTON_HEAD_SCREW = "flanged_button_head_screw"
    COUNTERSUNK_SCREW = "countersunk_screw"
    HEX_BOLT = "hex_bolt"
    HEX_SCREW = "hex_screw"

    @property
    def form(self) -> component_form_t:
        return FORMS[self.value]

    @property
    def designation(self) -> str:
        return self.form.designation


class property_class_t(Enum):
    """ISO 898-1 steel and ISO 3506-1 stainless property classes."""

    C8_8 = "8.8"
    C10_9 = "10.9"
    C12_9 = "12.9"
    A2_70 = "A2-70"
    A2_80 = "A2-80"
    A4_70 = "A4-70"
    A4_80 = "A4-80"


_STEEL = frozenset({material_t.STEEL, material_t.ALLOY_STEEL})
COMPATIBLE_MATERIALS: dict[property_class_t, frozenset[material_t]] = {
    property_class_t.C8_8: _STEEL,
    property_class_t.C10_9: _STEEL,
    property_class_t.C12_9: _STEEL,
    property_class_t.A2_70: frozenset({material_t.STAINLESS_A2}),
    property_class_t.A2_80: frozenset({material_t.STAINLESS_A2}),
    property_class_t.A4_70: frozenset({material_t.STAINLESS_A4}),
    property_class_t.A4_80: frozenset({material_t.STAINLESS_A4}),
}
# Unambiguous inference only (D8): a stainless class names its steel group;
# ISO 898-1 classes cover carbon and alloy steels, which infers only "steel".
INFERRED_MATERIAL: dict[property_class_t, material_t] = {
    property_class_t.C8_8: material_t.STEEL,
    property_class_t.C10_9: material_t.STEEL,
    property_class_t.C12_9: material_t.STEEL,
    property_class_t.A2_70: material_t.STAINLESS_A2,
    property_class_t.A2_80: material_t.STAINLESS_A2,
    property_class_t.A4_70: material_t.STAINLESS_A4,
    property_class_t.A4_80: material_t.STAINLESS_A4,
}


@dataclass(frozen=True, slots=True)
class fastener_spec_t:
    """``geometry`` is resolved once at decode and reused (immutable)."""

    subtype: fastener_subtype_t
    geometry: screw_geometry_t
    property_class: property_class_t | None = None
    material: material_t | None = None
    material_inferred: bool = False
    finish: finish_t | None = None
    manufacturer: str | None = None
    supplier: str | None = None
    supplier_part_number: str | None = None

    @property
    def standard(self) -> product_standard_t | None:
        """The one selected standard; held by the resolved geometry."""
        return self.geometry.standard
