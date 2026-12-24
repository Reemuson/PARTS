"""Registry of component families implemented by the primitive-plan route."""

from __future__ import annotations

from dataclasses import dataclass

from src.families.api import family_handler_t, family_label_t
from src.families.contract import THYRISTOR_SUBTYPES
from src.families.capacitor.handler import CAPACITOR_FAMILY
from src.families.diode.handler import DIODE_FAMILY
from src.families.fastener.handler import FASTENER_FAMILY
from src.families.resistor.handler import RESISTOR_FAMILY
from src.families.thyristor.handler import THYRISTOR_FAMILY
from src.families.transistor.handler import TRANSISTOR_FAMILY
from src.families.vacuum_tube.handler import VACUUM_TUBE_FAMILY


@dataclass(frozen=True, slots=True)
class family_registration_t:
    family_id: str
    handler: family_handler_t


@dataclass(frozen=True, slots=True)
class family_registry_t:
    registrations: tuple[family_registration_t, ...]

    def __post_init__(self) -> None:
        identities = tuple(item.family_id for item in self.registrations)
        if len(identities) != len(set(identities)):
            raise ValueError("duplicate component-family registration")

    @property
    def kinds(self) -> frozenset[str]:
        """Component kinds this registry can render (a thyristor is a transistor)."""
        return frozenset(
            "transistor" if item.family_id == "thyristor" else item.family_id
            for item in self.registrations
        )

    def resolve(self, label: family_label_t) -> family_handler_t:
        family_id = _family_id(label.kind, label.subtype)
        for registration in self.registrations:
            if registration.family_id == family_id:
                return registration.handler
        raise ValueError(f"unsupported component family: {label.kind}/{label.subtype}")


def _family_id(kind: str, subtype: str) -> str:
    if kind == "transistor" and subtype in THYRISTOR_SUBTYPES:
        return "thyristor"
    return kind


FAMILY_HANDLERS = family_registry_t(
    (
        family_registration_t("resistor", RESISTOR_FAMILY),
        family_registration_t("diode", DIODE_FAMILY),
        family_registration_t("transistor", TRANSISTOR_FAMILY),
        family_registration_t("capacitor", CAPACITOR_FAMILY),
        family_registration_t("thyristor", THYRISTOR_FAMILY),
        family_registration_t("fastener", FASTENER_FAMILY),
        family_registration_t("vacuum_tube", VACUUM_TUBE_FAMILY),
    )
)
