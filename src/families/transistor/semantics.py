"""Typed non-thyristor transistor symbol resolution."""

from src.families.contract import THYRISTOR_SUBTYPES
from src.symbols.models import (
    bjt_symbol_parameters_t,
    channel_t,
    fet_mode_t,
    igbt_symbol_parameters_t,
    jfet_symbol_parameters_t,
    mosfet_symbol_parameters_t,
    polarity_t,
    symbol_result_t,
)
from src.symbols.resolution import resolve_symbol_request


def resolve_symbol(
    subtype: str,
    *,
    polarity: polarity_t | None,
    channel: channel_t | None,
    mode: fet_mode_t | None,
    base_count: int,
    collector_count: int,
    emitter_count: int,
    gate_count: int,
) -> symbol_result_t:
    if subtype in THYRISTOR_SUBTYPES:
        raise ValueError("thyristor semantics do not belong to the transistor family")
    if subtype in {"bjt", "darlington"}:
        if gate_count != 1:
            raise ValueError("insulated gate count is invalid for BJT transistors")
        if polarity is None:
            raise ValueError(f"{subtype} polarity must be explicit")
        return resolve_symbol_request(
            f"transistor.{subtype}",
            bjt_symbol_parameters_t(
                polarity,
                subtype == "darlington",
                base_count,
                collector_count,
                emitter_count,
            ),
        )
    if (base_count, collector_count, emitter_count) != (1, 1, 1):
        raise ValueError("BJT terminal counts are invalid for non-BJT transistors")
    if subtype == "mosfet":
        if channel is None or mode is None:
            raise ValueError("MOSFET channel and mode must be explicit")
        return resolve_symbol_request(
            "transistor.mosfet",
            mosfet_symbol_parameters_t(channel, mode, gate_count),
        )
    if subtype == "jfet":
        if gate_count != 1:
            raise ValueError("insulated gate count is invalid for JFET transistors")
        if channel is None:
            raise ValueError("JFET channel must be explicit")
        return resolve_symbol_request(
            "transistor.jfet", jfet_symbol_parameters_t(channel)
        )
    if subtype == "igbt":
        if channel is None:
            raise ValueError("IGBT channel must be explicit")
        return resolve_symbol_request(
            "transistor.igbt", igbt_symbol_parameters_t(channel, gate_count)
        )
    raise ValueError(f"unsupported transistor symbol semantics: {subtype!r}")
