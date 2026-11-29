"""Generate the owner-review galleries through the production typed route.

Writes nine PDFs (default ``out/review/``):

- ``components.pdf``: ``config/examples/electrical_coverage.json``, one label
  per supported kind, subtype, selector and package.
- ``packages.pdf``: one label per package definition in the typed catalogue,
  each drawn by a component family that accepts it, with neutral captions.
- ``symbols.pdf``: every registered schematic symbol.
- ``fasteners.pdf``: ``config/examples/fasteners_iso4762.json``,
  ``fasteners_metric.json``, ``fasteners_set_screws.json`` and
  ``fasteners_nuts.json``, ``fasteners_washers.json`` and
  ``fasteners_imperial.json`` and ``fasteners_asme.json`` on every
  supported paper layout, one page per job and layout, so each form compares
  across layouts.

- ``set-screws.pdf``: every set screw point form (ISO 4026-4029) at six sizes,
  grouped by size, on every supported paper layout.
- ``nuts.pdf``: every nut form (ISO 4032, 4033, 4035, 7040, 10511) at six
  sizes, grouped by size, on every supported paper layout.
- ``washers.pdf``: every plain washer form (ISO 7089, 7090, 7092, 7093-1) at
  six sizes, grouped by size, on every supported paper layout.
- ``imperial.pdf``: generic socket cap, hexagon head and cup point set
  screws, hexagon nuts and plain washers on Unified (UNC/UNF) threads at
  eight sizes from #4 to 1/2 in, grouped by size, on every supported layout.

- ``asme-nuts.pdf`` and ``asme-washers.pdf``: every registered ASME nut and
  plain washer style and size, on all four layouts.
- ``asme.pdf``: every ASME B18.3 and B18.2.1 product form at eight sizes from
  #4 to 1/2 in (the hex forms from 1/4 in), grouped by size, on every layout.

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
from src.mechanical.asme_nuts_washers import ASME_NUT_WASHER_STANDARDS
from src.mechanical.forms import washer_form_t
from src.mechanical.threads import thread_series_t, unified_pitches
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
    ROOT / "config" / "examples" / "fasteners_set_screws.json",
    ROOT / "config" / "examples" / "fasteners_nuts.json",
    ROOT / "config" / "examples" / "fasteners_washers.json",
    ROOT / "config" / "examples" / "fasteners_imperial.json",
    ROOT / "config" / "examples" / "fasteners_asme.json",
    ROOT / "config" / "examples" / "fasteners_asme_nuts.json",
    ROOT / "config" / "examples" / "fasteners_asme_washers.json",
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
            warnings.extend(
                f"{raw.title} {layout} {warning}" for warning in plan.warnings
            )
    return job_plan_t("Fastener gallery", tuple(pages), tuple(warnings))


_SET_SCREW_STANDARDS = (
    ("flat_point_set_screw", "ISO 4026"),
    ("cone_point_set_screw", "ISO 4027"),
    ("dog_point_set_screw", "ISO 4028"),
    ("cup_point_set_screw", "ISO 4029"),
)
_SET_SCREW_SIZES = (
    ("M3", 8),
    ("M5", 12),
    ("M6", 16),
    ("M8", 20),
    ("M10", 25),
    ("M12", 30),
)


def set_screw_comparison_job() -> dict[str, Any]:
    """One label per size and point form, grouped by size for comparison."""
    labels = [
        {
            "kind": "fastener",
            "subtype": subtype,
            "spec": {
                "thread": thread,
                "length": f"{length} mm",
                "standard": {"id": standard},
                "property_class": "45H",
            },
        }
        for thread, length in _SET_SCREW_SIZES
        for subtype, standard in _SET_SCREW_STANDARDS
    ]
    return {
        "schema_version": 1,
        "title": "Set Screw Comparison",
        "layout": "AVERY_L7144",
        "labels": labels,
    }


def set_screw_gallery_plan() -> job_plan_t:
    """The point-form comparison planned on every supported layout."""
    raw = decode_schema_v1(set_screw_comparison_job())
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in get_paper_layouts():
        plan = preflight_job(replace(raw, layout=layout))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t("Set screw comparison", tuple(pages), tuple(warnings))


_NUT_STANDARDS = (
    ("hex_nut", "ISO 4032", "8"),
    ("high_hex_nut", "ISO 4033", "10"),
    ("thin_hex_nut", "ISO 4035", "04"),
    ("nylon_insert_lock_nut", "ISO 7040", "8"),
    ("thin_nylon_insert_lock_nut", "ISO 10511", "05"),
)
_NUT_SIZES = ("M3", "M5", "M6", "M8", "M10", "M12")


def nut_comparison_job() -> dict[str, Any]:
    """One label per size and nut form, grouped by size for comparison.

    ISO 4033 starts at M5, so M3 uses the generic high nut."""
    labels = []
    for thread in _NUT_SIZES:
        for subtype, standard, property_class in _NUT_STANDARDS:
            spec: dict[str, Any] = {"thread": thread, "property_class": property_class}
            if not (standard == "ISO 4033" and thread == "M3"):
                spec["standard"] = {"id": standard}
            spec["finish"] = "zinc_clear"
            labels.append({"kind": "fastener", "subtype": subtype, "spec": spec})
    return {
        "schema_version": 1,
        "title": "Nut Comparison",
        "layout": "AVERY_L7144",
        "labels": labels,
    }


def nut_gallery_plan() -> job_plan_t:
    """The nut-form comparison planned on every supported layout."""
    raw = decode_schema_v1(nut_comparison_job())
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in get_paper_layouts():
        plan = preflight_job(replace(raw, layout=layout))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t("Nut comparison", tuple(pages), tuple(warnings))


_WASHER_STANDARDS = (
    ("plain_washer", "ISO 7089"),
    ("chamfered_plain_washer", "ISO 7090"),
    ("small_series_plain_washer", "ISO 7092"),
    ("large_series_plain_washer", "ISO 7093-1"),
)
_WASHER_SIZES = ("M3", "M5", "M6", "M8", "M10", "M12")
_WASHER_SIZES_BELOW_SCOPE = {("chamfered_plain_washer", "M3")}  # ISO 7090 is M5+


def washer_comparison_job() -> dict[str, Any]:
    """One label per size and washer form, grouped by size for comparison.

    ISO 7090 starts at M5, so M3 uses the generic chamfered washer."""
    labels = []
    for size in _WASHER_SIZES:
        for subtype, standard in _WASHER_STANDARDS:
            spec: dict[str, Any] = {"nominal_size": size}
            if (subtype, size) not in _WASHER_SIZES_BELOW_SCOPE:
                spec["standard"] = {"id": standard}
            spec.update(
                {
                    "material": "steel",
                    "finish": "zinc_clear",
                    "hardness_class": "200 HV",
                }
            )
            labels.append({"kind": "fastener", "subtype": subtype, "spec": spec})
    return {
        "schema_version": 1,
        "title": "Washer Comparison",
        "layout": "AVERY_L7144",
        "labels": labels,
    }


def washer_gallery_plan() -> job_plan_t:
    """The washer-form comparison planned on every supported layout."""
    raw = decode_schema_v1(washer_comparison_job())
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in get_paper_layouts():
        plan = preflight_job(replace(raw, layout=layout))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t("Washer comparison", tuple(pages), tuple(warnings))


# (size, coarse thread, fine thread, screw length, set screw length): binary
# fraction lengths of about four and one and a half diameters.
_IMPERIAL_SIZES = (
    ("#4", "#4-40 UNC", "#4-48 UNF", "1/2 in", "1/8 in"),
    ("#6", "#6-32 UNC", "#6-40 UNF", "1/2 in", "3/16 in"),
    ("#8", "#8-32 UNC", "#8-36 UNF", "5/8 in", "1/4 in"),
    ("#10", "#10-24 UNC", "#10-32 UNF", "3/4 in", "1/4 in"),
    ("1/4 in", "1/4-20 UNC", "1/4-28 UNF", "1 in", "3/8 in"),
    ("5/16 in", "5/16-18 UNC", "5/16-24 UNF", "1 1/4 in", "1/2 in"),
    ("3/8 in", "3/8-16 UNC", "3/8-24 UNF", "1 1/2 in", "1/2 in"),
    ("1/2 in", "1/2-13 UNC", "1/2-20 UNF", "2 in", "3/4 in"),
)


def imperial_comparison_job() -> dict[str, Any]:
    """Generic forms on Unified threads, grouped by size, with no product
    standard, so proportions are illustrative. SAE grades are stated only
    where they are defined: J429 and J995 start at 1/4 in, so the numbered
    sizes carry none."""
    labels: list[dict[str, Any]] = []
    for size, coarse, fine, length, set_length in _IMPERIAL_SIZES:
        graded = not size.startswith("#")
        specs: tuple[tuple[str, dict[str, Any]], ...] = (
            (
                "socket_cap_screw",
                {
                    "thread": coarse,
                    "length": length,
                    "material": "alloy_steel",
                    "finish": "black_oxide",
                },
            ),
            (
                "hex_screw",
                {
                    "thread": fine,
                    "length": length,
                    **({"grade": "SAE J429 Grade 5"} if graded else {}),
                    "finish": "zinc_clear",
                },
            ),
            (
                "cup_point_set_screw",
                {
                    "thread": coarse,
                    "length": set_length,
                    "material": "alloy_steel",
                    "finish": "black_oxide",
                },
            ),
            (
                "hex_nut",
                {
                    "thread": coarse,
                    **({"grade": "SAE J995 Grade 5"} if graded else {}),
                    "finish": "zinc_clear",
                },
            ),
            (
                "plain_washer",
                {"nominal_size": size, "material": "steel", "finish": "zinc_clear"},
            ),
        )
        labels.extend(
            {"kind": "fastener", "subtype": subtype, "spec": spec}
            for subtype, spec in specs
        )
    return {
        "schema_version": 1,
        "title": "Imperial Comparison",
        "layout": "AVERY_L7144",
        "labels": labels,
    }


def imperial_gallery_plan() -> job_plan_t:
    """The imperial comparison planned on every supported layout."""
    raw = decode_schema_v1(imperial_comparison_job())
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in get_paper_layouts():
        plan = preflight_job(replace(raw, layout=layout))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t("Imperial comparison", tuple(pages), tuple(warnings))


# (size, coarse, fine, socket/hex length, set screw length, countersunk length).
_ASME_SIZES = (
    ("#4", "#4-40", "#4-48", "1/2 in", "1/4 in", "1/2 in"),
    ("#6", "#6-32", "#6-40", "5/8 in", "5/16 in", "5/8 in"),
    ("#8", "#8-32", "#8-36", "3/4 in", "3/8 in", "3/4 in"),
    ("#10", "#10-24", "#10-32", "3/4 in", "3/8 in", "3/4 in"),
    ("1/4", "1/4-20", "1/4-28", "1 in", "1/2 in", "1 in"),
    ("5/16", "5/16-18", "5/16-24", "1 1/4 in", "1/2 in", "1 1/4 in"),
    ("3/8", "3/8-16", "3/8-24", "1 1/2 in", "5/8 in", "1 1/2 in"),
    ("1/2", "1/2-13", "1/2-20", "2 in", "3/4 in", "2 in"),
)


def asme_comparison_job() -> dict[str, Any]:
    """Every registered ASME product form on UNC and UNF threads, grouped by
    size: B18.3 socket head cap, button head, flat countersunk and the four
    set screw points; B18.2.1 hex bolt and hex cap screw from 1/4 in (the
    standard has no numbered sizes). Head screws use the UNRC/UNRF thread form
    B18.3 states; set screws and hex parts use UNC/UNF."""
    labels: list[dict[str, Any]] = []
    for size, coarse, fine, length, set_length, flat_length in _ASME_SIZES:
        cap = {
            "length": length,
            "material": "alloy_steel",
            "finish": "black_oxide",
        }
        specs: list[tuple[str, str, dict[str, Any]]] = [
            ("socket_cap_screw", "ASME B18.3", {"thread": f"{coarse} UNRC", **cap}),
            ("button_head_screw", "ASME B18.3", {"thread": f"{fine} UNRF", **cap}),
            (
                "countersunk_screw",
                "ASME B18.3",
                {"thread": f"{coarse} UNRC", **cap, "length": flat_length},
            ),
        ]
        specs += [
            (
                point,
                "ASME B18.3",
                {
                    "thread": f"{coarse} UNC",
                    "length": set_length,
                    "material": "alloy_steel",
                    "finish": "black_oxide",
                },
            )
            for point in (
                "flat_point_set_screw",
                "cone_point_set_screw",
                "dog_point_set_screw",
                "cup_point_set_screw",
            )
        ]
        if not size.startswith("#"):
            hex_spec = {"length": length, "finish": "zinc_clear"}
            specs += [
                (
                    "hex_bolt",
                    "ASME B18.2.1",
                    {
                        "thread": f"{coarse} UNC",
                        **hex_spec,
                        "grade": "SAE J429 Grade 5",
                    },
                ),
                (
                    "hex_screw",
                    "ASME B18.2.1",
                    {"thread": f"{fine} UNF", **hex_spec, "grade": "SAE J429 Grade 8"},
                ),
            ]
        labels.extend(
            {
                "kind": "fastener",
                "subtype": subtype,
                "spec": {**spec, "standard": {"id": standard}},
            }
            for subtype, standard, spec in specs
        )
    return {
        "schema_version": 1,
        "title": "ASME Comparison",
        "layout": "AVERY_L7144",
        "labels": labels,
    }


def asme_gallery_plan() -> job_plan_t:
    """The ASME comparison planned on every supported layout."""
    raw = decode_schema_v1(asme_comparison_job())
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in get_paper_layouts():
        plan = preflight_job(replace(raw, layout=layout))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t("ASME comparison", tuple(pages), tuple(warnings))


def asme_nut_washer_gallery(is_washer: bool) -> job_plan_t:
    """Compare all selected rows of each style using the normal job path."""
    labels: list[dict[str, Any]] = []
    title = "ASME Plain Washers" if is_washer else "ASME Nuts"
    for standards in ASME_NUT_WASHER_STANDARDS.values():
        for standard in standards:
            profile = standard.profile
            if isinstance(profile.form, washer_form_t) != is_washer:
                continue
            for size in profile.rows:
                identity = standard.identity
                spec: dict[str, Any] = {
                    "standard": {
                        "id": identity.designation,
                        "edition": identity.edition,
                        "style": profile.style,
                    },
                    "material": "steel",
                    "finish": "zinc_clear",
                }
                if is_washer:
                    spec["nominal_size"] = size.text
                else:
                    coarse = unified_pitches(size)[thread_series_t.COARSE]
                    spec["thread"] = f"{size.name}-{coarse} UNC"
                labels.append(
                    {"kind": "fastener", "subtype": profile.subtype, "spec": spec}
                )
    raw = decode_schema_v1(
        {"schema_version": 1, "title": title, "layout": "AVERY_L7144", "labels": labels}
    )
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in get_paper_layouts():
        plan = preflight_job(replace(raw, layout=layout))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t(title, tuple(pages), tuple(warnings))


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
    set_screws = destination / "set-screws.pdf"
    render_pdf(set_screws, set_screw_gallery_plan())
    nuts = destination / "nuts.pdf"
    render_pdf(nuts, nut_gallery_plan())
    washers = destination / "washers.pdf"
    render_pdf(washers, washer_gallery_plan())
    imperial = destination / "imperial.pdf"
    render_pdf(imperial, imperial_gallery_plan())
    asme = destination / "asme.pdf"
    render_pdf(asme, asme_gallery_plan())
    asme_nuts = destination / "asme-nuts.pdf"
    render_pdf(asme_nuts, asme_nut_washer_gallery(is_washer=False))
    asme_washers = destination / "asme-washers.pdf"
    render_pdf(asme_washers, asme_nut_washer_gallery(is_washer=True))
    return (
        components,
        packages,
        symbols,
        fasteners,
        set_screws,
        nuts,
        washers,
        imperial,
        asme,
        asme_nuts,
        asme_washers,
    )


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
