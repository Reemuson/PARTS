"""Contract tests for the public API in src/api.py."""

from __future__ import annotations

import base64
import copy
import json
import re
import threading
import zlib
from pathlib import Path

import pytest
from reportlab import rl_config

import src.api as api
import src.drawing.replay as replay
import src.planning.preflight as preflight
from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.core.diagnostics import diagnostic_from_error
from src.core.errors import config_error_t, parts_error_t
from src.planning.paper_layouts import get_paper_layouts

ROOT = Path(__file__).resolve().parents[1]


def _resistor(value: str = "10 kΩ") -> dict:
    return {"kind": "resistor", "subtype": "fixed", "spec": {"resistance": value}}


def _capacitor(spec: dict | None = None) -> dict:
    return {
        "kind": "capacitor",
        "subtype": "ceramic",
        "spec": {"capacitance": "100 nF"} if spec is None else spec,
    }


def _job(labels: list, layout: str = "EJ_RANGE_24", **extra) -> dict:
    return {
        "schema_version": 1,
        "title": "API test",
        "layout": layout,
        "labels": labels,
        **extra,
    }


def _shipped_jobs() -> list[Path]:
    paths = []
    for path in sorted((ROOT / "config").rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "labels" in data:
            paths.append(path)
    return paths


def _content_streams(pdf: bytes) -> list[bytes]:
    streams = []
    for match in re.finditer(rb"stream\r?\n(.*?)endstream", pdf, re.DOTALL):
        body = match.group(1).strip()
        if body.endswith(b"~>"):
            data = zlib.decompress(base64.a85decode(body[:-2]))
            if b" cm" in data[:80]:  # page content, not fonts or metadata
                # Shading names are numbered per document, not per drawing.
                streams.append(re.sub(rb"/Sh\d+", b"/Sh", data))
    return streams


# --- public surface ----------------------------------------------------------


def test_public_names_are_exported_and_resolve() -> None:
    assert api.API_VERSION == 1
    for name in api.__all__:
        assert hasattr(api, name), name


def test_report_is_json_serialisable() -> None:
    report = api.validate_job(_job([_resistor(), _capacitor({})]))
    text = json.dumps(report.to_dict())
    assert json.loads(text)["ok"] is False


# --- validation --------------------------------------------------------------


def test_mechanical_override_uses_job_schema_and_geometry_validation() -> None:
    dimensions = {"inner_diameter": "7 mm"}
    label = {
        "kind": "fastener",
        "subtype": "plain_washer",
        "spec": {
            "nominal_size": "M6",
            "standard": {"id": "ISO 7089"},
            "dimensions": dimensions,
        },
    }
    job = _job([label])
    assert api.validate_job(job).ok
    assert api.render_job_pdf(job, reproducible=True).startswith(b"%PDF-")

    dimensions["inner_diameter"] = "5 mm"
    report = api.validate_job(job).to_dict()
    assert not report["ok"]
    assert "could not pass the fastener" in json.dumps(report)


@pytest.mark.parametrize("path", _shipped_jobs(), ids=lambda p: p.name)
def test_analysis_plan_equals_preflight_plan(path: Path) -> None:
    analysis = api.analyze_job(json.loads(path.read_text(encoding="utf-8")))
    assert analysis.report.ok, analysis.report.errors
    assert analysis.plan == preflight.preflight_job(load_job_config(path))
    assert analysis.sheet_count == len(analysis.plan.pages)


def test_validation_does_not_render(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("validation must not create a PDF canvas")

    monkeypatch.setattr(replay, "Canvas", forbidden)
    assert api.validate_job(_job([_resistor()])).ok


def test_independent_errors_are_collected_per_label_without_cascades() -> None:
    data = _job(
        [
            _resistor(),
            {**_resistor(), "bogus": 1},  # 1: schema
            _capacitor(),
            _capacitor({}),  # 3: decode, required field
            _resistor("5 furlongs"),  # 4: decode, unit
            None,
            _resistor("1 kΩ"),
        ],
        title="",  # job-wide
    )
    report = api.validate_job(data)
    assert not report.ok
    assert sorted(report.label_errors) == [1, 3, 4]
    assert all(len(items) == 1 for items in report.label_errors.values())
    assert [item.path for item in report.job_errors] == ["title"]
    stages = {i: items[0].stage for i, items in report.label_errors.items()}
    assert stages == {1: "schema", 3: "decode", 4: "decode"}
    assert report.label_errors[3][0].path == "labels[3].spec.capacitance"
    assert report.label_errors[3][0].code == "E_VALUE_INVALID"
    assert report.label_errors[1][0].code == "E_SCHEMA_INVALID"
    assert api.analyze_job(data).plan is None


def test_label_errors_do_not_block_other_labels_planning(monkeypatch) -> None:
    original = preflight._plan_label

    def failing(label, cell, font, metrics, scale=1.0):
        if label.spec.resistance.magnitude == 7:
            raise ValueError("cannot fit")
        return original(label, cell, font, metrics, scale)

    monkeypatch.setattr(preflight, "_plan_label", failing)
    data = _job([_resistor("7 Ω"), _resistor(), _resistor("7 Ω"), _resistor("2 Ω")])
    report = api.validate_job(data)
    assert sorted(report.label_errors) == [0, 2]
    item = report.label_errors[2][0]
    assert (item.stage, item.code, item.path) == (
        "preflight",
        "E_LABEL_CONTENT_INVALID",
        "labels[2]",
    )
    with pytest.raises(config_error_t) as raised:
        preflight.preflight_job(decode_schema_v1(data))
    assert raised.value.detail == "labels[0]: cannot fit"


BAD_JOBS = {
    "schema-label": _job([_resistor(), {**_resistor(), "bogus": 1}]),
    "schema-job": _job([_resistor()], title=""),
    "decode-unit": _job([_resistor("5 furlongs")]),
    "decode-required": _job([_capacitor({})]),
    "unsupported-kind": _job(
        [{"kind": "integrated_circuit", "subtype": "logic", "part_number": "x"}]
    ),
    "layout": _job([_resistor()], layout="NOPE"),
}


@pytest.mark.parametrize("name", sorted(BAD_JOBS))
def test_first_fail_first_error_is_among_collected_errors(name: str) -> None:
    data = BAD_JOBS[name]
    with pytest.raises(parts_error_t) as raised:
        preflight.preflight_job(decode_schema_v1(copy.deepcopy(data)))
    stage = "schema" if "schema" in raised.value.message else "decode"
    expected = diagnostic_from_error(raised.value, stage=stage)
    report = api.validate_job(data)
    assert (expected.path, expected.message) in {
        (item.path, item.message) for item in report.errors
    }


def test_integrated_circuit_is_reported_as_unsupported() -> None:
    report = api.validate_job(BAD_JOBS["unsupported-kind"])
    assert not report.ok


def test_warnings_are_structured_and_match_plan_text() -> None:
    data = _job([{**_resistor(), "package": {"id": "DO-200"}}, _resistor()])
    analysis = api.analyze_job(data)
    warning_items = analysis.report.warnings
    if warning_items:
        assert analysis.plan is not None
        assert tuple(item.legacy_text for item in warning_items) == (
            analysis.plan.warnings
        )
    config = decode_schema_v1(copy.deepcopy(data))
    assert tuple(i.legacy_text for i in warning_items) == (
        preflight.preflight_job(config).warnings
    )


def test_warning_from_shipped_job_is_structured() -> None:
    for path in _shipped_jobs():
        analysis = api.analyze_job(json.loads(path.read_text(encoding="utf-8")))
        if analysis.report.warnings:
            item = analysis.report.warnings[0]
            assert item.severity == "warning"
            assert item.label_index is not None
            assert item.path is not None and item.path.startswith("labels[")
            assert analysis.plan is not None
            assert item.legacy_text in analysis.plan.warnings
            return
    pytest.skip("no shipped job produces a warning")


# --- single labels -----------------------------------------------------------


def test_validate_label_is_independent_of_the_rest_of_a_job() -> None:
    report = api.validate_label(_resistor("5 furlongs"), index=7)
    assert sorted(report.label_errors) == [7]
    assert report.errors[0].path == "labels[7].spec.resistance"
    assert api.validate_label(_resistor()).ok


def test_validate_label_reports_a_bad_layout_as_job_wide() -> None:
    report = api.validate_label(_resistor(), layout="NOPE")
    assert not report.ok
    assert report.job_errors and not report.label_errors


@pytest.mark.parametrize("outlines", [False, True])
@pytest.mark.parametrize("layout", sorted(get_paper_layouts()))
def test_label_plan_equals_its_plan_in_a_job(layout: str, outlines: bool) -> None:
    geometry = get_paper_layouts()[layout]
    capacity = geometry.num_stickers_horizontal * geometry.num_stickers_vertical
    labels = [_resistor(f"{n + 1} kΩ") for n in range(capacity + 3)]
    options = {"draw_outlines": outlines}
    data = _job(labels, layout=layout, options=options)
    full = api.plan_job(data)
    for index in (0, 1, capacity - 1, capacity, capacity + 2):
        single = api.plan_label(
            labels[index], layout=layout, options=options, index=index
        )
        assert single == full.pages[index // capacity].labels[index % capacity]


def test_plan_label_raises_a_structured_error() -> None:
    with pytest.raises(api.validation_error_t) as raised:
        api.plan_label(_resistor("x"))
    assert not raised.value.report.ok
    assert isinstance(raised.value, config_error_t)


def test_label_pdf_has_physical_label_size_and_sheet_artwork() -> None:
    layout = get_paper_layouts()["EJ_RANGE_24"]
    label = _resistor()
    pdf = api.render_label_pdf(label, layout="EJ_RANGE_24", reproducible=True)
    box = re.search(rb"/MediaBox \[ ([\d. -]+) \]", pdf)
    assert box is not None
    values = [float(v) for v in box.group(1).split()]
    assert values[:2] == [0, 0]
    assert values[2] == pytest.approx(float(layout.sticker_width), abs=1e-3)
    assert values[3] == pytest.approx(float(layout.sticker_height), abs=1e-3)
    sheet = api.render_job_pdf(_job([label]), reproducible=True)
    sheet_ops = _content_streams(sheet)[0].decode("latin-1")
    label_ops = _content_streams(pdf)[0].decode("latin-1")
    # The label page replays the sheet's operators after one translation.
    block = sheet_ops[sheet_ops.index("q\n") :]
    assert block.rstrip() in label_ops
    assert re.search(r"1 0 0 1 -[\d.]+ -[\d.]+ cm", label_ops)


# --- selected sheets ---------------------------------------------------------


def _many(count: int = 60) -> dict:
    return _job([_resistor(f"{n + 1} kΩ") for n in range(count)])


def test_selected_sheets_equal_the_same_sheets_of_the_full_plan() -> None:
    data = _many()
    full = api.plan_job(data)
    assert len(full.pages) == 3
    part = api.plan_job(data, sheets=[2, 0])
    assert part.pages == (full.pages[0], full.pages[2])
    only = api.plan_job(data, sheets=[1])
    assert only.pages == (full.pages[1],)


def test_selected_sheet_ignores_invalid_labels_on_other_sheets() -> None:
    data = _many()
    data["labels"][0] = _resistor("5 furlongs")
    assert not api.validate_job(data).ok
    assert api.validate_job(data, sheets=[1]).ok
    assert api.validate_job(data, sheets=[0]).label_errors.keys() == {0}


def test_selected_sheet_still_reports_job_wide_errors() -> None:
    data = _many()
    data["title"] = ""
    assert not api.validate_job(data, sheets=[1]).ok


@pytest.mark.parametrize("sheets", [[], [3], [-1]])
def test_invalid_sheet_selection_raises(sheets: list[int]) -> None:
    with pytest.raises(ValueError):
        api.plan_job(_many(), sheets=sheets)


def test_selected_sheet_pdf_matches_the_full_pdf_page() -> None:
    data = _many()
    full = _content_streams(api.render_job_pdf(data, reproducible=True))
    part = _content_streams(api.render_job_pdf(data, sheets=[1], reproducible=True))
    assert part[0] == full[1]


def test_planning_only_selected_sheets_plans_fewer_labels() -> None:
    seen: list[int] = []
    api.plan_job(_many(), sheets=[2], progress=lambda s, d, t: seen.append(t))
    assert seen and set(seen) == {12}


# --- rendering ---------------------------------------------------------------


def test_pdf_bytes_match_file_output_and_are_reproducible(tmp_path: Path) -> None:
    data = _many(30)
    first = api.render_job_pdf(data, reproducible=True)
    second = api.render_job_pdf(data, reproducible=True)
    assert first == second and first.startswith(b"%PDF")
    plan = api.plan_job(data)
    target = tmp_path / "job.pdf"
    replay.render_pdf(target, plan, reproducible=True)
    assert target.read_bytes() == first


def test_reproducible_option_leaves_global_configuration_alone() -> None:
    before = rl_config.invariant
    api.render_job_pdf(_many(5), reproducible=True)
    assert rl_config.invariant == before


def test_default_rendering_is_unchanged(tmp_path: Path) -> None:
    plan = api.plan_job(_many(5))
    target = tmp_path / "default.pdf"
    replay.render_pdf(target, plan)
    assert target.read_bytes().startswith(b"%PDF")
    assert b"/CreationDate" in target.read_bytes()


def test_progress_reports_plan_then_render() -> None:
    events: list[tuple[str, int, int]] = []
    api.render_job_pdf(_many(30), progress=lambda *a: events.append(a))
    stages = [event[0] for event in events]
    assert stages[0] == "plan" and stages[-1] == "render"
    assert events[-1] == ("render", 2, 2)
    assert ("plan", 30, 30) in events


def test_render_plan_rejects_sheet_selection() -> None:
    with pytest.raises(ValueError):
        api.render_job_pdf(api.plan_job(_many(5)), sheets=[0])


def test_concurrent_calls_do_not_leak_state() -> None:
    data = _many(30)
    expected = api.render_job_pdf(data, reproducible=True)
    results: list[bytes] = []
    errors: list[BaseException] = []

    def work() -> None:
        try:
            for _ in range(3):
                results.append(api.render_job_pdf(data, reproducible=True))
        except BaseException as error:  # noqa: BLE001 - surfaced below
            errors.append(error)

    threads = [threading.Thread(target=work) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors
    assert results and all(item == expected for item in results)
    assert rl_config.invariant == 0
    assert api.render_job_pdf(data, reproducible=True) == expected


def test_large_job_validates_and_renders_in_reasonable_time() -> None:
    import time

    labels = [_resistor(f"{n % 900 + 1} kΩ") for n in range(1000)]
    started = time.perf_counter()
    analysis = api.analyze_job(_job(labels))
    planned = time.perf_counter() - started
    assert analysis.report.ok and analysis.plan is not None
    assert len(analysis.plan.pages) == 42
    assert planned < 30  # generous bound; typical native time is about 1 s
    assert api.render_job_pdf(analysis.plan).startswith(b"%PDF")


def test_selected_sheet_ignores_schema_errors_on_other_sheets() -> None:
    data = _many()
    data["labels"][0] = {**_resistor(), "bogus": 1}
    assert api.validate_job(data, sheets=[1]).ok
    assert api.validate_job(data, sheets=[0]).label_errors.keys() == {0}
    assert not api.validate_job(data).ok


def test_progress_reaches_its_total_when_labels_are_invalid_or_empty() -> None:
    data = _many(30)
    data["labels"][3] = _resistor("5 furlongs")
    data["labels"][4] = None
    events: list[tuple[str, int, int]] = []
    api.analyze_job(data, progress=lambda *a: events.append(a))
    assert events[-1] == ("plan", 28, 28)


def test_validation_error_survives_copy_and_pickle() -> None:
    import copy
    import pickle

    with pytest.raises(api.validation_error_t) as raised:
        api.plan_label(_resistor("x"))
    for clone in (copy.copy(raised.value), pickle.loads(pickle.dumps(raised.value))):
        assert clone.report == raised.value.report
        assert clone.message == raised.value.message
