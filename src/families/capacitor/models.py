"""Immutable capacitor-family semantic records."""

from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Mapping

from src.families.models import (
    label_base_t,
    printed_text_marking_t,
    spec_value_t,
    unmarked_marking_t,
)
from src.symbols.models import capacitor_function_t, capacitor_polarisation_t

capacitor_marking_t = printed_text_marking_t | unmarked_marking_t


@dataclass(frozen=True, slots=True)
class capacitor_spec_t:
    """Decoded capacitor values plus the optional physical marking.

    ``marking`` is ``None`` when the physical marking is unspecified.
    """

    values: Mapping[str, spec_value_t] = field(
        default_factory=lambda: MappingProxyType({})
    )
    marking: capacitor_marking_t | None = None


class capacitor_technology_t(Enum):
    CERAMIC = "ceramic"
    CERAMIC_MULTILAYER = "ceramic_multilayer"
    ALUMINIUM_ELECTROLYTIC = "aluminium_electrolytic"
    TANTALUM = "tantalum"
    FILM = "film"
    MICA = "mica"
    PAPER = "paper"
    SUPERCAPACITOR = "supercapacitor"


class capacitor_construction_t(Enum):
    POLYMER = "polymer"


class capacitor_safety_class_t(Enum):
    X1 = "X1"
    X2 = "X2"
    Y1 = "Y1"
    Y2 = "Y2"


class capacitor_application_t(Enum):
    CROSSOVER = "crossover"


@dataclass(frozen=True, slots=True)
class capacitor_identity_t:
    function: capacitor_function_t
    technology: capacitor_technology_t
    construction: capacitor_construction_t | None = None
    dielectric: str | None = None
    polarisation: capacitor_polarisation_t | None = None
    safety_class: capacitor_safety_class_t | None = None
    application: capacitor_application_t | None = None


@dataclass(frozen=True)
class capacitor_label_t(label_base_t):
    spec: capacitor_spec_t = capacitor_spec_t()
