"""Regression coverage for owner-review gallery generation."""

from pathlib import Path

from tools.generate_review_galleries import generate


def test_component_package_and_symbol_galleries_render(tmp_path: Path):
    paths = generate(tmp_path)

    assert {path.name for path in paths} == {
        "components.pdf",
        "packages.pdf",
        "symbols.pdf",
        "fasteners.pdf",
        "set-screws.pdf",
        "nuts.pdf",
        "washers.pdf",
        "imperial.pdf",
        "asme.pdf",
        "asme-nuts.pdf",
        "asme-washers.pdf",
        "vacuum-tubes.pdf",
        "resistor-bands.pdf",
        "led-packages.pdf",
        "vacuum-tube-symbols.pdf",
    }
    assert all(path.read_bytes().startswith(b"%PDF-") for path in paths)
