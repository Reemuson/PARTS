"""The field and package contract: what each component subtype accepts.

This table is the only source of field applicability, requiredness, unit
categories, bounds, enumerations, terminal roles, package suitability and
printed captions and order. The decoder, the presenters and ``capabilities()``
read it; none of them keeps a second list.

A component kind registers one ``kind_contract_t`` in ``KIND_CONTRACTS``. The
electrical kinds are declared here; the fastener kind is derived from the
mechanical registries (``families/fastener/contract.py``).

Expected-rating lists (``offered``), package profiles and terminal roles are
engineering judgement, not datasheet requirements.
"""

from __future__ import annotations

from dataclasses import replace
from enum import Enum
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from src.families.contract_types import (
    field_definition_t,
    field_need_t,
    field_shows_t,
    field_type_t,
    field_use_t,
    kind_contract_t,
    package_profile_t,
    subtype_contract_t,
)
from src.families.fastener.contract import FASTENER

# ---------------------------------------------------------------- definitions

_T = field_type_t


def _quantity(category: str, **options: Any) -> field_definition_t:
    return field_definition_t(_T.QUANTITY, category, **options)


def _enum(*values: str) -> field_definition_t:
    return field_definition_t(_T.ENUM, values=values)


def _count(maximum: int) -> field_definition_t:
    return field_definition_t(_T.INTEGER, minimum=1, maximum=maximum)


_VOLTAGE, _CURRENT = _quantity("voltage"), _quantity("current")
_POWER, _FREQUENCY = _quantity("power"), _quantity("frequency")
_CAPACITANCE = _quantity("capacitance")
_ENFORCED_RESISTANCE = _quantity("resistance", always_enforced=True)
_MARKING = field_definition_t(_T.MARKING)

_RESISTOR_DEFINITIONS = {
    "resistance": _ENFORCED_RESISTANCE,
    # A percentage or an absolute deviation: each use states its categories.
    "tolerance": _quantity("tolerance", always_enforced=True),
    "power_rating": _quantity("power", always_enforced=True),
    "temperature_coefficient": _quantity(
        "temperature_coefficient", signed=True, always_enforced=True
    ),
    "temperature_range": field_definition_t(
        _T.RANGE, "temperature", signed=True, always_enforced=True
    ),
    "marking": _MARKING,
    "band_count": field_definition_t(_T.INTEGER, values=(4, 5)),
}
_CAPACITOR_DEFINITIONS = {
    "capacitance": _CAPACITANCE,
    "minimum_capacitance": replace(_CAPACITANCE, at_most="maximum_capacitance"),
    "maximum_capacitance": _CAPACITANCE,
    "tolerance": _RESISTOR_DEFINITIONS["tolerance"],
    "rated_voltage": _VOLTAGE,
    "temperature_range": _RESISTOR_DEFINITIONS["temperature_range"],
    "esr": _quantity("resistance"),
    "ripple_current": _CURRENT,
    "leakage_current": _CURRENT,
    "test_frequency": _FREQUENCY,
    "dielectric": field_definition_t(_T.TEXT),
    "marking": _MARKING,
}
_DIODE_DEFINITIONS = {
    "reverse_voltage": _VOLTAGE,
    "forward_current": _CURRENT,
    "forward_voltage": _VOLTAGE,
    "reverse_recovery_time": _quantity("time", always_enforced=True),
    "zener_voltage": _VOLTAGE,
    "zener_test_current": _CURRENT,
    "power_dissipation": _POWER,
    "breakdown_voltage": field_definition_t(_T.RANGE, "voltage", always_enforced=True),
    "stand_off_voltage": _VOLTAGE,
    "clamp_voltage": _VOLTAGE,
    "peak_current": _CURRENT,
    "peak_power": _POWER,
    "luminous_intensity": _quantity("luminous_intensity"),
    "wavelength": _quantity("length", units=("nm",), always_enforced=True),
    "viewing_angle": _quantity("angle", always_enforced=True),
    "minimum_capacitance": _CAPACITOR_DEFINITIONS["minimum_capacitance"],
    "maximum_capacitance": _CAPACITANCE,
    "test_voltage": _VOLTAGE,
    # Compared without case, spaces or hyphens.
    "lens": field_definition_t(
        _T.TEXT, known_values=("waterclear", "clear", "diffused")
    ),
    "directionality": _enum("unidirectional", "bidirectional"),
    "junction": _enum("pn", "schottky"),
}
_TRANSISTOR_DEFINITIONS = {
    "polarity": _enum("npn", "pnp"),
    "channel": _enum("n", "p"),
    "mode": _enum("enhancement", "depletion"),
    "base_count": _count(5),
    "collector_count": _count(3),
    "emitter_count": _count(3),
    "gate_count": _count(3),
    "power_dissipation": _POWER,
    "collector_emitter_voltage": _VOLTAGE,
    "continuous_collector_current": _CURRENT,
    "peak_collector_current": _CURRENT,
    "dc_current_gain_min": field_definition_t(
        _T.NUMBER, "ratio", at_most="dc_current_gain_max"
    ),
    "dc_current_gain_max": field_definition_t(_T.NUMBER, "ratio"),
    "transition_frequency": _FREQUENCY,
    "base_emitter_on_voltage": _VOLTAGE,
    "drain_source_voltage": _VOLTAGE,
    "continuous_drain_current": _CURRENT,
    "peak_drain_current": _CURRENT,
    "drain_source_on_resistance": _ENFORCED_RESISTANCE,
    # Negative for a P-channel or depletion-mode part.
    "gate_threshold_voltage": _quantity("voltage", signed=True),
    "gate_charge": _quantity("charge", always_enforced=True),
    "zero_gate_drain_current": _CURRENT,
    "gate_source_cutoff_voltage": _quantity(
        "voltage", signed=True, always_enforced=True
    ),
    "transconductance": _quantity("conductance", always_enforced=True),
    "collector_emitter_saturation_voltage": _VOLTAGE,
    "maximum_gate_emitter_voltage": _VOLTAGE,
    "switching_energy": _quantity("energy", always_enforced=True),
    "repetitive_peak_off_state_voltage": _VOLTAGE,
    "rms_on_state_current": _CURRENT,
    "gate_trigger_current": _CURRENT,
    "gate_trigger_voltage": _VOLTAGE,
    "holding_current": _CURRENT,
}

