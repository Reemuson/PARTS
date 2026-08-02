"""Schema-v1 pinout and symbol resolution."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

from src.core.errors import config_error_t
from src.packages.schema_v1 import resolved_package_v1_t


@dataclass(frozen=True)
class terminal_assignment_t:
    terminal: str
    function: str


@dataclass(frozen=True)
class resolved_symbol_t:
    symbol_id: str
    parameters: Mapping[str, str]
    support: str = "renderable"


NO_SYMBOL = "no_symbol"


def decode_pinout(
    raw: Mapping[str, Any] | None,
    package: resolved_package_v1_t | None,
    *,
    path: str,
) -> tuple[terminal_assignment_t, ...]:
    if raw is None:
        return ()
    if package is None:
        _fail(path, "pinout requires a package")
    assignments: list[terminal_assignment_t] = []
    for terminal, function in sorted(raw.items()):
        if terminal not in package.terminals:
            _fail(f"{path}.{terminal}", f"unknown terminal for package {package.canonical_id}")
        if not isinstance(function, str) or not function.strip():
            _fail(f"{path}.{terminal}", "function must be a non-empty string")
        assignments.append(terminal_assignment_t(terminal, function))
    return tuple(assignments)


def resolve_symbol(label: Mapping[str, Any], *, path: str) -> resolved_symbol_t:
    if "symbol" in label:
        _fail(f"{path}.symbol", "user-supplied symbol IDs are not accepted")
    kind = label.get("kind")
    subtype = label.get("subtype")
    spec = label.get("spec", {})
    if kind == "resistor" and subtype == "fixed":
        return resolved_symbol_t("resistor.fixed", MappingProxyType({}))
    if kind == "integrated_circuit":
        return resolved_symbol_t(NO_SYMBOL, MappingProxyType({}), support="none")
    if kind == "diode":
        ids = {
            "standard": "diode.standard", "rectifier": "diode.rectifier", "signal": "diode.standard",
            "fast_recovery": "diode.fast_recovery", "zener": "diode.zener", "schottky": "diode.schottky",
            "led": "diode.led", "photodiode": "diode.photodiode", "tvs": "diode.tvs",
            "tunnel": "diode.tunnel", "varactor": "diode.varactor",
        }
        symbol_id = ids.get(subtype)
        if symbol_id is None:
            _fail(f"{path}.subtype", f"unsupported diode symbol combination {subtype!r}")
        if subtype == "tvs":
            directionality = spec.get("directionality")
            if directionality not in {"unidirectional", "bidirectional"}:
                _fail(f"{path}.spec.directionality", "required and must be explicit")
            return resolved_symbol_t(symbol_id, MappingProxyType({"directionality": directionality}))
        return resolved_symbol_t(symbol_id, MappingProxyType({}))
    if kind == "transistor":
        if subtype in {"bjt", "darlington"}:
            polarity = spec.get("polarity")
            if polarity not in {"npn", "pnp"}:
                _fail(f"{path}.spec.polarity", "required and must be npn or pnp")
            return resolved_symbol_t(f"transistor.{subtype}", MappingProxyType({"polarity": polarity}))
        if subtype in {"mosfet", "jfet", "igbt"}:
            channel = spec.get("channel")
            if channel not in {"n", "p"}:
                _fail(f"{path}.spec.channel", "required and must be n or p")
            parameters = {"channel": channel}
            if subtype == "mosfet":
                mode = spec.get("mode")
                if mode not in {"enhancement", "depletion"}:
                    _fail(f"{path}.spec.mode", "required and must be enhancement or depletion")
                parameters["mode"] = mode
            return resolved_symbol_t(f"transistor.{subtype}", MappingProxyType(parameters))
        if subtype in {"scr", "triac"}:
            return resolved_symbol_t(f"transistor.{subtype}", MappingProxyType({}))
        _fail(f"{path}.subtype", f"unsupported transistor symbol combination {subtype!r}")
    if kind == "capacitor":
        if subtype in {"standard", "ceramic", "monolithic", "film", "mica", "paper", "electrolytic", "tantalum", "polymer", "supercapacitor", "variable", "trimmer"}:
            return resolved_symbol_t(f"capacitor.{subtype}", MappingProxyType({}))
    _fail(f"{path}.kind", f"unsupported symbol combination {kind!r}/{subtype!r}")


def _fail(path: str, message: str) -> None:
    raise config_error_t("Invalid schema-v1 semantic data", detail=f"{path}: {message}")
