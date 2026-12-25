"""Vacuum-tube decoding, bases, illustration modes, diagnostics and presets."""

from __future__ import annotations

import copy
import json
import re
from math import atan2, degrees, hypot
from pathlib import Path
from typing import Any, Callable

import pytest

from src.api import (
    analyze_label,
    capabilities,
    label_from_vacuum_tube_preset,
    plan_label,
    render_label_pdf,
    vacuum_tube_presets,
    validate_job,
    validate_label,
    validation_error_t,
)
from src.config.models import decode_schema_v1
from src.drawing.primitives import (
    arc_to_t,
    circle_t,
    primitive_bounds,
    rounded_rectangle_t,
    path_t,
    text_run_t,
)
from src.drawing.styles import colour_t
from src.families.vacuum_tube.artwork import HEATER_COLOUR
from src.families.vacuum_tube.bases import ADDED_BASES as LATER_BASES
from src.families.vacuum_tube.bases import STANDARD_BASES
from src.families.vacuum_tube.decode import _RESERVED_BASES
from src.families.vacuum_tube.models import termination_t, vacuum_tube_label_t
from src.families.vacuum_tube.presentation import (
    _rating_cells,
    _typical_cells,
    caption,
    cell_groups,
    compact_condition,
)
from src.presentation.text_markup import parse_text_markup, text_position_t
from src.families.vacuum_tube.presets import PRESET_PATH, parse_presets
from tests.test_vacuum_tube_topology import PINOUTS, _generic

ROOT = Path(__file__).resolve().parents[1]
LAYOUTS = ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24", "AVERY_5260")
PRESET_IDS = [item.preset_id for item in vacuum_tube_presets()]


def _el84(**changes: Any) -> dict[str, Any]:
    label = label_from_vacuum_tube_preset("el84")
    label.update(changes)
    return label


def _words(plan: Any) -> str:
    """Every printed character, in drawing order and without spaces."""
    items = list(plan.primitives)
    for part in plan.illustrations:
        items += part.primitives
    text = "".join(item.text for item in items if isinstance(item, text_run_t))
    return text.replace(" ", "")


def _plain(markup: str) -> str:
    """Markup as ``_words`` returns it."""
    return "".join(part.text for part in parse_text_markup(markup)).replace(" ", "")


def _codes(report: Any) -> list[str]:
    return [item.code for item in report.diagnostics]


def _notes(label: dict[str, Any], **options: Any) -> dict[str | None, str]:
    """Details kept off the label by design, by path."""
    report = validate_label(label, **options)
    found: dict[str | None, str] = {}
    for item in report.infos:
        if item.code == "I_DETAIL_NOT_PRINTED":
            found[item.path] = f"{found.get(item.path, '')} {item.message}".strip()
    return found


def _only_error(label: dict[str, Any], **options: Any) -> Any:
    report = validate_label(label, **options)
    assert len(report.errors) == 1, report.diagnostics
    return report.errors[0]


# ------------------------------------------------------------------ kind


@pytest.mark.parametrize("kind", ["valve", "tube", "nixie"])
def test_common_names_are_rejected_with_the_real_kind(kind):
    for strictness in ("strict", "compat"):
        error = _only_error(_el84(kind=kind), strictness=strictness)
        assert error.code == "E_FAMILY_UNSUPPORTED"
        assert error.path == "labels[0].kind"
        assert f"unknown kind {kind!r}; use 'vacuum_tube'" in error.message


def test_schema_errors_of_a_tube_name_the_tube_field():
    error = _only_error(_el84(pinuot={}))
    assert "pinuot" in error.message


def test_other_kinds_keep_their_own_schema_messages():
    error = _only_error({"kind": "resistor", "part_number": "R1", "pinout": 3})
    assert "vacuum" not in error.message and "base" not in error.message


# ------------------------------------------------------------------ bases

CIRCLE = {
    "designation": "Test",
    "view": "bottom",
    "layout": "circle",
    "positions_from": "schematic",
    "position_count": 9,
    "numbering": "clockwise",
}
XY: dict[str, Any] = {
    "designation": "Test",
    "view": "bottom",
    "layout": "xy",
    "positions_from": "schematic",
    "pins": [
        {
            "id": str(index),
            "x": ((index - 1) % 3 - 1) * 0.5,
            "y": (index - 1) // 3 * 0.4,
        }
        for index in range(1, 10)
    ],
}


def _pins(**first: Any) -> list[dict[str, Any]]:
    pins = copy.deepcopy(XY["pins"])
    pins[0].update(first)
    return pins


BASE_CASES = [
    ("view-not-bottom", {**CIRCLE, "view": "top"}),
    ("unknown-layout", {**CIRCLE, "layout": "grid"}),
    ("unknown-termination", {**CIRCLE, "termination": "solder"}),
    ("unknown-key", {**CIRCLE, "key": "arrow"}),
    ("unknown-numbering_basis", {**CIRCLE, "numbering_basis": "guess"}),
    ("unknown-positions_from", {**CIRCLE, "positions_from": "photo"}),
    ("field-not-used", {**CIRCLE, "width_mm": 10}),
    ("field-not-used", {**XY, "numbering": "clockwise"}),
    ("dimension-missing", {**CIRCLE, "positions_from": "mm"}),
    (
        "dimension-not-positive",
        {**CIRCLE, "positions_from": "mm", "pin_circle_mm": 0},
    ),
    ("schematic-with-dimension", {**CIRCLE, "pin_circle_mm": 12}),
    ("schematic-with-dimension", {**XY, "width_mm": 12, "height_mm": 12}),
    ("position-count", {**CIRCLE, "position_count": 99}),
    ("numbering-not-stated", {**CIRCLE, "numbering": "left"}),
    ("pin-ids-count", {**CIRCLE, "pin_ids": ["1", "2"]}),
    ("no-pins", {**CIRCLE, "pin_ids": [None] * 9}),
    ("first-pin-angle", {**CIRCLE, "first_pin_angle_deg": 900}),
    ("duplicate-pin", {**CIRCLE, "pin_ids": ["1"] * 9}),
    ("duplicate-pin", {**CIRCLE, "top_caps": ["1"]}),
    ("pin-count", {**XY, "pins": []}),
    ("pin-value", {**XY, "pins": _pins(size=9)}),
    ("pin-outside-outline", {**XY, "pins": _pins(x=3)}),
    ("coincident-pins", {**XY, "pins": _pins(x=0.0)}),
    (
        "outline-not-round",
        {**XY, "positions_from": "mm", "width_mm": 12, "height_mm": 9},
    ),
]


@pytest.mark.parametrize(("case", "base"), BASE_CASES)
def test_each_invalid_base_is_named_inline_and_in_the_job(case, base):
    inline = _only_error(_el84(base=base))
    assert inline.code == "E_TUBE_BASE_INVALID"
    assert f"{case}:" in inline.message
    assert inline.path and inline.path.startswith("labels[0].base")
    settings = {"bases": {"MINE": base}}
    named = _only_error(_el84(base="MINE"), vacuum_tube=settings)
    assert f"{case}:" in named.message
    assert "MINE" in str(named.path) + named.message


def test_an_invalid_job_base_is_reported_once():
    job = {
        "schema_version": 1,
        "title": "Test",
        "layout": "EJ_RANGE_24",
        "vacuum_tube": {"bases": {"MINE": {**CIRCLE, "view": "top"}}},
        "labels": [_el84(base="MINE"), _el84()],
    }
    report = validate_job(job)
    assert _codes(report) == ["E_TUBE_BASE_INVALID"]


def test_missing_view_or_position_source_is_refused():
    for field in ("view", "positions_from"):
        base = {name: value for name, value in CIRCLE.items() if name != field}
        assert field in _only_error(_el84(base=base)).message


@pytest.mark.parametrize(
    ("case", "changes", "settings"),
    [
        ("unknown-base", {"base": "B8Z"}, None),
        ("standard-name", {}, {"bases": {"B9A": CIRCLE}}),
        ("pin-not-on-base", {"base": "B7G"}, None),
    ],
)
def test_base_references_are_checked(case, changes, settings):
    error = _only_error(_el84(**changes), vacuum_tube=settings)
    assert f"{case}:" in error.message


def test_named_and_inline_bases_draw_the_same_label():
    inline = plan_label(_el84(base=XY))
    named = plan_label(_el84(base="MINE"), vacuum_tube={"bases": {"MINE": XY}})
    assert inline == named
    assert "schematic" not in _words(inline)
    assert "schematic" in _notes(_el84(base=XY))["labels[0].base"]


def test_a_dimensioned_custom_base_is_not_marked_schematic():
    base = {**CIRCLE, "positions_from": "mm", "pin_circle_mm": 12.0}
    assert "schematic" not in _notes(_el84(base=base))["labels[0].base"]


def test_top_cap_is_captioned():
    label = _el84(base={**CIRCLE, "top_caps": ["TC"]})
    label["pinout"].update({"7": "nc", "TC": "a"})
    assert "TCa" in _words(plan_label(label, layout="EJ_RANGE_24"))


