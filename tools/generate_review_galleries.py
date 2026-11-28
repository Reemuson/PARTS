"""Generate the owner-review galleries through the production typed route.

Writes four PDFs (default ``out/review/``):

- ``components.pdf``: ``config/examples/electrical_coverage.json``, one label
  per supported kind, subtype, selector and package.
- ``packages.pdf``: one label per package definition in the typed catalogue,
  each drawn by a component family that accepts it, with neutral captions.
- ``symbols.pdf``: every registered schematic symbol.
- ``fasteners.pdf``: ``config/examples/fasteners_iso4762.json`` and
  ``config/examples/fasteners_metric.json`` on every supported paper layout,
  one page per job and layout, so each form compares across layouts.

Every gallery is planned by the same preflight and replay code as a real job,
so what is reviewed is what prints.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path
from typing import Any

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.drawing.replay import render_pdf
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.models import package_definition_t
from src.planning.models import job_plan_t, page_plan_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from tools.generate_symbol_gallery import build_gallery as build_symbol_gallery

ROOT = Path(__file__).resolve().parents[1]
COVERAGE_JOB = ROOT / "config" / "examples" / "electrical_coverage.json"
FASTENER_JOBS = (
    ROOT / "config" / "examples" / "fasteners_iso4762.json",
    ROOT / "config" / "examples" / "fasteners_metric.json",
)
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


def package_gallery_job() -> dict[str, Any]:
    """Return a schema-v1 job with one label per package definition."""
    labels = [
        _package_label(definition)
        for definition in sorted(
            SHIPPED_PACKAGE_CATALOGUE.definitions,
            key=lambda item: (item.composer_id.value, item.package_id.value),
        )
    ]
    return {
        "schema_version": 1,
        "title": "Package Gallery",
        "layout": "AVERY_L7144",
        "labels": labels,
    }


def _package_label(definition: package_definition_t) -> dict[str, Any]:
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
    if composer in {"capacitor-disc", "capacitor-bead", "radial-can", "box"} or (
        package_id.startswith(("CAP-", "EIA-"))
    ):
        subtype = {
            "capacitor-disc": "ceramic",
            "capacitor-bead": "monolithic",
            "radial-can": "electrolytic",
            "box": "film",
        }.get(composer, "tantalum" if package_id.startswith("EIA-") else "electrolytic")
        return {
            "kind": "capacitor",
            "subtype": subtype,
            **base,
            "spec": {"capacitance": "10 µF" if subtype != "ceramic" else "100 nF"},
        }
    if composer == "led-round":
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
    return {
        "kind": "resistor",
        "subtype": "fixed",
        **base,
        "spec": {"resistance": "1 kΩ", "tolerance": "5 %"},
    }


def fastener_gallery_plan() -> job_plan_t:
    """The fastener examples planned on every supported layout."""
    jobs = tuple(load_job_config(path) for path in FASTENER_JOBS)
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in get_paper_layouts():
        for raw in jobs:
            plan = preflight_job(replace(raw, layout=layout))
            pages.extend(plan.pages)
            warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t("Fastener gallery", tuple(pages), tuple(warnings))


def generate(destination: Path) -> tuple[Path, ...]:
    destination.mkdir(parents=True, exist_ok=True)
    components = destination / "components.pdf"
    packages = destination / "packages.pdf"
    symbols = destination / "symbols.pdf"
    render_pdf(
        components,
        preflight_job(load_job_config(COVERAGE_JOB)),
    )
    render_pdf(packages, preflight_job(decode_schema_v1(package_gallery_job())))
    render_pdf(symbols, build_symbol_gallery())
    fasteners = destination / "fasteners.pdf"
    render_pdf(fasteners, fastener_gallery_plan())
    return components, packages, symbols, fasteners


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "out" / "review", help="directory"
    )
    for path in generate(parser.parse_args().output):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
