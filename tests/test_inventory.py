import json
from pathlib import Path

from src.packages.outline_db import OUTLINES, PACKAGE_ALIASES, PACKAGE_VARIANTS
from src.packages.registry import FAMILY_DRAWERS
from src.symbols.capacitor import CAPACITOR_DRAWERS
from src.symbols.diode import DIODE_DRAWERS
from src.symbols.transistor import TRANSISTOR_DRAWERS

JOBS = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "jobs"


def test_package_alias_targets_exist():
    assert all(target in OUTLINES for target in PACKAGE_ALIASES.values())
    assert all(record["base_id"] in OUTLINES for record in PACKAGE_VARIANTS.values())


def test_registered_drawers_are_callable():
    assert all(callable(drawer) for drawer in FAMILY_DRAWERS.values())
    assert all(callable(drawer) for drawer in DIODE_DRAWERS.values())
    assert all(callable(drawer) for drawer in TRANSISTOR_DRAWERS.values())
    assert all(callable(drawer) for drawer in CAPACITOR_DRAWERS.values())


def test_inventory_ordering_is_deterministic():
    assert list(sorted(OUTLINES)) == sorted(OUTLINES)
    assert list(sorted(PACKAGE_ALIASES.items())) == sorted(PACKAGE_ALIASES.items())
    assert list(sorted(PACKAGE_VARIANTS)) == sorted(PACKAGE_VARIANTS)
    assert list(sorted(FAMILY_DRAWERS)) == sorted(FAMILY_DRAWERS)
    assert list(sorted(DIODE_DRAWERS)) == sorted(DIODE_DRAWERS)
    assert list(sorted(TRANSISTOR_DRAWERS)) == sorted(TRANSISTOR_DRAWERS)
    assert list(sorted(CAPACITOR_DRAWERS)) == sorted(CAPACITOR_DRAWERS)


def test_baseline_summary_counts():
    directly_renderable = sum(
        1 for entry in OUTLINES.values() if entry.get("family_id") in FAMILY_DRAWERS
    )
    # Legacy characterisation snapshot, revised in WP-01d after the SMD chip
    # resistor and MELF outlines were added (see docs/baseline-inventory.md).
    assert len(OUTLINES) == 148
    assert len(PACKAGE_ALIASES) == 65
    assert len(PACKAGE_VARIANTS) == 49
    assert len(FAMILY_DRAWERS) == 18
    assert directly_renderable == 41


def test_catalogue_ids_that_are_also_aliases():
    collisions = {
        package_id: PACKAGE_ALIASES[package_id]
        for package_id in OUTLINES
        if package_id in PACKAGE_ALIASES
    }
    assert collisions == {
        "DO-201": "DO-201-AD",
        "TO-205": "TO-205-AD",
        "TO-206": "TO-206-AA",
        "TO-218": "TO-218-AA",
        "TO-220": "TO-220-AB",
        "TO-236": "SOT-23",
    }


def test_irregular_qualifiers_are_located():
    config_path = JOBS / "capacitors_config.json"
    labels = json.loads(config_path.read_text(encoding="utf-8"))["labels"]
    assert all(
        not isinstance(label, dict)
        or "@" not in str(label.get("package", {}).get("id", ""))
        for label in labels
    )