# Angles are clockwise from the bottom, seen from below, in pin order.
ADDED_BASES = {
    "UX5": ("UX5", 19.05, (30, 90, 180, 270, 330)),
    "UX6": ("UX6", 19.05, (30, 90, 150, 210, 270, 330)),
    "UX7": ("UX7", 19.05, (26, 78, 129, 180, 231, 282, 334)),
    "MAGNOVAL": ("Magnoval", 17.45, (36, 72, 108, 144, 180, 216, 252, 288, 324)),
    "DECAL": ("Decal", 11.89, (27, 61, 95, 129, 163, 197, 231, 265, 299, 333)),
    "DUODECAR": ("Duodecar", 19.05, tuple(n * 360 / 13 for n in range(1, 13))),
    "E8-10": ("E8-10", 5.97, (40, 80, 120, 160, 200, 240, 280, 320)),
    "B8A": ("Rimlock", 11.5, tuple(22.5 + 45 * n for n in range(8))),
    "NEO-EIGHTAR": ("Neo Eightar", 15.24, tuple(22.5 + 45 * n for n in range(8))),
    "DUODECAL": ("Duodecal", 27.0, tuple(15 + 30 * n for n in range(12))),
}
INFERRED_BASES = ("B13B", "UX4", "UX5", "UX6", "UX7", "DUODECAR")
_TRIODES = ("a@A", "g@A", "k@A", "h", "h", "a@B", "g@B", "k@B")
# A plausible tube for each added base, as subtype and electrodes from pin 1.
# None of them is a real type; validation needs a heater, so a common one is stated.
ADDED_TUBES = {
    "UX5": ("triode", ("h", "a", "g", "k", "h")),
    "UX6": ("pentode", ("h", "a", "g2", "g1", "k,g3", "h")),
    "UX7": ("pentode", ("h", "a", "g2", "g3", "g1", "k", "h")),
    "MAGNOVAL": ("pentode", ("nc", "g1", "k,g3", "h", "h", "nc", "a", "nc", "g2")),
    "DECAL": ("double_triode", (*_TRIODES, "nc", "nc")),
    "DUODECAR": (
        "double_triode",
        ("h", *_TRIODES[:3], *_TRIODES[5:], *["nc"] * 4, "h"),
    ),
    "E8-10": ("double_triode", _TRIODES),
    "B8A": ("pentode", ("h", "a", "nc", "g3", "g2", "g1", "k", "h")),
    "NEO-EIGHTAR": ("double_triode", _TRIODES),
    "DUODECAL": ("double_triode", (*_TRIODES, "nc", "nc", "nc", "nc")),
}


def _on_base(base: str) -> dict[str, Any]:
    subtype, electrodes = ADDED_TUBES[base]
    return {
        "kind": "vacuum_tube",
        "subtype": subtype,
        "part_number": f"{base} TEST",
        "base": base,
        "pinout": {str(n): text for n, text in enumerate(electrodes, 1)},
        "illustration": "base",
        "spec": {
            "heater": {
                "type": "indirect",
                "supplies": [{"voltage": "6.3 V", "current": "0.3 A"}],
            }
        },
    }


@pytest.mark.parametrize("name", ADDED_BASES)
def test_each_added_base_has_the_recorded_geometry(name):
    designation, circle_mm, angles = ADDED_BASES[name]
    base = STANDARD_BASES[name]
    assert (base.designation, base.pin_circle_mm) == (designation, circle_mm)
    assert [pin.terminal for pin in base.pins] == [
        str(n) for n in range(1, len(angles) + 1)
    ]
    measured = [(270 - degrees(atan2(pin.y, pin.x))) % 360 for pin in base.pins]
    assert measured == pytest.approx(angles)
    assert [hypot(pin.x, pin.y) for pin in base.pins] == pytest.approx(
        [0.66] * len(angles)
    )
    large = {"UX6": (1, 6), "UX7": (1, 7)}.get(name, ())
    assert [pin.size for pin in base.pins] == pytest.approx(
        [1.248 if n in large else 1.0 for n in range(1, len(angles) + 1)]
    )
    flying = termination_t.FLYING_LEADS if name == "E8-10" else termination_t.PINS
    assert base.termination is flying


@pytest.mark.parametrize("layout", ["AVERY_L7157", "AVERY_5260", "EJ_RANGE_24"])
@pytest.mark.parametrize("name", ADDED_BASES)
def test_each_added_base_draws_without_text_collisions(name, layout):
    label = _on_base(name)
    assert "drawn base" in _resolved(label, layout=layout)
    plan = plan_label(label, layout=layout)
    (drawing,) = plan.illustrations
    boxes = [
        item.bounds
        for item in (*plan.primitives, *drawing.primitives)
        if isinstance(item, text_run_t)
    ]
    captions = [i.text for i in drawing.primitives if isinstance(i, text_run_t)]
    assert [text.split()[0] for text in captions] == list(label["pinout"])
    for index, first in enumerate(boxes):
        for second in boxes[index + 1 :]:
            assert (
                first.right <= second.left
                or second.right <= first.left
                or first.top <= second.bottom
                or second.top <= first.bottom
            ), (first, second)


@pytest.mark.parametrize("name", sorted(STANDARD_BASES))
def test_only_inferred_bases_report_inferred_numbering(name):
    pins = [pin.terminal for pin in STANDARD_BASES[name].pins]
    label = {
        "kind": "vacuum_tube",
        "subtype": "voltage_regulator",
        "part_number": "MAP",
        "base": name,
        "pinout": {pin: "nc" for pin in pins} | {pins[0]: "a", pins[1]: "k"},
    }
    note = _notes(label, layout="EJ_RANGE_24").get("labels[0].base", "")
    assert ("numbering of this base is inferred" in note) == (name in INFERRED_BASES)


STANDARD_NAMES = sorted(
    {
        spelling
        for name, base in STANDARD_BASES.items()
        if name not in LATER_BASES
        for text in (name, base.designation)
        for spelling in (text, text.lower(), text.upper(), text.swapcase())
    }
)


@pytest.mark.parametrize("name", [name for name in STANDARD_NAMES if name.isalnum()])
def test_a_job_cannot_redefine_a_standard_base(name):
    error = _only_error(_el84(), vacuum_tube={"bases": {name: CIRCLE}})
    assert error.code == "E_TUBE_BASE_INVALID"
    assert f"standard-name: {name!r} is a standard base" in error.message
    assert "choose another name" in error.message


def test_the_standard_names_of_0_6_0_are_reserved():
    assert len(STANDARD_BASES) == 15 and len(LATER_BASES) == 3
    for name, base in STANDARD_BASES.items():
        names = {name.upper(), base.designation.upper()}
        assert names.isdisjoint(_RESERVED_BASES) == (name in LATER_BASES)
        assert name in LATER_BASES or names <= _RESERVED_BASES


@pytest.mark.parametrize("name", ("B8A", "b8a", "Rimlock", "DUODECAL"))
def test_a_job_keeps_its_own_base_under_a_name_added_later(name):
    """The job's geometry is drawn exactly as under any other name, with a note."""

    def drawn(own_name: str) -> Any:
        settings = {"bases": {own_name: CIRCLE}}
        label = _el84(base=own_name)
        return analyze_label(label, vacuum_tube=settings, layout="EJ_RANGE_24")

    kept, renamed = drawn(name), drawn("MY_BASE")
    assert kept.report.ok and kept.plan == renamed.plan
    note = "the job's own base, not the standard base"
    assert any(note in item.message for item in kept.report.infos)
    assert not any(note in item.message for item in renamed.report.infos)


def test_another_letter_case_of_a_kept_name_is_not_the_standard_base():
    label = _el84(base="b8a")
    error = _only_error(label, vacuum_tube={"bases": {"B8A": CIRCLE}})
    assert "'b8a' differs in letter case from this job's own base 'B8A'" in (
        error.message
    )


@pytest.mark.parametrize("name", sorted(STANDARD_BASES))
def test_an_inline_base_may_print_a_standard_designation(name):
    own = {**CIRCLE, "designation": STANDARD_BASES[name].designation}
    assert validate_label(_el84(base=own), layout="EJ_RANGE_24").ok


# ----------------------------------------------------------------- pinout


@pytest.mark.parametrize(
    ("case", "pins"),
    [
        ("unknown-electrode", {"7": "plate"}),
        ("section-not-a-letter", {"7": "a@1"}),
        ("section-not-allowed", {"4": "h@T"}),
        ("duplicate-electrode", {"3": "k,k,g3"}),
        ("unconnected-with-electrode", {"6": "ic,a"}),
        ("heater-ends", {"5": "ic"}),
        ("heater-and-filament", {"5": "f"}),
        ("heater-missing", {"4": "ic", "5": "ic"}),
        ("anode-missing", {"7": "ic"}),
        ("grid-names", {"9": "g4"}),
        ("section-missing", {"6": "a@B", "8": "k@B"}),
        ("wrong-electrodes", {"2": "g", "9": "ic", "3": "k"}),
        ("jumper-ends", {"1": "jumper"}),
    ],
)
def test_each_invalid_pinout_is_named(case, pins):
    label = _el84()
    label["pinout"].update(pins)
    error = _only_error(label)
    assert error.code == "E_TUBE_PINOUT_INVALID"
    assert f"{case}:" in error.message


@pytest.mark.parametrize(
    ("case", "pins"),
    [
        ("numeral-missing", {"3": "k"}),
        ("unknown-numeral", {"3": "k@11"}),
        ("duplicate-numeral", {"3": "k@2"}),
        ("heater-not-allowed", {"3": "h", "4": "h"}),
    ],
)
def test_each_invalid_numeral_pinout_is_named(case, pins):
    label = label_from_vacuum_tube_preset("zm1040")
    label["pinout"].update(pins)
    assert f"{case}:" in _only_error(label).message


@pytest.mark.parametrize(
    ("case", "pins"),
    [
        ("link-unknown-pin", ["1", "19"]),
        ("link-repeated-pin", ["1", "1"]),
        ("link-different-electrodes", ["1", "3"]),
    ],
)
def test_each_invalid_link_is_named(case, pins):
    label = label_from_vacuum_tube_preset("zm1040")
    label["pin_links"] = [{"pins": pins, "link": "external"}]
    assert f"{case}:" in _only_error(label).message


# -------------------------------------------------------------- ratings


def _spec(change: Callable[[dict[str, Any]], Any]) -> dict[str, Any]:
    label = _el84()
    change(label["spec"])
    return label


