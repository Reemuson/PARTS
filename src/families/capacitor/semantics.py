"""Typed capacitor function, polarisation, and symbol resolution."""

from src.symbols.models import (
    capacitor_symbol_parameters_t,
    capacitor_function_t,
    capacitor_polarisation_t,
    symbol_result_t,
)
from src.symbols.resolution import resolve_symbol_request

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


def resolve_symbol(subtype: str) -> symbol_result_t:
    if subtype not in FIXED_SUBTYPES | {"variable", "trimmer"}:
        raise ValueError(f"unsupported capacitor symbol semantics: {subtype!r}")
    function = capacitor_function_t(
        subtype if subtype in {"variable", "trimmer"} else "fixed"
    )
    polarisation = (
        capacitor_polarisation_t.POLARISED
        if subtype in POLARISED_SUBTYPES
        else capacitor_polarisation_t.NON_POLARISED
    )
    name = (
        "polarised"
        if polarisation is capacitor_polarisation_t.POLARISED
        else function.value
    )
    return resolve_symbol_request(
        f"capacitor.{name}", capacitor_symbol_parameters_t(function, polarisation)
    )
