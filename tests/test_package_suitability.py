"""Which packages each component is offered, accepts and refuses."""

from __future__ import annotations

import pytest

from src.api import analyze_label
from src.capabilities import capabilities
from src.drawing.primitives import (
    circle_t,
    line_t,
    path_t,
    primitive_bounds,
    rectangle_t,
    text_run_t,
)
from src.families.contract import (
    KIND_CONTRACTS,
    package_profile,
    package_suitability,
    suitability_t,
)
from src.packages.catalogue import RETIRED_PACKAGE_NAMES, SHIPPED_PACKAGE_CATALOGUE

USUAL = suitability_t.COMPATIBLE
UNUSUAL = suitability_t.UNUSUAL
REFUSED = suitability_t.INCOMPATIBLE

CASES = (
    # A large chip outline is shared, but only resistors come in it as a rule.
    ("resistor", "fixed", "2512", USUAL),
    ("capacitor", "ceramic", "2512", UNUSUAL),
    ("capacitor", "mica", "2512", UNUSUAL),
    ("capacitor", "electrolytic", "2512", UNUSUAL),
    ("capacitor", "tantalum", "2512", UNUSUAL),
    ("capacitor", "trimmer", "2512", UNUSUAL),
    ("diode", "standard", "2512", UNUSUAL),
    ("diode", "led", "2512", UNUSUAL),
    ("capacitor", "monolithic", "0603", USUAL),
    ("capacitor", "monolithic", "CAP-DISC", UNUSUAL),
    ("capacitor", "mica", "1210", USUAL),
    ("capacitor", "film", "CAP-BEAD", USUAL),
    ("capacitor", "paper", "CAP-AXIAL", USUAL),
    ("capacitor", "paper", "0805", UNUSUAL),
    ("capacitor", "electrolytic", "CAP-RADIAL", USUAL),
    ("capacitor", "electrolytic", "EIA-7343-31", UNUSUAL),
    ("capacitor", "polymer", "EIA-7343-31", USUAL),
    ("capacitor", "polymer", "EIA-3216-18", UNUSUAL),
    ("capacitor", "supercapacitor", "CAP-AXIAL", UNUSUAL),
    ("capacitor", "tantalum", "CAP-TANTALUM", USUAL),
    ("capacitor", "tantalum", "CAP-BEAD", USUAL),
    ("capacitor", "tantalum", "0603", USUAL),
    ("capacitor", "ceramic", "CAP-TANTALUM", REFUSED),
    ("capacitor", "ceramic", "EIA-3216-18", REFUSED),
    ("capacitor", "ceramic", "TO-220-AB", REFUSED),
    ("resistor", "fixed", "SOT-23", REFUSED),
    ("resistor", "fixed", "PLCC-2-3528", REFUSED),
    ("diode", "led", "0603", USUAL),
    ("diode", "led", "PLCC-2-3528", USUAL),
    ("diode", "led", "DO-200-AA", REFUSED),
    ("diode", "zener", "LED-2835", REFUSED),
    ("diode", "zener", "0603", USUAL),
    ("diode", "schottky", "R-6", USUAL),
    ("transistor", "jfet", "TO-247", USUAL),
    ("diode", "photodiode", "PLCC-2-3528", UNUSUAL),
    ("diode", "rectifier", "DO-200-AB", USUAL),
    ("diode", "rectifier", "DO-200", USUAL),
    ("diode", "signal", "DO-200-AB", UNUSUAL),
    ("diode", "signal", "DO-214-AB", UNUSUAL),
    ("diode", "varactor", "TO-220-AC", UNUSUAL),
    ("diode", "dual_common_cathode", "TO-247", USUAL),
    ("diode", "dual_common_cathode", "DO-204-AL", REFUSED),
    ("transistor", "bjt", "TO-226-AA", USUAL),
    ("transistor", "igbt", "SOT-23", UNUSUAL),
    ("transistor", "bjt", "0603", REFUSED),
    # A text-only name is accepted on any part, but offered only where it is usual.
    ("resistor", "fixed", "DO-200", UNUSUAL),
)


@pytest.mark.parametrize(("kind", "subtype", "package_id", "expected"), CASES)
def test_representative_pairs(kind, subtype, package_id, expected):
    assert package_suitability(kind, subtype, package_id) is expected


def test_capabilities_publish_the_same_answer_for_every_pair():
    """A client can decide from the published lists alone, in either direction."""
    published = capabilities()["packages"]
    renderable = {item["id"]: item["renderable"] for item in published["records"]}
    names = {USUAL: "compatible", UNUSUAL: "unusual"}
    for kind, contract in KIND_CONTRACTS.items():
        for subtype, record in contract.subtypes.items():
            if record.package_profile is None:
                continue
            profile = published["profiles"][record.package_profile]
            for package_id, drawn in renderable.items():
                expected = package_suitability(kind, subtype, package_id)
                listed = [n for n in names.values() if package_id in profile[n]]
                if drawn:
                    assert listed == [names[key] for key in names if key is expected]
                else:
                    assert ("compatible" in listed) == (expected is USUAL)


