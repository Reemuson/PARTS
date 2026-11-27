from dataclasses import FrozenInstanceError
from decimal import Decimal
from pathlib import Path

import pytest

from src.config.models import decode_schema_v1

from src.config.config_loader import load_job_config
from src.config.models import job_t
from src.drawing.primitives import primitive_bounds, text_run_t
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.composers.registry import PHASE_3_COMPOSERS
from src.planning.preflight_v02 import preflight_v02_job
from src.planning.text_markup import (
    parse_text_markup,
    text_position_t,
    text_segment_t,
)
from src.planning.geometry import rect_t
from src.families.resistor.composer import (
    COLOURS,
    compose_resistor_illustration,
    prepared_resistor_illustration_t,
    prepared_smd_code_t,
)
from src.families.resistor.encodings import calculate_resistor_encodings
from src.families.resistor.illustration import build_resistor_illustration_content
from src.families.resistor.models import (
    resistor_colour_t,
    resistor_illustration_content_t,
)
from src.symbols.catalogue import SYMBOL_CATALOGUE

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "tests" / "fixtures" / "jobs"
DIODE_PACKAGES = {
    "5MM ROUND T/H": "led-round",
    "DO-201-AA": "axial-cylindrical",
    "DO-201-AD": "axial-cylindrical",
    "DO-204-AH": "axial-cylindrical",
    "DO-204-AL": "axial-cylindrical",
    "DO-213-AB": "melf",
    "DO-214-AA": "two-terminal-smd",
    "DO-214-AB": "two-terminal-smd",
    "DO-214-AC": "two-terminal-smd",
    "R-6": "axial-cylindrical",
    "SOT-23": "three-terminal-smd",
    "T-18": "axial-cylindrical",
    "TO-206-AA": "round-can",
    "TO-220-AB": "to220",
}


def _typed_job(name: str):
    return load_job_config(str(JOBS / name)).typed_job


def test_current_symbol_catalogue_is_exact_and_unique():
    expected = {
        "resistor.fixed",
        "resistor.adjustable",
        "resistor.preset",
        "resistor.potentiometer",
        "resistor.trimmer_potentiometer",
        "diode.standard",
        "diode.zener",
        "diode.schottky",
        "diode.led",
        "diode.photodiode",
        "diode.varactor",
        "diode.tunnel",
        "diode.tvs.unidirectional",
        "diode.tvs.bidirectional",
        "transistor.bjt",
        "transistor.darlington",
        "transistor.mosfet",
        "transistor.jfet",
        "transistor.igbt",
        "transistor.scr",
        "transistor.triac",
        "capacitor.fixed",
        "capacitor.polarised",
        "capacitor.variable",
        "capacitor.trimmer",
    }
    actual = {item.symbol_id.value for item in SYMBOL_CATALOGUE.definitions}
    assert actual == expected
    assert len(actual) == len(SYMBOL_CATALOGUE.definitions) == 25


def test_shipped_diode_package_and_composer_coverage_is_exact():
    for package_id, composer_id in DIODE_PACKAGES.items():
        definition = SHIPPED_PACKAGE_CATALOGUE.definition(package_id)
        assert definition.composer_id.value == composer_id
        assert PHASE_3_COMPOSERS.resolve(definition.composer_id)


def test_resistor_prepared_content_is_immutable_and_uses_shared_colours():
    content = resistor_illustration_content_t((), ())
    prepared = prepared_resistor_illustration_t(content, ())
    with pytest.raises(FrozenInstanceError):
        setattr(prepared, "codes", ())
    assert COLOURS[resistor_colour_t.RED].red == pytest.approx(1.0)


def test_complete_shipped_resistor_and_diode_jobs_preflight():
    for filename, label_count in (
        ("resistors_e12_config.json", 164),
        ("diodes_config.json", 69),
        ("leds_config.json", 27),
    ):
        plan = preflight_v02_job(_typed_job(filename))
        labels = tuple(label for page in plan.pages for label in page.labels)
        assert len(labels) == label_count
        for label in labels:
            for primitive in label.primitives:
                assert label.clip.contains(primitive_bounds(primitive))
            for illustration in label.illustrations:
                for primitive in illustration.primitives:
                    assert label.clip.contains(primitive_bounds(primitive))


