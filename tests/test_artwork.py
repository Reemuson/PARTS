from typing import Any
from xml.etree import ElementTree

import pytest

from src.api import plan_label
from src.artwork import (
    artwork_error_t,
    list_packages,
    list_symbols,
    render_package,
    render_symbol,
)
from src.packages.catalogue import SHIPPED_PACKAGE_CATALOGUE
from src.packages.models import two_terminal_smd_geometry_t
from src.planning.models import package_primitive_plan_t
from src.symbols.catalogue import SYMBOL_CATALOGUE


def test_package_discovery_and_reference_artwork():
    catalogue = SHIPPED_PACKAGE_CATALOGUE
    entries = list_packages()
    assert {entry["id"] for entry in entries} == (
        {item.package_id.value for item in catalogue.definitions}
        | {item.package_id.value for item in catalogue.text_only_records}
    )
    for entry in entries:
        if not entry["renderable"]:
            with pytest.raises(artwork_error_t, match="text-only"):
                render_package(entry["id"])
            continue
        reference = entry["configuration"]["reference"]
        artwork = render_package(entry["id"], width=180, height=90)
        assert artwork == render_package(
            entry["id"], configuration=reference, width=180, height=90
        )
        assert artwork.to_dict()["media_type"] == "image/svg+xml"
        root = ElementTree.fromstring(artwork.svg)
        assert root.get("width") == "180px"
        assert root.get("height") == "90px"
        assert root.get("preserveAspectRatio") == "xMidYMid meet"
        for alias in entry["aliases"]:
            assert render_package(alias, width=180, height=90) == artwork


def test_symbol_discovery_and_selectors():
    entries = list_symbols()
    assert {entry["id"] for entry in entries} == {
        item.symbol_id.value for item in SYMBOL_CATALOGUE.definitions
    }
    for entry in entries:
        identifier = entry["id"]
        reference = render_symbol(identifier)
        ElementTree.fromstring(reference.svg)
        assert reference == render_symbol(identifier)
        for key, field in entry["configuration"].items():
            values = (
                field["enum"] if "enum" in field else range(1, field["maximum"] + 1)
            )
            for value in values:
                configured = render_symbol(identifier, configuration={key: value})
                ElementTree.fromstring(configured.svg)
                assert (configured == reference) == (value == field["default"])


def test_configured_package_retains_family_appearance():
    red = {
        "kind": "diode",
        "subtype": "led",
        "part_number": "5MM-LED",
        "spec": {"wavelength": "625 nm", "lens": "diffused"},
    }
    blue = {
        "kind": "diode",
        "subtype": "led",
        "part_number": "5MM-LED",
        "spec": {"wavelength": "470 nm", "lens": "diffused"},
    }
    package_id = next(
        entry["id"]
        for entry in list_packages()
        if entry["renderable"]
        and entry["configuration"]["reference"]["subtype"] == "led"
    )
    configured = render_package(package_id, configuration=red)
    assert configured != render_package(package_id, configuration=blue)
    label_plan = plan_label(red | {"package": {"id": package_id}})
    assert any(
        isinstance(plan, package_primitive_plan_t) for plan in label_plan.illustrations
    )


def test_physical_package_viewport_calibrates_two_terminal_pad_span():
    ns = {"svg": "http://www.w3.org/2000/svg"}
    for entry in list_packages():
        if "physical" not in entry["scaling"]:
            continue
        definition = SHIPPED_PACKAGE_CATALOGUE.definition(entry["id"])
        geometry = definition.geometry
        assert isinstance(geometry, two_terminal_smd_geometry_t)
        artwork = render_package(entry["id"], scaling="physical")
        assert artwork.unit == "mm"
        root = ElementTree.fromstring(artwork.svg)
        _, _, view_width, view_height = map(float, root.attrib["viewBox"].split())
        pad1, pad2, *_ = root.findall("./svg:g/svg:rect", ns)
        span = (
            float(pad2.attrib["x"])
            + float(pad2.attrib["width"])
            - float(pad1.attrib["x"])
        )
        assert artwork.width / view_width == pytest.approx(artwork.height / view_height)
        assert artwork.width / view_width * span == pytest.approx(
            float(geometry.body_length_mm + 2 * geometry.pad_width_mm)
        )


def test_configured_marking_is_safe_xml():
    config: dict[str, Any] = {
        "kind": "resistor",
        "subtype": "fixed",
        "spec": {"resistance": "1 kΩ", "marking": {"kind": "code", "text": "<&"}},
    }
    artwork = render_package("0805", configuration=config)
    root = ElementTree.fromstring(artwork.svg)
    marking = root.find(".//{http://www.w3.org/2000/svg}text")
    assert marking is not None and marking.text == "<&"
    config["spec"]["marking"]["text"] = "1\x00"
    with pytest.raises(artwork_error_t, match="invalid XML") as caught:
        render_package("0805", configuration=config)
    assert caught.value.code == "E_ARTWORK_CONFIG"


@pytest.mark.parametrize(
    ("invoke", "code", "path"),
    [
        (lambda: render_package("unknown"), "E_ARTWORK_ID", "id"),
        (lambda: render_symbol("unknown"), "E_ARTWORK_ID", "id"),
        (
            lambda: render_package("TO-92", scaling="physical"),
            "E_ARTWORK_UNSUPPORTED",
            "scaling",
        ),
        (
            lambda: render_package("0603", scaling="physical", width=50),
            "E_ARTWORK_VIEWPORT",
            "scaling",
        ),
        (
            lambda: render_package("0603", width=float("nan")),
            "E_ARTWORK_VIEWPORT",
            "width",
        ),
        (
            lambda: render_symbol("diode.standard", height=True),
            "E_ARTWORK_VIEWPORT",
            "height",
        ),
        (
            lambda: render_symbol("diode.standard", configuration={"channel": "n"}),
            "E_ARTWORK_CONFIG",
            "configuration.channel",
        ),
        (
            lambda: render_symbol(
                "transistor.mosfet", configuration={"gate_count": True}
            ),
            "E_ARTWORK_CONFIG",
            "configuration.gate_count",
        ),
        (
            lambda: render_package("0603", configuration={"package": {"id": "0805"}}),
            "E_ARTWORK_CONFIG",
            "configuration.package.id",
        ),
        (
            lambda: render_package("0603", configuration={}),
            "E_ARTWORK_CONFIG",
            "configuration",
        ),
    ],
)
def test_invalid_artwork_input(invoke, code, path):
    with pytest.raises(artwork_error_t) as caught:
        invoke()
    assert caught.value.to_dict()["code"] == code
    assert caught.value.to_dict()["path"] == path
    if path == "configuration":
        assert caught.value.to_dict()["diagnostics"]
