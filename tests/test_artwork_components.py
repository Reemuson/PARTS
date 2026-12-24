from typing import Any
from xml.etree import ElementTree

import pytest

from src.api import (
    capabilities,
    label_from_vacuum_tube_preset,
    vacuum_tube_presets,
    validate_label,
)
from src.artwork import (
    artwork_error_t,
    list_components,
    render_component,
    render_package,
    render_symbol,
)

_SVG = "{http://www.w3.org/2000/svg}"
_COMPONENTS = {entry["id"]: entry for entry in list_components()}


def _reference(component_id: str) -> dict[str, Any]:
    return _COMPONENTS[component_id]["configuration"]["reference"]


def _texts(svg: str) -> list[str]:
    root = ElementTree.fromstring(svg)
    return ["".join(item.itertext()) for item in root.iter(f"{_SVG}text")]


def test_components_follow_the_published_subtypes():
    published = capabilities()
    expected = {
        f"fastener.{subtype}"
        for subtype in published["kinds"]["details"]["fastener"]["subtypes"]["values"]
    } | {f"vacuum_tube.{subtype}" for subtype in published["vacuum_tubes"]["subtypes"]}
    listed = list_components()
    assert [entry["id"] for entry in listed] == sorted(expected)
    for entry in listed:
        assert entry["id"] == f"{entry['family']}.{entry['subtype']}"
        assert entry["scaling"] == ["fit"]
        assert entry["configuration"]["format"] == "parts-job-v1-label"
        assert entry["configuration"]["reference"]["kind"] == entry["family"]
        assert entry["configuration"]["reference"]["subtype"] == entry["subtype"]
    illustrative = {
        entry["subtype"] for entry in listed if entry["configuration"]["illustrative"]
    }
    presets = {preset.subtype for preset in vacuum_tube_presets()}
    assert illustrative == set(published["vacuum_tubes"]["subtypes"]) - presets
    # Fresh data: a caller may edit what it gets.
    listed[0]["configuration"]["reference"]["spec"].clear()
    assert list_components()[0]["configuration"]["reference"]["spec"]


@pytest.mark.parametrize("component_id", sorted(_COMPONENTS))
def test_every_component_has_a_strict_reference_and_artwork(component_id):
    reference = _reference(component_id)
    # A numeric indicator names its cathodes inside the envelope.
    is_indicator = component_id == "vacuum_tube.numeric_indicator"
    cathode_names = list("0123456789") if is_indicator else []
    # The largest tubes do not fit the default label, so a larger one is used.
    assert validate_label(reference, layout="EJ_RANGE_24").ok
    for width, height in ((240, 136), (256, 256)):
        artwork = render_component(component_id, width=width, height=height)
        assert artwork == render_component(component_id, width=width, height=height)
        result = artwork.to_dict()
        assert result["id"] == component_id
        assert result["kind"] == "component"
        assert result["representative"] is True
        root = ElementTree.fromstring(artwork.svg)
        assert root.get("width") == f"{width}px"
        assert root.get("height") == f"{height}px"
        configured = render_component(
            component_id, configuration=reference, width=width, height=height
        )
        assert configured.representative is False
        if reference["kind"] == "fastener":
            assert configured.svg == artwork.svg
        else:
            # Pin numbers belong to one tube, not to its type.
            assert _texts(artwork.svg) == cathode_names
            assert len(_texts(configured.svg)) > len(cathode_names)


@pytest.mark.parametrize("preset", vacuum_tube_presets(), ids=lambda p: p.preset_id)
def test_every_tube_preset_renders_with_its_pin_numbers(preset):
    label = label_from_vacuum_tube_preset(preset.preset_id)
    artwork = render_component(
        f"vacuum_tube.{preset.subtype}",
        configuration=label,
        width=240,
        height=136,
    )
    assert artwork.representative is False
    drawn = [
        number
        for item in ElementTree.fromstring(artwork.svg).iter(f"{_SVG}text")
        for number in "".join(item.itertext()).split(",")
    ]
    for pin, name in label["pinout"].items():
        if name not in ("nc", "ic"):
            assert ("cap" if pin.startswith("TC") else pin) in drawn


