"""WP-02a capacitor family tests: presentation, reference code, marking."""

from decimal import Decimal
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.drawing.primitives import primitive_bounds, text_run_t
from src.families.capacitor.encodings import capacitance_code
from src.families.capacitor.handler import CAPACITOR_FAMILY
from src.families.models import quantity_t
from src.families.registry import FAMILY_HANDLERS
from src.planning.geometry import rect_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import preflight_job
from src.planning.text_metrics import reportlab_font_metrics_t

ROOT = Path(__file__).resolve().parents[1]
WORKSHOP = ROOT / "config" / "workshop" / "capacitors.json"
METRICS = reportlab_font_metrics_t()
BOUNDS = rect_t(0.0, 0.0, 40.0, 60.0)


def _q(value: str, unit: str) -> quantity_t:
    return quantity_t(Decimal(value), unit)


@pytest.mark.parametrize(
    ("capacitance", "tolerance", "code"),
    (
        (("1", "pF"), ("0.25", "pF"), "1p0C"),
        (("4.7", "pF"), None, "4p7"),
        (("0.47", "pF"), None, "p47"),
        (("10", "pF"), ("5", "%"), "100J"),
        (("100", "nF"), ("10", "%"), "104K"),
        (("1", "µF"), ("20", "%"), "105M"),
        (("22", "µF"), None, "226"),
        (("1.5", "nF"), ("3", "%"), "152"),
    ),
)
def test_reference_code_follows_iec_60062(capacitance, tolerance, code):
    assert (
        capacitance_code(
            _q(*capacitance), None if tolerance is None else _q(*tolerance)
        )
        == code
    )


def test_values_without_an_exact_code_get_none():
    assert capacitance_code(_q("470", "µF"), None) is None
    assert capacitance_code(_q("1.234", "nF"), None) is None


def _job(*labels):
    return decode_schema_v1(
        {
            "schema_version": 1,
            "title": "capacitors",
            "layout": "AVERY_L7144",
            "labels": list(labels),
        }
    )


def _disc(**spec_extra):
    spec = {"capacitance": "100 nF", "rated_voltage": "50 V", "tolerance": "10 %"}
    spec.update(spec_extra)
    return {
        "kind": "capacitor",
        "subtype": "ceramic",
        "package": {"id": "CAP-DISC"},
        "spec": spec,
    }


def test_capacitors_use_the_registered_family_handler():
    label = _job(_disc()).labels[0]
    assert FAMILY_HANDLERS.resolve(label) is CAPACITOR_FAMILY


def test_secondary_row_shows_classification_and_dielectric():
    content = CAPACITOR_FAMILY.present(_job(_disc(dielectric="X7R")).labels[0])
    assert content.secondary_text == "Ceramic  X7R"
    assert content.specification_lines[0] == "C = 100 nF ±10 %"


def _texts(label):
    return [
        item.text
        for plan in CAPACITOR_FAMILY.compose_illustrations(
            label, BOUNDS, "Helvetica", METRICS
        )
        for item in plan.primitives
        if isinstance(item, text_run_t)
    ]


def test_unspecified_marking_draws_reference_code_only():
    # The reference row shows 104K; nothing else is drawn as if printed.
    assert _texts(_job(_disc()).labels[0]) == ["104K"]


def test_printed_marking_is_drawn_exactly_as_given():
    label = _job(_disc(marking={"kind": "code", "text": "104 K 50V"})).labels[0]
    assert sorted(_texts(label)) == ["104 K 50V", "104K"]


def test_workshop_capacitor_job_renders_within_bounds():
    job = load_job_config(WORKSHOP)
    plan = preflight_job(job)
    labels = [label for page in plan.pages for label in page.labels]
    capacity = (
        get_paper_layouts()[job.layout].num_stickers_horizontal
        * get_paper_layouts()[job.layout].num_stickers_vertical
    )
    assert sum(label is not None for label in job.labels) == 56
    assert len(labels) == len(plan.pages) * capacity
    for label in labels:
        for illustration in label.illustrations:
            for primitive in illustration.primitives:
                assert label.clip.contains(primitive_bounds(primitive))


def test_workshop_dielectric_codes_are_valid_eia_codes():
    job = load_job_config(WORKSHOP)
    codes = {
        label.spec.values.get("dielectric") for label in job.labels if label is not None
    }
    assert codes <= {"C0G", "NP0", "X5R", "X7R", "Y5P", "Y5U", "Y5V", "Z5U"}
