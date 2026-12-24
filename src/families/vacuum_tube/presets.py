"""Reference presets: transcribed maker data that becomes an ordinary label.

``presets.json`` holds the data. Every value must have been transcribed by two
readers. Both read the same scan, so a preset is checked for transcription
errors, not confirmed by an independent source. A value with one reading is
listed as ``pending`` and may not appear in the label. Loading fails if the
file breaks these rules.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
from typing import Any, Iterator, Mapping

PRESET_PATH = Path(__file__).with_name("presets.json")
PRESET_FORMAT = 1
REQUIRED_READERS = 2
_SOURCE_FIELDS = ("maker", "document", "date", "pages", "url")
_VIEW_BASES = ("stated", "inferred", "not_recorded")
# First matching prefix gives the reading scope of a label value.
_SCOPES = (
    ("spec.equivalents", "equivalents"),
    ("spec.heater", "heater"),
    ("spec.ratings", "ratings"),
    ("spec.characteristics", "characteristics"),
    ("base", "base"),
    ("pinout", "pinout"),
    ("pin_links", "pinout"),
    ("part_number", "identity"),
    ("subtype", "identity"),
)
_UNREAD = frozenset({"kind"})  # set by PARTS, not by the sheet


@dataclass(frozen=True, slots=True)
class vacuum_tube_preset_t:
    """One preset. ``label`` is read-only here; copy it to edit it."""

    preset_id: str
    title: str
    subtype: str
    label: Mapping[str, Any]
    source: Mapping[str, str]
    view: Mapping[str, str]
    readings: tuple[Mapping[str, Any], ...]
    pending: tuple[Mapping[str, Any], ...]
    notes: tuple[str, ...]
    meaning: str

    def summary(self) -> dict[str, Any]:
        """Plain JSON data for a list or a chooser."""
        return {
            "id": self.preset_id,
            "title": self.title,
            "subtype": self.subtype,
            "equivalents": list(self.label["spec"].get("equivalents", ())),
            "base": self.label["base"],
            "rating_system": self.label["spec"]["ratings"]["system"],
            "source": dict(self.source),
            "view": dict(self.view),
            "pending": [dict(item) for item in self.pending],
            "notes": list(self.notes),
            "meaning": self.meaning,
        }


def vacuum_tube_presets() -> tuple[vacuum_tube_preset_t, ...]:
    """Every shipped preset, in the order of the data file."""
    return _load()


def label_from_vacuum_tube_preset(preset_id: str) -> dict[str, Any]:
    """Return an ordinary, editable schema-v1 label filled from a preset.

    The label keeps no live link to the preset. Its ``metadata`` records where
    the values came from. Raises ``KeyError`` for an unknown id.
    """
    for preset in _load():
        if preset.preset_id == preset_id:
            label = copy.deepcopy(dict(preset.label))
            label["metadata"] = {
                "preset": preset.preset_id,
                "source": dict(preset.source),
                "notes": list(preset.notes),
                "meaning": preset.meaning,
            }
            return label
    raise KeyError(preset_id)


@lru_cache(maxsize=1)
def _load() -> tuple[vacuum_tube_preset_t, ...]:
    return parse_presets(json.loads(PRESET_PATH.read_text(encoding="utf-8")))


def parse_presets(data: Mapping[str, Any]) -> tuple[vacuum_tube_preset_t, ...]:
    """Check a preset document and return its records."""
    if data.get("format") != PRESET_FORMAT:
        raise ValueError(f"preset format must be {PRESET_FORMAT}")
    presets = tuple(_parse(item, data["meaning"]) for item in data["presets"])
    ids = [item.preset_id for item in presets]
    if len(ids) != len(set(ids)):
        raise ValueError("preset ids must be unique")
    return presets


def _parse(item: Mapping[str, Any], meaning: str) -> vacuum_tube_preset_t:
    name, label, source = item["id"], item["label"], item["source"]
    for field in _SOURCE_FIELDS:
        if not str(source.get(field, "")).strip():
            raise ValueError(f"preset {name}: source {field} is missing")
    if label["spec"]["ratings"]["maker"] != source["maker"]:
        raise ValueError(f"preset {name}: ratings and source name different makers")
    if item["view"]["basis"] not in _VIEW_BASES:
        raise ValueError(f"preset {name}: unknown view basis")
    leaves = dict(_leaves(label))
    for path in leaves:
        scope = _scope(path)
        if scope is None:
            continue
        readers = {
            reading["reader"]
            for reading in item["readings"]
            if scope in reading["scope"]
        }
        if len(readers) < REQUIRED_READERS:
            raise ValueError(f"preset {name}: {path} lacks two readings")
    for pending in item["pending"]:
        field = pending["field"]
        if any(path == field or path.startswith(f"{field}.") for path in leaves):
            raise ValueError(f"preset {name}: {field} is pending but present")
    return vacuum_tube_preset_t(
        name,
        label["part_number"],
        label["subtype"],
        MappingProxyType(label),
        MappingProxyType(source),
        MappingProxyType(item["view"]),
        tuple(MappingProxyType(reading) for reading in item["readings"]),
        tuple(MappingProxyType(pending) for pending in item["pending"]),
        tuple(item["notes"]),
        meaning,
    )


def _scope(path: str) -> str | None:
    if path in _UNREAD:
        return None
    if path.rsplit(".", 1)[-1] in ("condition", "conditions"):
        return "conditions"
    for prefix, scope in _SCOPES:
        if path == prefix or path.startswith(f"{prefix}."):
            return scope
    raise ValueError(f"preset field {path} has no reading scope")


def _leaves(value: Any, path: str = "") -> Iterator[tuple[str, Any]]:
    if isinstance(value, Mapping):
        items: Any = value.items()
    elif isinstance(value, list):
        items = enumerate(value)
    else:
        yield path, value
        return
    for key, item in items:
        yield from _leaves(item, f"{path}.{key}" if path else str(key))