# ------------------------------------------------------------- field use rows

_Fields = Mapping[str, field_use_t]


def _text(caption: str | None = None, **options: Any) -> field_use_t:
    return field_use_t(shows=field_shows_t.TEXT, caption=caption, **options)


def _ratings(*rows: tuple[str, str]) -> dict[str, field_use_t]:
    return {name: _text(caption) for name, caption in rows}


def _reversed_ratings(fields: _Fields, keep: Iterable[str] = ()) -> tuple[str, ...]:
    """Default drop order: optional rating lines, the last printed first."""
    kept = frozenset(keep)
    return tuple(
        name
        for name, use in reversed(tuple(fields.items()))
        if use.shows is field_shows_t.TEXT
        and use.caption is not None
        and use.need is field_need_t.OPTIONAL
        and name not in kept
    )


_REQUIRED_TEXT = field_use_t(field_need_t.REQUIRED, field_shows_t.TEXT)
_REQUIRED_SYMBOL = field_use_t(field_need_t.REQUIRED, field_shows_t.SYMBOL)
_SYMBOL = field_use_t(shows=field_shows_t.SYMBOL)
# Meaningful for the device, but outside its printed set.
_RETAINED = field_use_t()

# ------------------------------------------------------------------- resistor

AXIAL_COMPOSER = "axial-cylindrical"
CHIP_COMPOSER = "two-terminal-smd"

_RESISTOR_COMMON: _Fields = {
    "resistance": _REQUIRED_TEXT,
    "tolerance": _text(joins="resistance", categories=("percent", "resistance")),
    **_ratings(
        ("power_rating", "P"),
        ("temperature_coefficient", "TCR"),
        ("temperature_range", "T_op"),
    ),
}
_RESISTOR_FIXED: _Fields = {
    **_RESISTOR_COMMON,
    "marking": field_use_t(
        shows=field_shows_t.ARTWORK, composers=(CHIP_COMPOSER,), unmet_is_error=True
    ),
    "band_count": field_use_t(
        shows=field_shows_t.ARTWORK,
        composers=(AXIAL_COMPOSER,),
        with_fields=("tolerance",),
        unmet_is_error=True,
    ),
}


def _resistor(
    subtype: str, label: str, synonym_of: str | None = None
) -> subtype_contract_t:
    fixed = subtype == "fixed"
    fields = _RESISTOR_FIXED if fixed else _RESISTOR_COMMON
    return subtype_contract_t(
        label=label,
        fields=MappingProxyType(dict(fields)),
        drop_order=_reversed_ratings(fields),
        package_profile="resistor_fixed" if fixed else "resistor_adjustable",
        synonym_of=synonym_of,
    )


_RESISTORS = {
    "fixed": _resistor("fixed", "Fixed Resistor"),
    "adjustable": _resistor("adjustable", "Variable Resistor"),
    "variable": _resistor("variable", "Variable Resistor", "adjustable"),
    "rheostat": _resistor("rheostat", "Rheostat"),
    "preset": _resistor("preset", "Preset Resistor"),
    "trimmer_resistor": _resistor("trimmer_resistor", "Trimmer Resistor"),
    "potentiometer": _resistor("potentiometer", "Potentiometer"),
    "trimmer_potentiometer": _resistor(
        "trimmer_potentiometer", "Trimmer Potentiometer"
    ),
    "trimmer": _resistor("trimmer", "Trimmer Potentiometer", "trimmer_potentiometer"),
}

# ------------------------------------------------------------------ capacitor

_CAPACITOR_COMPOSERS = (
    AXIAL_COMPOSER,
    "box",
    "capacitor-bead",
    "capacitor-disc",
    "capacitor-drop",
    "radial-can",
    CHIP_COMPOSER,
)
_LOSS_CAPTIONS = {
    "esr": "ESR",
    "ripple_current": "I_ripple",
    "leakage_current": "I_leak",
}


def _capacitor(
    label: str,
    profile: str,
    *,
    expected: Iterable[str] = (),
    losses: tuple[str, ...] = ("esr", "ripple_current", "leakage_current"),
    adjustable: bool = False,
    synonym_of: str | None = None,
) -> subtype_contract_t:
    """Losses are always printed when given; ``expected`` ones are offered."""
    fields: dict[str, field_use_t] = {}
    if adjustable:
        fields["minimum_capacitance"] = replace(_REQUIRED_TEXT, caption="C")
        fields["maximum_capacitance"] = replace(
            _REQUIRED_TEXT, joins="minimum_capacitance"
        )
        leader = "minimum_capacitance"
        # A line only when neither the title nor the calculated code shows it.
        fields["capacitance"] = _text("C_nom", offered=False)
        fields["tolerance"] = replace(_RETAINED, categories=("percent", "capacitance"))
    else:
        leader = "capacitance"
        fields["capacitance"] = replace(_REQUIRED_TEXT, caption="C")
        fields["tolerance"] = _text(
            joins="capacitance", categories=("percent", "capacitance")
        )
    fields["test_frequency"] = _text(joins=leader)
    fields["rated_voltage"] = _text("V_R")
    fields["temperature_range"] = _text("T_op")
    for name in losses:
        fields[name] = _text(_LOSS_CAPTIONS[name], offered=name in expected)
    fields["dielectric"] = _text()
    fields["marking"] = field_use_t(
        shows=field_shows_t.ARTWORK, composers=_CAPACITOR_COMPOSERS
    )
    return subtype_contract_t(
        label=label,
        fields=MappingProxyType(fields),
        package_profile=profile,
        synonym_of=synonym_of,
        drop_order=(
            *(("capacitance",) if adjustable else ()),
            *reversed(_LOSS_CAPTIONS),
            "temperature_range",
            "rated_voltage",
        ),
    )


