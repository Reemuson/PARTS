"""Generate the owner-review galleries through the production typed route.

Writes fifteen PDFs (default ``out/review/``):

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
- ``vacuum-tubes.pdf``: every vacuum-tube preset and the custom-base examples
  on every supported layout.
- ``resistor-bands.pdf`` and ``led-packages.pdf``: every banded resistor body
  and value case, and every through-hole LED lamp, on every supported layout.
- ``vacuum-tube-symbols.pdf``: each tube symbol, large, with its electrodes named.

Every gallery is planned by the same preflight and replay code as a real job,
so what is reviewed is what prints.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from math import hypot
from pathlib import Path
from typing import Any

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.core.fonts import load_regular_font
from src.drawing.primitives import (
    line_t,
    polyline_t,
    rounded_rectangle_t,
    text_run_t,
)
from src.drawing.replay import render_pdf
from src.drawing.styles import colour_t, fill_t, stroke_t, text_style_t
from src.families.vacuum_tube.artwork import fit_symbol
from src.families.vacuum_tube.models import vacuum_tube_label_t
from src.families.vacuum_tube.presentation import (
    classification as tube_classification,
)
from src.families.vacuum_tube.presets import (
    label_from_vacuum_tube_preset,
    vacuum_tube_presets,
)
from src.mechanical.asme_nuts_washers import ASME_NUT_WASHER_STANDARDS
from src.mechanical.forms import washer_form_t
from src.mechanical.threads import thread_series_t, unified_pitches
from src.families.vacuum_tube.symbol import compose_tube_symbol, tube_symbol_t
from src.families.vacuum_tube.topology import NUMERALS
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.reference_artwork import reference_package_label
from src.planning.geometry import point_t, rect_t
from src.planning.models import (
    job_plan_t,
    label_plan_t,
    page_plan_t,
    symbol_primitive_plan_t,
)
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t
from tools.generate_symbol_gallery import build_gallery as build_symbol_gallery

ROOT = Path(__file__).resolve().parents[1]
COVERAGE_JOB = ROOT / "config" / "examples" / "electrical_coverage.json"
VACUUM_TUBE_JOB = ROOT / "config" / "examples" / "vacuum_tubes.json"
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


def package_gallery_job() -> dict[str, Any]:
    """Return a schema-v1 job with one label per package definition."""
    labels = [
        reference_package_label(definition)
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


def vacuum_tube_gallery_plan() -> job_plan_t:
    """Every preset and the custom-base example on every label size."""
    title = "PARTS vacuum-tube review gallery"
    job = json.loads(VACUUM_TUBE_JOB.read_text(encoding="utf-8"))
    presets = [
        label_from_vacuum_tube_preset(item.preset_id) for item in vacuum_tube_presets()
    ]
    # Presets come first; the example adds the custom and flying-lead bases.
    job["labels"] = presets + [
        label for label in job["labels"] if "preset" not in label.get("metadata", {})
    ]
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24", "AVERY_5260"):
        plan = preflight_job(decode_schema_v1({**job, "layout": layout}))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t(title, tuple(pages), tuple(warnings))


# Values that exercise every band case: four and five bands, gold and silver
# multiplier and tolerance, no stated tolerance and zero ohm.
_BAND_CASES = (
    ("4.7 kΩ", "5 %"),
    ("4.7 kΩ", "1 %"),
    ("10 kΩ", "10 %"),
    ("0.47 Ω", None),
    ("1 Ω", "5 %"),
    ("82 kΩ", None),
    ("0 Ω", None),
)
_BAND_PACKAGES = (None, "MELF-0102", "MELF-0204", "MELF-0207")


def resistor_band_gallery_plan() -> job_plan_t:
    """Colour bands on every banded body and value case, on every layout."""
    labels = []
    for package in _BAND_PACKAGES:
        for resistance, tolerance in _BAND_CASES:
            spec = {"resistance": resistance}
            if tolerance is not None:
                spec["tolerance"] = tolerance
            label = {"kind": "resistor", "subtype": "fixed", "spec": spec}
            if package is not None:
                label["package"] = {"id": package}
            labels.append(label)
    job = {"schema_version": 1, "title": "Resistor Bands", "labels": labels}
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24", "AVERY_5260"):
        plan = preflight_job(decode_schema_v1({**job, "layout": layout}))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t("Resistor band gallery", tuple(pages), tuple(warnings))


# Without terminals, with terminals, and water clear, so that relative size,
# polarity cues and lens styles compare down each column.
_LED_STYLES = (
    ("625 nm", "diffused", None),
    ("525 nm", "diffused", {"1": "K", "2": "A"}),
    ("470 nm", "water clear", {"1": "A", "2": "K"}),
)


def led_package_gallery_plan() -> job_plan_t:
    """Every through-hole LED lamp in three styles, on every layout."""
    packages = [
        definition.package_id.value
        for definition in SHIPPED_PACKAGE_CATALOGUE.definitions
        if definition.composer_id.value == "led-round"
    ]
    labels = []
    for wavelength, lens, pinout in _LED_STYLES:
        for package in packages:
            label = {
                "kind": "diode",
                "subtype": "led",
                "part_number": package,
                "package": {"id": package},
                "spec": {
                    "wavelength": wavelength,
                    "lens": lens,
                },
            }
            if pinout is not None:
                label["pinout"] = pinout
            labels.append(label)
    job = {"schema_version": 1, "title": "LED Packages", "labels": labels}
    pages: list[page_plan_t] = []
    warnings: list[str] = []
    for layout in ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24", "AVERY_5260"):
        plan = preflight_job(decode_schema_v1({**job, "layout": layout}))
        pages.extend(plan.pages)
        warnings.extend(f"{layout} {warning}" for warning in plan.warnings)
    return job_plan_t("LED package gallery", tuple(pages), tuple(warnings))


# Topologies that no preset shows. The pinouts are illustrative, not real types.
_ILLUSTRATIVE_VALVES = (
    ("diode", {"1": "a", "2": "k", "3": "h", "4": "h"}),
    ("tetrode", {"1": "a", "2": "g2", "3": "g1", "4": "k", "5": "h", "6": "h"}),
    (
        "heptode",
        {
            "1": "a",
            "2": "g5",
            "3": "g4",
            "4": "g3",
            "5": "g2",
            "6": "g1",
            "7": "k",
            "8": "h",
            "9": "h",
        },
    ),
    (
        "triode_hexode",
        {
            "1": "a@H",
            "2": "g2@H,g4@H",
            "3": "g3@H",
            "4": "g1@H",
            "5": "a@T",
            "6": "g@T",
            "7": "k",
            "8": "h",
            "9": "h",
        },
    ),
    (
        "multi_section",
        {"1": "a@D", "2": "k", "3": "a@T", "4": "g@T", "5": "h", "6": "h"},
    ),
    ("triode", {"1": "a", "2": "g", "3": "f", "4": "f", "5": "fct"}),
    ("voltage_regulator", {"1": "a", "2": "k", "3": "pr"}),
    ("triode", {"TC": "a", "1": "g", "2": "k", "3": "h", "4": "h"}),
)
_SYMBOL_NOTE = (
    "Section letters: A and B, the sections of a double tube; D diode; T triode; "
    "P pentode; H hexode or heptode.",
    "Dashed lines are grids or shields; a large dot inside the envelope marks gas "
    "filling.",
)
_ELECTRODE_NAMES = {
    "a": "anode",
    "k": "cathode",
    "g": "control grid",
    "g1": "control grid",
    "g2": "screen grid",
    "g3": "suppressor grid",
    "g4": "grid 4",
    "g5": "grid 5",
    "g'": "g prime",
    "bp": "beam plates",
    "s": "shield",
    "h": "heater",
    "hct": "heater tap",
    "f": "filament",
    "fct": "filament tap",
    "d": "deflector",
    "target": "target",
    "pr": "primer",
    "jumper": "base link",
}
_GALLERY_PAGE = (595.0, 842.0)
_GALLERY_COLUMNS, _GALLERY_ROWS = 2, 3
_GALLERY_CAPTION = 7.0
_GALLERY_FOOT = 34.0


def _electrode_name(subtype: str, pin: Any, item: Any) -> str:
    """The electrode in words, with its section or numeral."""
    name = _ELECTRODE_NAMES[item.name]
    if subtype == "beam_tetrode" and item.name == "g3":
        name = "beam plates"
    if item.name in ("g3", "g5") and subtype in (
        "heptode",
        "triode_heptode",
        "triode_hexode",
    ):
        name = f"grid {item.name[1]}"
    if item.name == "g1" and subtype == "thyratron":
        name = "control grid"
    return f"{name} {item.section}" if item.section else name


def vacuum_tube_symbol_entries() -> tuple[tuple[str, str, vacuum_tube_label_t], ...]:
    """(class, example type, label) for every subtype and distinct topology."""
    jobs = []
    for preset in vacuum_tube_presets():
        label = label_from_vacuum_tube_preset(preset.preset_id)
        jobs.append((str(label["part_number"]), label))
    for subtype, pinout in _ILLUSTRATIVE_VALVES:
        cap = [name for name in pinout if name == "TC"]
        heating = "direct" if "f" in pinout.values() else "indirect"
        supply = {"voltage": "6.3 V", "current": "0.3 A"}
        spec = {"heater": {"type": heating, "supplies": [supply]}}
        jobs.append(
            (
                "illustrative pinout",
                {
                    "kind": "vacuum_tube",
                    "subtype": subtype,
                    "part_number": "EXAMPLE",
                    "base": {
                        "designation": "Example",
                        "view": "bottom",
                        "layout": "circle",
                        "positions_from": "schematic",
                        "position_count": len(pinout) - len(cap),
                        "top_caps": cap,
                        "numbering": "clockwise",
                    },
                    "pinout": pinout,
                    "spec": {} if subtype == "voltage_regulator" else spec,
                },
            )
        )
    entries, seen = [], set()
    for example, raw in jobs:
        job = {
            "schema_version": 1,
            "title": "Gallery",
            "layout": "EJ_RANGE_24",
            "labels": [raw],
        }
        tube = decode_schema_v1(job).labels[0]
        assert isinstance(tube, vacuum_tube_label_t)
        assert tube.topology is not None
        # Tubes that differ only in pin numbers share a drawing.
        shape = tuple(
            sorted(
                tuple(sorted(node.split("#")[0] for node in net.nodes))
                for net in tube.topology.nets
            )
        )
        key = (tube.subtype, shape, bool(tube.base and tube.base.external))
        if key in seen:
            continue
        seen.add(key)
        entries.append((tube_classification(tube), example, tube))
    return tuple(entries)


def vacuum_tube_symbol_gallery_plan() -> job_plan_t:
    """Each tube symbol drawn large, with every terminal and electrode named."""
    font = load_regular_font()
    metrics = reportlab_font_metrics_t()
    width, height = _GALLERY_PAGE
    cell_width = width / _GALLERY_COLUMNS
    cell_height = (height - _GALLERY_FOOT) / _GALLERY_ROWS
    per_page = _GALLERY_COLUMNS * _GALLERY_ROWS
    entries = vacuum_tube_symbol_entries()
    pages = []
    for start in range(0, len(entries), per_page):
        labels = []
        for index, (name, example, label) in enumerate(entries[start:][:per_page]):
            row, column = divmod(index, _GALLERY_COLUMNS)
            cell = rect_t(
                column * cell_width,
                height - (row + 1) * cell_height,
                cell_width,
                cell_height,
            )
            labels.append(_annotated_symbol(cell, name, example, label, font, metrics))
        foot = rect_t(0.0, 0.0, width, _GALLERY_FOOT)
        note = tuple(
            _text(line, width / 2.0, 20.0 - 11.0 * index, 8.0, font, metrics)
            for index, line in enumerate(_SYMBOL_NOTE)
        )
        labels.append(label_plan_t(foot, foot, note))
        pages.append(page_plan_t(width, height, tuple(labels)))
    return job_plan_t("PARTS tube symbol gallery", tuple(pages))


def _text(text: str, x: float, y: float, size: float, font: str, metrics: Any) -> Any:
    """One run centred on ``x`` with its baseline at ``y``."""
    wide = metrics.text_width(text, font, size)
    return text_run_t(
        text,
        point_t(x - wide / 2.0, y),
        rect_t(x - wide / 2.0, y - 0.22 * size, wide, size),
        text_style_t(font, size, fill_t(colour_t(0.0, 0.0, 0.0))),
    )


def _spread_row(
    wanted: list[float], widths: list[float], cell: rect_t, gap: float
) -> list[float]:
    """Centres near ``wanted``, left to right, that neither overlap nor leave."""
    places: list[float] = []
    low = cell.left + 1.0
    for x, wide in zip(wanted, widths, strict=True):
        places.append(max(x, low + wide / 2.0))
        low = places[-1] + wide / 2.0 + gap
    high = cell.right - 1.0
    for index in reversed(range(len(places))):
        places[index] = min(places[index], high - widths[index] / 2.0)
        high = places[index] - widths[index] / 2.0 - gap
    # Centre a crowded row on the leads that it names.
    shift = (sum(wanted) - sum(places)) / len(places)
    room_left = places[0] - widths[0] / 2.0 - (cell.left + 1.0)
    room_right = cell.right - 1.0 - (places[-1] + widths[-1] / 2.0)
    shift = max(-room_left, min(room_right, shift))
    return [place + shift for place in places]


def _drawn_lead_ends(
    symbol: tube_symbol_t, drawing: symbol_primitive_plan_t
) -> list[point_t]:
    """Where the drawn lead of each terminal ends, on the page.

    Exactly one stroke must end at each terminal. It may be a path: a lead and a
    stroke of the same weight that it meets are drawn as one.
    """
    envelope = drawing.primitives[0]
    assert isinstance(envelope, rounded_rectangle_t)
    unit = envelope.bounds.height / (symbol.top - symbol.bottom)
    centre = envelope.bounds.left + envelope.bounds.width / 2.0
    drawn: list[point_t] = []
    for item in drawing.primitives:
        if isinstance(item, line_t):
            drawn.extend((item.start, item.end))
        elif isinstance(item, polyline_t):
            drawn.extend((item.points[0], item.points[-1]))
    ends = []
    for terminal in symbol.terminals:
        x = centre + unit * terminal.at[0]
        y = envelope.bounds.bottom + unit * (terminal.at[1] - symbol.bottom)
        (end,) = (at for at in drawn if hypot(at.x - x, at.y - y) < 1e-6)
        ends.append(end)
    return ends


def _annotated_symbol(
    cell: rect_t,
    name: str,
    example: str,
    label: vacuum_tube_label_t,
    font: str,
    metrics: Any,
) -> label_plan_t:
    assert label.topology is not None
    symbol = compose_tube_symbol(label.topology)
    # Room above for the title lines and the captions of the top leads.
    area = rect_t(
        cell.left + 75.0, cell.bottom + 62.0, cell.width - 150.0, cell.height - 134.0
    )
    drawing = fit_symbol(symbol, area, metrics, pin_numbers=False, scale=2.0)
    lead_ends = _drawn_lead_ends(symbol, drawing)
    electrodes = {pin.terminal: pin for pin in label.pins}
    centre = cell.left + cell.width / 2.0
    items = [
        _text(name, centre, cell.top - 18.0, 11.0, font, metrics),
        _text(example, centre, cell.top - 30.0, 8.0, font, metrics),
    ]
    thin = stroke_t(colour_t(0.5, 0.5, 0.5), 0.3)
    ends: dict[str, list[tuple[float, float, list[str]]]] = {}
    for terminal, lead_end in zip(symbol.terminals, lead_ends, strict=True):
        names: list[str] = []
        for number in terminal.pins:
            pin = electrodes[number]
            for item in pin.electrodes:
                word = _electrode_name(label.subtype, pin, item)
                # A numeral goes on its own line, so that ten cathodes fit.
                parts = word.split(" ") if item.section in NUMERALS else [word]
                names.extend(part for part in parts if part not in names)
        assert label.base is not None
        if set(terminal.pins) & {item.id for item in label.base.external}:
            names.append("on top cap")
        lines = [f"pin {', '.join(terminal.pins)}", *names]
        ends.setdefault(terminal.side, []).append((lead_end.x, lead_end.y, lines))
    for side, found in ends.items():
        if side in ("left", "right"):
            # One line each, level with its lead.
            outward = 1.0 if side == "right" else -1.0
            for x, y, lines in found:
                line = f"{lines[0]}: {', '.join(lines[1:])}"
                wide = metrics.text_width(line, font, _GALLERY_CAPTION)
                room = x - cell.left if side == "left" else cell.right - x
                size = _GALLERY_CAPTION * min(1.0, (room - 5.0) / wide)
                middle = x + outward * (wide * size / _GALLERY_CAPTION / 2.0 + 3.0)
                items.append(_text(line, middle, y - 0.35 * size, size, font, metrics))
            continue
        # One row, spread sideways, each joined to its lead.
        found.sort(key=lambda item: item[0])
        size = _GALLERY_CAPTION if len(found) < 8 else 6.0
        widths = [
            max(metrics.text_width(line, font, size) for line in lines)
            for _, _, lines in found
        ]
        places = _spread_row([x for x, _, _ in found], widths, cell, 3.0)
        for (x, y, lines), middle in zip(found, places, strict=True):
            up = side == "top"
            near = y + 14.0 if up else y - 14.0
            items.append(line_t(point_t(x, y), point_t(middle, near), thin))
            for index, line in enumerate(lines):
                if up:
                    baseline = near + 2.0 + (len(lines) - 1 - index) * 1.15 * size
                else:
                    baseline = near - (index + 1) * 1.15 * size
                items.append(_text(line, middle, baseline, size, font, metrics))
    return label_plan_t(cell, cell, tuple(items), (drawing,))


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
    vacuum_tubes = destination / "vacuum-tubes.pdf"
    render_pdf(vacuum_tubes, vacuum_tube_gallery_plan())
    resistor_bands = destination / "resistor-bands.pdf"
    render_pdf(resistor_bands, resistor_band_gallery_plan())
    led_packages = destination / "led-packages.pdf"
    render_pdf(led_packages, led_package_gallery_plan())
    vacuum_tube_symbols = destination / "vacuum-tube-symbols.pdf"
    render_pdf(vacuum_tube_symbols, vacuum_tube_symbol_gallery_plan())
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
        vacuum_tubes,
        resistor_bands,
        led_packages,
        vacuum_tube_symbols,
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
