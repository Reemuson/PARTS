"""Typed SCR and TRIAC symbol resolution."""

from src.families.contract import THYRISTOR_SUBTYPES
from src.symbols.models import fixed_symbol_parameters_t, symbol_result_t
from src.symbols.resolution import resolve_symbol_request


def resolve_symbol(subtype: str, *, gate_count: int = 1) -> symbol_result_t:
    if subtype not in THYRISTOR_SUBTYPES:
        raise ValueError(f"unsupported thyristor semantics: {subtype!r}")
    if gate_count != 1:
        raise ValueError("insulated gate count is invalid for thyristors")
    return resolve_symbol_request(f"transistor.{subtype}", fixed_symbol_parameters_t())