_LOSSES = tuple(_LOSS_CAPTIONS)
_CAPACITORS = {
    "standard": _capacitor("Ceramic", "capacitor_ceramic", synonym_of="ceramic"),
    "ceramic": _capacitor("Ceramic", "capacitor_ceramic"),
    "monolithic": _capacitor("Multilayer Ceramic", "capacitor_multilayer"),
    "film": _capacitor("Film", "capacitor_film", expected=("esr",)),
    "mica": _capacitor("Mica", "capacitor_mica"),
    "paper": _capacitor("Paper", "capacitor_paper"),
    "electrolytic": _capacitor(
        "Aluminium Electrolytic", "capacitor_electrolytic", expected=_LOSSES
    ),
    "tantalum": _capacitor(
        "Tantalum",
        "capacitor_tantalum",
        expected=_LOSSES,
        losses=("esr", "leakage_current", "ripple_current"),
    ),
    "polymer": _capacitor("Aluminium Polymer", "capacitor_polymer", expected=_LOSSES),
    "supercapacitor": _capacitor(
        "Supercapacitor", "capacitor_supercapacitor", expected=_LOSSES
    ),
    "variable": _capacitor("Variable", "capacitor_adjustable", adjustable=True),
    "trimmer": _capacitor("Trimmer", "capacitor_adjustable", adjustable=True),
}

# ---------------------------------------------------------------------- diode

# Every diode prints every rating it is given; ``offered`` marks the ones that
# a datasheet for the subtype normally states.
_DIODE_RATINGS = (
    ("reverse_voltage", "V_R"),
    ("forward_current", "I_F"),
    ("forward_voltage", "V_F"),
    ("reverse_recovery_time", "T_rr"),
    ("zener_voltage", "V_Z"),
    ("zener_test_current", "I_ZT"),
    ("power_dissipation", "P_D"),
    ("breakdown_voltage", "V_BR"),
    ("stand_off_voltage", "V_WM"),
    ("clamp_voltage", "V_C"),
    ("peak_current", "I_pk"),
    ("peak_power", "P_pk"),
    ("luminous_intensity", "I_V"),
    ("wavelength", "λ"),
    ("viewing_angle", "θ"),
)
_GENERAL = frozenset(
    {
        "reverse_voltage",
        "forward_current",
        "forward_voltage",
        "peak_current",
        "power_dissipation",
    }
)
_RECTIFYING = _GENERAL | {"reverse_recovery_time"}
_JUNCTION_CAPACITANCE = frozenset(
    {"minimum_capacitance", "maximum_capacitance", "test_voltage"}
)
# A recovery time does not describe these subtypes. A Schottky value is
# retained, because some makers state one.
_NO_RECOVERY_TIME = frozenset({"zener", "tvs", "led", "varactor"})
# The rating that is the device's nominal value, never left off its label.
_DIODE_IDENTITY = {
    "zener": ("zener_voltage",),
    "varactor": ("minimum_capacitance",),
}
# Expected ratings that say least about the device, left off before the others.
_DIODE_MINOR = {
    "led": ("viewing_angle", "reverse_voltage"),
    "zener": ("forward_voltage", "forward_current"),
}


def _diode(
    subtype: str, label: str, profile: str, expected: Iterable[str]
) -> subtype_contract_t:
    offered = frozenset(expected)
    dual = profile == "diode_dual"
    fields: dict[str, field_use_t] = {}
    for name, caption in _DIODE_RATINGS:
        if name == "reverse_recovery_time":
            if subtype in _NO_RECOVERY_TIME:
                continue
            if subtype == "schottky":
                fields[name] = _RETAINED
                continue
        fields[name] = _text(
            caption,
            offered=name in offered,
            unless=(
                ("junction", "schottky")
                if dual and name == "reverse_recovery_time"
                else None
            ),
        )
    pair = _JUNCTION_CAPACITANCE <= offered
    fields["minimum_capacitance"] = _text(
        "C", offered=pair, with_fields=("maximum_capacitance",)
    )
    fields["maximum_capacitance"] = _text(
        offered=pair,
        joins="minimum_capacitance",
        with_fields=("minimum_capacitance",),
    )
    fields["test_voltage"] = _text(
        offered=pair,
        joins="minimum_capacitance",
        with_fields=("minimum_capacitance", "maximum_capacitance"),
    )
    # Any diode drawn in a lens body reads it; only an LED is expected to.
    fields["lens"] = field_use_t(
        shows=field_shows_t.ARTWORK, composers=("led-round",), offered=subtype == "led"
    )
    if subtype == "tvs":
        fields["directionality"] = field_use_t(
            field_need_t.CONDITIONAL,
            field_shows_t.SYMBOL,
            waived_by_metadata=("data_status", "unverified_stock_identity"),
        )
    if dual:
        fields["junction"] = _SYMBOL
    minor = _DIODE_MINOR.get(subtype, ())
    ratings = _reversed_ratings(fields, keep=_DIODE_IDENTITY.get(subtype, ()))
    return subtype_contract_t(
        label,
        MappingProxyType(fields),
        profile,
        drop_order=tuple(
            sorted(ratings, key=lambda name: (fields[name].offered, name not in minor))
        ),
    )


