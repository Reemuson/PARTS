"""Any terminal name is accepted, so a long one must not reject a label."""

import pytest

from src.api import analyze_label
from src.drawing.primitives import text_run_t
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE as CATALOGUE
from src.packages.reference_artwork import reference_package_label
from src.planning.models import package_primitive_plan_t

LAYOUTS = ("AVERY_L7144", "AVERY_L7157", "AVERY_5260", "EJ_RANGE_24")
NAMES = ("ANODE", "Cathode", "CASE/GND", "Cathode band", "Not connected internally")
CAPTIONED = tuple(
    item.package_id.value
    for item in CATALOGUE.definitions
    if reference_package_label(item)["kind"] in ("diode", "transistor")
)


def _label(package_id: str, names) -> dict:
    label = reference_package_label(CATALOGUE.definition(package_id))
    terminals = CATALOGUE.definition(package_id).topology.terminals
    label["pinout"] = {
        item.terminal_id.value: names[index % len(names)]
        for index, item in enumerate(terminals)
    }
    return label


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("package_id", CAPTIONED)
def test_long_names_are_printed_or_reported(package_id, layout):
    for start in range(len(NAMES)):
        names = NAMES[start:] + NAMES[:start]
        label = _label(package_id, names)
        for strictness in ("strict", "compat"):
            result = analyze_label(label, layout=layout, strictness=strictness)
            assert result.plan is not None, (names, result.report.to_dict())
            package = next(
                item
                for item in result.plan.illustrations
                if isinstance(item, package_primitive_plan_t)
            )
            drawn = {
                item.text.upper()
                for item in package.primitives
                if isinstance(item, text_run_t)
            }
            missing = {
                f"labels[0].pinout.{terminal}"
                for terminal, name in label["pinout"].items()
                if name.upper() not in drawn
            }
            reported = {
                item.path
                for item in result.report.warnings
                if item.code == "W_FIELD_NOT_PRINTED"
            }
            assert missing == {path for path in reported if path and ".pinout." in path}


def test_ordinary_names_keep_the_nominal_size():
    result = analyze_label(_label("DO-204-AL", ("A", "K")))
    assert not [w for w in result.report.warnings if "pin names" in w.message]


@pytest.mark.parametrize("names", (("a", "k"), ("A", "C"), ("Anode", "K")))
def test_led_cathode_cue_does_not_depend_on_the_spelling(names):
    def paths(pinout):
        plan = analyze_label(_label("5MM ROUND T/H", pinout)).plan
        assert plan is not None
        return [
            type(item).__name__
            for item in plan.illustrations[-1].primitives
            if not isinstance(item, text_run_t)
        ]

    assert paths(names) == paths(("A", "K"))
    assert paths(names) != paths(("X", "Y"))
