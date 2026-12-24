"""Subtypes and rating fields: which apply, how they print, what may be dropped."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class cathode_rule_t(Enum):
    HEATED = "heated"
    COLD = "cold"
    EITHER = "either"


@dataclass(frozen=True, slots=True)
class field_t:
    """One rating or characteristic. ``category`` None is a plain number.

    ``is_limit`` is false for values that describe how the tube behaves, so
    that the maker's rating system is never printed as if it covered them.
    """

    caption: str
    category: str | None
    is_minimum: bool = False
    is_maximum: bool = False
    is_limit: bool = True


FIELDS: dict[str, field_t] = {
    "anode_voltage": field_t("V_a", "voltage"),
    "anode_dissipation": field_t("P_a", "power"),
    "total_anode_dissipation": field_t("P_{a,tot}", "power"),
    "screen_voltage": field_t("V_g2", "voltage"),
    "screen_dissipation": field_t("P_g2", "power"),
    "cathode_current": field_t("I_k", "current"),
    "anode_current": field_t("I_a", "current"),
    "average_anode_current": field_t("I_{a,av}", "current"),
    "peak_anode_current": field_t("I_{a,peak}", "current"),
    "output_current": field_t("I_o", "current"),
    "peak_inverse_voltage": field_t("PIV", "voltage"),
    "peak_forward_voltage": field_t("PFV", "voltage"),
    "heater_cathode_voltage": field_t("V_hk", "voltage"),
    "deflector_voltage": field_t("V_D", "voltage"),
    "target_voltage": field_t("V_target", "voltage"),
    "minimum_target_voltage": field_t("V_target", "voltage", is_minimum=True),
    "maintaining_voltage": field_t("V_burn", "voltage", is_limit=False),
    "maintaining_voltage_range": field_t("V_burn range", "voltage", is_limit=False),
    "ignition_voltage": field_t("V_ign", "voltage", is_maximum=True, is_limit=False),
    "extinguishing_voltage": field_t(
        "V_ext", "voltage", is_minimum=True, is_limit=False
    ),
    "minimum_supply_voltage": field_t("Supply", "voltage", is_minimum=True),
    "operating_current": field_t("I", "current"),
    "starting_current": field_t("I_start", "current"),
    "minimum_cathode_current": field_t("I_k", "current", is_minimum=True),
    "average_cathode_current": field_t("I_{k,av}", "current"),
    "peak_cathode_current": field_t("I_{k,peak}", "current"),
    "decimal_point_current": field_t("I_dp", "current"),
    "total_dissipation": field_t("P_tot", "power"),
    "voltage_drop": field_t("Drop", "voltage", is_limit=False),
    "warm_up_time": field_t("Warm-up", "time", is_minimum=True),
    "ionisation_time": field_t("t_ion", "time", is_limit=False),
    "deionisation_time": field_t("t_deion", "time", is_limit=False),
    "amplification_factor": field_t("µ", None),
    "screen_amplification_factor": field_t("µ_g2g1", None),
    "transconductance": field_t("g_m", "conductance"),
    "digit_height": field_t("Digit height", "length", is_limit=False),
}

_DIODE = ("peak_inverse_voltage", "output_current", "anode_current")
_DIODE_MORE = ("peak_anode_current", "voltage_drop", "heater_cathode_voltage")
_AMPLIFIER = ("anode_voltage", "anode_dissipation")
_SCREEN = ("screen_voltage", "screen_dissipation")
_AMPLIFIER_MORE = (
    "total_anode_dissipation",
    "cathode_current",
    "anode_current",
    "transconductance",
    "amplification_factor",
    "heater_cathode_voltage",
)
_SCREEN_MORE = (*_AMPLIFIER_MORE, "screen_amplification_factor")
_REGULATOR = ("maintaining_voltage", "operating_current", "minimum_supply_voltage")
_REGULATOR_MORE = (
    "maintaining_voltage_range",
    "ignition_voltage",
    "starting_current",
)


@dataclass(frozen=True, slots=True)
class subtype_t:
    """Rules of one subtype.

    ``sections`` lists the accepted section kinds; ``None`` accepts any mix.
    ``primary`` ratings are never dropped for space; ``secondary`` ratings may
    be, last first, and each one dropped is reported.

    ``electrodes`` lists the only electrodes of an indicator or a cold tube;
    ``None`` is a grid tube, whose section kinds decide its grids. ``required``
    names electrodes that the pinout must have. ``minimum_sections`` applies
    where ``sections`` is ``None``. ``section_letters`` pairs the conventional
    letter of each section with its kind; other capital letters stay valid.
    ``beam_grid`` is the grid that some makers print for the beam plates.
    """

    title: str
    cathode: cathode_rule_t
    sections: tuple[tuple[str, ...], ...] | None
    primary: tuple[str, ...]
    secondary: tuple[str, ...]
    electrodes: tuple[str, ...] | None = None
    required: tuple[str, ...] = ()
    minimum_sections: int = 1
    section_letters: tuple[tuple[str, str], ...] = ()
    beam_grid: str | None = None
    numeral_cathodes: bool = False

    @property
    def fields(self) -> tuple[str, ...]:
        return (*self.primary, *self.secondary)

    @property
    def least_sections(self) -> int:
        if self.cathode is cathode_rule_t.COLD:
            return 0
        if self.sections is None:
            return self.minimum_sections
        return min(len(item) for item in self.sections)


_HEATED = cathode_rule_t.HEATED
_DIODES = (("A", "diode"), ("B", "diode"))
_REGULATOR_ELECTRODES = ("a", "k", "pr", "jumper")

SUBTYPES: dict[str, subtype_t] = {
    "diode": subtype_t("Diode", _HEATED, (("diode",),), _DIODE, _DIODE_MORE),
    "double_diode": subtype_t(
        "Double diode",
        _HEATED,
        (("diode", "diode"),),
        _DIODE,
        _DIODE_MORE,
        section_letters=_DIODES,
    ),
    "rectifier": subtype_t(
        "Rectifier",
        _HEATED,
        (("diode",), ("diode", "diode")),
        _DIODE,
        _DIODE_MORE,
        section_letters=_DIODES,
    ),
    "triode": subtype_t("Triode", _HEATED, (("triode",),), _AMPLIFIER, _AMPLIFIER_MORE),
    "double_triode": subtype_t(
        "Double triode",
        _HEATED,
        (("triode", "triode"),),
        _AMPLIFIER,
        _AMPLIFIER_MORE,
        section_letters=(("A", "triode"), ("B", "triode")),
    ),
    "tetrode": subtype_t(
        "Tetrode", _HEATED, (("tetrode",),), (*_AMPLIFIER, *_SCREEN), _SCREEN_MORE
    ),
    "beam_tetrode": subtype_t(
        "Beam tetrode",
        _HEATED,
        (("tetrode",),),
        (*_AMPLIFIER, *_SCREEN),
        _SCREEN_MORE,
        beam_grid="g3",
    ),
    "pentode": subtype_t(
        "Pentode", _HEATED, (("pentode",),), (*_AMPLIFIER, *_SCREEN), _SCREEN_MORE
    ),
    "heptode": subtype_t(
        "Heptode", _HEATED, (("heptode",),), (*_AMPLIFIER, *_SCREEN), _SCREEN_MORE
    ),
    "triode_pentode": subtype_t(
        "Triode-pentode",
        _HEATED,
        (("pentode", "triode"),),
        (*_AMPLIFIER, *_SCREEN),
        _SCREEN_MORE,
        section_letters=(("P", "pentode"), ("T", "triode")),
    ),
    "triode_hexode": subtype_t(
        "Triode-hexode",
        _HEATED,
        (("hexode", "triode"),),
        (*_AMPLIFIER, *_SCREEN),
        _SCREEN_MORE,
        section_letters=(("H", "hexode"), ("T", "triode")),
    ),
    "triode_heptode": subtype_t(
        "Triode-heptode",
        _HEATED,
        (("heptode", "triode"),),
        (*_AMPLIFIER, *_SCREEN),
        _SCREEN_MORE,
        section_letters=(("H", "heptode"), ("T", "triode")),
    ),
    "multi_section": subtype_t(
        "Multi-section tube",
        _HEATED,
        None,
        (*_AMPLIFIER, *_SCREEN),
        (*_SCREEN_MORE, "peak_inverse_voltage", "output_current", "peak_anode_current"),
        minimum_sections=2,
    ),
    "tuning_indicator": subtype_t(
        "Tuning indicator",
        _HEATED,
        None,
        ("anode_voltage", "target_voltage", "minimum_target_voltage"),
        ("anode_dissipation", "deflector_voltage", "cathode_current"),
        electrodes=("a", "g", "k", "g'", "g3", "d", "target", "h", "hct"),
        required=("a", "g", "k", "target"),
        section_letters=_DIODES,
    ),
    "voltage_regulator": subtype_t(
        "Voltage regulator",
        cathode_rule_t.COLD,
        None,
        _REGULATOR,
        _REGULATOR_MORE,
        electrodes=_REGULATOR_ELECTRODES,
        required=("a", "k"),
    ),
    "voltage_reference": subtype_t(
        "Voltage reference",
        cathode_rule_t.COLD,
        None,
        _REGULATOR,
        _REGULATOR_MORE,
        electrodes=_REGULATOR_ELECTRODES,
        required=("a", "k"),
    ),
    "numeric_indicator": subtype_t(
        "Numeric indicator",
        cathode_rule_t.COLD,
        None,
        (
            "minimum_supply_voltage",
            "cathode_current",
            "average_cathode_current",
        ),
        (
            "ignition_voltage",
            "maintaining_voltage",
            "peak_cathode_current",
            "minimum_cathode_current",
            "extinguishing_voltage",
            "decimal_point_current",
            "total_dissipation",
            "digit_height",
        ),
        electrodes=("a", "k", "pr"),
        required=("a", "k"),
        numeral_cathodes=True,
    ),
    "thyratron": subtype_t(
        "Thyratron",
        cathode_rule_t.EITHER,
        (("triode",), ("tetrode",)),
        (
            "peak_forward_voltage",
            "peak_inverse_voltage",
            "average_anode_current",
            "average_cathode_current",
        ),
        (
            "peak_anode_current",
            "peak_cathode_current",
            "warm_up_time",
            "voltage_drop",
            "heater_cathode_voltage",
            "deionisation_time",
            "ionisation_time",
        ),
    ),
}

# Kinds people try first. Each is rejected with a pointer to the real kind.
KIND_HINTS = ("valve", "tube", "vacuum_valve", "thermionic_valve", "nixie")