@pytest.mark.parametrize(
    ("case", "change"),
    [
        ("unknown-rating", lambda s: s["ratings"]["values"].update(vaa="1 V")),
        (
            "rating-not-applicable",
            lambda s: s["ratings"]["values"].update(digit_height="9 mm"),
        ),
        ("unit-missing", lambda s: s["ratings"]["values"].update(anode_voltage=300)),
        (
            "range-order",
            lambda s: s["ratings"]["values"].update(anode_voltage="9 V..1 V"),
        ),
        (
            "unknown-section",
            lambda s: s["ratings"].update(sections={"Q": {"anode_voltage": "1 V"}}),
        ),
        ("markup-in-text", lambda s: s["ratings"].update(maker="A_B")),
        ("heater-missing", lambda s: s.pop("heater")),
        ("heater-type", lambda s: s["heater"].update(type="direct")),
        (
            "not-a-number",
            lambda s: s["characteristics"]["values"].update(
                screen_amplification_factor="nineteen"
            ),
        ),
    ],
)
def test_each_invalid_specification_is_named(case, change):
    error = _only_error(_spec(change))
    assert error.code == "E_TUBE_SPEC_INVALID"
    assert f"{case}:" in error.message


def test_ratings_need_a_maker_and_a_rating_system():
    for field in ("maker", "system"):
        error = _only_error(_spec(lambda spec: spec["ratings"].pop(field)))
        assert field in error.message


def test_maker_system_and_conditions_are_printed():
    label = _spec(lambda spec: spec["ratings"].update(conditions="Ta 25 °C"))
    words = _words(plan_label(label, layout="EJ_RANGE_24"))
    assert "DESCTR" in words and "Ta25°C" in words and "Philips" not in words
    assert (
        "'Philips'"
        in _notes(label, layout="EJ_RANGE_24")["labels[0].spec.ratings.maker"]
    )
    label = label_from_vacuum_tube_preset("85a2")
    assert "85Vtypat5.5mA" in _words(plan_label(label, layout="EJ_RANGE_24"))


# ---------------------------------------------------- modes and fallback


def _resolved(label: dict[str, Any], **options: Any) -> str:
    report = validate_label(label, **options)
    assert not report.errors, report.errors
    (info,) = (d for d in report.infos if d.code == "I_ILLUSTRATION_RESOLVED")
    return info.message


def test_mode_source_is_engine_then_job_then_label():
    job = {"illustration": "base"}
    wide = {"layout": "AVERY_L7157"}
    assert "auto (engine default), drawn symbol_base" in _resolved(_el84(), **wide)
    text = _resolved(_el84(), vacuum_tube=job, **wide)
    assert "base (job" in text and "drawn base" in text
    label = _el84(illustration="symbol")
    text = _resolved(label, vacuum_tube=job, **wide)
    assert "symbol (label" in text and "drawn symbol" in text


def test_the_narrow_label_takes_no_symbol():
    assert "drawn base" in _resolved(_el84(), layout="AVERY_L7144")
    for mode in ("symbol", "symbol_base"):
        error = _only_error(_el84(illustration=mode), layout="AVERY_L7144")
        assert error.code == "E_ILLUSTRATION_UNFIT"
        assert error.path == "labels[0].illustration"


def test_the_automatic_choice_falls_back_to_text():
    label = label_from_vacuum_tube_preset("ech81")
    narrow = "AVERY_L7144"
    for item in (label, {**label, "illustration": "auto"}):
        report = validate_label(item, layout=narrow)
        assert not report.errors
        (warning,) = (
            d for d in report.warnings if d.code == "W_ILLUSTRATION_TEXT_ONLY"
        )
        # It says that the base view was tried, and why it is not there.
        assert "requested auto" in warning.message and "base: " in warning.message
    for strict in ({"on_unfit": "error"}, {"illustration": "base"}):
        assert (
            _only_error({**label, **strict}, layout=narrow).code
            == "E_ILLUSTRATION_UNFIT"
        )
        error = _only_error(label, vacuum_tube=strict, layout=narrow)
        assert error.code == "E_ILLUSTRATION_UNFIT"


def test_a_stated_drawing_becomes_text_only_on_request():
    label = {**label_from_vacuum_tube_preset("ech81"), "illustration": "base"}
    error = _only_error(label, layout="AVERY_L7144")
    assert error.code == "E_ILLUSTRATION_UNFIT"
    settings = {"on_unfit": "text_only"}
    for report in (
        validate_label(label, layout="AVERY_L7144", vacuum_tube=settings),
        validate_label({**label, **settings}, layout="AVERY_L7144"),
    ):
        assert not report.errors
        assert "W_ILLUSTRATION_TEXT_ONLY" in _codes(report)
    override = {**label, "on_unfit": "error"}
    _only_error(override, layout="AVERY_L7144", vacuum_tube=settings)


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_text_only_prints_identification_base_and_every_pin(preset_id, layout):
    label = label_from_vacuum_tube_preset(preset_id)
    label["illustration"] = "text_only"
    plan = plan_label(label, layout=layout)
    words = _words(plan)
    assert not plan.illustrations
    assert label["part_number"].replace(" ", "") in words
    assert f",{_base_name(label)}" in words.lower()
    position = words.index("Pins")
    for pin in label["pinout"]:
        position = words.index(pin, position + 1)


def _base_name(label: dict[str, Any]) -> str:
    base = label["base"]
    name = base if isinstance(base, str) else base["designation"]
    return name.replace(" ", "").lower()


def _supplied(label: dict[str, Any]) -> list[tuple[str, list[str]]]:
    """Every supplied value below ``spec``, as (path, texts to find)."""
    spec = label["spec"]
    found = [("spec.equivalents", list(spec.get("equivalents", [])))]
    for index, supply in enumerate(spec.get("heater", {}).get("supplies", [])):
        keys = [k for k in ("voltage", "current", "arrangement") if k in supply]
        found.append((f"spec.heater.supplies[{index}]", [supply[k] for k in keys]))
    for group in ("ratings", "characteristics"):
        block = spec.get(group, {})
        if "conditions" in block:
            found.append((f"spec.{group}.conditions", [block["conditions"]]))
        sets = {"values": block.get("values", {})}
        sets |= {f"sections.{k}": v for k, v in block.get("sections", {}).items()}
        for where, values in sets.items():
            for name, value in values.items():
                texts = []
                for item in value if isinstance(value, list) else [value]:
                    if isinstance(item, dict):
                        texts += [str(item["value"]), item["condition"]]
                    else:
                        texts.append(str(item))
                pieces = [part for text in texts for part in text.split("..")]
                if any(".." in text for text in texts):
                    pieces[0] = pieces[0].split(" ")[0]  # the unit prints once
                found.append((f"spec.{group}.{where}.{name}", pieces))
    return found


@pytest.mark.parametrize("strictness", ["strict", "compat"])
@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_every_value_is_printed_or_reported(preset_id, layout, strictness):
    label = label_from_vacuum_tube_preset(preset_id)
    options: dict[str, Any] = {"layout": layout, "strictness": strictness}
    analysis = analyze_label(label, **options)
    report = analysis.report
    plan = analysis.plan
    assert report.ok and plan is not None
    # No silent change to text.
    is_text = "W_ILLUSTRATION_TEXT_ONLY" in _codes(report)
    assert is_text == (not plan.illustrations)
    words = _words(plan)
    reported = {
        str(item.path).removeprefix("labels[0].")
        for item in report.diagnostics
        if item.code in ("W_FIELD_NOT_PRINTED", "I_DETAIL_NOT_PRINTED")
    }
    heater = label["spec"].get("heater")
    if heater:
        # Arrangements share a row and its unit: "6.3 / 12.6 V".
        letter = "h" if heater["type"] == "indirect" else "f"
        for symbol, key in (("V", "voltage"), ("I", "current")):
            parts = [supply[key].split(" ") for supply in heater["supplies"]]
            numbers = "/".join(number for number, _ in parts)
            assert f"{symbol}{letter}={numbers}{parts[-1][1]}" in words
    for path, texts in _supplied(label):
        if path.startswith("spec.heater"):
            _, _, *arrangement = texts
            assert not arrangement or f"{path}.arrangement" in reported
            continue
        # Conditions print in their short form, with subscripts.
        shown = [_plain(compact_condition(text)) for text in texts]
        printed = all(text in words for text in shown)
        assert printed or path in reported, path
    # Identification, base and the full pinout are never dropped.
    assert label["part_number"] in words
    for name in label["spec"].get("equivalents", []):
        assert name in words, name
    assert _base_name(label) in words.lower()
    assert "spec.ratings.maker" in reported
    if any("the symbol has no pin numbers" in item.message for item in report.infos):
        reported.remove("illustration")
    assert all(path.startswith(("spec.", "base", "pin_links")) for path in reported)
    if not plan.illustrations:
        words = words.split("Pins")[-1]
    for pin, electrodes in label["pinout"].items():
        shown = electrodes.replace("@", "").lower()
        if plan.illustrations:
            shown = shown.replace("jumper", "jmp")  # the base drawing's caption
        assert f"{pin}{shown}" in words.lower(), pin


def test_required_text_that_cannot_fit_is_an_error_not_a_truncation():
    label = _el84(illustration="text_only")
    label["spec"]["ratings"]["conditions"] = "a long condition " * 11
    error = _only_error(label, layout="AVERY_L7144")
    assert error.code == "E_ILLUSTRATION_UNFIT"
    with pytest.raises(validation_error_t):
        render_label_pdf(label, layout="AVERY_L7144")


def test_base_view_captions_match_the_pinout_and_skip_absent_pins():
    label = label_from_vacuum_tube_preset("5y3gt")
    label["illustration"] = "base"
    plan = plan_label(label, layout="EJ_RANGE_24")
    captions = {
        item.text
        for part in plan.illustrations
        for item in part.primitives
        if isinstance(item, text_run_t)
    }
    assert captions == {"1 NC", "2 f", "4 aB", "6 aA", "8 f"}


