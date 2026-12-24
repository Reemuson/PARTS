"""WP-01b regression tests: diode polarity, package identity, captions, LEDs."""

from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.drawing.primitives import clip_group_t, rectangle_t, text_run_t
from src.drawing.styles import colour_t
from src.families.diode.handler import DIODE_FAMILY, led_lens_colour
from src.families.registry import FAMILY_HANDLERS
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.planning.geometry import rect_t
from src.planning.text_metrics import reportlab_font_metrics_t

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "tests" / "fixtures" / "jobs"
FONT = "Helvetica"
BOUNDS = rect_t(0.0, 0.0, 60.0, 50.0)
METRICS = reportlab_font_metrics_t()


def _job(*labels):
    return decode_schema_v1(
        {
            "schema_version": 1,
            "title": "diode correctness",
            "layout": "AVERY_L7144",
            "labels": list(labels),
        }
    )


def _shipped(part_number: str):
    job = load_job_config(JOBS / "diodes_config.json")
    return next(
        label
        for label in job.labels
        if label is not None and label.part_number == part_number
    )


def _package_plan(label):
    plans = DIODE_FAMILY.compose_illustrations(label, BOUNDS, FONT, METRICS)
    return plans[-1]


def _captions(plan):
    return [item for item in plan.primitives if isinstance(item, text_run_t)]


def _tvs(directionality: str):
    return {
        "kind": "diode",
        "subtype": "tvs",
        "part_number": "TVS",
        "package": {"id": "DO-204-AL"},
        "spec": {"directionality": directionality},
    }


def test_smd_diode_gets_cathode_band_at_terminal_two():
    label = _shipped("SS14")
    assert [(item.terminal, item.function) for item in label.pinout] == [
        ("1", "A"),
        ("2", "K"),
    ]
    plan = _package_plan(label)
    texts = {item.text: item for item in _captions(plan)}
    assert set(texts) == {"A", "K"}
    assert texts["A"].bounds.right < texts["K"].bounds.left


def test_bidirectional_tvs_has_no_cathode_marking_or_captions():
    job = _job(_tvs("unidirectional"), _tvs("bidirectional"))
    unidirectional, bidirectional = job.labels
    assert [item.function for item in unidirectional.pinout] == ["A", "K"]
    assert bidirectional.pinout == ()
    uni_plan = _package_plan(unidirectional)
    bi_plan = _package_plan(bidirectional)
    assert _captions(bi_plan) == []
    # The only filled rectangle on an axial body is the polarity band, which
    # is clipped to the rounded body.
    assert any(isinstance(item, rectangle_t) for item in _flatten(uni_plan.primitives))
    assert not any(
        isinstance(item, rectangle_t) for item in _flatten(bi_plan.primitives)
    )


def _flatten(primitives):
    for item in primitives:
        if isinstance(item, clip_group_t):
            yield from _flatten(item.primitives)
        else:
            yield item


@pytest.mark.parametrize(
    ("part_number", "package_id"),
    (
        ("SM4004", "DO-213-AB"),
        ("SM5819", "DO-213-AB"),
        ("SM5822", "DO-214-AB"),
        ("BY229", "TO-220-AC"),
        ("MBR735", "TO-220-AC"),
        ("MBR20100CT", "TO-220-AB"),
    ),
)
def test_datasheet_package_identities(part_number, package_id):
    label = _shipped(part_number)
    assert label.package_instance.definition.package_id.value == package_id
    assert (
        FAMILY_HANDLERS.resolve(label).present(label).printable_package_designation
        == package_id
    )


def test_to220ac_is_two_terminal_with_tab_cathode_pinout():
    definition = SHIPPED_PACKAGE_CATALOGUE.definition("TO-220-AC")
    assert [item.terminal_id.value for item in definition.topology.terminals] == [
        "1",
        "2",
    ]
    label = _shipped("BY229")
    assert [(item.terminal, item.function) for item in label.pinout] == [
        ("1", "K"),
        ("2", "A"),
    ]


@pytest.mark.parametrize("part_number", ("BY229", "MBR20100CT"))
def test_to220_captions_never_overlap(part_number):
    # WP-04d horizontal side view: captions stack bottom-to-top in
    # terminal order (terminal 1 lowest) at the lead ends.
    captions = sorted(
        _captions(_package_plan(_shipped(part_number))),
        key=lambda item: item.bounds.bottom,
    )
    label = _shipped(part_number)
    assert len(captions) == len(label.pinout)
    assert [item.text for item in captions] == [
        item.function for item in sorted(label.pinout, key=lambda i: i.terminal)
    ]
    for lower, upper in zip(captions, captions[1:]):
        assert lower.bounds.top <= upper.bounds.bottom


def _led(wavelength: str | None, lens: str = "diffused"):
    spec = {"lens": lens}
    if wavelength is not None:
        spec["wavelength"] = wavelength
    return _job(
        {
            "kind": "diode",
            "subtype": "led",
            "part_number": "LED",
            "package": {"id": "5MM ROUND T/H"},
            "spec": spec,
        }
    ).labels[0]


@pytest.mark.parametrize(
    ("wavelength", "dominant"),
    (
        ("700 nm", "red"),
        ("625 nm", "red"),
        ("605 nm", "orange"),
        ("588 nm", "yellow"),
        ("525 nm", "green"),
        ("470 nm", "blue"),
    ),
)
def test_led_lens_follows_emission_wavelength(wavelength, dominant):
    colour = led_lens_colour(_led(wavelength))
    channels = {"red": colour.red, "green": colour.green, "blue": colour.blue}
    if dominant == "orange":
        assert colour.red > colour.green > colour.blue
    elif dominant == "yellow":
        assert colour.red > 0.9 and colour.green > 0.8 and colour.blue < 0.2
    else:
        assert max(channels, key=lambda name: channels[name]) == dominant


def test_water_clear_lens_is_a_lighter_tint_and_unknown_is_neutral():
    diffused = led_lens_colour(_led("625 nm"))
    clear = led_lens_colour(_led("625 nm", "waterclear"))
    assert clear.green > diffused.green and clear.blue > diffused.blue
    neutral = led_lens_colour(_led(None))
    assert neutral == colour_t(0.93, 0.93, 0.93)
