from dataclasses import replace
from pathlib import Path

import pytest

from src.config.models import decode_schema_v1
from src.core.errors import render_error_t
from src.layout.paper_layouts import get_paper_layouts
from src.preflight import preflight_job
from main import main


def decode(*labels):
    return decode_schema_v1(
        {
            "schema_version": 1,
            "title": "preflight",
            "layout": "AVERY_L7144",
            "labels": list(labels),
        }
    )


def resistor(**extra):
    value = {"kind": "resistor", "subtype": "fixed", "spec": {"resistance": "1 kΩ"}}
    value.update(extra)
    return value


def test_plan_contains_null_positions_and_all_rendering_decisions():
    plan = preflight_job(
        decode(None, resistor(package={"id": "TO-220-AB"}, pinout={"1": "in"}))
    )
    assert [entry.position for entry in plan.entries] == [0, 1]
    assert plan.entries[0].content is None
    assert plan.entries[1].package_drawer is not None
    assert plan.entries[1].symbol.symbol_id == "resistor.fixed"
    assert plan.entries[1].region.width > 0


def test_warning_order_is_stable_and_unique():
    plan = preflight_job(
        decode(
            resistor(package={"id": "DO-200"}), None, resistor(package={"id": "DO-200"})
        )
    )
    assert plan.warnings == (
        "W_PACKAGE_TEXT_ONLY labels[0].package: DO-200",
        "W_PACKAGE_TEXT_ONLY labels[2].package: DO-200",
    )


@pytest.mark.parametrize("field", ["title", "specification"])
def test_overflow_fails_at_the_required_text_role(field):
    label = resistor()
    if field == "title":
        label["part_number"] = "X" * 1000
    elif field == "secondary":
        label["subtype"] = "X" * 1000
    else:
        label["spec"]["resistance"] = "9" * 1000 + " Ω"
    with pytest.raises(render_error_t, match="Required text does not fit"):
        preflight_job(decode(label))


def test_long_secondary_text_fails():
    job = decode(resistor())
    label = replace(job.labels[0], subtype="X" * 1000)
    job = replace(job, labels=(label,))
    with pytest.raises(render_error_t, match="Required text does not fit"):
        preflight_job(job)


def test_missing_glyph_is_rejected():
    with pytest.raises(render_error_t, match="Required glyph"):
        preflight_job(decode(resistor(part_number="☃")))


def test_non_positive_region_is_rejected():
    layout = replace(get_paper_layouts()["AVERY_L7144"], sticker_width=0)
    with pytest.raises(render_error_t, match="Invalid drawing region"):
        preflight_job(decode(resistor()), layout=layout)


def test_cli_preflight_failure_preserves_existing_output_and_creates_no_temp():
    config = Path(__file__).parent / ".preflight-fail.json"
    output = Path(__file__).parent / ".preflight-existing.pdf"
    config.write_text(
        '{"schema_version": 1, "title": "fail", "layout": "AVERY_L7144", '
        '"labels": [{"kind": "resistor", "subtype": "fixed", "part_number": "'
        + "X" * 1000
        + '", "spec": {"resistance": "1 kΩ"}}]}',
        encoding="utf-8",
    )
    output.write_bytes(b"existing")
    try:
        assert main(["main.py", str(config), "--output", str(output)]) != 0
        assert output.read_bytes() == b"existing"
        assert not list(output.parent.glob(f".{output.stem}.*.pdf"))
    finally:
        config.unlink(missing_ok=True)
        output.unlink(missing_ok=True)
