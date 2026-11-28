"""Targeted WP-02 review corrections and package/symbol acceptance checks."""

from math import hypot
from pathlib import Path

from src.config.config_loader import load_job_config
from src.core.fonts import load_font_family
from src.drawing.styles import colour_t
from src.drawing.primitives import (
    line_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_bounds,
    rounded_rectangle_t,
    text_run_t,
)
from src.families.capacitor.handler import CAPACITOR_FAMILY
from src.families.captions import PIN_CAPTION_SIZE
from src.families.diode.handler import DIODE_FAMILY
from src.packages.helpers.cylindrical_body import (
    resolve_cylindrical_polarity_band_colour,
)
from src.packages.models import package_material_t
from src.families.resistor.presentation import present_resistor
from src.planning.geometry import rect_t
from src.planning.text_metrics import reportlab_font_metrics_t
from src.symbols.composers.registry import SYMBOL_COMPOSERS
from src.symbols.models import polarity_t
from src.symbols.resolution import resolve_diode_symbol, resolve_transistor_symbol

ROOT = Path(__file__).resolve().parents[1]
MIXED = ROOT / "config" / "examples" / "mixed_components.json"
COVERAGE = ROOT / "config" / "examples" / "electrical_coverage.json"
RESISTORS = ROOT / "tests" / "fixtures" / "jobs" / "resistors_e12_config.json"
FONT = load_font_family()
METRICS = reportlab_font_metrics_t()


def _labels(path: Path):
    job = load_job_config(path)
    return {label.part_number: label for label in job.labels if label is not None}


def _all_labels(path: Path):
    job = load_job_config(path)
    return [label for label in job.labels if label is not None]


def test_bav99_has_two_series_diodes_and_readable_physical_pin_functions():
    label = _labels(MIXED)["BAV99"]
    assert label.subtype == "dual_series"
    assert {item.terminal: item.function for item in label.pinout} == {
        "1": "A1",
        "2": "K2",
        "3": "K1/A2",
    }
    package_plan = DIODE_FAMILY.compose_illustrations(
        label, rect_t(0, 0, 50, 60), FONT, METRICS
    )[-1]
    captions = sorted(
        (item for item in package_plan.primitives if isinstance(item, text_run_t)),
        key=lambda item: item.bounds.left,
    )
    assert {item.text for item in captions} == {"A1", "K1/A2", "K2"}
    assert all(item.style.font_size == PIN_CAPTION_SIZE for item in captions)
    captions_by_text = {item.text: item for item in captions}
    top = captions_by_text["K1/A2"].bounds
    left = captions_by_text["A1"].bounds
    right = captions_by_text["K2"].bounds
    assert top.bottom > max(left.top, right.top)
    assert left.right + 3.0 <= right.left
    # WP-04d: captions associate directly with their pads; no leaders.
    assert not [item for item in package_plan.primitives if isinstance(item, line_t)]


def test_dual_series_symbol_contains_two_forward_diodes_and_midpoint_branch():
    request = resolve_diode_symbol("dual_series")
    plan = SYMBOL_COMPOSERS.resolve(request.composer_id)(
        request.parameters, rect_t(0, 0, 80, 60)
    )
    triangles = [
        item
        for item in plan.primitives
        if isinstance(item, path_t) and item.fill is not None
    ]
    assert len(triangles) == 2
    # Both elements point the same way (anode 1 -> cathode 2).
    assert all(
        triangle.commands[2].point.x > triangle.commands[0].point.x
        for triangle in triangles
    )
    first_tip = min(t.commands[2].point.x for t in triangles)
    second_base = max(t.commands[0].point.x for t in triangles)
    # The midpoint tap rises from the conductor joining cathode 1 to anode 2.
    taps = [
        item
        for item in plan.primitives
        if isinstance(item, line_t)
        and item.start.x == item.end.x
        and 30.0 in (item.start.y, item.end.y)
        and max(item.start.y, item.end.y) > 30.0
    ]
    assert len(taps) == 1
    assert first_tip < taps[0].start.x < second_base
    assert any(
        isinstance(item, line_t)
        and item.start.y == item.end.y == 30.0
        and min(item.start.x, item.end.x) <= first_tip
        and max(item.start.x, item.end.x) >= second_base
        for item in plan.primitives
    )