_DIODES = {
    "standard": _diode("standard", "Diode", "diode", _RECTIFYING),
    "rectifier": _diode("rectifier", "Rectifier Diode", "diode_rectifier", _RECTIFYING),
    "signal": _diode(
        "signal", "Signal Diode", "diode_signal", _RECTIFYING | _JUNCTION_CAPACITANCE
    ),
    "fast_recovery": _diode(
        "fast_recovery", "Fast-Recovery Diode", "diode_rectifier", _RECTIFYING
    ),
    "zener": _diode(
        "zener",
        "Zener Diode",
        "diode_zener",
        (
            "zener_voltage",
            "zener_test_current",
            "power_dissipation",
            "forward_voltage",
            "forward_current",
        ),
    ),
    "schottky": _diode(
        "schottky", "Schottky Diode", "diode_schottky", _GENERAL | _JUNCTION_CAPACITANCE
    ),
    "led": _diode(
        "led",
        "LED",
        "diode_led",
        (
            "forward_voltage",
            "forward_current",
            "reverse_voltage",
            "luminous_intensity",
            "wavelength",
            "viewing_angle",
        ),
    ),
    "photodiode": _diode(
        "photodiode",
        "Photodiode",
        "diode_photo",
        _JUNCTION_CAPACITANCE
        | {"reverse_voltage", "power_dissipation", "wavelength", "viewing_angle"},
    ),
    "varactor": _diode(
        "varactor",
        "Varactor Diode",
        "diode_small",
        _JUNCTION_CAPACITANCE | {"reverse_voltage", "forward_current"},
    ),
    "tunnel": _diode(
        "tunnel",
        "Tunnel Diode",
        "diode_small",
        _JUNCTION_CAPACITANCE
        | {"forward_current", "forward_voltage", "power_dissipation"},
    ),
    "tvs": _diode(
        "tvs",
        "TVS Diode",
        "diode_tvs",
        (
            "stand_off_voltage",
            "breakdown_voltage",
            "clamp_voltage",
            "peak_current",
            "peak_power",
        ),
    ),
    "dual_series": _diode(
        "dual_series", "Dual Series Diode", "diode_dual", _RECTIFYING
    ),
    "dual_common_cathode": _diode(
        "dual_common_cathode", "Dual Common-Cathode Diode", "diode_dual", _RECTIFYING
    ),
    "dual_common_anode": _diode(
        "dual_common_anode", "Dual Common-Anode Diode", "diode_dual", _RECTIFYING
    ),
}
_DIODE_COMPOSERS = frozenset(
    {
        AXIAL_COMPOSER,
        "melf",
        CHIP_COMPOSER,
        "three-terminal-smd",
        "round-can",
        "led-round",
        "to218",
        "to220",
        "to247",
        "bpw34",
        "press-pack",
    }
)

# ----------------------------------------------------------------- transistor

# A field that names a terminal or structure the device lacks does not apply.
# A field that is meaningful for the device but not printed is retained.
THYRISTOR_SUBTYPES = frozenset({"scr", "triac"})
_BJT: _Fields = {
    "polarity": _REQUIRED_SYMBOL,
    "base_count": _SYMBOL,
    "collector_count": _SYMBOL,
    "emitter_count": _SYMBOL,
    **_ratings(
        ("collector_emitter_voltage", "V_CEO"),
        ("continuous_collector_current", "I_C"),
        ("peak_collector_current", "I_CM"),
        ("power_dissipation", "P_D"),
        ("dc_current_gain_min", "h_FE"),
    ),
    "dc_current_gain_max": _text(
        joins="dc_current_gain_min", with_fields=("dc_current_gain_min",)
    ),
    **_ratings(
        ("transition_frequency", "f_T"),
        ("base_emitter_on_voltage", "V_BE(on)"),
    ),
    "collector_emitter_saturation_voltage": _RETAINED,
    "switching_energy": _RETAINED,
    "transconductance": _RETAINED,
}
_MOSFET: _Fields = {
    "channel": _REQUIRED_SYMBOL,
    "mode": _REQUIRED_SYMBOL,
    "gate_count": _SYMBOL,
    **_ratings(
        ("drain_source_voltage", "V_DS"),
        ("continuous_drain_current", "I_D"),
        ("peak_drain_current", "I_DM"),
        ("drain_source_on_resistance", "R_DS(on)"),
        ("power_dissipation", "P_D"),
        ("gate_threshold_voltage", "V_GS(th)"),
        ("gate_charge", "Q_G"),
    ),
    "zero_gate_drain_current": _RETAINED,
    "gate_source_cutoff_voltage": _RETAINED,
    "transconductance": _RETAINED,
    "switching_energy": _RETAINED,
}
_JFET: _Fields = {
    "channel": _REQUIRED_SYMBOL,
    **_ratings(
        ("drain_source_voltage", "V_DS"),
        ("continuous_drain_current", "I_D"),
        ("power_dissipation", "P_D"),
        ("zero_gate_drain_current", "I_DSS"),
        ("gate_source_cutoff_voltage", "V_GS(off)"),
        ("transconductance", "g_m"),
    ),
    "peak_drain_current": _RETAINED,
    "drain_source_on_resistance": _RETAINED,
    "gate_charge": _RETAINED,
    "mode": _RETAINED,
}
_IGBT: _Fields = {
    "channel": _REQUIRED_SYMBOL,
    "gate_count": _SYMBOL,
    **_ratings(
        ("collector_emitter_voltage", "V_CES"),
        ("continuous_collector_current", "I_C"),
        ("power_dissipation", "P_D"),
        ("collector_emitter_saturation_voltage", "V_CE(sat)"),
        ("maximum_gate_emitter_voltage", "V_GE(max)"),
        ("switching_energy", "E_sw"),
        ("gate_charge", "Q_G"),
    ),
    "peak_collector_current": _RETAINED,
    "gate_threshold_voltage": _RETAINED,
    "transconductance": _RETAINED,
    # Every IGBT symbol is drawn as the enhancement type.
    "mode": replace(_RETAINED, values=("enhancement",)),
}
_THYRISTOR: _Fields = {
    **_ratings(
        ("repetitive_peak_off_state_voltage", "V_DRM"),
        ("rms_on_state_current", "I_T(RMS)"),
        ("gate_trigger_current", "I_GT"),
        ("gate_trigger_voltage", "V_GT"),
        ("holding_current", "I_H"),
    ),
    "power_dissipation": _RETAINED,
    "gate_count": replace(_RETAINED, values=(1,)),
}
_BJT_DROP_ORDER = (
    "base_emitter_on_voltage",
    "peak_collector_current",
    "transition_frequency",
    "dc_current_gain_min",
    "power_dissipation",
    "continuous_collector_current",
    "collector_emitter_voltage",
)
_MOSFET_DROP_ORDER = (
    "peak_drain_current",
    "gate_charge",
    "gate_threshold_voltage",
    "power_dissipation",
    "drain_source_on_resistance",
    "continuous_drain_current",
    "drain_source_voltage",
)
_IGBT_DROP_ORDER = (
    "switching_energy",
    "maximum_gate_emitter_voltage",
    "gate_charge",
    "collector_emitter_saturation_voltage",
    "power_dissipation",
    "continuous_collector_current",
    "collector_emitter_voltage",
)


