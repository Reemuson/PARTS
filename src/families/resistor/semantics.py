"""Typed resistor semantic resolution."""

from src.symbols.models import fixed_symbol_parameters_t, symbol_result_t
from src.symbols.resolution import resolve_symbol_request


def resolve_symbol(subtype: str) -> symbol_result_t:
    symbols = {
        "fixed": "resistor.fixed",
        "adjustable": "resistor.adjustable",
        "variable": "resistor.adjustable",
        "rheostat": "resistor.adjustable",
        "preset": "resistor.preset",
        "trimmer_resistor": "resistor.preset",
        "potentiometer": "resistor.potentiometer",
        "trimmer_potentiometer": "resistor.trimmer_potentiometer",
        "trimmer": "resistor.trimmer_potentiometer",
    }
    try:
        symbol = symbols[subtype]
    except KeyError as error:
        raise ValueError(
            f"unsupported resistor symbol semantics: {subtype!r}"
        ) from error
    return resolve_symbol_request(symbol, fixed_symbol_parameters_t())
