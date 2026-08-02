import json
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.core.errors import config_error_t


CONFIG_DIR = Path(__file__).parents[1] / "config"


@pytest.mark.parametrize("path", sorted(CONFIG_DIR.glob("*.json")))
def test_every_shipped_job_is_schema_v1_and_decodes(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema_version"] == 1
    assert data["$schema"] == "../schema/parts-job-v1.schema.json"
    decode_schema_v1(data)


def test_migration_preserves_null_positions_and_is_deterministic():
    data = json.loads((CONFIG_DIR / "leds_config.json").read_text(encoding="utf-8"))
    assert [index for index, label in enumerate(data["labels"]) if label is None] == [
        22,
        23,
        25,
    ]
    first = decode_schema_v1(data)
    second = decode_schema_v1(data)
    assert first == second


def test_legacy_root_is_rejected_by_production_loader():
    path = CONFIG_DIR / ".legacy-test.json"
    path.write_text(
        json.dumps({"title": "legacy", "layout": "AVERY_L7144", "labels": []}),
        encoding="utf-8",
    )
    with pytest.raises(config_error_t, match="Legacy configuration"):
        load_job_config(str(path))
    path.unlink()


def test_migrated_transistor_and_tvs_forms_are_explicit():
    transistors = json.loads(
        (CONFIG_DIR / "transistors_config.json").read_text(encoding="utf-8")
    )
    assert all(
        label["subtype"] in {"bjt", "darlington"}
        for label in transistors["labels"]
        if label
    )
    diodes = json.loads((CONFIG_DIR / "diodes_config.json").read_text(encoding="utf-8"))
    assert all(
        label.get("subtype") not in {"tvs-bi", "tvs-uni"}
        for label in diodes["labels"]
        if label
    )