def _transistor(
    label: str, fields: _Fields, profile: str, drop_order: tuple[str, ...] = ()
) -> subtype_contract_t:
    return subtype_contract_t(
        label,
        MappingProxyType(dict(fields)),
        profile,
        drop_order=drop_order or _reversed_ratings(fields),
    )


_TRANSISTORS = {
    "bjt": _transistor("BJT", _BJT, "bjt", _BJT_DROP_ORDER),
    "darlington": _transistor("Darlington Transistor", _BJT, "bjt", _BJT_DROP_ORDER),
    "mosfet": _transistor("MOSFET", _MOSFET, "mosfet", _MOSFET_DROP_ORDER),
    "jfet": _transistor("JFET", _JFET, "jfet"),
    "igbt": _transistor("IGBT", _IGBT, "igbt", _IGBT_DROP_ORDER),
    "scr": _transistor("SCR", _THYRISTOR, "scr"),
    "triac": _transistor("TRIAC", _THYRISTOR, "triac"),
}

# ------------------------------------------------------------------- packages

# Text-only package records print a designation and draw nothing. Any subtype that
# takes a package accepts them; a profile names the ones that are usual for it.
TEXT_ONLY_CLASS = "text_only"
PACKAGE_CLASSES: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "chip": (
            "01005",
            "0201",
            "0402",
            "0603",
            "0805",
            "1206",
            "1210",
            "1812",
            "2010",
            "2512",
        ),
        "melf": ("MELF-0102", "MELF-0204", "MELF-0207"),
        "melf_diode": ("DO-213-AB",),
        "moulded_smd_diode": ("DO-214-AA", "DO-214-AB", "DO-214-AC"),
        "moulded_tantalum": (
            "EIA-3216-12",
            "EIA-3216-18",
            "EIA-3528-12",
            "EIA-3528-21",
            "EIA-6032-15",
            "EIA-6032-28",
            "EIA-7343-20",
            "EIA-7343-31",
            "EIA-7343-43",
            "EIA-7360-38",
        ),
        "dipped_tantalum": ("CAP-TANTALUM",),
        "axial_semiconductor": (
            "DO-201-AA",
            "DO-201-AD",
            "DO-204-AH",
            "DO-204-AL",
            "R-6",
            "T-18",
        ),
        "axial_resistor": ("RES-AXIAL",),
        "axial_capacitor": ("CAP-AXIAL",),
        "radial_capacitor": ("CAP-DISC", "CAP-BEAD", "CAP-RADIAL", "CAP-BOX"),
        "smd_three_lead": ("SOT-23", "SOT-323"),
        "smd_power": ("TO-243-AA",),
        "leaded_three": (
            "TO-218-AA",
            "TO-220-AB",
            "TO-225-AA",
            "TO-226-AA",
            "TO-247",
            "TO-264",
        ),
        "leaded_two": ("TO-220-AC",),
        "metal_can": ("TO-204-AA", "TO-205-AD", "TO-206-AA"),
        "led_lens": (
            "LED-3MM",
            "LED-5MM",
            "LED-8MM",
            "LED-10MM",
            "LED-5MM-FLAT",
            "LED-RECT-2X5",
        ),
        "led_surface": ("LED-2835", "PLCC-2-3528"),
        "photodiode_body": ("BPW34",),
        "press_pack": ("DO-200-AA", "DO-200-AB", "DO-200-AC"),
        TEXT_ONLY_CLASS: ("DO-200", "DO-200-AD"),
    }
)
PACKAGE_CLASS_BY_ID: Mapping[str, str] = MappingProxyType(
    {
        package_id: name
        for name, package_ids in PACKAGE_CLASSES.items()
        for package_id in package_ids
    }
)
# Accepted refinements that change neither the text nor the drawing, by
# composer: the box is a front view, so its depth is not visible.
PACKAGE_FIELDS_NOT_SHOWN: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {"box": ("body_width_mm",)}
)


