import json
import math
from dataclasses import replace
from pathlib import Path

import pytest

from src.config.config_loader import load_job_config
from src.config.models import decode_schema_v1
from src.core.errors import config_error_t
from src.core.units import POINTS_PER_MM
from src.drawing.primitives import (
    circle_t,
    line_to_t,
    move_to_t,
    path_t,
    primitive_bounds,
    rectangle_t,
    rounded_rectangle_t,
)
from src.families.fastener.models import fastener_label_t
from src.families.fastener.presentation import present_fastener
from src.mechanical.resolution import provenance_t
from src.planning.preflight import preflight_job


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


def test_supplier_declarations_print_with_registered_reference_geometry():
    path = ROOT / "config" / "workshop" / "metric_supplier_identified.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    declarations = {
        "SB04PCM030016": ("ISO 7380", "2004", 5.7, 1.65),
        "SB04PCM040025": ("ISO 7380", "2004", 7.6, 2.2),
        "SB04PCM050008": ("ISO 7380", "2004", 9.5, 2.75),
        "SH04PCM040010": ("DIN 912", "1983", 7.0, 4.0),
        "SH04PCM050030": ("DIN 912", "1983", 8.5, 5.0),
        "NN04PCM05": ("DIN 985", "1987", 8.0, 5.0),
        "NH04PCM04": ("DIN 934", "1987", 7.0, 3.2),
        "NH04PCM05": ("DIN 934", "1987", 8.0, 4.0),
    }
    found = {}
    for raw, label in zip(data["labels"], decode_schema_v1(data).labels, strict=True):
        assert isinstance(label, fastener_label_t)
        part = label.spec.supplier_part_number
        if part is None or part not in declarations:
            continue
        declared, edition, width, height = declarations[part]
        assert raw["metadata"]["supplier_declared_standard"] == declared
        standard = label.spec.standard
        assert standard is not None and standard.equivalence is None
        assert standard.identity.designation == declared
        assert standard.identity.edition == edition
        content = present_fastener(label.part_number, label.spec)
        assert content.secondary_text == f"{declared} {label.spec.subtype.designation}"
        if label.spec.subtype.is_nut:
            nut = label.spec.nut
            bounds = (nut.across_flats, nut.height)
            if part == "NN04PCM05":
                assert nut.insert is not None
                assert nut.insert.height.value_mm == pytest.approx(1.8)
                assert nut.insert.height.provenance is provenance_t.CALCULATED
                assert "minimum hex body height" in (nut.insert.height.basis or "")
        else:
            head = label.spec.screw.head
            assert head.diameter is not None
            bounds = (head.diameter, head.height)
        for dimension, expected in zip(bounds, (width, height), strict=True):
            assert dimension.value_mm == expected
            assert dimension.provenance is provenance_t.STANDARD_DERIVED
        found[part] = (declared, edition, width, height)
    assert found == declarations


def test_supplier_reference_dimensions_reach_the_l7144_illustration_primitives():
    job = load_job_config(ROOT / "config/workshop/metric_supplier_identified.json")
    page = preflight_job(job).pages[0]
    scale = POINTS_PER_MM / 2
    checked = 0
    for label, cell in zip(job.labels, page.labels, strict=True):
        assert isinstance(label, fastener_label_t)
        spec = label.spec
        if spec.supplier != "Fastener Warehouse":
            continue
        assert spec.standard is not None
        checked += 1
        primitives = cell.illustrations[0].primitives
        painted_paths = [
            p for p in primitives if isinstance(p, path_t) and p.fill is not None
        ]
        if spec.subtype.is_nut:
            nut = spec.nut
            body, *collar, face = painted_paths
            radial_span = 2 * nut.across_flats.value_mm * scale / math.sqrt(3)
            assert primitive_bounds(face).height == pytest.approx(radial_span)
            side = primitive_bounds(replace(body, stroke=None))
            assert side.width == pytest.approx(nut.hexagon_height_mm * scale)
            bearing_vertices = [
                cmd.point.y
                for cmd in body.commands
                if isinstance(cmd, (move_to_t, line_to_t))
                and math.isclose(cmd.point.x, side.left, abs_tol=1e-8)
            ]
            assert max(bearing_vertices) - min(bearing_vertices) == pytest.approx(
                nut.bearing_diameter.value_mm * scale
            )
            if nut.insert is not None:
                (collar_path,) = collar
                collar_box = primitive_bounds(replace(collar_path, stroke=None))
                assert collar_box.width == pytest.approx(
                    nut.insert.height.value_mm * scale
                )
            else:
                assert not collar
                bearing_circle = next(p for p in primitives if isinstance(p, circle_t))
                assert 2 * bearing_circle.radius == pytest.approx(
                    nut.bearing_diameter.value_mm * scale
                )
        else:
            screw = spec.screw
            assert screw.head.diameter is not None and screw.drive is not None
            socket = primitive_bounds(replace(painted_paths[0], stroke=None))
            assert socket.width == pytest.approx(screw.drive.size.value_mm * scale)
            if spec.subtype.value == "socket_cap_screw":
                (head,) = [p for p in primitives if isinstance(p, rounded_rectangle_t)]
                head_box = head.bounds
            else:
                head_box = primitive_bounds(replace(painted_paths[-1], stroke=None))
            assert head_box.width == pytest.approx(screw.head.height.value_mm * scale)
            assert head_box.height == pytest.approx(
                screw.head.diameter.value_mm * scale
            )
            plain_shanks = [p for p in primitives if isinstance(p, rectangle_t)]
            if screw.threaded_length.value_mm < screw.shank_length_mm:
                (shank,) = plain_shanks
                assert shank.bounds.width == pytest.approx(
                    (screw.shank_length_mm - screw.threaded_length.value_mm) * scale
                )
            else:
                assert not plain_shanks
    assert checked == 8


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