def test_resistor_plan_has_two_independent_bodies_and_all_codes():
    content = build_resistor_illustration_content(
        calculate_resistor_encodings(Decimal("1000"), Decimal("1"))
    )
    style = text_style_t("Helvetica", 7, fill_t(colour_t(0, 0, 0)))
    prepared = prepared_resistor_illustration_t(
        content,
        tuple(
            prepared_smd_code_t(code.text, 16, 8, style) for code in content.smd_codes
        ),
    )
    illustration = compose_resistor_illustration(prepared, rect_t(0, 0, 120, 60))
    codes = [
        item.text for item in illustration.primitives if isinstance(item, text_run_t)
    ]
    assert len(illustration.primitives) >= 6
    assert len(codes) == 3


def test_unfinished_kind_rejects_without_a_partial_plan():
    """Integrated circuits remain unmigrated (WP-07) and fail explicitly."""
    mixed = _typed_job("example_config.json")
    assert preflight_v02_job(mixed).pages
    integrated_circuit = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "ic",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "integrated_circuit",
                    "subtype": "logic",
                    "part_number": "74HC00",
                    "spec": {},
                }
            ],
        }
    ).labels[0]
    job = job_t(
        mixed.schema_version,
        mixed.title,
        mixed.layout,
        (*mixed.labels, integrated_circuit),
        mixed.options,
        mixed.metadata,
        mixed.schema,
    )
    with pytest.raises(
        ValueError, match=r"labels\[37\]: component kind is not migrated"
    ):
        preflight_v02_job(job)


@pytest.mark.parametrize(
    ("text", "segments"),
    (
        (
            "V_R = 40 V",
            (
                text_segment_t("V"),
                text_segment_t("R", text_position_t.SUBSCRIPT),
                text_segment_t(" = 40 V"),
            ),
        ),
        (
            "R_DS(on) = 1 Ω",
            (
                text_segment_t("R"),
                text_segment_t("DS(on)", text_position_t.SUBSCRIPT),
                text_segment_t(" = 1 Ω"),
            ),
        ),
        (
            "E^2 and E^{max}",
            (
                text_segment_t("E"),
                text_segment_t("2", text_position_t.SUPERSCRIPT),
                text_segment_t(" and E"),
                text_segment_t("max", text_position_t.SUPERSCRIPT),
            ),
        ),
    ),
)
def test_specification_markup_parser(text, segments):
    assert parse_text_markup(text) == segments


def test_preflight_positions_subscript_before_replay():
    plan = preflight_v02_job(_typed_job("diodes_config.json"))
    runs = [
        item
        for item in plan.pages[0].labels[0].primitives
        if isinstance(item, text_run_t)
    ]
    index = next(index for index, run in enumerate(runs) if run.text == "R")
    base, subscript, suffix = runs[index - 1 : index + 2]
    assert (base.text, subscript.text, suffix.text) == ("V", "R", " = 200 V")
    assert subscript.style.font_size < base.style.font_size
    assert subscript.origin.y < base.origin.y


def test_specification_lines_share_one_font_size():
    plan = preflight_v02_job(_typed_job("resistors_e12_config.json"))
    label = plan.pages[0].labels[0]
    sizes = {
        run.style.font_size
        for run in label.primitives
        if isinstance(run, text_run_t) and run.text in {"10 Ω ±1 %", "P = 0.5 W"}
    }
    assert len(sizes) == 1


def test_short_labels_stack_rows_from_the_top():
    plan = preflight_v02_job(_typed_job("resistors_e12_config.json"))
    label = next(
        item
        for page in plan.pages
        for item in page.labels
        if any(
            isinstance(run, text_run_t) and run.text == "0 Ω"
            for run in item.primitives
        )
    )
    runs = [
        run
        for run in label.primitives
        if isinstance(run, text_run_t) and run.text == "0 Ω"
    ]
    title, value = sorted(runs, key=lambda run: -run.origin.y)
    # Two rows occupy the top half of the cell, not its full height.
    assert title.origin.y - value.origin.y < label.cell.height / 2.0
    assert value.origin.y > label.cell.bottom + label.cell.height / 3.0
