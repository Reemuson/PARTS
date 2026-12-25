"""Illustrative component configurations for the package catalogue."""

from typing import Any

from src.packages.models import package_definition_t

_LEADED_TRANSISTOR_COMPOSERS = frozenset(
    {
        "three-terminal-smd",
        "round-can",
        "to92",
        "to220",
        "to204",
        "to218",
        "to225",
        "to243",
        "to247",
        "to264",
    }
)


def reference_package_label(definition: package_definition_t) -> dict[str, Any]:
    package_id = definition.package_id.value
    composer = definition.composer_id.value
    terminals = [item.terminal_id.value for item in definition.topology.terminals]
    base: dict[str, Any] = {"part_number": package_id, "package": {"id": package_id}}
    if composer == "bpw34":
        return {
            "kind": "diode",
            "subtype": "photodiode",
            **base,
        }
    if composer in {
        "capacitor-disc",
        "capacitor-bead",
        "capacitor-drop",
        "radial-can",
        "box",
    } or (package_id.startswith(("CAP-", "EIA-"))):
        subtype = {
            "capacitor-disc": "ceramic",
            "capacitor-bead": "monolithic",
            "capacitor-drop": "tantalum",
            "radial-can": "electrolytic",
            "box": "film",
        }.get(composer, "tantalum" if package_id.startswith("EIA-") else "electrolytic")
        return {
            "kind": "capacitor",
            "subtype": subtype,
            **base,
            "spec": {"capacitance": "10 µF" if subtype != "ceramic" else "100 nF"},
        }
    if composer == "led-round" or package_id in {"LED-2835", "PLCC-2-3528"}:
        return {
            "kind": "diode",
            "subtype": "led",
            **base,
            "spec": {"wavelength": "625 nm", "lens": "diffused"},
        }
    if package_id == "TO-220-AC":
        return {
            "kind": "diode",
            "subtype": "rectifier",
            **base,
            "spec": {"reverse_voltage": "100 V"},
            "pinout": {"1": "K", "2": "A"},
        }
    if composer in _LEADED_TRANSISTOR_COMPOSERS:
        functions = {"case": "c"}
        names = iter(("b", "e") if "case" in terminals else ("e", "b", "c"))
        pinout = {
            terminal: functions.get(terminal) or next(names) for terminal in terminals
        }
        return {
            "kind": "transistor",
            "subtype": "bjt",
            **base,
            "spec": {"polarity": "npn"},
            "pinout": pinout,
        }
    if package_id.startswith(("DO-", "R-", "T-")):
        return {
            "kind": "diode",
            "subtype": "rectifier",
            **base,
            "spec": {"reverse_voltage": "100 V"},
        }
    # A package picture shows one body, not one per band encoding.
    spec: dict[str, Any] = {"resistance": "1 kΩ", "tolerance": "5 %"}
    if composer == "axial-cylindrical":
        spec["band_count"] = 4
    elif composer == "melf":
        # Three significant digits leave only the five-band code.
        spec = {"resistance": "4.99 kΩ", "tolerance": "1 %"}
    return {"kind": "resistor", "subtype": "fixed", **base, "spec": spec}
