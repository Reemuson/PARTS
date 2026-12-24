"""Through-hole LED lamps: identifiers, printed names, size and polarity cues."""

import pytest

from src.api import analyze_label
from src.drawing.primitives import path_t, primitive_bounds
from src.families.contract import PACKAGE_CLASSES
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE

LAYOUTS = ("AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24", "AVERY_5260")
ROUND = ("LED-3MM", "LED-5MM", "LED-8MM", "LED-10MM")
LAMPS = (*ROUND, "LED-5MM-FLAT", "LED-RECT-2X5")


def _plan(package_id, layout="AVERY_L7144", pinout=None):
    label = {
        "kind": "diode",
        "subtype": "led",
        "part_number": "LED",
        "package": {"id": package_id},
        "spec": {"wavelength": "625 nm", "lens": "diffused"},
    }
    if pinout is not None:
        label["pinout"] = pinout
    result = analyze_label(label, layout=layout)
    assert result.plan is not None, result.report.errors
    return result.plan


def _lens(plan):
    return next(
        primitive
        for illustration in plan.illustrations
        for primitive in illustration.primitives
        if isinstance(primitive, path_t) and primitive.stroke and primitive.fill
        if primitive.stroke.width == 0.3
    )


def test_the_published_class_lists_every_lamp():
    catalogued = {
        item.package_id.value
        for item in SHIPPED_PACKAGE_CATALOGUE.definitions
        if item.composer_id.value == "led-round"
    }
    assert catalogued == set(LAMPS) == set(PACKAGE_CLASSES["led_lens"])


@pytest.mark.parametrize(
    ("alias", "package_id"),
    (
        ("5MM ROUND T/H", "LED-5MM"),
        ("T-1 3/4", "LED-5MM"),
        ("T-1", "LED-3MM"),
        ("8MM ROUND T/H", "LED-8MM"),
        ("10MM ROUND T/H", "LED-10MM"),
        ("5MM FLAT TOP T/H", "LED-5MM-FLAT"),
        ("2X5MM RECT T/H", "LED-RECT-2X5"),
    ),
)
def test_aliases_draw_the_canonical_lamp(alias, package_id):
    assert SHIPPED_PACKAGE_CATALOGUE.definition(alias).package_id.value == package_id
    assert _plan(alias) == _plan(package_id)


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("pinout", (None, {"1": "K", "2": "A"}))
def test_round_lamps_print_in_size_order(layout, pinout):
    """Body height and body length both step up visibly with lamp size."""
    bodies = [primitive_bounds(_lens(_plan(item, layout, pinout))) for item in ROUND]
    for smaller, larger in zip(bodies, bodies[1:]):
        assert larger.height > 1.1 * smaller.height
        assert larger.width > 1.1 * smaller.width


@pytest.mark.parametrize("layout", LAYOUTS)
def test_both_5_mm_lamps_share_one_scale(layout):
    dome, flat = (
        primitive_bounds(_lens(_plan(item, layout))).height
        for item in ("LED-5MM", "LED-5MM-FLAT")
    )
    assert flat == pytest.approx(dome)


@pytest.mark.parametrize(
    ("package_id", "has_flat"),
    (
        ("LED-3MM", False),
        ("LED-5MM", True),
        ("LED-8MM", True),
        ("LED-10MM", False),
        ("LED-5MM-FLAT", True),
        ("LED-RECT-2X5", False),
    ),
)
def test_cathode_flat_only_where_the_drawing_shows_one(package_id, has_flat):
    """A known polarity shortens the flange on one side only if the part does."""
    known = _lens(_plan(package_id, pinout={"1": "K", "2": "A"}))
    mirrored = _lens(_plan(package_id, pinout={"1": "A", "2": "K"}))
    assert (known.commands != mirrored.commands) is has_flat
