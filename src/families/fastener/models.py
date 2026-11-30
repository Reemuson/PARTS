"""Typed fastener specification decoded at the configuration boundary."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.families.models import label_base_t
from src.mechanical.forms import (
    FORMS,
    component_form_t,
    nut_form_t,
    washer_form_t,
)
from src.mechanical.nuts import nut_geometry_t
from src.mechanical.properties import (
    finish_t,
    hardness_class_t,
    inch_grade_t,
    material_t,
    property_class_t,
)
from src.mechanical.resolution import screw_geometry_t
from src.mechanical.standard_types import product_standard_t
from src.mechanical.washers import washer_geometry_t


class fastener_subtype_t(Enum):
    SOCKET_CAP_SCREW = "socket_cap_screw"
    BUTTON_HEAD_SCREW = "button_head_screw"
    FLANGED_BUTTON_HEAD_SCREW = "flanged_button_head_screw"
    COUNTERSUNK_SCREW = "countersunk_screw"
    HEX_BOLT = "hex_bolt"
    HEX_SCREW = "hex_screw"
    FLAT_POINT_SET_SCREW = "flat_point_set_screw"
    CONE_POINT_SET_SCREW = "cone_point_set_screw"
    DOG_POINT_SET_SCREW = "dog_point_set_screw"
    CUP_POINT_SET_SCREW = "cup_point_set_screw"
    HEX_NUT = "hex_nut"
    HIGH_HEX_NUT = "high_hex_nut"
    THIN_HEX_NUT = "thin_hex_nut"
    NYLON_INSERT_LOCK_NUT = "nylon_insert_lock_nut"
    THIN_NYLON_INSERT_LOCK_NUT = "thin_nylon_insert_lock_nut"
    PLAIN_WASHER = "plain_washer"
    CHAMFERED_PLAIN_WASHER = "chamfered_plain_washer"
    SMALL_SERIES_PLAIN_WASHER = "small_series_plain_washer"
    LARGE_SERIES_PLAIN_WASHER = "large_series_plain_washer"

    @property
    def form(self) -> component_form_t | nut_form_t | washer_form_t:
        return FORMS[self.value]

    @property
    def is_nut(self) -> bool:
        return isinstance(self.form, nut_form_t)

    @property
    def is_washer(self) -> bool:
        return isinstance(self.form, washer_form_t)

    @property
    def designation(self) -> str:
        return self.form.designation


@dataclass(frozen=True, slots=True)
class fastener_spec_t:
    """``geometry`` is resolved once at decode and reused (immutable): a
    screw, nut or washer geometry by subtype. ``hardness`` is a washer's
    Vickers class; screws and nuts use ``property_class`` (ISO metric) or
    ``grade`` (inch)."""

    subtype: fastener_subtype_t
    geometry: screw_geometry_t | nut_geometry_t | washer_geometry_t
    property_class: property_class_t | None = None
    grade: inch_grade_t | None = None
    material: material_t | None = None
    material_inferred: bool = False
    hardness: hardness_class_t | None = None
    finish: finish_t | None = None
    manufacturer: str | None = None
    supplier: str | None = None
    supplier_part_number: str | None = None
    declared_standard: str | None = None

    @property
    def screw(self) -> screw_geometry_t:
        """The geometry of a screw subtype; ``TypeError`` for a nut."""
        if not isinstance(self.geometry, screw_geometry_t):
            raise TypeError(f"{self.subtype.value} is not a screw")
        return self.geometry

    @property
    def nut(self) -> nut_geometry_t:
        """The geometry of a nut subtype; ``TypeError`` for a screw."""
        if not isinstance(self.geometry, nut_geometry_t):
            raise TypeError(f"{self.subtype.value} is not a nut")
        return self.geometry

    @property
    def washer(self) -> washer_geometry_t:
        """The geometry of a washer subtype; ``TypeError`` otherwise."""
        if not isinstance(self.geometry, washer_geometry_t):
            raise TypeError(f"{self.subtype.value} is not a washer")
        return self.geometry

    @property
    def standard(self) -> product_standard_t | None:
        """The registered profile selection held by the resolved geometry."""
        return self.geometry.standard


@dataclass(frozen=True, kw_only=True)
class fastener_label_t(label_base_t):
    """Mechanical label: no package, pinout or symbol (base defaults)."""

    spec: fastener_spec_t
