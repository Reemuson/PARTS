"""The annotated valve symbol gallery covers every class and names every pin."""

from __future__ import annotations

import re

from src.drawing.primitives import text_run_t
from src.families.vacuum_tube.fields import SUBTYPES
from tools.generate_review_galleries import (
    vacuum_tube_symbol_entries,
    vacuum_tube_symbol_gallery_plan,
)


def test_every_subtype_has_a_symbol_with_every_terminal_named():
    entries = vacuum_tube_symbol_entries()
    assert {label.subtype for _, _, label in entries} == set(SUBTYPES)
    plan = vacuum_tube_symbol_gallery_plan()
    cells = [cell for page in plan.pages for cell in page.labels[:-1]]
    assert len(cells) == len(entries)
    for (name, example, label), cell in zip(entries, cells, strict=True):
        words = [p.text for p in cell.primitives if isinstance(p, text_run_t)]
        assert words[:2] == [name, example]
        named: set[str] = set()
        for word in words:
            if match := re.fullmatch(r"pin ([^:]+)(?::.*)?", word):
                named.update(match[1].split(", "))
        unconnected = {
            pin.terminal for pin in label.pins if pin.electrodes[0].name in ("nc", "ic")
        }
        assert named == {pin.terminal for pin in label.pins} - unconnected, name
    words = [
        p.text
        for page in plan.pages
        for cell in page.labels
        for p in cell.primitives
        if isinstance(p, text_run_t)
    ]
    for electrode in ("on top cap", "primer", "filament tap", "base link"):
        assert electrode in words or any(electrode in word for word in words)
    assert any(word.startswith("Section letters") for word in words)
