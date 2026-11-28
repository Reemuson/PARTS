"""Typed capacitor function, polarisation, identity, and symbol resolution."""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.families.capacitor.models import (
    capacitor_application_t,
    capacitor_construction_t,
    capacitor_identity_t,
    capacitor_safety_class_t,
    capacitor_technology_t,
)
from src.symbols.models import (
    capacitor_symbol_parameters_t,
    capacitor_function_t,
    capacitor_polarisation_t,
    symbol_result_t,
)
from src.symbols.resolution import resolve_symbol_request

if TYPE_CHECKING:
    from src.config.models import capacitor_label_t

FIXED_SUBTYPES = frozenset(
    {
        "standard",
        "ceramic",
        "monolithic",
        "film",
        "mica",
        "paper",
        "electrolytic",
        "tantalum",
        "polymer",
        "supercapacitor",
    }
)
POLARISED_SUBTYPES = frozenset(
    {"electrolytic", "tantalum", "polymer", "supercapacitor"}
)


_TECHNOLOGIES = {
    "standard": capacitor_technology_t.CERAMIC,
    "ceramic": capacitor_technology_t.CERAMIC,
    "monolithic": capacitor_technology_t.CERAMIC_MULTILAYER,
    "film": capacitor_technology_t.FILM,
    "crossover": capacitor_technology_t.FILM,
    "mica": capacitor_technology_t.MICA,
    "paper": capacitor_technology_t.PAPER,
    "electrolytic": capacitor_technology_t.ALUMINIUM_ELECTROLYTIC,
    "tantalum": capacitor_technology_t.TANTALUM,
    "polymer": capacitor_technology_t.ALUMINIUM_ELECTROLYTIC,
    "supercapacitor": capacitor_technology_t.SUPERCAPACITOR,
    "variable": capacitor_technology_t.CERAMIC,
    "trimmer": capacitor_technology_t.CERAMIC,
}


def _function(subtype: str) -> capacitor_function_t:
    return capacitor_function_t(
        subtype if subtype in {"variable", "trimmer"} else "fixed"
    )


def _polarisation(subtype: str) -> capacitor_polarisation_t:
    return (
        capacitor_polarisation_t.POLARISED
        if subtype in POLARISED_SUBTYPES
        else capacitor_polarisation_t.NON_POLARISED
    )


def resolve_identity(label: capacitor_label_t) -> capacitor_identity_t:
    """Resolve the typed capacitor identity from the decoded label."""
    subtype = label.subtype
    technology = _TECHNOLOGIES.get(subtype)
    if technology is None:
        raise ValueError(f"unsupported capacitor presentation subtype: {subtype}")
    dielectric_value = label.spec.values.get("dielectric")
    dielectric = dielectric_value if isinstance(dielectric_value, str) else None
    safety = (
        capacitor_safety_class_t(dielectric)
        if dielectric in {"X1", "X2", "Y1", "Y2"}
        else None
    )
    return capacitor_identity_t(
        _function(subtype),
        technology,
        capacitor_construction_t.POLYMER if subtype == "polymer" else None,
        None if safety is not None else dielectric,
        _polarisation(subtype),
        safety,
        capacitor_application_t.CROSSOVER if subtype == "crossover" else None,
    )


def resolve_symbol(subtype: str) -> symbol_result_t:
    if subtype not in FIXED_SUBTYPES | {"variable", "trimmer"}:
        raise ValueError(f"unsupported capacitor symbol semantics: {subtype!r}")
    function = _function(subtype)
    polarisation = _polarisation(subtype)
    name = (
        "polarised"
        if polarisation is capacitor_polarisation_t.POLARISED
        else function.value
    )
    return resolve_symbol_request(
        f"capacitor.{name}", capacitor_symbol_parameters_t(function, polarisation)
    )
