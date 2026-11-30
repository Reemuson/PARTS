import json
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.core.errors import config_error_t
from src.families.fastener.models import fastener_label_t
from src.mechanical.resolution import provenance_t


ROOT = Path(__file__).parents[1]
SHIPPED_JOBS = sorted((ROOT / "config").rglob("*.json"))
CONFIG_DIR = ROOT / "tests" / "fixtures" / "jobs"


def test_shipped_jobs_are_split_into_workshop_and_examples():
    groups = {path.parent.name for path in SHIPPED_JOBS}
    assert groups == {"workshop", "examples"}


@pytest.mark.parametrize(
    "path", SHIPPED_JOBS, ids=lambda path: f"{path.parent.name}/{path.name}"
)
def test_every_shipped_job_is_schema_v1_and_decodes(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema_version"] == 1
    assert data["$schema"] == "../../schema/parts-job-v1.schema.json"
    decode_schema_v1(data)


def test_decoding_preserves_null_positions_and_is_deterministic():
    data = json.loads((CONFIG_DIR / "leds_config.json").read_text(encoding="utf-8"))
    assert [index for index, label in enumerate(data["labels"]) if label is None] == [
        22,
        23,
        25,
    ]
    first = decode_schema_v1(data)
    second = decode_schema_v1(data)
    assert first == second


@pytest.mark.parametrize(
    ("standard", "thread", "diagnostic"),
    [
        ({"id": "DIN 985"}, "M4", "does not cover socket_cap_screw"),
        ({"id": "DIN 912"}, "#8-32 UNC", "requires an ISO metric thread"),
        (
            {"id": "DIN 912", "edition": "1979"},
            "M4",
            "edition '1979' is not registered",
        ),
        ({"id": "DIN 912", "style": "cap"}, "M4", "does not take standard.style"),
        ({"id": "DIN 9999"}, "M4", "Invalid schema-v1 configuration"),
    ],
)
def test_supplier_declarations_are_validated(standard, thread, diagnostic):
    data = {
        "schema_version": 1,
        "title": "Standard validation",
        "layout": "AVERY_L7144",
        "labels": [
            {
                "kind": "fastener",
                "subtype": "socket_cap_screw",
                "spec": {"thread": thread, "length": "10 mm", "standard": standard},
            }
        ],
    }
    with pytest.raises(config_error_t) as error:
        decode_schema_v1(data)
    assert diagnostic in f"{error.value.message} {error.value.detail}"


def test_unversioned_supplier_declaration_keeps_unregistered_size_illustrative():
    label = decode_schema_v1(
        {
            "schema_version": 1,
            "title": "Unregistered DIN size",
            "layout": "AVERY_L7144",
            "labels": [
                {
                    "kind": "fastener",
                    "subtype": "socket_cap_screw",
                    "spec": {
                        "thread": "M6",
                        "length": "16 mm",
                        "standard": {"id": "DIN 912"},
                    },
                }
            ],
        }
    ).labels[0]
    assert isinstance(label, fastener_label_t)
    assert label.spec.standard is None
    assert label.spec.declared_standard == "DIN 912"
    assert label.spec.screw.head.height.provenance is provenance_t.ILLUSTRATIVE


def test_configuration_without_schema_version_is_rejected():
    path = CONFIG_DIR / ".invalid-schema-test.json"
    path.write_text(
        json.dumps({"title": "missing version", "layout": "AVERY_L7144", "labels": []}),
        encoding="utf-8",
    )
    with pytest.raises(config_error_t, match="Invalid schema-v1 configuration"):
        load_job_config(str(path))
    path.unlink()


def test_transistor_and_tvs_forms_are_explicit():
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


def test_print_acceptance_example_covers_electrical_families_and_is_sample_data():
    data = json.loads(
        (ROOT / "config" / "examples" / "print_acceptance.json").read_text(
            encoding="utf-8"
        )
    )
    labels = [label for label in data["labels"] if label is not None]

    assert {label["kind"] for label in labels} == {
        "resistor",
        "capacitor",
        "diode",
        "transistor",
    }
    assert any(label["subtype"] == "led" for label in labels)
    assert any(label["subtype"] in {"scr", "triac"} for label in labels)
    assert data["options"]["draw_outlines"] is True
    assert "not a workshop inventory" in data["metadata"]["purpose"]