def _profile(
    compatible: tuple[str, ...],
    unusual: tuple[str, ...],
    terminal_count: int,
    roles: str,
    reason: str,
    contradicting_roles: str = "",
) -> package_profile_t:
    """Build a profile from package class names and single package ids."""

    def expand(names: tuple[str, ...]) -> frozenset[str]:
        return frozenset(
            package_id
            for name in names
            for package_id in PACKAGE_CLASSES.get(name, (name,))
        )

    suited = expand(compatible)
    return package_profile_t(
        suited,
        expand(unusual) - suited,
        terminal_count,
        tuple(roles.split()),
        reason,
        tuple(contradicting_roles.split()),
    )


def _narrowed(
    base: package_profile_t, compatible: tuple[str, ...], reason: str | None = None
) -> package_profile_t:
    """A profile that accepts what ``base`` accepts but calls less of it usual."""
    chosen = _profile(compatible, (), base.terminal_count, "", "").compatible
    accepted = base.compatible | base.unusual
    if not chosen <= accepted:
        raise ValueError(f"not in the base profile: {sorted(chosen - accepted)}")
    return replace(
        base,
        compatible=chosen,
        unusual=accepted - chosen,
        reason=base.reason if reason is None else reason,
    )


# A shared outline does not make a package usual for a part: "unusual" means that a
# job may state it, not that a picker should offer it.
_RESISTOR_PROFILES = {
    "resistor_fixed": _profile(
        ("axial_resistor", "chip", "melf"),
        ("axial_semiconductor", "axial_capacitor", "melf_diode"),
        2,
        "",
        "a fixed resistor uses an axial, chip or MELF body",
    ),
    "resistor_adjustable": _profile(
        (), (), 3, "", "no potentiometer or trimmer body is catalogued"
    ),
}
_CERAMIC_CAPACITOR = _profile(
    (
        *("01005", "0201", "0402", "0603", "0805", "1206", "1210", "1812"),
        *("CAP-DISC", "CAP-BEAD", "CAP-BOX", "CAP-AXIAL"),
    ),
    ("CAP-RADIAL", "chip"),
    2,
    "",
    "it uses a disc, bead, box, axial or chip body",
)
_FILM_CAPACITOR = _profile(
    (
        *("0603", "0805", "1206", "1210", "1812"),
        *("CAP-BOX", "CAP-AXIAL", "CAP-BEAD"),
    ),
    ("CAP-DISC", "CAP-RADIAL", "chip"),
    2,
    "",
    "it uses a box, axial, dipped or chip body",
)
_ELECTROLYTIC_CAPACITOR = _profile(
    ("CAP-RADIAL", "CAP-AXIAL"),
    ("CAP-BOX", "CAP-DISC", "CAP-BEAD", "chip", "moulded_tantalum"),
    2,
    "+ -",
    "it uses a radial can or axial body",
)
_CAPACITOR_PROFILES = {
    "capacitor_ceramic": _CERAMIC_CAPACITOR,
    "capacitor_multilayer": _narrowed(
        _CERAMIC_CAPACITOR,
        (
            *("01005", "0201", "0402", "0603", "0805", "1206", "1210", "1812"),
            *("CAP-BEAD", "CAP-BOX", "CAP-AXIAL"),
        ),
    ),
    # Chip mica: Cornell Dubilier types MC and MCN, 0805, 1210, 1812 (and 2220).
    "capacitor_mica": _narrowed(
        _CERAMIC_CAPACITOR,
        ("CAP-BEAD", "0805", "1210", "1812"),
        "it uses a dipped or chip body",
    ),
    "capacitor_film": _FILM_CAPACITOR,
    "capacitor_paper": _narrowed(
        _FILM_CAPACITOR, ("CAP-AXIAL", "CAP-BOX"), "it uses an axial or box body"
    ),
    "capacitor_electrolytic": _ELECTROLYTIC_CAPACITOR,
    "capacitor_supercapacitor": _narrowed(
        _ELECTROLYTIC_CAPACITOR,
        ("CAP-RADIAL", "CAP-BOX"),
        "it uses a radial can or box body",
    ),
    "capacitor_polymer": _profile(
        ("CAP-RADIAL", "EIA-7343-20", "EIA-7343-31", "EIA-7343-43"),
        ("CAP-AXIAL", "CAP-BOX", "CAP-DISC", "CAP-BEAD", "chip", "moulded_tantalum"),
        2,
        "+ -",
        "it uses a radial can or moulded chip body",
    ),
    "capacitor_tantalum": _profile(
        (
            *("moulded_tantalum", "dipped_tantalum", "CAP-BEAD", "CAP-AXIAL"),
            *("0402", "0603", "0805"),
        ),
        ("CAP-RADIAL", "CAP-DISC", "CAP-BOX", "chip"),
        2,
        "+ -",
        "it uses a moulded chip, dipped or axial body",
    ),
    "capacitor_adjustable": _profile(
        (), ("radial_capacitor", "chip"), 2, "", "no trimmer body is catalogued"
    ),
}
# Not the name of one electrode, so it may be given to several terminals.
SHARED_ROLES = ("NC", "CASE", "TAB", "IO", "GND", "VCC")
_COMMON_ROLES = " NC CASE TAB"
# Some makers write C for the cathode.
_DIODE_ROLES = "A A1 A2 K K1 K2 C AK KA" + _COMMON_ROLES
_NOT_DIODE_ROLES = "B D E G S MT"
_DIODE_PROFILES = {
    "diode": _profile(
        (
            "axial_semiconductor",
            "melf_diode",
            "melf",
            "moulded_smd_diode",
            "smd_three_lead",
            "leaded_two",
            "press_pack",
            TEXT_ONLY_CLASS,
        ),
        ("chip", "TO-205-AD", "TO-206-AA", "TO-220-AB"),
        2,
        _DIODE_ROLES,
        "it uses a two-lead diode body, or a three-lead one with a spare lead",
        _NOT_DIODE_ROLES,
    ),
    "diode_led": _profile(
        ("led_lens", "led_surface", "0402", "0603", "0805", "1206"),
        ("chip", "smd_three_lead", "axial_semiconductor", "TO-205-AD", "TO-206-AA"),
        2,
        _DIODE_ROLES,
        "it uses a lens or chip body",
        _NOT_DIODE_ROLES,
    ),
    "diode_photo": _profile(
        (
            *("photodiode_body", "LED-3MM", "LED-5MM", "LED-5MM-FLAT"),
            *("LED-RECT-2X5", "TO-205-AD", "TO-206-AA", "1206"),
        ),
        ("led_lens", "led_surface", "chip", "smd_three_lead"),
        2,
        _DIODE_ROLES,
        "it uses a windowed or lens body",
        _NOT_DIODE_ROLES,
    ),
    "diode_dual": _profile(
        ("smd_three_lead", "TO-218-AA", "TO-220-AB", "TO-247"),
        ("TO-205-AD", "TO-206-AA"),
        3,
        _DIODE_ROLES,
        "two junctions need three terminals",
        _NOT_DIODE_ROLES,
    ),
}
_GLASS_DIODES = ("DO-204-AH", "MELF-0102", "MELF-0204", "smd_three_lead")
_SMALL_CHIPS = ("0402", "0603", "0805", "1206")
_POWER_AXIAL = ("DO-201-AA", "DO-201-AD", "DO-204-AL", "T-18")
_DIODE_PROFILES |= {
    "diode_rectifier": _narrowed(
        _DIODE_PROFILES["diode"],
        (
            *(*_POWER_AXIAL, "R-6", "melf_diode", "moulded_smd_diode"),
            *("leaded_two", "press_pack", TEXT_ONLY_CLASS),
        ),
    ),
    "diode_schottky": _narrowed(
        _DIODE_PROFILES["diode"],
        (
            *(*_GLASS_DIODES, *_SMALL_CHIPS, *_POWER_AXIAL),
            *("R-6", "melf_diode", "moulded_smd_diode", "leaded_two"),
        ),
    ),
    "diode_signal": _narrowed(
        _DIODE_PROFILES["diode"], (*_GLASS_DIODES, *_SMALL_CHIPS, "DO-204-AL")
    ),
    "diode_zener": _narrowed(
        _DIODE_PROFILES["diode"],
        # 0603: Comchip CZRU52C.
        (*_GLASS_DIODES, *_POWER_AXIAL, "melf_diode", "moulded_smd_diode", "0603"),
    ),
    "diode_small": _narrowed(_DIODE_PROFILES["diode"], (*_GLASS_DIODES, "TO-206-AA")),
    "diode_tvs": replace(
        _narrowed(
            _DIODE_PROFILES["diode"],
            (
                *(*_SMALL_CHIPS, "0201", *_POWER_AXIAL, "R-6", "smd_three_lead"),
                *("melf_diode", "moulded_smd_diode"),
            ),
        ),
        roles=tuple(f"{_DIODE_ROLES} IO GND VCC".split()),
        # D is a data line of a protection array.
        contradicting_roles=tuple("B E G S MT".split()),
    ),
}


