"""Parse compact subscript and superscript notation before PDF replay."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from functools import lru_cache


class text_position_t(Enum):
    BASELINE = "baseline"
    SUBSCRIPT = "subscript"
    SUPERSCRIPT = "superscript"


@dataclass(frozen=True, slots=True)
class text_segment_t:
    text: str
    position: text_position_t = text_position_t.BASELINE
    # White-on-black knockout tag (legacy capacitor dielectric/tolerance).
    knockout: bool = False

    def __post_init__(self) -> None:
        if not self.text:
            raise ValueError("text segment cannot be empty")


KNOCKOUT_OPEN = "[["
KNOCKOUT_CLOSE = "]]"


def knockout(text: str) -> str:
    """Return ``text`` marked as one knockout tag."""
    return f"{KNOCKOUT_OPEN}{text}{KNOCKOUT_CLOSE}"


# Stand-ins that keep markup characters out of the parser's sight.
_LITERALS = {ord(mark): chr(0xE000 + ord(mark)) for mark in "_^[]"}
_RESTORED = {ord(stand_in): chr(mark) for mark, stand_in in _LITERALS.items()}


def literal(text: str) -> str:
    """Return ``text`` so that it prints exactly as given, without markup."""
    return text.translate(_LITERALS)


@lru_cache(maxsize=4096)
def parse_text_markup(text: str) -> tuple[text_segment_t, ...]:
    """Parse `_token`, `^token`, braced forms and `[[tag]]` knockouts."""
    if not text:
        raise ValueError("marked-up text cannot be empty")
    segments: list[text_segment_t] = []
    rest = text
    while KNOCKOUT_OPEN in rest:
        start = rest.index(KNOCKOUT_OPEN)
        stop = rest.find(KNOCKOUT_CLOSE, start + len(KNOCKOUT_OPEN))
        if stop < 0:
            break
        if start:
            segments.extend(_parse_scripts(rest[:start]))
        tag = rest[start + len(KNOCKOUT_OPEN) : stop]
        if not tag:
            raise ValueError("knockout tag cannot be empty")
        segments.append(text_segment_t(tag, knockout=True))
        rest = rest[stop + len(KNOCKOUT_CLOSE) :]
    if rest:
        segments.extend(_parse_scripts(rest))
    return tuple(segments)


def _parse_scripts(text: str) -> tuple[text_segment_t, ...]:
    segments: list[text_segment_t] = []
    plain: list[str] = []
    index = 0
    while index < len(text):
        marker = text[index]
        if marker not in {"_", "^"}:
            plain.append(marker)
            index += 1
            continue
        parsed = _marked_token(text, index + 1)
        if parsed is None:
            plain.append(marker)
            index += 1
            continue
        token, index = parsed
        _append(segments, "".join(plain), text_position_t.BASELINE)
        plain.clear()
        position = (
            text_position_t.SUBSCRIPT if marker == "_" else text_position_t.SUPERSCRIPT
        )
        _append(segments, token, position)
    _append(segments, "".join(plain), text_position_t.BASELINE)
    return tuple(segments)


def _marked_token(text: str, start: int) -> tuple[str, int] | None:
    if start >= len(text):
        return None
    if text[start] == "{":
        stop = text.find("}", start + 1)
        if stop < 0 or stop == start + 1:
            return None
        return text[start + 1 : stop], stop + 1
    stop = start
    while stop < len(text) and (text[stop].isalnum() or text[stop] in "()"):
        stop += 1
    return None if stop == start else (text[start:stop], stop)


def _append(
    segments: list[text_segment_t], text: str, position: text_position_t
) -> None:
    if not text:
        return
    text = text.translate(_RESTORED)
    if segments and segments[-1].position is position:
        previous = segments.pop()
        segments.append(text_segment_t(previous.text + text, position))
    else:
        segments.append(text_segment_t(text, position))