def _pin_inks(
    label: dict[str, Any], settings: dict[str, Any] | None = None
) -> dict[str, set[colour_t]]:
    """The colours of each pin mark, by the caption that stands nearest to it."""
    label = {**label, "illustration": "base"}
    plan = plan_label(label, layout="EJ_RANGE_24", vacuum_tube=settings)
    items = [item for part in plan.illustrations for item in part.primitives]
    captions = [item for item in items if isinstance(item, text_run_t)]
    radius = max(item.radius for item in items if isinstance(item, circle_t))
    found: dict[str, set[colour_t]] = {}
    for item in items:
        if not isinstance(item, circle_t) or item.fill is None:
            continue
        if item.radius > radius / 5:
            continue
        x, y = item.centre.x, item.centre.y
        near = min(
            captions,
            key=lambda c: hypot(
                x - min(max(x, c.bounds.left), c.bounds.right),
                y - min(max(y, c.bounds.bottom), c.bounds.top),
            ),
        )
        inks = {item.fill.colour}
        if item.stroke is not None:
            inks.add(item.stroke.colour)
        found[near.text] = inks
    return found


def test_heater_pins_are_printed_in_colour_and_the_job_can_turn_it_off():
    label = label_from_vacuum_tube_preset("ecc83")
    black = {colour_t(0.0, 0.0, 0.0)}
    pins = _pin_inks(label)
    assert len(pins) == 9
    heated = {text for text, inks in pins.items() if inks == {HEATER_COLOUR}}
    assert heated == {"4 h", "5 h", "9 hct"}
    assert all(inks == black for text, inks in pins.items() if text not in heated)
    assert _pin_inks(label, {"heater_pins": "colour"}) == pins
    assert all(
        inks == black for inks in _pin_inks(label, {"heater_pins": "black"}).values()
    )


def test_a_pin_shared_with_the_filament_counts_as_a_heater_pin():
    label = label_from_vacuum_tube_preset("1t4")
    assert {pin for pin, names in label["pinout"].items() if "," in names} == {
        "1",
        "5",
    }
    heated = {
        text.split()[0]
        for text, inks in _pin_inks(label).items()
        if inks == {HEATER_COLOUR}
    }
    assert heated == {"1", "5", "7"}


def _heated(label: dict[str, Any]) -> set[str]:
    return {
        text.split()[0]
        for text, inks in _pin_inks(label).items()
        if inks == {HEATER_COLOUR}
    }


def test_a_heater_on_a_top_cap_is_printed_in_colour():
    pinout = {**_6U7G, "7": "g1", "cap": "h"}
    assert _heated(_capped("pentode", pinout)) == {"2", "cap"}


def test_heater_pins_of_a_base_that_is_not_round_are_printed_in_colour():
    # Its captions stand in columns, so the marks are taken in pin order instead.
    label = _el84(base=XY, illustration="base")
    plan = plan_label(label, layout="EJ_RANGE_24")
    circles = [
        item
        for part in plan.illustrations
        for item in part.primitives
        if isinstance(item, circle_t) and item.fill is not None
    ]
    assert len(circles) == len(XY["pins"])
    coloured = {
        pin["id"]
        for pin, mark in zip(XY["pins"], circles)
        if mark.fill is not None and mark.fill.colour == HEATER_COLOUR
    }
    heaters = {pin for pin, name in label["pinout"].items() if name == "h"}
    assert coloured == heaters == {"4", "5"}


def test_only_the_job_states_how_heater_pins_print():
    job = {
        "schema_version": 1,
        "title": "Heater pins",
        "layout": "EJ_RANGE_24",
        "vacuum_tube": {"heater_pins": "red"},
        "labels": [_el84()],
    }
    assert len(validate_job(job).errors) == 1
    job["vacuum_tube"] = {"heater_pins": "black"}
    assert not validate_job(job).errors
    assert validate_label(_el84(heater_pins="black")).errors
    assert capabilities()["vacuum_tubes"]["heater_pins"] == ["colour", "black"]


def test_inferred_numbering_is_reported_and_not_printed():
    marked = set()
    for preset in vacuum_tube_presets():
        label = label_from_vacuum_tube_preset(preset.preset_id)
        label["illustration"] = "base"
        words = _words(plan_label(label, layout="EJ_RANGE_24"))
        assert "Bottomview" not in words and "inferred" not in words
        notes = _notes(label, layout="EJ_RANGE_24")
        if "numbering" in notes.get("labels[0].base", ""):
            marked.add(preset.preset_id)
    assert marked == {"26", "300b", "5636", "zm1020", "zm1040"}
    # Each sheet's own statement stays in the provenance.
    views = [preset.view["basis"] for preset in vacuum_tube_presets()]
    assert {name: views.count(name) for name in views} == {
        "not_recorded": 12,
        "inferred": 15,
        "stated": 13,
    }
    base = {**CIRCLE, "numbering_basis": "inferred"}
    assert "inferred" in _notes(_el84(base=base))["labels[0].base"]


def test_g_prime_is_printed():
    for preset_id in ("em80", "em84", "em87"):
        label = label_from_vacuum_tube_preset(preset_id)
        words = _words(plan_label(label, layout="EJ_RANGE_24"))
        assert "k,g'" in words and "g3" not in words


def test_the_same_label_in_a_job_and_alone():
    settings = {"illustration": "base"}
    job = {
        "schema_version": 1,
        "title": "Test",
        "layout": "AVERY_L7157",
        "vacuum_tube": settings,
        "labels": [_el84()],
    }
    alone = validate_label(_el84(), layout="AVERY_L7157", vacuum_tube=settings)
    assert validate_job(job).diagnostics == alone.diagnostics


# --------------------------------------------------------------- presets


def test_forty_presets_ship_with_their_source():
    assert len(PRESET_IDS) == 40
    assert not {"807", "b5750"} & set(PRESET_IDS)
    for preset in vacuum_tube_presets():
        summary = preset.summary()
        assert json.loads(json.dumps(summary)) == summary
        assert summary["source"]["url"].startswith("https://")
        assert "independent source" in summary["meaning"]


@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_a_preset_becomes_ordinary_editable_job_data(preset_id):
    label = label_from_vacuum_tube_preset(preset_id)
    label["part_number"] = "CHANGED"
    label["pinout"].clear()
    fresh = label_from_vacuum_tube_preset(preset_id)
    assert fresh["part_number"] != "CHANGED" and fresh["pinout"]
    assert fresh["metadata"]["source"]["document"]
    assert validate_label(fresh, layout="EJ_RANGE_24").ok


def test_unknown_preset_is_a_key_error():
    with pytest.raises(KeyError):
        label_from_vacuum_tube_preset("807")


@pytest.mark.parametrize(
    ("message", "change"),
    [
        ("two readings", lambda p: p["readings"].pop(0)),
        ("different makers", lambda p: p["source"].update(maker="Other")),
        ("source date", lambda p: p["source"].update(date="")),
        ("view basis", lambda p: p["view"].update(basis="guess")),
        (
            "pending but present",
            lambda p: p["pending"].append({"field": "spec.heater", "value": None}),
        ),
    ],
)
def test_a_preset_that_breaks_the_rules_is_refused(message, change):
    data = json.loads(PRESET_PATH.read_text(encoding="utf-8"))
    change(data["presets"][0])
    with pytest.raises(ValueError, match=message):
        parse_presets(data)


# The nested ratings have no ``KIND_CONTRACTS`` entry; this is the drift test.
SAMPLES = {
    "voltage": "7 V",
    "current": "7 mA",
    "power": "7 W",
    "time": "7 s",
    "length": "7 mm",
    "conductance": "7 mA/V",
    "number": 7,
}


def test_schema_and_capabilities_name_the_same_subtypes():
    data = capabilities()
    details = data["kinds"]["details"]["vacuum_tube"]
    assert details["renderable"] is True
    assert set(details["subtypes"]["values"]) == set(data["vacuum_tubes"]["subtypes"])


@pytest.mark.parametrize("subtype", sorted(capabilities()["vacuum_tubes"]["subtypes"]))
def test_every_rating_behaves_as_advertised(subtype):
    tubes = capabilities()["vacuum_tubes"]
    rule = tubes["subtypes"][subtype]
    assert PINOUTS[subtype][0] == subtype
    label = _generic(subtype)
    for group in ("ratings", "characteristics"):
        for name, rating in tubes["ratings"].items():
            spec = dict(label.get("spec", {}))
            block: dict[str, Any] = {"values": {name: SAMPLES[rating["category"]]}}
            if group == "ratings":
                block |= {"maker": "Maker", "system": "not_stated"}
            tried = {**label, "spec": {**spec, group: block}}
            for strictness in ("strict", "compat"):
                report = validate_label(
                    tried, layout="EJ_RANGE_24", strictness=strictness
                )
                applies = name in rule["primary_ratings"] + rule["secondary_ratings"]
                assert report.ok is applies, (group, name)
                if applies:
                    assert "W_FIELD_NOT_PRINTED" not in _codes(report), name
                    continue
                assert _codes(report) == ["E_TUBE_SPEC_INVALID"]
                assert "rating-not-applicable" in report.errors[0].message


@pytest.mark.parametrize("strictness", ["strict", "compat"])
def test_tube_errors_are_errors_in_both_modes(strictness):
    cases = [
        ("E_TUBE_BASE_INVALID", _el84(base="B8Z")),
        ("E_TUBE_PINOUT_INVALID", _el84(pinout={"1": "a", "2": "plate"})),
        (
            "E_TUBE_SPEC_INVALID",
            _spec(lambda spec: spec["ratings"]["values"].update(digit_height="3 mm")),
        ),
        # The unit check is the shared one, as for every other kind.
        (
            "E_VALUE_INVALID",
            _spec(lambda spec: spec["ratings"]["values"].update(anode_voltage="3 A")),
        ),
        ("E_SCHEMA_INVALID", _el84(subtype="magnetron")),
    ]
    for code, label in cases:
        assert _only_error(label, strictness=strictness).code == code


def test_capabilities_list_the_tables_in_use():
    tubes = capabilities()["vacuum_tubes"]
    assert [item["id"] for item in tubes["presets"]] == PRESET_IDS
    assert {item["id"] for item in tubes["bases"]} == {
        "B7G",
        "B9A",
        "OCTAL",
        "B13B",
        "UX4",
        "UX5",
        "UX6",
        "UX7",
        "MAGNOVAL",
        "DECAL",
        "DUODECAR",
        "E8-10",
        "B8A",
        "NEO-EIGHTAR",
        "DUODECAL",
    }
    positions = {item["id"]: item["positions"] for item in tubes["bases"]}
    assert set(positions.values()) == {"mm"}


