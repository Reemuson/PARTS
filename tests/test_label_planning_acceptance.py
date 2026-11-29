from dataclasses import FrozenInstanceError
from decimal import Decimal
from pathlib import Path

import pytest

from src.config.models import decode_schema_v1
from src.core.errors import config_error_t

from src.config.config_loader import load_job_config
from src.drawing.primitives import primitive_bounds, text_run_t
from src.drawing.styles import colour_t, fill_t, text_style_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.composers.registry import PACKAGE_COMPOSERS
from src.planning.preflight import preflight_job
from src.planning.label_text import SPECIFICATION_SIZE
from src.presentation.text_markup import (
    parse_text_markup,
    text_position_t,
    text_segment_t,
)
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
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
    return load_job_config(JOBS / name)


def test_current_symbol_catalogue_is_exact_and_unique():
    expected = {
        "resistor.fixed",
        "resistor.adjustable",
        "resistor.preset",
        "resistor.potentiometer",
        "resistor.trimmer_potentiometer",
        "diode.standard",
        "diode.dual_series",
        "diode.dual_common_cathode",
        "diode.dual_common_anode",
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
    assert len(actual) == len(SYMBOL_CATALOGUE.definitions) == 28


def test_shipped_diode_package_and_composer_coverage_is_exact():
    for package_id, composer_id in DIODE_PACKAGES.items():
        definition = SHIPPED_PACKAGE_CATALOGUE.definition(package_id)
        assert definition.composer_id.value == composer_id
        assert PACKAGE_COMPOSERS.resolve(definition.composer_id)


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
        ("leds_config.json", 24),
    ):
        job = _typed_job(filename)
        plan = preflight_job(job)
        labels = tuple(label for page in plan.pages for label in page.labels)
        assert sum(label is not None for label in job.labels) == label_count
        layout = get_paper_layouts()[job.layout]
        capacity = layout.num_stickers_horizontal * layout.num_stickers_vertical
        assert len(labels) == len(plan.pages) * capacity
        assert len(plan.pages) == (label_count + capacity - 1) // capacity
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


def test_unsupported_integrated_circuit_family_rejects_without_a_partial_plan():
    """Integrated-circuit jobs fail before planning starts."""
    with pytest.raises(config_error_t, match="Unsupported component family"):
        decode_schema_v1(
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
        )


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
    plan = preflight_job(_typed_job("diodes_config.json"))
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


def test_resistor_power_specification_uses_specification_font_size():
    plan = preflight_job(_typed_job("resistors_e12_config.json"))
    label = plan.pages[0].labels[0]
    power_runs = [
        run
        for run in label.primitives
        if isinstance(run, text_run_t) and run.text == "P = 1/2 W"
    ]
    assert len(power_runs) == 1
    assert power_runs[0].style.font_size == SPECIFICATION_SIZE


def test_zero_ohm_identity_is_printed_once_and_centred():
    plan = preflight_job(_typed_job("resistors_e12_config.json"))
    label = next(
        item
        for page in plan.pages
        for item in page.labels
        if any(
            isinstance(run, text_run_t) and run.text == "0 Ω" for run in item.primitives
        )
    )
    runs = [
        run
        for run in label.primitives
        if isinstance(run, text_run_t) and run.text == "0 Ω"
    ]
    assert len(runs) == 1
    # WP-04d legacy generic resistor layout: one large value, centred.
    centre = runs[0].bounds.bottom + runs[0].bounds.height / 2.0
    assert centre == pytest.approx(label.cell.bottom + label.cell.height / 2.0, abs=2.5)
