"""Immutable registry of pure v0.2 symbol composers."""

from src.symbols.composers.api import (
    symbol_composer_registration_t,
    symbol_composer_registry_t,
)
from src.symbols.composers.capacitor import compose_capacitor
from src.symbols.composers.diode import (
    compose_bidirectional_tvs,
    compose_dual_series,
    compose_led,
    compose_photodiode,
    compose_schottky,
    compose_standard,
    compose_varactor,
    compose_tunnel,
    compose_zener,
)
from src.symbols.composers.resistor import (
    compose_adjustable_resistor,
    compose_potentiometer,
    compose_preset_resistor,
    compose_resistor,
    compose_trimmer_potentiometer,
)
from src.symbols.composers.transistor import (
    compose_bjt,
    compose_igbt,
    compose_jfet,
    compose_mosfet,
    compose_scr,
    compose_triac,
)
from src.symbols.models import symbol_composer_id_t


def _registration(identity, compose):
    return symbol_composer_registration_t(symbol_composer_id_t(identity), compose)


SYMBOL_COMPOSERS = symbol_composer_registry_t(
    tuple(
        _registration(identity, compose)
        for identity, compose in (
            ("resistor.fixed", compose_resistor),
            ("resistor.adjustable", compose_adjustable_resistor),
            ("resistor.preset", compose_preset_resistor),
            ("resistor.potentiometer", compose_potentiometer),
            (
                "resistor.trimmer_potentiometer",
                compose_trimmer_potentiometer,
            ),
            ("diode.standard", compose_standard),
            ("diode.dual_series", compose_dual_series),
            ("diode.zener", compose_zener),
            ("diode.schottky", compose_schottky),
            ("diode.led", compose_led),
            ("diode.photodiode", compose_photodiode),
            ("diode.varactor", compose_varactor),
            ("diode.tunnel", compose_tunnel),
            ("diode.tvs.bidirectional", compose_bidirectional_tvs),
            ("transistor.bjt", compose_bjt),
            ("transistor.mosfet", compose_mosfet),
            ("transistor.jfet", compose_jfet),
            ("transistor.igbt", compose_igbt),
            ("transistor.scr", compose_scr),
            ("transistor.triac", compose_triac),
            ("capacitor", compose_capacitor),
        )
    )
)
