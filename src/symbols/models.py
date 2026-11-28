"""Immutable symbol identities, selectors, requests, and parameter records."""

from dataclasses import dataclass
from enum import Enum
from typing import TypeAlias


@dataclass(frozen=True, slots=True)
class symbol_id_t:
    value: str

    def __post_init__(self) -> None:
        if not self.value.strip():
            raise ValueError("symbol ID must contain text")


@dataclass(frozen=True, slots=True)
class symbol_composer_id_t:
    value: str

    def __post_init__(self) -> None:
        if not self.value.strip():
            raise ValueError("symbol composer ID must contain text")


class directionality_t(Enum):
    UNIDIRECTIONAL = "unidirectional"
    BIDIRECTIONAL = "bidirectional"


class polarity_t(Enum):
    NPN = "npn"
    PNP = "pnp"


class channel_t(Enum):
    N = "n"
    P = "p"


class fet_mode_t(Enum):
    ENHANCEMENT = "enhancement"
    DEPLETION = "depletion"


class capacitor_function_t(Enum):
    FIXED = "fixed"
    VARIABLE = "variable"
    TRIMMER = "trimmer"


class capacitor_polarisation_t(Enum):
    NON_POLARISED = "non_polarised"
    POLARISED = "polarised"


class diode_junction_t(Enum):
    PN = "pn"
    SCHOTTKY = "schottky"


class dual_diode_topology_t(Enum):
    SERIES = "series"
    COMMON_CATHODE = "common_cathode"
    COMMON_ANODE = "common_anode"


@dataclass(frozen=True, slots=True)
class dual_diode_symbol_parameters_t:
    topology: dual_diode_topology_t
    junction: diode_junction_t = diode_junction_t.PN


@dataclass(frozen=True, slots=True)
class fixed_symbol_parameters_t:
    pass


@dataclass(frozen=True, slots=True)
class diode_symbol_parameters_t:
    directionality: directionality_t = directionality_t.UNIDIRECTIONAL


@dataclass(frozen=True, slots=True)
class bjt_symbol_parameters_t:
    polarity: polarity_t
    darlington: bool = False
    base_count: int = 1
    collector_count: int = 1
    emitter_count: int = 1

    def __post_init__(self) -> None:
        _validate_count("base count", self.base_count, 5)
        _validate_count("collector count", self.collector_count, 3)
        _validate_count("emitter count", self.emitter_count, 3)


@dataclass(frozen=True, slots=True)
class mosfet_symbol_parameters_t:
    channel: channel_t
    mode: fet_mode_t
    gate_count: int = 1

    def __post_init__(self) -> None:
        _validate_count("gate count", self.gate_count, 3)


@dataclass(frozen=True, slots=True)
class jfet_symbol_parameters_t:
    channel: channel_t


@dataclass(frozen=True, slots=True)
class igbt_symbol_parameters_t:
    channel: channel_t
    gate_count: int = 1

    def __post_init__(self) -> None:
        _validate_count("gate count", self.gate_count, 3)


@dataclass(frozen=True, slots=True)
class capacitor_symbol_parameters_t:
    function: capacitor_function_t
    polarisation: capacitor_polarisation_t


symbol_parameters_t: TypeAlias = (
    fixed_symbol_parameters_t
    | diode_symbol_parameters_t
    | dual_diode_symbol_parameters_t
    | bjt_symbol_parameters_t
    | mosfet_symbol_parameters_t
    | jfet_symbol_parameters_t
    | igbt_symbol_parameters_t
    | capacitor_symbol_parameters_t
)


@dataclass(frozen=True, slots=True)
class supported_symbol_request_t:
    symbol_id: symbol_id_t
    composer_id: symbol_composer_id_t
    parameters: symbol_parameters_t

    @property
    def support(self) -> str:
        return "renderable"


@dataclass(frozen=True, slots=True)
class approved_no_symbol_t:
    reason: str

    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise ValueError("no-symbol reason must contain text")

    @property
    def symbol_id(self) -> str:
        return "no_symbol"

    @property
    def support(self) -> str:
        return "none"


symbol_result_t: TypeAlias = supported_symbol_request_t | approved_no_symbol_t


def _validate_count(name: str, value: int, maximum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if not 1 <= value <= maximum:
        raise ValueError(f"{name} must be between one and {maximum}")
