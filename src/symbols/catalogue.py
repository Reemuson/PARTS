"""Immutable canonical symbol catalogue."""

from dataclasses import dataclass

from src.symbols.models import symbol_composer_id_t, symbol_id_t
from src.symbols.models import (
    bjt_symbol_parameters_t,
    capacitor_symbol_parameters_t,
    diode_symbol_parameters_t,
    dual_diode_symbol_parameters_t,
    fixed_symbol_parameters_t,
    igbt_symbol_parameters_t,
    jfet_symbol_parameters_t,
    mosfet_symbol_parameters_t,
)


@dataclass(frozen=True, slots=True)
class symbol_definition_t:
    symbol_id: symbol_id_t
    composer_id: symbol_composer_id_t
    parameter_type: type[object]


@dataclass(frozen=True, slots=True)
class symbol_catalogue_t:
    definitions: tuple[symbol_definition_t, ...]

    def __post_init__(self) -> None:
        ids = tuple(item.symbol_id for item in self.definitions)
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate symbol ID")

    def resolve(self, symbol_id: symbol_id_t) -> symbol_definition_t:
        for definition in self.definitions:
            if definition.symbol_id == symbol_id:
                return definition
        raise KeyError(symbol_id.value)


def _definition(
    symbol: str, composer: str, parameter_type: type[object]
) -> symbol_definition_t:
    return symbol_definition_t(
        symbol_id_t(symbol), symbol_composer_id_t(composer), parameter_type
    )


SYMBOL_CATALOGUE = symbol_catalogue_t(
    tuple(
        _definition(symbol, composer, parameter_type)
        for symbol, composer, parameter_type in (
            ("resistor.fixed", "resistor.fixed", fixed_symbol_parameters_t),
            (
                "resistor.adjustable",
                "resistor.adjustable",
                fixed_symbol_parameters_t,
            ),
            ("resistor.preset", "resistor.preset", fixed_symbol_parameters_t),
            (
                "resistor.potentiometer",
                "resistor.potentiometer",
                fixed_symbol_parameters_t,
            ),
            (
                "resistor.trimmer_potentiometer",
                "resistor.trimmer_potentiometer",
                fixed_symbol_parameters_t,
            ),
            ("diode.standard", "diode.standard", diode_symbol_parameters_t),
            ("diode.dual_series", "diode.dual", dual_diode_symbol_parameters_t),
            (
                "diode.dual_common_cathode",
                "diode.dual",
                dual_diode_symbol_parameters_t,
            ),
            (
                "diode.dual_common_anode",
                "diode.dual",
                dual_diode_symbol_parameters_t,
            ),
            ("diode.zener", "diode.zener", diode_symbol_parameters_t),
            ("diode.schottky", "diode.schottky", diode_symbol_parameters_t),
            ("diode.led", "diode.led", diode_symbol_parameters_t),
            ("diode.photodiode", "diode.photodiode", diode_symbol_parameters_t),
            ("diode.varactor", "diode.varactor", diode_symbol_parameters_t),
            ("diode.tunnel", "diode.tunnel", diode_symbol_parameters_t),
            ("diode.tvs.unidirectional", "diode.zener", diode_symbol_parameters_t),
            (
                "diode.tvs.bidirectional",
                "diode.tvs.bidirectional",
                diode_symbol_parameters_t,
            ),
            ("transistor.bjt", "transistor.bjt", bjt_symbol_parameters_t),
            ("transistor.darlington", "transistor.bjt", bjt_symbol_parameters_t),
            ("transistor.mosfet", "transistor.mosfet", mosfet_symbol_parameters_t),
            ("transistor.jfet", "transistor.jfet", jfet_symbol_parameters_t),
            ("transistor.igbt", "transistor.igbt", igbt_symbol_parameters_t),
            ("transistor.scr", "transistor.scr", fixed_symbol_parameters_t),
            ("transistor.triac", "transistor.triac", fixed_symbol_parameters_t),
            ("capacitor.fixed", "capacitor", capacitor_symbol_parameters_t),
            ("capacitor.polarised", "capacitor", capacitor_symbol_parameters_t),
            ("capacitor.variable", "capacitor", capacitor_symbol_parameters_t),
            ("capacitor.trimmer", "capacitor", capacitor_symbol_parameters_t),
        )
    )
)
