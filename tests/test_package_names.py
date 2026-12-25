"""Other accepted package names: lookup, printing and the message for a wrong one."""

import pytest

from src.api import analyze_label
from src.drawing.primitives import text_run_t
from src.packages.catalogue import SHIPPED_ALIASES, SHIPPED_PACKAGE_CATALOGUE

LAYOUTS = ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24", "AVERY_5260")


def _diode(package_id, **spec):
    return {
        "kind": "diode",
        "subtype": "rectifier",
        "part_number": "S1M",
        "package": {"id": package_id},
        "spec": spec or {"reverse_voltage": "1000 V"},
    }


def _transistor(package_id):
    return {
        "kind": "transistor",
        "subtype": "bjt",
        "part_number": "2N3055",
        "package": {"id": package_id},
        "spec": {"polarity": "npn"},
    }


def _analyse(label, layout="AVERY_L7157"):
    result = analyze_label(label, layout=layout)
    assert result.plan is not None, result.report.errors
    return result


def _runs(label, layout="AVERY_L7157"):
    plan = _analyse(label, layout).plan
    return [item for item in plan.primitives if isinstance(item, text_run_t)]


def _text(label, layout="AVERY_L7157"):
    return "".join(run.text for run in _runs(label, layout))


@pytest.mark.parametrize(
    ("alias", "canonical"),
    (
        ("DO-35", "DO-204-AH"),
        ("DO-41", "DO-204-AL"),
        ("SMA", "DO-214-AC"),
        ("SMB", "DO-214-AA"),
        ("SMC", "DO-214-AB"),
        ("TO-3", "TO-204-AA"),
        ("TO-39", "TO-205-AD"),
        ("TO-18", "TO-206-AA"),
        ("TO-126", "TO-225-AA"),
        ("TO-92", "TO-226-AA"),
    ),
)
def test_a_common_name_selects_its_standard_outline(alias, canonical):
    assert SHIPPED_PACKAGE_CATALOGUE.resolve(alias).package_id.value == canonical


@pytest.mark.parametrize("name", ("TO-220", "DO-27", "SOD-80", "TO-236"))
def test_a_name_with_several_outlines_is_not_guessed(name):
    with pytest.raises(KeyError):
        SHIPPED_PACKAGE_CATALOGUE.resolve(name)


def test_the_supplied_name_follows_the_designation():
    assert "DO-214-AA (SMB)" in _text(_diode("SMB"))
    assert "TO-204-AA (TO-3)" in _text(_transistor("TO-3"))
    assert "TO-226-AA (TO-92)" in _text(_transistor("TO-92"))


def test_the_canonical_name_prints_alone():
    assert "DO-214-AA" in _text(_diode("DO-214-AA"))
    assert "(" not in _text(_diode("DO-214-AA"))


@pytest.mark.parametrize(
    ("alias", "canonical"),
    (
        ("Case A", "EIA-3216-18"),
        ("Case B", "EIA-3528-21"),
        ("Case C", "EIA-6032-28"),
        ("Case D", "EIA-7343-31"),
    ),
)
def test_a_tantalum_case_letter_follows_the_standard_size(alias, canonical):
    label = {
        "kind": "capacitor",
        "subtype": "tantalum",
        "part_number": "TAJ",
        "package": {"id": alias},
        "spec": {"capacitance": "10 uF", "rated_voltage": "16 V"},
    }
    assert f"{canonical} ({alias})" in _text(label)
    label["package"] = {"id": canonical}
    assert canonical in _text(label) and alias not in _text(label)


def test_a_job_with_the_former_identifier_draws_the_same_package():
    """TO-92 was the identifier up to 0.6.0: only the printed name may differ."""
    former, current = (
        _analyse(_transistor(name)).plan for name in ("TO-92", "TO-226-AA")
    )
    assert former.illustrations == current.illustrations
    definition = SHIPPED_PACKAGE_CATALOGUE.definition("TO-92")
    assert definition is SHIPPED_PACKAGE_CATALOGUE.definition("TO-226-AA")


@pytest.mark.parametrize("layout", LAYOUTS)
def test_the_supplied_name_never_makes_text_smaller(layout):
    """The name is added at no cost, or it is left off."""
    named = _analyse(_diode("SMB"), layout)
    plain = _analyse(_diode("DO-214-AA"), layout)
    assert named.report.warnings == plain.report.warnings
    sizes = [
        [
            run.style.font_size
            for run in result.plan.primitives
            if isinstance(run, text_run_t)
        ]
        for result in (named, plain)
    ]
    assert sizes[0] == sizes[1]


def test_the_supplied_name_is_left_off_where_it_does_not_fit():
    label = {
        "kind": "capacitor",
        "subtype": "tantalum",
        "part_number": "TAJD107K016RNJ",
        "package": {"id": "Case D"},
        "spec": {"capacitance": "100 uF", "rated_voltage": "16 V"},
    }
    shown = {layout for layout in LAYOUTS if "(Case D)" in _text(label, layout)}
    assert "AVERY_L7157" in shown and "AVERY_L7144" not in shown
    assert "EIA-7343-31" in _text(label, "AVERY_L7144")


def test_a_former_identifier_and_a_repeated_name_do_not_print():
    hidden = {alias.value for alias in SHIPPED_ALIASES if not alias.printed}
    assert "T-1 3/4" in hidden
    assert {name for name in hidden if name != "T-1 3/4"} == {
        alias.value for alias in SHIPPED_ALIASES if alias.value.endswith("T/H")
    }


@pytest.mark.parametrize(
    ("name", "message"),
    (
        ("TO-220", "unknown package 'TO-220'; did you mean TO-220-AB or TO-220-AC?"),
        ("sma", "unknown package 'sma'; did you mean SMA?"),
        ("NOPE", "unknown package 'NOPE'"),
    ),
)
def test_an_unknown_name_says_so_and_offers_near_ones(name, message):
    report = analyze_label(_transistor(name), layout="AVERY_L7157").report
    assert any(item.message.endswith(message) for item in report.errors), report.errors
