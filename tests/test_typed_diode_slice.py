from __future__ import annotations

import subprocess
import inspect
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from PIL import Image, ImageChops
from reportlab.pdfgen.canvas import Canvas

from src.config.config_loader import load_job_config
from src.config.models import diode_label_t, quantity_t
from src.core.errors import render_error_t
from src.core.fonts import load_font_family
from src.render_engine import render_labels
from src.render_slices.typed_diode import (
    build_typed_diode_plan,
    draw_typed_diode,
    draw_typed_axial_package,
    draw_typed_diode_symbol,
    present_typed_diode,
)


ROOT = Path(__file__).parents[1]
BASELINES = ROOT / "tests" / "fixtures" / "raster_baselines"


@pytest.fixture(scope="module")
def diode_job():
    return load_job_config(str(ROOT / "config" / "diodes_config.json"))


def _raster(pdf: Path, stem: Path) -> Path:
    stem.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "pdftoppm",
            "-f",
            "1",
            "-l",
            "1",
            "-r",
            "72",
            "-png",
            "-singlefile",
            str(pdf),
            str(stem),
        ],
        check=True,
        capture_output=True,
    )
    return stem.with_suffix(".png")


def _render(diode_job, pdf: Path, typed: bool) -> Path:
    pdf.parent.mkdir(parents=True, exist_ok=True)
    font = load_font_family()
    plan = (
        build_typed_diode_plan(diode_job.typed_job.labels[0], diode_job.layout)
        if typed
        else None
    )
    canvas = Canvas(str(pdf), pagesize=diode_job.layout.pagesize)
    render_labels(
        canvas,
        diode_job.layout,
        diode_job.labels,
        diode_job.options,
        font,
        typed_diode_plan=plan if typed else None,
    )
    canvas.save()
    return pdf


def test_selected_fixture_and_semantic_snapshot(diode_job):
    label = diode_job.typed_job.labels[0]
    assert label.part_number == "UF4003"
    assert label.subtype == "fast_recovery"
    assert label.package.canonical_id == "DO-204-AL"
    assert present_typed_diode(label) == (
        "UF4003",
        "DO-204-AL",
        ("V_R = 200 V", "I_F = 1 A", "T_rr = 50 ns"),
    )


def test_plan_records_established_geometry_and_typed_drawers(diode_job):
    plan = build_typed_diode_plan(diode_job.typed_job.labels[0], diode_job.layout)
    assert plan.position == 0
    assert plan.symbol == plan.symbol.__class__("diode.fast_recovery", "standard")
    assert plan.package == plan.package.__class__("DO-204-AL", 4.7, 2.7, "epoxy", "tht")
    assert plan.symbol_rect.width == pytest.approx(30.888, abs=0.01)
    assert plan.symbol_rect.height == pytest.approx(36.0567, abs=0.01)
    assert (
        plan.package_rect.left,
        plan.package_rect.bottom,
        plan.package_rect.width,
        plan.package_rect.height,
    ) == pytest.approx(
        (83.9288409448819, 752.4850393700789, 27.7992, 19.230236220472445)
    )
    assert [(item.text, item.role) for item in plan.text] == [
        ("UF4003", "title"),
        ("DO-204-AL", "package"),
        ("V_R = 200 V", "specification"),
        ("I_F = 1 A", "specification"),
        ("T_rr = 50 ns", "specification"),
    ]
    assert plan.divider == plan.divider.__class__(
        19.672440944881895, 66.7064409448819, 778.8975590551182, 0.6
    )
    expected_positions = (
        (19.672440944881895, 790.5975590551183, 9.0),
        (19.672440944881895, 781.5975590551183, 5.4),
        (19.672440944881895, 772.4175590551182, 5.4),
        (19.672440944881895, 765.6675590551182, 5.4),
        (19.672440944881895, 758.9175590551182, 5.4),
    )
    for item, expected in zip(plan.text, expected_positions):
        assert (item.x, item.baseline, item.font_size) == pytest.approx(expected)


def test_typed_path_is_pixel_identical_to_established_diode(diode_job):
    out = ROOT / ".docs" / "typed-diode-comparison"
    before = _raster(_render(diode_job, out / "legacy.pdf", False), out / "legacy")
    after = _raster(_render(diode_job, out / "typed.pdf", True), out / "typed")
    expected = Image.open(BASELINES / "diode.png")
    assert Image.open(before).size == (596, 842)
    assert Image.open(after).size == (596, 842)
    assert ImageChops.difference(expected, Image.open(before)).getbbox() is None
    assert ImageChops.difference(expected, Image.open(after)).getbbox() is None


def test_resistor_control_is_pixel_identical():
    job = load_job_config(str(ROOT / "config" / "resistors_e12_config.json"))
    out = ROOT / ".docs" / "typed-diode-comparison"
    image = Image.open(
        _raster(_render(job, out / "resistor.pdf", False), out / "resistor")
    )
    assert (
        ImageChops.difference(Image.open(BASELINES / "resistor.png"), image).getbbox()
        is None
    )


def test_seven_specifications_fail_before_drawing(diode_job):
    label = diode_job.typed_job.labels[0]
    values = dict(label.spec.values)
    values.update(
        {
            "forward_voltage": quantity_t(Decimal("1"), "V"),
            "zener_voltage": quantity_t(Decimal("2"), "V"),
            "zener_test_current": quantity_t(Decimal("3"), "A"),
            "power_dissipation": quantity_t(Decimal("4"), "W"),
        }
    )
    invalid = diode_label_t(
        **{**label.__dict__, "spec": label.spec.__class__(values)},
    )
    with pytest.raises(render_error_t, match="Too many specification lines"):
        build_typed_diode_plan(invalid, diode_job.layout)


def test_typed_renderer_restores_canvas_state(diode_job):
    plan = build_typed_diode_plan(diode_job.typed_job.labels[0], diode_job.layout)
    state_pdf = ROOT / ".docs" / "typed-diode-comparison" / "state.pdf"
    state_pdf.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(state_pdf), pagesize=diode_job.layout.pagesize)
    before = canvas._code[:]
    draw_typed_diode(canvas, plan, load_font_family())
    assert canvas._code != before
    canvas.save()


def test_typed_drawer_contracts_and_exception_restore(diode_job):
    plan = build_typed_diode_plan(diode_job.typed_job.labels[0], diode_job.layout)
    assert list(inspect.signature(draw_typed_diode_symbol).parameters) == [
        "canvas",
        "rect",
        "symbol",
    ]
    assert list(inspect.signature(draw_typed_axial_package).parameters) == [
        "canvas",
        "rect",
        "package",
    ]

    def fail_package(canvas, rect, package):
        raise RuntimeError("planned package failure")

    failing = replace(plan, package_drawer=fail_package)
    canvas = Canvas(str(ROOT / ".docs" / "typed-diode-comparison" / "failure.pdf"))
    depth = len(canvas.state_stack)
    with pytest.raises(RuntimeError, match="planned package failure"):
        draw_typed_diode(canvas, failing, load_font_family())
    assert len(canvas.state_stack) == depth
    canvas.save()
