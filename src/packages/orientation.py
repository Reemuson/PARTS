"""Which true turn of a package view a label shows.

An in-line outline always has its body left and its leads right, whatever the
pins do, so that a row of labels reads alike. A small metal can has no such
side: it is turned in its own plane so that the collector, drain, anode or MT2
is above the emitter, source, cathode or MT1, as on the symbol. A view is never
mirrored. Without that pair and one control terminal a can keeps its standard
view.
"""

from collections.abc import Mapping, Sequence
from enum import Enum

from src.packages.models import package_geometry_kind_t


class view_turn_t(Enum):
    """A turn of the standard view, in anticlockwise quarter turns."""

    NONE = 0
    QUARTER = 1
    HALF = 2
    THREE_QUARTER = 3


# (upper, lower, control) pin functions of the symbols that have a main pair.
_MAIN_PAIRS = (
    ("C", "E", "B"),
    ("C", "E", "G"),
    ("D", "S", "G"),
    ("A", "K", "G"),
    ("MT2", "MT1", "G"),
    # Other names of the same TRIAC terminals.
    ("T2", "T1", "G"),
    ("A2", "A1", "G"),
)
# Underside view of the small metal cans (TO-205-AD, TO-206-AA): pin 1 left,
# pin 2 above, pin 3 right; degrees anticlockwise from +x.
CAN_PIN_ANGLES_DEGREES = (180, 90, 0)
_DIRECTIONS = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
# Where the symbol has its (upper, lower, control) terminals.
_SYMBOL_DIRECTIONS = ((0, 1), (0, -1), (-1, 0))


def resolve_view_turn(
    kind: package_geometry_kind_t,
    terminals: Sequence[str],
    functions: Mapping[str, str],
) -> view_turn_t:
    """Return the turn for a package from its resolved pin functions.

    ``terminals`` are the terminal IDs in topology order and ``functions``
    maps a terminal ID to its function name.
    """
    if kind is not package_geometry_kind_t.ROUND_CAN:
        return view_turn_t.NONE
    pins = [functions.get(item, "").upper() for item in terminals]
    for pair in _MAIN_PAIRS:
        if len(pins) == 3 and sorted(pins) == sorted(pair):
            break
    else:
        return view_turn_t.NONE
    return _can_turn(tuple(pins.index(name) for name in pair))


def _can_turn(indices: tuple[int, ...]) -> view_turn_t:
    """The turn with the pair upright that is nearest the symbol's layout."""
    scores: list[tuple[int, int, view_turn_t]] = []
    for turn in view_turn_t:
        places = tuple(
            _DIRECTIONS[(CAN_PIN_ANGLES_DEGREES[at] + 90 * turn.value) % 360]
            for at in indices
        )
        if places[0][1] <= places[1][1]:
            continue
        distance = sum(
            (x - sx) ** 2 + (y - sy) ** 2
            for (x, y), (sx, sy) in zip(places, _SYMBOL_DIRECTIONS, strict=True)
        )
        scores.append((distance, turn.value, turn))
    return min(scores, key=lambda item: item[:2])[2]
