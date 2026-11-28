"""Schema-v1 pinout decoding and typed symbol-resolution boundary."""

from dataclasses import dataclass
from typing import Any, Mapping, NoReturn

from src.core.errors import config_error_t
from src.packages.models import resolved_package_instance_t
from src.symbols.models import (
    diode_junction_t,
    approved_no_symbol_t,
    channel_t,
    directionality_t,
    fet_mode_t,
    polarity_t,
    symbol_result_t,
)
from src.families.capacitor.semantics import resolve_symbol as resolve_capacitor_symbol
from src.families.diode.semantics import resolve_symbol as resolve_diode_symbol
from src.families.resistor.semantics import resolve_symbol as resolve_resistor_symbol
from src.families.thyristor.semantics import resolve_symbol as resolve_thyristor_symbol
from src.families.transistor.semantics import (
    resolve_symbol as resolve_transistor_symbol,
)


@dataclass(frozen=True)
class terminal_assignment_t:
    terminal: str
    function: str


def decode_pinout(
    raw: Mapping[str, Any] | None,
    package: resolved_package_instance_t | None,
    *,
    path: str,
) -> tuple[terminal_assignment_t, ...]:
    if raw is None:
        return ()
    if package is None:
        _fail(path, "pinout requires a package")
    assert package is not None
    terminal_ids = {item.terminal_id.value for item in package.topology.terminals}
    assignments: list[terminal_assignment_t] = []
    for terminal, function in sorted(raw.items()):
        if terminal not in terminal_ids:
            _fail(
                f"{path}.{terminal}",
                f"unknown terminal for package {package.definition.package_id.value}",
            )
        if not isinstance(function, str) or not function.strip():
            _fail(f"{path}.{terminal}", "function must be a non-empty string")
        assignments.append(terminal_assignment_t(terminal, function))
    return tuple(assignments)


def resolve_symbol(label: Mapping[str, Any], *, path: str) -> symbol_result_t:
    if "symbol" in label:
        _fail(f"{path}.symbol", "user-supplied symbol IDs are not accepted")
    kind = label.get("kind")
    subtype_raw = label.get("subtype")
    if not isinstance(subtype_raw, str):
        _fail(f"{path}.subtype", "must be a string")
    subtype: str = subtype_raw
    spec = label.get("spec", {})
    try:
        if kind == "resistor":
            return resolve_resistor_symbol(subtype)
        if kind == "diode":
            direction = spec.get("directionality")
            if (
                subtype == "tvs"
                and direction is None
                and label.get("metadata", {}).get("data_status")
                == "unverified_stock_identity"
            ):
                return approved_no_symbol_t(
                    "TVS directionality is unverified for this stock identity"
                )
            junction = spec.get("junction")
            return resolve_diode_symbol(
                subtype,
                None if direction is None else directionality_t(direction),
                None if junction is None else diode_junction_t(junction),
            )
        if kind == "transistor":
            polarity = spec.get("polarity")
            channel = spec.get("channel")
            mode = spec.get("mode")
            if subtype in {"scr", "triac"}:
                return resolve_thyristor_symbol(
                    subtype, gate_count=spec.get("gate_count", 1)
                )
            return resolve_transistor_symbol(
                subtype,
                polarity=None if polarity is None else polarity_t(polarity),
                channel=None if channel is None else channel_t(channel),
                mode=None if mode is None else fet_mode_t(mode),
                base_count=spec.get("base_count", 1),
                collector_count=spec.get("collector_count", 1),
                emitter_count=spec.get("emitter_count", 1),
                gate_count=spec.get("gate_count", 1),
            )
        if kind == "capacitor":
            return resolve_capacitor_symbol(subtype)
    except (TypeError, ValueError) as error:
        _fail(path, str(error))
    _fail(f"{path}.kind", f"unsupported symbol combination {kind!r}/{subtype!r}")


def _fail(path: str, message: str) -> NoReturn:
    raise config_error_t("Invalid schema-v1 semantic data", detail=f"{path}: {message}")
