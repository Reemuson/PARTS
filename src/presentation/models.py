"""Immutable final semantic content returned by family presenters."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.symbols.models import symbol_result_t
from src.packages.models import resolved_package_instance_t, text_only_package_t


class capacitor_function_t(Enum):
    FIXED = "fixed"
    VARIABLE = "variable"
    TRIMMER = "trimmer"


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


class capacitor_polarisation_t(Enum):
    NON_POLARISED = "non_polarised"
    POLARISED = "polarised"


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


@dataclass(frozen=True, slots=True)
class presented_package_annotation_t:
    terminal_labels: tuple[tuple[str, str], ...]
    body_colour: str | None = None


@dataclass(frozen=True, slots=True)
class label_content_t:
    title: str
    component_classification: str | None
    badges: tuple[str, ...]
    printable_package_designation: str | None
    specification_lines: tuple[str, ...]
    symbol: symbol_result_t | None
    package_instance: resolved_package_instance_t | None
    package_annotation: presented_package_annotation_t | None
    capacitor_identity: capacitor_identity_t | None = None
    # Optional identity-row text replacing the package designation, for a
    # family whose established layout shows classification there instead.
    secondary_text: str | None = None

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("presented title must contain text")
        if any(not line.strip() for line in self.specification_lines):
            raise ValueError("specification lines cannot be blank")
        if len(self.specification_lines) > 6:
            raise ValueError("visible specification policy exceeds six lines")


def printable_package_designation(label: object) -> str | None:
    """Return the designation from a drawable or explicit text-only record."""
    instance = getattr(label, "package_instance", None)
    if isinstance(instance, resolved_package_instance_t):
        return instance.definition.printable_designation.value
    if isinstance(instance, text_only_package_t):
        return instance.printable_designation.value
    return None


def drawable_package_instance(label: object) -> resolved_package_instance_t | None:
    """Return a package definition that has a physical composer."""
    instance = getattr(label, "package_instance", None)
    return (
        instance if isinstance(instance, resolved_package_instance_t) else None
    )


# Units written without a separating space (SI Brochure 5.4.3: plane angle in
# degrees, minutes and seconds). Every other unit, including %, keeps a space.
_UNSPACED_UNITS = frozenset({"°", "′", "″"})


def format_quantity(value: object) -> str:
    """Return the visible text for one decoded quantity."""
    magnitude = format(getattr(value, "magnitude"), "f")
    unit = getattr(value, "unit")
    separator = "" if unit in _UNSPACED_UNITS else " "
    return f"{magnitude}{separator}{unit}"