def test_every_drawable_package_is_usual_for_some_component():
    offered: set[str] = set()
    for kind, contract in KIND_CONTRACTS.items():
        for subtype in contract.subtypes:
            profile = package_profile(kind, subtype)
            if profile is not None:
                offered |= profile.compatible
    drawable = {i.package_id.value for i in SHIPPED_PACKAGE_CATALOGUE.definitions}
    assert drawable <= offered


def _capacitor(package, subtype="tantalum", **extra):
    package = package if isinstance(package, dict) else {"id": package}
    return {
        "kind": "capacitor",
        "subtype": subtype,
        "part_number": "TAJ",
        "package": package,
        "spec": {"capacitance": "10 uF", "rated_voltage": "16 V"},
        **extra,
    }


def _diode(package_id, subtype, cathode=None, **spec):
    label = {
        "kind": "diode",
        "subtype": subtype,
        "part_number": "D1",
        "package": {"id": package_id},
        "spec": spec,
    }
    if cathode is not None:
        label["pinout"] = {"1": "K", "2": "A"} if cathode == 1 else {"1": "A", "2": "K"}
    return label


def _errors(label):
    return [str(item) for item in analyze_label(label).report.errors]


def _package(label):
    result = analyze_label(label)
    assert result.plan is not None, result.report
    return result.plan.illustrations[-1].primitives


@pytest.mark.parametrize(("retired", "current"), RETIRED_PACKAGE_NAMES.items())
def test_a_retired_name_is_refused_with_its_replacement(retired, current):
    (error,) = _errors(_capacitor(retired))
    assert retired in error and f"use {current}" in error
    assert _errors(_capacitor(current)) == []


@pytest.mark.parametrize("letter", "ABCD")
def test_a_case_letter_belongs_to_tantalum_only(letter):
    assert _errors(_capacitor(f"Case {letter}")) == []
    (error,) = _errors(_capacitor(f"Case {letter}", "polymer"))
    assert "tantalum parts only" in error


@pytest.mark.parametrize("letter", "ERSTUVWX")
def test_a_case_letter_that_makers_do_not_share_is_unknown(letter):
    (error,) = _errors(_capacitor(f"Case {letter}"))
    assert "unknown" in error.lower()


@pytest.mark.parametrize("positive", (1, 2))
def test_the_dipped_tantalum_plus_is_on_the_positive_side(positive):
    pinout = {"1": "+", "2": "-"} if positive == 1 else {"1": "-", "2": "+"}
    primitives = _package(_capacitor("CAP-TANTALUM", pinout=pinout))
    body = max(
        (primitive_bounds(i) for i in primitives if isinstance(i, path_t)),
        key=lambda box: box.width * box.height,
    )
    centre = body.left + body.width / 2.0
    mark = [primitive_bounds(i) for i in primitives if isinstance(i, line_t)]
    mark = [box for box in mark if body.bottom < box.top < body.top]
    assert mark
    for box in mark:
        assert (box.left + box.width / 2.0 < centre) == (positive == 1)
        assert body.left < box.left and box.right < body.right
    captions = [primitive_bounds(i) for i in primitives if isinstance(i, text_run_t)]
    offsets = [box.left + box.width / 2.0 - centre for box in captions]
    assert len(offsets) == 2 and sum(offsets) == pytest.approx(0.0, abs=1e-6)
    assert all(box.top < body.bottom for box in captions)


@pytest.mark.parametrize("package_id", ("0402", "1206", "PLCC-2-3528", "LED-2835"))
def test_an_led_is_marked_at_the_cathode_only_when_it_is_known(package_id):
    drawn = {
        cathode: _package(_diode(package_id, "led", cathode, wavelength="470 nm"))
        for cathode in (None, 1, 2)
    }
    marks = {}
    for cathode, primitives in drawn.items():
        dark = [
            primitive_bounds(item)
            for item in primitives
            if isinstance(item, (rectangle_t, path_t))
            and item.fill is not None
            and max(item.fill.colour.red, item.fill.colour.blue) < 0.4
        ]
        marks[cathode] = [box.left + box.width / 2.0 for box in dark]
    assert marks[None] == []
    assert len(marks[1]) == len(marks[2]) == 1
    captions = {
        run.text: primitive_bounds(run).left
        for run in drawn[1]
        if isinstance(run, text_run_t)
    }
    assert captions["K"] < marks[1][0] < marks[2][0]
    assert any(isinstance(item, circle_t) for item in drawn[1]) == (
        package_id == "PLCC-2-3528"
    )


@pytest.mark.parametrize("package_id", ("DO-200-AA", "DO-200-AB", "DO-200-AC"))
@pytest.mark.parametrize("cathode", (1, 2))
def test_a_press_pack_has_its_cathode_at_the_flange(package_id, cathode):
    primitives = _package(_diode(package_id, "rectifier", cathode))
    captions = {
        run.text: primitive_bounds(run)
        for run in primitives
        if isinstance(run, text_run_t)
    }
    parts = [
        primitive_bounds(item) for item in primitives if isinstance(item, rectangle_t)
    ]
    flange = max(parts, key=lambda box: box.width)
    pole = parts[0]
    assert flange.bottom > pole.bottom + pole.height / 2.0
    assert captions["K"].bottom >= pole.top and captions["A"].top <= pole.bottom