def _transistor_profile(roles: str, contradicting_roles: str) -> package_profile_t:
    return _profile(
        ("leaded_three", "metal_can", "smd_three_lead", "smd_power"),
        (),
        3,
        roles + _COMMON_ROLES,
        "it needs a three-terminal transistor body",
        contradicting_roles,
    )


# Numbered roles match the ``*_count`` selectors of multiple-electrode parts.
_TRANSISTOR_PROFILES = {
    "bjt": _transistor_profile(
        "B C E B1 B2 B3 B4 B5 C1 C2 C3 E1 E2 E3", "G D S A K MT"
    ),
    "fet": _transistor_profile("G D S G1 G2 G3", "B C E A K MT"),
    "igbt": _transistor_profile("G C E G1 G2 G3", "B D S A K MT"),
    "scr": _transistor_profile("A K G", "B C D E S MT"),
    "triac": _transistor_profile("MT1 MT2 A1 A2 T1 T2 G", "B C D E S K"),
}

_POWER_TABS = ("TO-218-AA", "TO-220-AB", "TO-247", "TO-264")
_TRANSISTOR_PROFILES |= {
    "mosfet": _narrowed(
        _TRANSISTOR_PROFILES["fet"],
        ("leaded_three", "TO-204-AA", "TO-205-AD", "smd_three_lead", "smd_power"),
    ),
    "jfet": _narrowed(
        _TRANSISTOR_PROFILES["fet"],
        (
            *("TO-226-AA", "TO-205-AD", "TO-206-AA", "smd_three_lead", "smd_power"),
            "TO-247",  # silicon carbide, such as onsemi UJ3N065025K3S
        ),
    ),
    "igbt": _narrowed(_TRANSISTOR_PROFILES["igbt"], (*_POWER_TABS, "TO-204-AA")),
    "scr": _narrowed(
        _TRANSISTOR_PROFILES["scr"],
        ("leaded_three", "metal_can", "SOT-23", "smd_power"),
    ),
    "triac": _narrowed(
        _TRANSISTOR_PROFILES["triac"],
        ("leaded_three", "TO-204-AA", "TO-205-AD", "smd_power"),
    ),
}
del _TRANSISTOR_PROFILES["fet"]

