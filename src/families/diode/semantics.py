"""Typed diode semantic and symbol resolution."""

from src.symbols.models import (
    diode_symbol_parameters_t,
    directionality_t,
    fixed_symbol_parameters_t,
    symbol_result_t,
)
from src.symbols.resolution import resolve_symbol_request


def resolve_symbol(
    subtype: str, directionality: directionality_t | None = None
) -> symbol_result_t:
    if subtype == "tvs":
        if directionality is None:
            raise ValueError("TVS directionality must be explicit")
        return resolve_symbol_request(
            f"diode.tvs.{directionality.value}",
            diode_symbol_parameters_t(directionality),
        )
    if subtype == "dual_series":
        return resolve_symbol_request("diode.dual_series", fixed_symbol_parameters_t())
    symbols = {
        "standard": "diode.standard",
        "rectifier": "diode.standard",
        "signal": "diode.standard",
        "fast_recovery": "diode.standard",
        "zener": "diode.zener",
        "schottky": "diode.schottky",
        "led": "diode.led",
        "photodiode": "diode.photodiode",
        "varactor": "diode.varactor",
        "tunnel": "diode.tunnel",
    }
    try:
        symbol = symbols[subtype]
    except KeyError as error:
        raise ValueError(f"unsupported diode symbol semantics: {subtype!r}") from error
    return resolve_symbol_request(symbol, diode_symbol_parameters_t())