@pytest.mark.parametrize("name", sorted(STANDARD_BASES))
def test_the_published_terminal_map_is_the_drawn_base(name):
    tubes = capabilities()["vacuum_tubes"]
    record = next(item for item in tubes["bases"] if item["id"] == name)
    published = record["terminal_map"]
    ids = [item["id"] for item in published["terminals"]]
    assert ids == record["terminals"]
    assert ids == [pin.terminal for pin in STANDARD_BASES[name].pins]
    pinout = {pin: "nc" for pin in ids} | {ids[0]: "a", ids[1]: "k"}
    label = {
        "kind": "vacuum_tube",
        "subtype": "voltage_regulator",
        "part_number": "MAP",
        "base": name,
        "pinout": pinout,
        "illustration": "base",
    }
    (drawing,) = plan_label(label, layout="EJ_RANGE_24").illustrations
    circles = [item for item in drawing.primitives if isinstance(item, circle_t)]
    outline = max(circles, key=lambda item: item.radius)
    pins = [item for item in circles if item.stroke and item.fill]
    assert published["outline"] == {"shape": "circle", "width": 2.0, "height": 2.0}
    places = [
        (
            (item.centre.x - outline.centre.x) / outline.radius,
            (item.centre.y - outline.centre.y) / outline.radius,
        )
        for item in pins
    ]
    assert len(places) == len(ids)
    for place, terminal in zip(places, published["terminals"]):
        assert place == pytest.approx((terminal["x"], terminal["y"]))
    unit_radius = min(
        item.radius / terminal["size"]
        for item, terminal in zip(pins, published["terminals"])
    )
    for item, terminal in zip(pins, published["terminals"]):
        assert item.radius == pytest.approx(unit_radius * terminal["size"])


def test_terminal_maps_state_their_scale_and_mark():
    bases = {item["id"]: item for item in capabilities()["vacuum_tubes"]["bases"]}
    maps = {name: item["terminal_map"] for name, item in bases.items()}
    assert {name: item["mark"]["shape"] for name, item in maps.items()} == {
        "B7G": "gap",
        "B9A": "gap",
        "OCTAL": "spigot",
        "B13B": "gap",
        "UX4": "none",
        "UX5": "none",
        "UX6": "none",
        "UX7": "none",
        "MAGNOVAL": "gap",
        "DECAL": "gap",
        "DUODECAR": "gap",
        "E8-10": "gap",
        "B8A": "nib",
        "NEO-EIGHTAR": "spigot",
        "DUODECAL": "spigot",
    }
    for name, item in maps.items():
        assert item["view"] == "bottom"
        assert json.loads(json.dumps(item)) == item
        assert (item["positions"], item["unit"]) == ("dimensioned", "mm")
        first = item["terminals"][0]
        circle_mm = 2 * hypot(first["x"], first["y"]) * item["scale"]
        assert circle_mm == pytest.approx(bases[name]["pin_circle_mm"])


@pytest.mark.parametrize("layout", ["AVERY_L7157", "AVERY_5260", "EJ_RANGE_24"])
def test_the_rimlock_nib_stands_outside_the_outline_clear_of_every_caption(layout):
    label = _on_base("B8A")
    label["pinout"].update({"1": "k,g3,s", "8": "k,g3,s"})  # the widest neighbours
    label["pinout"].update({"4": "h", "7": "h"})
    (drawing,) = plan_label(label, layout=layout).illustrations
    outline = max(
        (item for item in drawing.primitives if isinstance(item, circle_t)),
        key=lambda item: item.radius,
    )
    (nib,) = [item for item in drawing.primitives if isinstance(item, path_t)]
    arc = nib.commands[1]
    assert isinstance(arc, arc_to_t)
    centre = arc.bounds.left + arc.bounds.width / 2
    assert centre == pytest.approx(outline.centre.x)
    foot = outline.centre.y - outline.radius
    assert arc.bounds.bottom == pytest.approx(foot - 0.145 * outline.radius)
    for text in (i for i in drawing.primitives if isinstance(i, text_run_t)):
        assert (
            text.bounds.right < arc.bounds.left
            or text.bounds.left > arc.bounds.right
            or text.bounds.top < arc.bounds.bottom
            or text.bounds.bottom > foot
        ), text.text


@pytest.mark.parametrize("own", [CIRCLE, XY])
def test_a_custom_base_may_have_a_nib(own):
    label = _el84(base={**own, "key": "nib"}, illustration="base")
    (drawing,) = plan_label(label, layout="EJ_RANGE_24").illustrations
    assert any(isinstance(item, path_t) for item in drawing.primitives)


def test_terminal_maps_are_fresh_copies():
    first = capabilities()["vacuum_tubes"]["bases"]
    expected = copy.deepcopy(first)
    first[0]["terminal_map"]["terminals"].clear()
    first[0]["terminal_map"]["outline"]["width"] = 0.0
    assert capabilities()["vacuum_tubes"]["bases"] == expected


@pytest.mark.parametrize("name", ["vacuum_tubes", "vacuum_tube_collection"])
@pytest.mark.parametrize("layout", LAYOUTS)
def test_the_example_job_is_valid_on_every_layout(name, layout):
    path = ROOT / "config" / "examples" / f"{name}.json"
    job = json.loads(path.read_text(encoding="utf-8"))
    assert validate_job({**job, "layout": layout}).ok


def test_the_collection_job_prints_what_its_presets_say():
    path = ROOT / "config" / "examples" / "vacuum_tube_collection.json"
    labels = json.loads(path.read_text(encoding="utf-8"))["labels"]
    assert len(labels) == 14
    for label in labels:
        preset = label_from_vacuum_tube_preset(label["metadata"]["preset"])
        assert label["metadata"]["source"] == preset["metadata"]["source"]
        assert "drawn symbol_base" in _resolved(label, layout="EJ_RANGE_24")
        if label["part_number"] == "6BM8":  # the preset is ECL82
            assert preset["spec"].pop("equivalents") == ["6BM8"]
            assert label["spec"].pop("equivalents") == ["ECL82"]
            preset["part_number"] = "6BM8"
        assert {**label, "metadata": None} == {**preset, "metadata": None}


# --------------------------------------------------- bounds and wording


HUGE = 10**400


@pytest.mark.parametrize(
    "change",
    [
        {"position_count": HUGE},
        {"position_count": 9.0},
        {"first_pin_angle_deg": HUGE},
        {"positions_from": "mm", "pin_circle_mm": HUGE},
        {"designation": "x" * 40_000},
        {"top_caps": [f"C{index}" for index in range(500)]},
    ],
)
def test_out_of_range_base_values_are_base_errors(change):
    error = _only_error(_el84(base={**CIRCLE, **change}))
    assert error.code == "E_TUBE_BASE_INVALID"


@pytest.mark.parametrize("field", ["x", "y", "size", "width_mm"])
def test_out_of_range_pin_coordinates_are_base_errors(field):
    base: dict[str, Any] = {
        "designation": "XY",
        "view": "bottom",
        "layout": "xy",
        "positions_from": "mm",
        "width_mm": 20,
        "height_mm": 20,
        "pins": [{"id": "1", "x": 1, "y": 1}, {"id": "2", "x": -1, "y": 1}],
    }
    (base if field == "width_mm" else base["pins"][0])[field] = HUGE
    error = _only_error(_el84(base=base))
    assert error.code == "E_TUBE_BASE_INVALID"


@pytest.mark.parametrize(
    "value",
    [
        "1e4000000 V",
        "1e4000000",
        "1 V..1e4000000 V",
        pytest.param("9" * 40_000 + " V", id="long"),
        "1e99 V",
    ],
)
def test_an_unusable_number_is_rejected_before_it_is_expanded(value):
    label = _spec(lambda spec: spec["ratings"]["values"].update(anode_voltage=value))
    error = _only_error(label)
    assert error.code == "E_TUBE_SPEC_INVALID"
    assert "number-out-of-range" in error.message


@pytest.mark.parametrize(
    "value", [HUGE, 1e300, 1e-300, "1e4000000"], ids=["int", "big", "small", "text"]
)
def test_an_unusable_plain_number_is_rejected(value):
    values = {"amplification_factor": value}
    label = _spec(lambda spec: spec.update(characteristics={"values": values}))
    assert "number-out-of-range" in _only_error(label).message


@pytest.mark.parametrize("field", ["conditions", "maker"])
def test_long_free_text_is_rejected_early(field):
    label = _spec(lambda spec: spec["ratings"].update({field: "word " * 8_000}))
    assert "text-too-long" in _only_error(label).message


def test_a_range_is_ordered_across_units():
    for text, is_valid in (("300 V..2 kV", True), ("2 kV..300 V", False)):
        label = _spec(lambda spec: spec["ratings"]["values"].update(anode_voltage=text))
        report = validate_label(label, layout="EJ_RANGE_24")
        assert report.ok is is_valid
        if not is_valid:
            assert "range-order" in report.errors[0].message


def _printed(label: dict[str, Any], layout: str = "EJ_RANGE_24") -> str:
    return _words(plan_label(label, layout=layout))