def test_bpw34_example_resolves_to_a_flat_two_lead_package_without_guessed_polarity():
    label = _labels(MIXED)["BPW34"]
    assert label.package_instance is not None
    assert label.package_instance.definition.package_id.value == "BPW34"
    assert len(label.package_instance.topology.terminals) == 2
    plans = DIODE_FAMILY.compose_illustrations(
        label, rect_t(0, 0, 50, 60), FONT, METRICS
    )
    package_plan = plans[-1]
    bodies = [
        item
        for item in package_plan.primitives
        if isinstance(item, rounded_rectangle_t)
    ]
    assert len(bodies) == 1
    assert not any(isinstance(item, text_run_t) for item in package_plan.primitives)


def test_blue_axial_capacitor_polarity_stripe_uses_a_light_contrasting_colour():
    requested = (0.82, 0.82, 0.85)
    result = resolve_cylindrical_polarity_band_colour(
        colour_t(0.18, 0.33, 0.68),
        colour_t(0.75, 0.75, 0.75),
        colour_t(*requested),
        package_material_t.UNSPECIFIED,
    )
    assert (result.red, result.green, result.blue) == requested


def test_film_box_body_has_nearly_square_corners():
    label = next(
        label
        for label in _all_labels(COVERAGE)
        if label.package_instance is not None
        and label.package_instance.composer_id.value == "box"
    )
    plans = CAPACITOR_FAMILY.compose_illustrations(
        label, rect_t(0, 0, 50, 60), FONT, METRICS
    )
    bodies = [
        item
        for plan in plans
        for item in plan.primitives
        if isinstance(item, rounded_rectangle_t)
    ]
    assert bodies
    body = max(bodies, key=lambda item: item.bounds.width * item.bounds.height)
    assert body.radius <= min(body.bounds.width, body.bounds.height) * 0.03


def test_zero_ohm_label_does_not_repeat_its_title_as_a_value_row():
    zero = next(
        label
        for label in _all_labels(RESISTORS)
        if label.spec.resistance.magnitude == 0
    )
    content = present_resistor(zero)
    assert zero.part_number is None
    assert content.title == "0 Ω"
    assert content.specification_lines == ()


def test_transistor_multi_emitter_arrowheads_are_spatially_separated():
    request = resolve_transistor_symbol(
        "bjt", polarity=polarity_t.NPN, emitter_count=3
    )
    plan = SYMBOL_COMPOSERS.resolve(request.composer_id)(
        request.parameters, rect_t(0, 0, 80, 60)
    )
    heads = [
        item
        for item in plan.primitives
        if isinstance(item, path_t) and item.fill is not None
    ]
    centres = [
        (
            sum(
                command.point.x
                for command in item.commands
                if isinstance(command, (move_to_t, line_to_t))
            )
            / 3.0,
            sum(
                command.point.y
                for command in item.commands
                if isinstance(command, (move_to_t, line_to_t))
            )
            / 3.0,
        )
        for item in heads
    ]
    assert len(centres) == 3
    for index, first in enumerate(centres):
        assert all(
            hypot(first[0] - other[0], first[1] - other[1]) > 5.5
            for other in centres[index + 1 :]
        )
    head_bounds = sorted(
        (primitive_bounds(item) for item in heads), key=lambda item: item.left
    )
    assert all(
        left.right + 1.0 <= right.left
        for left, right in zip(head_bounds, head_bounds[1:])
    )


def test_thyristor_gate_conductors_touch_the_cathode_bus():
    for subtype in ("scr", "triac"):
        request = resolve_transistor_symbol(subtype)
        plan = SYMBOL_COMPOSERS.resolve(request.composer_id)(
            request.parameters, rect_t(0, 0, 80, 60)
        )
        gates = [
            item
            for item in plan.primitives
            if isinstance(item, path_t)
            and item.stroke is not None
            and item.fill is None
        ]
        assert len(gates) == 1
        start = gates[0].commands[0].point
        bars = [
            item
            for item in plan.primitives
            if isinstance(item, line_t) and item.start.y == item.end.y == start.y
        ]
        assert any(
            min(bar.start.x, bar.end.x) <= start.x <= max(bar.start.x, bar.end.x)
            for bar in bars
        )
