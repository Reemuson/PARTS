"""Explicit typed semantic-to-symbol resolution."""

from src.symbols.catalogue import SYMBOL_CATALOGUE, symbol_catalogue_t
from src.symbols.models import (
    bjt_symbol_parameters_t,
    capacitor_function_t,
    capacitor_polarisation_t,
    capacitor_symbol_parameters_t,
    channel_t,
    diode_junction_t,
    diode_symbol_parameters_t,
    directionality_t,
    dual_diode_symbol_parameters_t,
    dual_diode_topology_t,
    fet_mode_t,
    fixed_symbol_parameters_t,
    igbt_symbol_parameters_t,
    jfet_symbol_parameters_t,
    mosfet_symbol_parameters_t,
    polarity_t,
    supported_symbol_request_t,
    symbol_id_t,
    symbol_parameters_t,
    symbol_result_t,
)


def resolve_symbol_request(
    symbol: str,
    parameters: symbol_parameters_t,
    catalogue: symbol_catalogue_t = SYMBOL_CATALOGUE,
) -> supported_symbol_request_t:
    definition = catalogue.resolve(symbol_id_t(symbol))
    if not isinstance(parameters, definition.parameter_type):
        raise TypeError(f"symbol {symbol!r} received incompatible parameters")
    return supported_symbol_request_t(
        definition.symbol_id, definition.composer_id, parameters
    )


def resolve_resistor_symbol(subtype: str) -> symbol_result_t:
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
    symbol = symbols.get(subtype)
    if symbol is None:
        raise ValueError(f"unsupported resistor symbol semantics: {subtype!r}")
    return resolve_symbol_request(symbol, fixed_symbol_parameters_t())


DUAL_DIODE_SUBTYPES = {
    "dual_series": dual_diode_topology_t.SERIES,
    "dual_common_cathode": dual_diode_topology_t.COMMON_CATHODE,
    "dual_common_anode": dual_diode_topology_t.COMMON_ANODE,
}


def resolve_diode_symbol(
    subtype: str,
    directionality: directionality_t | None = None,
    junction: diode_junction_t | None = None,
) -> symbol_result_t:
    if subtype == "tvs":
        if directionality is None:
            raise ValueError("TVS directionality must be explicit")
        name = f"diode.tvs.{directionality.value}"
        return resolve_symbol_request(name, diode_symbol_parameters_t(directionality))
    if subtype in DUAL_DIODE_SUBTYPES:
        topology = DUAL_DIODE_SUBTYPES[subtype]
        return resolve_symbol_request(
            f"diode.dual_{topology.value}",
            dual_diode_symbol_parameters_t(topology, junction or diode_junction_t.PN),
        )
    if junction is not None:
        raise ValueError("diode junction applies only to dual diode subtypes")
    names = {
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
    symbol = names.get(subtype)
    if symbol is None:
        raise ValueError(f"unsupported diode symbol semantics: {subtype!r}")
    return resolve_symbol_request(symbol, diode_symbol_parameters_t())


def resolve_transistor_symbol(
    subtype: str,
    *,
    polarity: polarity_t | None = None,
    channel: channel_t | None = None,
    mode: fet_mode_t | None = None,
    base_count: int = 1,
    collector_count: int = 1,
    emitter_count: int = 1,
    gate_count: int = 1,
) -> symbol_result_t:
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
            "transistor.mosfet", mosfet_symbol_parameters_t(channel, mode, gate_count)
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
    if subtype in {"scr", "triac"}:
        if gate_count != 1:
            raise ValueError("insulated gate count is invalid for thyristors")
        return resolve_symbol_request(
            f"transistor.{subtype}", fixed_symbol_parameters_t()
        )
    raise ValueError(f"unsupported transistor symbol semantics: {subtype!r}")


def resolve_capacitor_symbol(
    function: capacitor_function_t, polarisation: capacitor_polarisation_t
) -> symbol_result_t:
    if (
        function in {capacitor_function_t.VARIABLE, capacitor_function_t.TRIMMER}
        and polarisation is capacitor_polarisation_t.POLARISED
    ):
        raise ValueError("variable and trimmer capacitor symbols cannot be polarised")
    name = (
        "polarised"
        if polarisation is capacitor_polarisation_t.POLARISED
        else function.value
    )
    return resolve_symbol_request(
        f"capacitor.{name}", capacitor_symbol_parameters_t(function, polarisation)
    )
