"""Typed diode semantic and symbol resolution."""

from src.symbols.models import (
    diode_junction_t,
    diode_symbol_parameters_t,
    directionality_t,
    dual_diode_symbol_parameters_t,
    symbol_result_t,
)
from src.symbols.resolution import DUAL_DIODE_SUBTYPES, resolve_symbol_request


def resolve_symbol(
    subtype: str,
    directionality: directionality_t | None = None,
    junction: diode_junction_t | None = None,
) -> symbol_result_t:
    if subtype == "tvs":
        if directionality is None:
            raise ValueError("TVS directionality must be explicit")
        return resolve_symbol_request(
            f"diode.tvs.{directionality.value}",
            diode_symbol_parameters_t(directionality),
        )
    if subtype in DUAL_DIODE_SUBTYPES:
        topology = DUAL_DIODE_SUBTYPES[subtype]
        return resolve_symbol_request(
            f"diode.dual_{topology.value}",
            dual_diode_symbol_parameters_t(topology, junction or diode_junction_t.PN),
        )
    if junction is not None:
        raise ValueError("diode junction applies only to dual diode subtypes")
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