_BL8_TYPICAL = (
    "typical.P.transconductance typical.T.amplification_factor "
    "typical.T.transconductance typical.conditions"
)
# Every value that a preset leaves off, by layout. A change here is a change in
# what people can read: add to it only on purpose.
UNPRINTED = {
    ("el34", "AVERY_L7144"): "typical.screen_amplification_factor",
    (
        "ecl82",
        "AVERY_L7144",
    ): "typical.P.transconductance typical.T.amplification_factor",
    ("ecl82", "AVERY_L7157"): "typical.P.transconductance typical.T.transconductance",
    (
        "ecl82",
        "AVERY_5260",
    ): "typical.P.transconductance typical.T.transconductance",
    (
        "ech81",
        "AVERY_L7144",
    ): "typical.conditions typical.T.amplification_factor typical.T.transconductance",
    (
        "ech81",
        "AVERY_L7157",
    ): "typical.conditions typical.T.amplification_factor typical.T.transconductance",
    (
        "ech81",
        "AVERY_5260",
    ): "typical.conditions typical.T.amplification_factor typical.T.transconductance",
    ("0d3", "AVERY_L7144"): "ignition_voltage maintaining_voltage_range",
    ("zm1040", "AVERY_L7144"): "typical.maintaining_voltage",
    ("2d21", "AVERY_L7144"): "ionisation_time",
    ("6ak5", "AVERY_L7144"): "typical.conditions typical.transconductance",
    ("6bl8", "AVERY_L7144"): _BL8_TYPICAL,
    ("6bl8", "AVERY_L7157"): _BL8_TYPICAL,
    ("6bl8", "AVERY_5260"): _BL8_TYPICAL,
    ("5636", "AVERY_L7144"): "typical.conditions typical.transconductance",
    ("6cm5", "AVERY_L7144"): (
        "typical.conditions typical.screen_amplification_factor "
        "typical.transconductance"
    ),
}


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_the_values_left_off_are_only_the_known_ones(preset_id, layout):
    label = label_from_vacuum_tube_preset(preset_id) | {"on_unfit": "text_only"}
    report = validate_label(label, layout=layout)
    assert report.ok, report.errors
    found = sorted(
        _short_path(str(item.path))
        for item in report.warnings
        if item.code == "W_FIELD_NOT_PRINTED"
    )
    assert found == sorted(UNPRINTED.get((preset_id, layout), "").split())


CHARACTERISED = [
    item
    for item in PRESET_IDS
    if "characteristics" in label_from_vacuum_tube_preset(item)["spec"]
]


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("preset_id", CHARACTERISED)
def test_typical_values_never_print_without_their_conditions(preset_id, layout):
    label = label_from_vacuum_tube_preset(preset_id) | {"on_unfit": "text_only"}
    label["spec"]["characteristics"]["conditions"] = "Va = 123 V"
    analysis = analyze_label(label, layout=layout)
    assert analysis.plan is not None
    dropped = {
        item.path.removeprefix("labels[0].")
        for item in analysis.report.warnings
        if item.code == "W_FIELD_NOT_PRINTED"
    }
    typical = {path for path, _ in _supplied(label) if path.startswith("spec.char")}
    typical.discard("spec.characteristics.conditions")
    is_any_printed = bool(typical - dropped)
    assert is_any_printed == ("123" in _words(analysis.plan))


def test_a_characteristic_range_is_marked_typical():
    label = label_from_vacuum_tube_preset("el84")
    label["spec"]["characteristics"] = {"values": {"anode_current": "40 mA..56 mA"}}
    assert "Ia=40–56mAtyp" in _printed(label)


def test_required_text_may_use_the_smallest_size_and_margin():
    label = label_from_vacuum_tube_preset("ech81") | {"on_unfit": "text_only"}
    label["spec"]["equivalents"] = ["CV4004"]
    label["spec"]["ratings"]["conditions"] = "both sections together"
    supply = {"voltage": "6.3 V", "current": "0.3 A"}
    label["spec"]["heater"]["supplies"] = [supply, dict(supply)]
    report = validate_label(label, layout="AVERY_L7144")
    assert report.ok, report.errors


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_text_keeps_clear_of_the_label_edge(preset_id, layout):
    label = label_from_vacuum_tube_preset(preset_id) | {"on_unfit": "text_only"}
    plan = plan_label(label, layout=layout)
    runs = [item for item in plan.primitives if isinstance(item, text_run_t)]
    lowest = min(item.bounds.bottom for item in runs)
    assert (lowest - plan.cell.bottom) * 25.4 / 72.0 >= 0.75


def _short_path(path: str) -> str:
    """``T.anode_voltage``, or ``typical.T.transconductance``."""
    name = path.split(".spec.")[-1].replace("characteristics.", "typical.")
    for part in ("ratings.values.", "ratings.sections.", "ratings."):
        name = name.replace(part, "")
    return name.replace("typical.sections.", "typical.").replace(
        "typical.values.", "typical."
    )


# A narrow label takes no symbol.
@pytest.mark.parametrize("layout", ["AVERY_L7157", "AVERY_5260", "EJ_RANGE_24"])
@pytest.mark.parametrize("preset_id", ["zm1020", "zm1040"])
def test_a_numeric_indicator_can_show_symbol_and_base(preset_id, layout):
    label = label_from_vacuum_tube_preset(preset_id)
    label["illustration"] = "symbol_base"
    assert validate_label(label, layout=layout).ok


@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_behaviour_and_typical_values_never_read_as_limits(preset_id):
    job = {"schema_version": 1, "title": "Test", "layout": "EJ_RANGE_24"}
    job["labels"] = [label_from_vacuum_tube_preset(preset_id)]
    (label,) = decode_schema_v1(job).labels
    assert isinstance(label, vacuum_tube_label_t)
    limits, behaviour = _rating_cells(label)
    assert not any(cell.text.endswith(" typ") for cell in limits)
    for cell in _typical_cells(label):
        # The conditions of the typical figures are in parentheses.
        assert cell.text.startswith("(") or cell.text.endswith(" typ"), cell.text
    for cell in behaviour:
        # A single figure is marked typical; a bound or a range says what it is.
        if " = " in cell.text and "–" not in cell.text:
            is_size = cell.text.startswith("Digit height")
            assert is_size or cell.text.endswith(" typ"), cell.text
    groups = cell_groups(label, pins="none")
    for group in groups:
        kinds = {cell in limits for cell in group}
        assert len(kinds) == 1, "limits share no group with other values"
    order = [cell in limits for group in groups for cell in group]
    after = [cell in behaviour for group in groups for cell in group]
    if any(order) and any(after):
        assert max(i for i, flag in enumerate(order) if flag) < after.index(True)


def test_values_run_from_heater_to_limits_to_typical_figures():
    words = _printed(label_from_vacuum_tube_preset("el84"))
    order = ["Vh=", "Ih=", "Va=", "Pa=", "Vg2=", "Pg2=", "Ik=", "gm="]
    places = [words.index(text) for text in order]
    assert places == sorted(places)
    words = _printed(label_from_vacuum_tube_preset("0a2"))
    assert words.index("I=5–30mA") < words.index("Vburn=151V")
    assert "Ik=2mAtyp" in _printed(label_from_vacuum_tube_preset("zm1020"))


def test_the_main_current_limit_outlasts_the_typical_figures():
    report = validate_label(label_from_vacuum_tube_preset("ecl82"), layout="AVERY_5260")
    dropped = {d.path for d in report.warnings if d.code == "W_FIELD_NOT_PRINTED"}
    typical = "labels[0].spec.characteristics.sections"
    assert f"{typical}.P.transconductance" in dropped
    assert not any(path.endswith("cathode_current") for path in dropped)


@pytest.mark.parametrize(
    ("given", "printed"),
    [
        ("each section except Pa total", "per section"),
        ("each diode", "per diode"),
        ("over 30 s max", "over ≤ 30 s"),
        ("average, 10 s max", "average, ≤ 10 s"),
        ("at Ia ≤ 1 mA", "at I_a ≤ 1 mA"),
        ("Va 100 V, Vg 0 V", "V_a 100 V, V_g 0 V"),
        ("with signal", "with signal"),
        ("Va 90 V, Vg2 67.5 V, Vg1 0 V", "V_a 90 V, V_g2 67.5 V, V_g1 0 V"),
        ("Rk 150 Ω, g3 at k", "R_k 150 Ω, g3 at k"),
        ("Va, Vg2 250 V", "V_a, V_g2 250 V"),
        ("at Vg2 ≤ 90 V", "at V_g2 ≤ 90 V"),
        ("T: Va; P: Ig5, Pg1, Ra", "T: V_a; P: I_g5, P_g1, R_a"),
        # "Pa" after a number is the pascal; alone it is the anode dissipation.
        ("at 10 Pa", "at 10 Pa"),
        ("10Pa to 1.5 Pa", "10Pa to 1.5 Pa"),
        ("1×10⁻³ Pa, 10⁵ Pa", "1×10⁻³ Pa, 10⁵ Pa"),
        ("1e3 Pa, 2E-3 Pa", "1e3 Pa, 2E-3 Pa"),
        ("Pa max", "P_a max"),
        ("Vg2 Pa", "V_g2 P_a"),
        # After a number "Va" and "Ia" are symbols: volt-ampere is "VA".
        ("Vg 0 Va 100 V", "V_g 0 V_a 100 V"),
        ("100 VA", "100 VA"),
        ("Vapour, Page, Ia1x, Rg1k, Vg6, va", "Vapour, Page, Ia1x, Rg1k, Vg6, va"),
        # A bracket next to a symbol stays on the line.
        ("(at Va)", "(at V_{a})"),
        ("{Va}", "{V_a}"),
    ],
)
def test_conditions_are_shortened_without_changing_them(given, printed):
    assert compact_condition(given) == printed


@pytest.mark.parametrize("given", ["V_a 100 V", "Va_x", "x_Va", "Va^2"])
def test_a_condition_with_markup_is_not_marked_again(given):
    printed = compact_condition(given)
    assert "".join(part.text for part in parse_text_markup(printed)) == given


@pytest.mark.parametrize("given", ["{Va}", "(at Va)", r"\Va", "[Va]"])
def test_a_subscript_keeps_the_literal_characters_around_it(given):
    parts = parse_text_markup(compact_condition(given))
    assert "".join(part.text for part in parts) == given
    lowered = [p.text for p in parts if p.position is text_position_t.SUBSCRIPT]
    assert lowered == ["a"]