# --------------------------------------------------------------- registration


def _kind(
    kind: str,
    label: str,
    definitions: Mapping[str, field_definition_t],
    subtypes: Mapping[str, subtype_contract_t],
    profiles: Mapping[str, package_profile_t],
    drawable_composers: frozenset[str] | None,
) -> kind_contract_t:
    return kind_contract_t(
        kind,
        label,
        MappingProxyType(definitions),
        MappingProxyType(subtypes),
        MappingProxyType(profiles),
        drawable_composers,
    )


KIND_CONTRACTS: Mapping[str, kind_contract_t] = MappingProxyType(
    {
        item.kind: item
        for item in (
            _kind(
                "resistor",
                "Resistor",
                _RESISTOR_DEFINITIONS,
                _RESISTORS,
                _RESISTOR_PROFILES,
                frozenset({AXIAL_COMPOSER, "melf", CHIP_COMPOSER}),
            ),
            _kind(
                "capacitor",
                "Capacitor",
                _CAPACITOR_DEFINITIONS,
                _CAPACITORS,
                _CAPACITOR_PROFILES,
                frozenset(_CAPACITOR_COMPOSERS),
            ),
            _kind(
                "diode",
                "Diode",
                _DIODE_DEFINITIONS,
                _DIODES,
                _DIODE_PROFILES,
                _DIODE_COMPOSERS,
            ),
            _kind(
                "transistor",
                "Transistor",
                _TRANSISTOR_DEFINITIONS,
                _TRANSISTORS,
                _TRANSISTOR_PROFILES,
                None,
            ),
            FASTENER,
        )
    }
)


def _merged_definitions() -> Mapping[str, field_definition_t]:
    """All definitions by field name; one name means the same in every kind."""
    merged: dict[str, field_definition_t] = {}
    for kind in KIND_CONTRACTS.values():
        for name, definition in kind.definitions.items():
            if merged.setdefault(name, definition) != definition:
                raise ValueError(f"field {name!r} has two definitions")
    return MappingProxyType(merged)


FIELD_DEFINITIONS = _merged_definitions()

# -------------------------------------------------------------------- queries

_NO_FIELDS: Mapping[str, field_use_t] = MappingProxyType({})


def subtype_contract(kind: str, subtype: str) -> subtype_contract_t | None:
    """The contract of one subtype, or ``None`` when either name is unknown."""
    entry = KIND_CONTRACTS.get(kind)
    return None if entry is None else entry.subtypes.get(subtype)


def fields_for(kind: str, subtype: str) -> Mapping[str, field_use_t]:
    entry = subtype_contract(kind, subtype)
    return _NO_FIELDS if entry is None else entry.fields


def subtype_label(kind: str, subtype: str) -> str:
    entry = subtype_contract(kind, subtype)
    return subtype if entry is None else entry.label


def drop_order(kind: str, subtype: str) -> tuple[str, ...]:
    """Fields whose lines a full label may leave off, least important first."""
    entry = subtype_contract(kind, subtype)
    return () if entry is None else entry.drop_order


def required_fields(
    kind: str, subtype: str, metadata: Mapping[str, Any] | None = None
) -> tuple[str, ...]:
    """Fields this label must state, after any metadata waiver."""
    result = []
    for name, use in fields_for(kind, subtype).items():
        waiver = use.waived_by_metadata
        waived = waiver is not None and (metadata or {}).get(waiver[0]) == waiver[1]
        if use.need is not field_need_t.OPTIONAL and not waived:
            result.append(name)
    return tuple(result)


def package_profile(kind: str, subtype: str) -> package_profile_t | None:
    entry = subtype_contract(kind, subtype)
    if entry is None or entry.package_profile is None:
        return None
    return KIND_CONTRACTS[kind].profiles[entry.package_profile]


class suitability_t(Enum):
    COMPATIBLE = "compatible"
    UNUSUAL = "unusual"
    INCOMPATIBLE = "incompatible"


def package_suitability(
    kind: str, subtype: str, package_id: str
) -> suitability_t | None:
    """How well a canonical package id suits a subtype; ``None`` if not stated.

    A subtype whose profile lists no package at all cannot take any.
    """
    profile = package_profile(kind, subtype)
    if profile is None:
        return None
    if not profile.compatible and not profile.unusual:
        return suitability_t.INCOMPATIBLE
    if package_id in profile.compatible:
        return suitability_t.COMPATIBLE
    if (
        package_id in profile.unusual
        or PACKAGE_CLASS_BY_ID.get(package_id) == TEXT_ONLY_CLASS
    ):
        return suitability_t.UNUSUAL
    return suitability_t.INCOMPATIBLE


def supports_composer(kind: str, composer: str) -> bool:
    """Whether the family can use packages drawn by ``composer`` at all."""
    allowed = KIND_CONTRACTS[kind].drawable_composers
    return allowed is None or composer in allowed


def polarised(kind: str, subtype: str) -> bool:
    """Whether the terminals of a two-terminal part carry ``+`` and ``-``."""
    profile = package_profile(kind, subtype)
    return profile is not None and "+" in profile.roles
