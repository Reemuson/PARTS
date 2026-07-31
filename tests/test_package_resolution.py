import pytest

from src.packages.resolve import resolve_package


@pytest.mark.parametrize(
    ("raw", "canonical", "printed"),
    [
        ("TO-220-AB", "TO-220-AB", "TO-220-AB"),
        ("TO220", "TO-220-AB", "TO-220-AB"),
        ("TO-220-AC", "TO-220-AB", "TO-220-AC"),
    ],
)
def test_current_package_resolution(raw, canonical, printed):
    resolved = resolve_package(raw)
    assert resolved is not None
    assert resolved.canonical_id == canonical
    assert resolved.print_id == printed


def test_qualifier_is_preserved_and_applied():
    resolved = resolve_package("TO-220-AB@glass@custom")
    assert resolved is not None
    assert resolved.qualifiers == ["glass", "custom"]
    assert resolved.params["material"] == "glass"
    assert resolved.params["qualifiers"] == ["custom"]


def test_unknown_package_does_not_resolve():
    assert resolve_package("not-a-package") is None