def test_no_preset_condition_keeps_a_listed_symbol_on_the_line():
    def conditions(value: Any) -> Any:
        if isinstance(value, dict):
            for key, item in value.items():
                if key in ("condition", "conditions"):
                    yield item
                yield from conditions(item)
        elif isinstance(value, list):
            for item in value:
                yield from conditions(item)

    listed = re.compile(r"\b[VIPR](a|k|g[1-5]?)\b")
    checked = 0
    for preset_id in PRESET_IDS:
        for text in conditions(label_from_vacuum_tube_preset(preset_id)["spec"]):
            parts = parse_text_markup(compact_condition(text))
            line = " ".join(
                p.text for p in parts if p.position is text_position_t.BASELINE
            )
            assert not listed.search(line), (preset_id, text)
            checked += bool(listed.search(text))
    assert checked >= 10


# -------------------------------------------------- anode current, 5869, UX4


def _example(part: str) -> tuple[dict[str, Any], dict[str, Any]]:
    path = ROOT / "config" / "examples" / "vacuum_tubes.json"
    job = json.loads(path.read_text(encoding="utf-8"))
    (label,) = [item for item in job["labels"] if item["part_number"] == part]
    return label, job["vacuum_tube"]


@pytest.mark.parametrize("layout", LAYOUTS)
def test_the_5869_prints_anode_current_and_no_voltage_drop(layout):
    label, settings = _example("5869")
    values = label["spec"]["ratings"]["values"]
    assert "voltage_drop" not in values
    assert not any(name.endswith("cathode_current") for name in values)
    drop = label["metadata"]["source_data"]["tube_voltage_drop"]
    assert (drop["value"], drop["class"]) == ("15 V", "class not stated")
    plan = plan_label(label, layout=layout, vacuum_tube=settings)
    words = _words(plan)
    assert "Drop" not in words and "15V" not in words
    assert "Ik" not in words
    report = validate_label(label, layout=layout, vacuum_tube=settings)
    dropped = " ".join(
        f"{d.path}" for d in report.warnings if d.code == "W_FIELD_NOT_PRINTED"
    )
    assert "anode_current" not in dropped
    assert "preset" not in label["metadata"]
    assert "5869" not in PRESET_IDS


def test_the_5869_states_both_sources():
    label, _ = _example("5869")
    metadata = label["metadata"]
    assert metadata["source"]["url"].endswith("/5869.pdf")
    assert metadata["catalogue_source"]["url"].endswith("/Amp58.pdf")
    plan = plan_label(label, layout="EJ_RANGE_24", vacuum_tube=_example("5869")[1])
    words = _words(plan)
    for text in ("I_{a,av}=1A", "I_{a,peak}=4A"):
        assert _plain(text) in words


@pytest.mark.parametrize("name", ["anode", "cathode"])
def test_a_thyratron_keeps_its_peak_current_like_its_peak_cathode_current(name):
    label = label_from_vacuum_tube_preset("2d21")
    values = label["spec"]["ratings"]["values"]
    values[f"peak_{name}_current"] = values.pop("peak_cathode_current")
    values[f"average_{name}_current"] = values.pop("average_cathode_current")
    limits, _ = _rating_cells(_decoded(label))
    orders = {cell.path.rsplit(".", 1)[1]: cell.drop_order for cell in limits}
    assert orders[f"average_{name}_current"] == 0
    assert orders[f"peak_{name}_current"] == 1


def test_peak_anode_current_stays_an_ordinary_limit_elsewhere():
    label = label_from_vacuum_tube_preset("ez81")
    label["spec"]["ratings"]["values"]["peak_anode_current"] = "1 A"
    limits, _ = _rating_cells(_decoded(label))
    (cell,) = [c for c in limits if c.path.endswith("peak_anode_current")]
    assert cell.drop_order > 1


def test_average_anode_current_is_published_for_thyratrons_only():
    tubes = capabilities()["vacuum_tubes"]
    assert tubes["ratings"]["average_anode_current"]["caption"] == "I_{a,av}"
    subtypes = tubes["subtypes"]
    using = {
        name
        for name, item in subtypes.items()
        if "average_anode_current"
        in (*item["primary_ratings"], *item["secondary_ratings"])
    }
    assert using == {"thyratron"}
    thyratron = subtypes["thyratron"]
    assert "average_anode_current" in thyratron["primary_ratings"]
    assert "average_cathode_current" in thyratron["primary_ratings"]
    assert thyratron["secondary_ratings"][:2] == [
        "peak_anode_current",
        "peak_cathode_current",
    ]


def test_ux4_has_the_gauge_geometry_with_the_large_pins_at_the_bottom():
    base = STANDARD_BASES["UX4"]
    assert (base.pin_circle_mm, base.positions.value) == (16.26, "mm")
    assert base.numbering.value == "inferred"
    measured = [(270 - degrees(atan2(pin.y, pin.x))) % 360 for pin in base.pins]
    assert measured == pytest.approx([46.99, 136.93, 223.07, 313.01], abs=0.01)
    assert [pin.size for pin in base.pins] == pytest.approx([1.248, 1.0, 1.0, 1.248])
    assert [pin.terminal for pin in base.pins if pin.y < 0] == ["1", "4"]
    # Chords of the RCA gauge: 0.468 and 0.437 in on a 0.640 in circle.
    one, two, three, four = base.pins
    for first, second, inches in ((one, four, 0.468), (two, three, 0.437)):
        chord = hypot(first.x - second.x, first.y - second.y) / (2 * 0.66) * 0.640
        assert chord == pytest.approx(inches, abs=0.0005)


@pytest.mark.parametrize(
    ("field", "alone", "in_section"),
    [
        ("total_anode_dissipation", "P_{a,tot}", "P_{aT,tot}"),
        ("peak_anode_current", "I_{a,peak}", "I_{aT,peak}"),
        ("average_cathode_current", "I_{k,av}", "I_{kT,av}"),
        ("peak_cathode_current", "I_{k,peak}", "I_{kT,peak}"),
        ("anode_voltage", "V_a", "V_aT"),
        ("screen_dissipation", "P_g2", "P_g2T"),
        ("transconductance", "g_m", "g_mT"),
        ("amplification_factor", "µ", "µ_T"),
        ("maintaining_voltage_range", "V_burn range", "V_burnT range"),
    ],
)
def test_a_qualifier_is_in_the_subscript_after_the_section_letter(
    field, alone, in_section
):
    assert caption(field, None) == alone
    assert capabilities()["vacuum_tubes"]["ratings"][field]["caption"] == alone
    assert caption(field, "T") == in_section
    for text in (alone, in_section):
        symbol, *lower = parse_text_markup(text.split(" ")[0])
        assert symbol.position is text_position_t.BASELINE
        assert all(item.position is text_position_t.SUBSCRIPT for item in lower)
        assert len(lower) <= 1


def test_a_qualifier_prints_in_one_subscript_run():
    plan = plan_label(label_from_vacuum_tube_preset("2d21"), layout="EJ_RANGE_24")
    texts = [item.text for item in _rows(plan)]
    assert "k,av" in texts and "k,peak" in texts
    assert not {" av", " peak"} & set(texts)


@pytest.mark.parametrize(
    ("system", "tag"),
    [
        ("design_centre", "DES CTR"),
        ("design_maximum", "DES MAX"),
        ("absolute_maximum", "ABS MAX"),
        ("not_stated", None),
    ],
)
def test_the_rating_system_is_a_reversed_tag(system, tag):
    label = _spec(lambda spec: spec["ratings"].update(system=system))
    plan = plan_label(label, layout="EJ_RANGE_24")
    runs = [item.text for item in plan.primitives if isinstance(item, text_run_t)]
    title, *_ = (item for item in plan.primitives if isinstance(item, text_run_t))
    for item in plan.primitives:
        if isinstance(item, text_run_t) and item.text == tag:
            assert item.origin.y == title.origin.y  # beside the title
    shown = [text for text in ("DES CTR", "DES MAX", "ABS MAX") if text in runs]
    assert shown == ([] if tag is None else [tag])
    notes = _notes(label, layout="EJ_RANGE_24")
    assert ("labels[0].spec.ratings.system" in notes) is (tag is None)


def test_double_triode_limits_say_what_they_apply_to():
    words = _printed(label_from_vacuum_tube_preset("6sn7gta"))
    assert "DESCTR" in words and "persection" in words and "except" not in words
    for preset_id in ("ecc81", "ecc82", "ecc83"):
        label = label_from_vacuum_tube_preset(preset_id)
        assert "notstated" not in _printed(label)
        note = _notes(label, layout="EJ_RANGE_24")["labels[0].spec.ratings.conditions"]
        assert "per section or total" in note


def test_a_link_that_is_not_stated_is_reported_and_an_external_one_printed():
    label = label_from_vacuum_tube_preset("zm1040")
    assert "Linkpins1+2externally" in _printed(label)
    label["pin_links"][0]["link"] = "not_stated"
    assert "Link" not in _printed(label)
    notes = _notes(label, layout="EJ_RANGE_24")
    assert "pins 1 and 2" in notes["labels[0].pin_links"]


def test_a_custom_base_prints_its_name_literally_and_reports_its_basis():
    base = {**CIRCLE, "designation": "A_b^c [[x]]"}
    for basis, text in (
        (None, "not stated"),
        ("not_stated", "not stated"),
        ("inferred", "inferred"),
        ("stated", None),
    ):
        named = base if basis is None else {**base, "numbering_basis": basis}
        assert ",A_b^c[[x]]" in _printed(_el84(base=named))
        note = _notes(_el84(base=named), layout="EJ_RANGE_24")["labels[0].base"]
        assert "schematic" in note and (text is None or text in note)


def _rows(plan: Any) -> list[text_run_t]:
    return [item for item in plan.primitives if isinstance(item, text_run_t)]


def _outline(plan: Any) -> Any:
    """The base view's outline circle."""
    return next(
        item for item in plan.illustrations[-1].primitives if isinstance(item, circle_t)
    )


