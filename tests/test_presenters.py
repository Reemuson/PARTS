from src.config.models import decode_schema_v1
from src.presentation.presenters import (
    present_capacitor,
    present_diode,
    present_integrated_circuit,
    present_resistor,
    present_transistor,
)


def decode(label):
    job = {
        "schema_version": 1,
        "title": "present",
        "layout": "AVERY_L7144",
        "labels": [label],
    }
    return decode_schema_v1(job).labels[0]


def test_resistor_presentation_derives_title_and_orders_values():
    content = present_resistor(
        decode(
            {
                "kind": "resistor",
                "subtype": "fixed",
                "spec": {
                    "resistance": "10 kΩ",
                    "power_rating": "0.25 W",
                    "tolerance": "1 %",
                },
            }
        )
    )
    assert content.title == "10 kΩ"
    assert content.secondary_text == "fixed"
    assert content.specification_lines == (
        ("Resistance", "10 kΩ"),
        ("Tolerance", "1 %"),
        ("Power rating", "0.25 W"),
    )


def test_diode_presentation_uses_part_number_and_field_order():
    content = present_diode(
        decode(
            {
                "kind": "diode",
                "subtype": "led",
                "part_number": "D1",
                "spec": {
                    "wavelength": "630 nm",
                    "forward_voltage": "2 V",
                    "lens": "clear",
                },
            }
        )
    )
    assert content.title == "D1"
    assert content.specification_lines == (
        ("Forward voltage", "2 V"),
        ("Wavelength", "630 nm"),
        ("Lens", "clear"),
    )


def test_transistor_presentation_places_selectors_before_ratings():
    content = present_transistor(
        decode(
            {
                "kind": "transistor",
                "subtype": "mosfet",
                "part_number": "Q1",
                "spec": {
                    "mode": "enhancement",
                    "drain_source_voltage": "30 V",
                    "channel": "n",
                },
            }
        )
    )
    assert content.title == "Q1"
    assert content.specification_lines == (
        ("Channel", "n"),
        ("Mode", "enhancement"),
        ("Drain-source voltage", "30 V"),
    )


def test_capacitor_presentation_derives_title_and_formats_temperature_range():
    content = present_capacitor(
        decode(
            {
                "kind": "capacitor",
                "subtype": "ceramic",
                "spec": {
                    "rated_voltage": "50 V",
                    "temperature_range": "-40 C..85 C",
                    "capacitance": "1 nF",
                },
            }
        )
    )
    assert content.title == "1 nF"
    assert content.specification_lines == (
        ("Capacitance", "1 nF"),
        ("Rated voltage", "50 V"),
        ("Temperature range", "-40 °C to 85 °C"),
    )


def test_integrated_circuit_presentation_is_text_first():
    content = present_integrated_circuit(
        decode(
            {
                "kind": "integrated_circuit",
                "subtype": "logic",
                "part_number": "U1",
                "spec": {"channel_count": 4, "family": "HC", "function": "quad gate"},
            }
        )
    )
    assert content.title == "U1"
    assert content.specification_lines == (
        ("Function", "quad gate"),
        ("Family", "HC"),
        ("Channel count", "4"),
    )
    assert content.symbol.symbol_id == "no_symbol"


def test_package_annotations_are_prepared_without_raw_data():
    content = present_resistor(
        decode(
            {
                "kind": "resistor",
                "subtype": "fixed",
                "package": {"id": "TO-220-AB"},
                "pinout": {"3": "out", "1": "in"},
                "spec": {"resistance": "1 kΩ"},
            }
        )
    )
    assert content.package_annotation.terminal_labels == (("1", "in"), ("3", "out"))
