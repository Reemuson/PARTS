import pytest

from src.config.schema_validation import validate_schema_v1
from src.core.errors import config_error_t


def _job(*labels):
    return {
        "schema_version": 1,
        "title": "Schema test",
        "layout": "AVERY_L7144",
        "labels": list(labels),
    }


@pytest.mark.parametrize(
    "label",
    [
        {"kind": "resistor", "subtype": "fixed", "spec": {"resistance": "10 kΩ"}},
        {"kind": "diode", "subtype": "standard", "part_number": "D1"},
        {
            "kind": "transistor",
            "subtype": "bjt",
            "part_number": "Q1",
            "spec": {"polarity": "npn"},
        },
        {
            "kind": "capacitor",
            "subtype": "ceramic",
            "spec": {"capacitance": "1 nF"},
        },
        {
            "kind": "integrated_circuit",
            "subtype": "logic",
            "part_number": "U1",
        },
    ],
)
def test_each_declared_schema_v1_kind_has_a_valid_shape(label):
    validate_schema_v1(_job(None, label))


def test_schema_hint_and_null_entries_are_accepted():
    job = _job(None, {"kind": "diode", "subtype": "led", "part_number": "D1"})
    job["$schema"] = "../schema/parts-job-v1.schema.json"
    job["metadata"] = {"owner": "test", "nested": {"value": None}}
    validate_schema_v1(job)


@pytest.mark.parametrize(
    ("change", "path"),
    [
        ({"title": ""}, "title"),
        (
            {"labels": [{"kind": "diode", "subtype": "standard", "part_number": ""}]},
            "labels[0].part_number",
        ),
        (
            {
                "labels": [
                    {
                        "kind": "diode",
                        "subtype": "standard",
                        "unknown": "x",
                        "part_number": "D1",
                    }
                ]
            },
            "labels[0].unknown",
        ),
        (
            {
                "labels": [
                    {
                        "kind": "resistor",
                        "subtype": "fixed",
                        "spec": {"resistance": 100},
                    }
                ]
            },
            "labels[0].spec.resistance",
        ),
    ],
)
def test_invalid_values_report_stable_paths(change, path):
    job = _job({"kind": "diode", "subtype": "standard", "part_number": "D1"})
    job.update(change)
    with pytest.raises(config_error_t) as error:
        validate_schema_v1(job)
    assert error.value.detail.startswith(path)


def test_root_and_label_structures_are_strict():
    with pytest.raises(config_error_t):
        validate_schema_v1(
            {
                "schema_version": 1,
                "title": "x",
                "layout": "AVERY_L7144",
                "labels": [{}],
                "extra": True,
            }
        )

    with pytest.raises(config_error_t):
        validate_schema_v1(_job({"kind": "unknown", "subtype": "x"}))