@pytest.mark.parametrize("layout", LAYOUTS)
def test_every_valve_label_starts_and_aligns_alike(layout):
    """One top margin, left edge and drawing centre line."""
    tops, lefts, centres = set(), set(), set()
    for preset_id in ("ecc83", "el84", "ez81", "0a2", "6v6gta"):
        label = label_from_vacuum_tube_preset(preset_id)
        plan = plan_label(label, layout=layout)
        title = _rows(plan)[0]
        tops.add(round(plan.cell.top - title.origin.y, 3))
        lefts.add(round(title.origin.x - plan.cell.left, 3))
        centres.add(round(_outline(plan).centre.y - plan.cell.bottom, 3))
    assert len(tops) == len(lefts) == len(centres) == 1


@pytest.mark.parametrize("layout", ["AVERY_L7144", "AVERY_L7157", "AVERY_5260"])
def test_short_captions_give_one_outline_size(layout):
    radii = {
        round(
            _outline(
                plan_label(label_from_vacuum_tube_preset(name), layout=layout)
            ).radius,
            3,
        )
        for name in ("ecc81", "ecc82", "ecc83")
    }
    assert len(radii) == 1


@pytest.mark.parametrize("layout", LAYOUTS)
def test_values_of_a_label_share_a_size_near_the_house_size(layout):
    """Dense labels may be reduced, but not below 85 % of the usual size."""
    for preset_id in ("ecc83", "el84", "ez81", "0a2", "6v6gta"):
        plan = plan_label(label_from_vacuum_tube_preset(preset_id), layout=layout)
        rows = [item.text for item in _rows(plan)]
        sizes = {
            round(item.style.font_size, 2)
            for item in _rows(plan)[rows.index("V") if "V" in rows else 0 :]
            if item.text.startswith(" =")
        }
        assert len(sizes) == 1, preset_id
        scale = {"AVERY_L7144": 1.0, "AVERY_L7157": 1.146, "AVERY_5260": 1.198}
        house = 5.4 * scale.get(layout, 1.35)
        assert min(sizes) >= 0.85 * house - 0.11, preset_id


def test_heater_arrangements_stay_in_the_same_order():
    words = _printed(label_from_vacuum_tube_preset("ecc83"))
    assert "Vh=6.3/12.6V" in words and "Ih=0.3/0.15A" in words


def test_terminals_that_the_pinout_leaves_out_are_reported():
    label = _el84(base={**CIRCLE, "top_caps": ["CAP"]})
    del label["pinout"]["8"]
    report = validate_label(label, layout="EJ_RANGE_24")
    (info,) = (d for d in report.infos if d.code == "I_PINS_OMITTED")
    assert info.path == "labels[0].pinout"
    assert "pin 8 and top cap CAP" in info.message
    assert "I_PINS_OMITTED" not in _codes(validate_label(_el84()))


# --------------------------------------------------------------- top caps


_6U7G = {"2": "h", "3": "a", "4": "g2", "5": "g3", "7": "h", "8": "k", "cap": "g1"}
_EL36 = {"2": "h", "4": "g2", "5": "g1", "7": "h", "8": "k,g3", "cap": "a"}
# A double triode with both anodes on caps.
_TWO_CAPS = {
    "1": "g@A",
    "3": "k@A",
    "4": "g@B",
    "6": "k@B",
    "7": "h",
    "8": "h",
    "cap": "a@A",
    "cap2": "a@B",
}


def _capped(
    subtype: str, pinout: dict[str, str], base: Any = "OCTAL", **changes: Any
) -> dict[str, Any]:
    supply = {"voltage": "6.3 V", "current": "0.3 A"}
    return {
        "kind": "vacuum_tube",
        "subtype": subtype,
        "part_number": "CAPPED",
        "base": base,
        "pinout": dict(pinout),
        "spec": {"heater": {"type": "indirect", "supplies": [supply]}},
        **changes,
    }


def _decoded(label: dict[str, Any]) -> vacuum_tube_label_t:
    job = {
        "schema_version": 1,
        "title": "Test",
        "layout": "EJ_RANGE_24",
        "labels": [label],
    }
    (decoded,) = decode_schema_v1(job).labels
    assert isinstance(decoded, vacuum_tube_label_t)
    return decoded


@pytest.mark.parametrize(
    ("subtype", "pinout", "captions"),
    [
        ("pentode", _6U7G, ["capg1"]),
        ("pentode", _EL36, ["capa"]),
        ("double_triode", _TWO_CAPS, ["capaA", "cap2aB"]),
    ],
)
def test_standard_bases_take_top_caps(subtype, pinout, captions):
    label = _capped(subtype, pinout, illustration="base")
    report = validate_label(label, layout="EJ_RANGE_24")
    assert report.ok
    assert "cap" not in "".join(
        d.message for d in report.infos if d.code == "I_PINS_OMITTED"
    )
    words = _words(plan_label(label, layout="EJ_RANGE_24"))
    assert all(caption in words for caption in captions)
    tube = _decoded(label)
    caps = [name for name in pinout if name.startswith("cap")]
    assert [pin.terminal for pin in tube.pins][-len(caps) :] == caps
    assert tube.base is not None
    assert [item.id for item in tube.base.external] == caps
    assert tube.base.pins == STANDARD_BASES["OCTAL"].pins
    assert tube.topology is not None
    assert all(any(cap in net.pins for net in tube.topology.nets) for cap in caps)


@pytest.mark.parametrize("mode", ["symbol", "text_only"])
def test_a_top_cap_works_as_a_pin_without_the_base_view(mode):
    label = _capped("pentode", _6U7G, illustration=mode)
    words = _words(plan_label(label, layout="AVERY_L7157"))
    assert "cap" in words


def test_a_top_cap_can_be_linked_to_a_pin():
    label = _capped("pentode", {**_6U7G, "1": "g1"})
    label["pin_links"] = [{"pins": ["1", "cap"], "link": "external"}]
    assert validate_label(label, layout="EJ_RANGE_24").ok


@pytest.mark.parametrize("name", sorted(STANDARD_BASES))
def test_every_standard_base_offers_the_same_top_caps(name):
    tubes = capabilities()["vacuum_tubes"]
    record = next(item for item in tubes["bases"] if item["id"] == name)
    top_cap = {"kind": "top_cap", "name": "top cap"}
    assert record["terminal_map"]["external"] == [
        {"id": "cap", **top_cap, "requires": None},
        {"id": "cap2", **top_cap, "requires": "cap"},
    ]
    assert not {"cap", "cap2"} & set(record["terminals"])
    first, second = record["terminals"][:2]
    label = _capped(
        "voltage_regulator", {first: "k", second: "nc", "cap": "a"}, base=name, spec={}
    )
    assert validate_label(label, layout="EJ_RANGE_24").ok


@pytest.mark.parametrize(
    ("key", "base"),
    [
        ("cap3", "OCTAL"),
        ("CAP", "OCTAL"),
        ("9", "OCTAL"),
        ("cap", CIRCLE),
    ],
)
def test_other_unknown_terminals_are_still_refused(key, base):
    error = _only_error(_capped("pentode", {**_6U7G, key: "nc"}, base=base))
    assert "pin-not-on-base:" in error.message


def test_a_second_top_cap_needs_the_first():
    pinout = {**_6U7G, "cap2": "g1"}
    del pinout["cap"]
    error = _only_error(_capped("pentode", pinout))
    assert error.code == "E_TUBE_PINOUT_INVALID"
    assert "terminal-requires:" in error.message
    assert error.path == "labels[0].pinout.cap2"


def test_optional_top_caps_that_are_not_named_change_nothing():
    tube = _decoded(_el84())
    assert tube.base is STANDARD_BASES["B9A"]
    assert tube.base.external == ()
    report = validate_label(_el84())
    assert "I_PINS_OMITTED" not in _codes(report)


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("base", ["OCTAL", "B9A", CIRCLE, XY], ids=str)
@pytest.mark.parametrize("count", [1, 2])
def test_top_cap_rows_stand_apart_from_the_base(layout, base, count):
    caps = ("cap", "cap2")[:count]
    if isinstance(base, dict):
        base = {**base, "top_caps": list(caps)}
        pins = ("1", "2", "3", "4")
    else:
        pins = ("1", "3", "4", "6")
    pinout = dict(zip(pins, ("h", "h", "k@A", "g@A")))
    pinout |= dict(zip(("cap", "cap2"), ("a@A", "nc")[:count]))
    label = _capped("triode", pinout, base=base, illustration="base")
    (drawing,) = plan_label(label, layout=layout).illustrations
    items = drawing.primitives
    outline = next(
        primitive_bounds(item)
        for item in items
        if isinstance(item, (circle_t, rounded_rectangle_t))
    )
    runs = [item for item in items if isinstance(item, text_run_t)]
    cap_runs = [item for item in runs if item.text.startswith("cap")]
    assert [item.text.split()[0] for item in cap_runs] == list(caps)
    size = cap_runs[0].style.font_size
    rows = []
    for run in cap_runs:
        text = run.bounds
        middle = run.origin.y + 0.36 * size
        # The ringed mark: an open ring level with and left of its caption.
        (ring,) = [
            item
            for item in items
            if isinstance(item, circle_t)
            and item.stroke
            and not item.fill
            and item.centre.x < text.left
            and abs(item.centre.y - middle) < 0.01
        ]
        assert 0 < text.left - (ring.centre.x + ring.radius) < size
        rows.append(
            (
                ring.centre.x - ring.radius,
                ring.centre.y - ring.radius,
                text.right,
                ring.centre.y + ring.radius,
            )
        )
    for left, bottom, right, top in rows:
        assert bottom > outline.top or right < outline.left or left > outline.right
        for run in runs:
            if run in cap_runs:
                continue
            other = run.bounds
            beside = other.left >= right or other.right <= left
            # A pin caption is never closer to a cap than a further cap row would be.
            assert beside or bottom - (run.origin.y + 0.72 * size) >= 0.35 * size - 0.01
    if count == 2:
        assert rows[1][3] < rows[0][1]