def test_configured_fastener_draws_its_own_label_without_text():
    component_id = "fastener.socket_cap_screw"
    label = {
        "kind": "fastener",
        "subtype": "socket_cap_screw",
        "spec": {"thread": "M5", "length": "80 mm", "finish": "black_oxide"},
    }
    artwork = render_component(component_id, configuration=label)
    assert artwork.representative is False
    assert artwork.svg != render_component(component_id).svg
    # A screw this long carries a print-scale mark on its label only.
    assert not list(ElementTree.fromstring(artwork.svg).iter(f"{_SVG}text"))


def test_earlier_artwork_keeps_its_dictionary():
    for artwork in (render_package("0603"), render_symbol("diode.led")):
        assert artwork.representative is None
        assert set(artwork.to_dict()) == {
            "artwork_version",
            "id",
            "kind",
            "width",
            "height",
            "unit",
            "media_type",
            "svg",
        }


@pytest.mark.parametrize(
    "component_id, keywords, code, path",
    [
        ("vacuum_tube.klystron", {}, "E_ARTWORK_ID", "id"),
        ("fastener", {}, "E_ARTWORK_ID", "id"),
        ("diode.led", {}, "E_ARTWORK_ID", "id"),
        ("", {}, "E_ARTWORK_ID", "id"),
        (None, {}, "E_ARTWORK_ID", "id"),
        ("fastener.hex_nut", {"width": 0}, "E_ARTWORK_VIEWPORT", "width"),
        ("fastener.hex_nut", {"height": 4097}, "E_ARTWORK_VIEWPORT", "height"),
        (
            "fastener.hex_nut",
            {"configuration": []},
            "E_ARTWORK_CONFIG",
            "configuration",
        ),
        (
            "fastener.hex_nut",
            {"configuration": _reference("vacuum_tube.diode")},
            "E_ARTWORK_CONFIG",
            "configuration.kind",
        ),
        (
            "fastener.hex_nut",
            {"configuration": _reference("fastener.thin_hex_nut")},
            "E_ARTWORK_CONFIG",
            "configuration.subtype",
        ),
        (
            "fastener.hex_nut",
            {"configuration": {"kind": "fastener", "subtype": "hex_nut"}},
            "E_ARTWORK_CONFIG",
            "configuration",
        ),
        (
            "vacuum_tube.diode",
            {"configuration": {"kind": "vacuum_tube", "subtype": "diode"}},
            "E_ARTWORK_CONFIG",
            "configuration",
        ),
        (
            # Schema-valid, but refused by the decoder: no heater supply.
            "vacuum_tube.diode",
            {"configuration": _reference("vacuum_tube.diode") | {"spec": {}}},
            "E_ARTWORK_CONFIG",
            "configuration",
        ),
        (
            # A base of the job's settings is not known here.
            "vacuum_tube.diode",
            {"configuration": _reference("vacuum_tube.diode") | {"base": "OWN_BASE"}},
            "E_ARTWORK_CONFIG",
            "configuration",
        ),
        *(
            # Refused by the decoder and by the planner.
            (
                "fastener.socket_cap_screw",
                {
                    "configuration": _reference("fastener.socket_cap_screw")
                    | {"spec": {"thread": thread, "length": length}}
                },
                "E_ARTWORK_CONFIG",
                "configuration",
            )
            for thread, length in (("M999", "20 mm"), ("M6", "9999 mm"))
        ),
    ],
)
def test_component_errors(component_id, keywords, code, path):
    with pytest.raises(artwork_error_t) as caught:
        render_component(component_id, **keywords)
    assert (caught.value.code, caught.value.path) == (code, path)
    if path == "configuration" and isinstance(keywords["configuration"], dict):
        assert caught.value.to_dict()["diagnostics"]


def test_refused_symbol_is_an_error_not_a_drawing():
    label = _reference("vacuum_tube.diode") | {
        "pinout": {"1": "a", "2": "k", "3": "h", "4": "h", "5": "a"},
        "pin_links": [{"pins": ["1", "5"], "link": "external"}],
    }
    label["base"] = label["base"] | {"position_count": 5}
    with pytest.raises(artwork_error_t, match="linked outside") as caught:
        render_component("vacuum_tube.diode", configuration=label)
    assert caught.value.code == "E_ARTWORK_UNSUPPORTED"
