"""Thread designations and basic geometry (docs/mechanical-fasteners.md §5.1).

A designation (``M4``, ``M4x0.5``) is parsed once at the configuration
boundary. Nominal designation and physical geometry are separate records: for
ISO metric threads the major diameter equals the nominal size, which is not
true of other families (pipe threads), so geometry is always looked up.

Sources (corroborated, docs/data-validation.md "Mechanical fasteners"):
ISO 261 coarse and first-choice fine pitches; ISO 68-1 basic minor diameter
D1 = D - 1.0825 P (5/8 H, H = 0.866025 P).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class thread_family_t(Enum):
    ISO_METRIC = "iso_metric"


class thread_series_t(Enum):
    COARSE = "coarse"
    FINE = "fine"


# ISO 261, M3–M6 only (WP-05b scope). Fine: first-choice fine pitch.
_ISO_METRIC_COARSE: dict[Decimal, Decimal] = {
    Decimal("3"): Decimal("0.5"),
    Decimal("4"): Decimal("0.7"),
    Decimal("5"): Decimal("0.8"),
    Decimal("6"): Decimal("1"),
}
_ISO_METRIC_FINE: dict[Decimal, tuple[Decimal, ...]] = {
    Decimal("3"): (Decimal("0.35"),),
    Decimal("4"): (Decimal("0.5"),),
    Decimal("5"): (Decimal("0.5"),),
    Decimal("6"): (Decimal("0.75"),),
}
_BASIC_MINOR_FACTOR = Decimal("1.0825")
_METRIC = re.compile(
    r"^M(?P<size>\d+(?:\.\d+)?)(?:\s*[x×]\s*(?P<pitch>\d+(?:\.\d+)?))?$"
)


@dataclass(frozen=True, slots=True)
class thread_designation_t:
    family: thread_family_t
    nominal_size: Decimal
    pitch_mm: Decimal
    series: thread_series_t

    @property
    def text(self) -> str:
        """ISO designation: coarse pitch is implied, fine pitch is written."""
        size = _plain(self.nominal_size)
        if self.series is thread_series_t.COARSE:
            return f"M{size}"
        return f"M{size}×{_plain(self.pitch_mm)}"

    @property
    def pitch_text(self) -> str:
        return f"P {_plain(self.pitch_mm)} mm"


@dataclass(frozen=True, slots=True)
class thread_geometry_t:
    major_diameter_mm: float
    pitch_mm: float
    minor_diameter_mm: float


def parse_thread(text: str) -> thread_designation_t:
    """Parse an ISO metric designation registered for M3–M6."""
    match = _METRIC.match(text.strip())
    if match is None:
        raise ValueError(
            f"unsupported thread designation {text!r}; "
            "use ISO metric, e.g. M4 or M4x0.5"
        )
    size = Decimal(match["size"]).normalize()
    coarse = _ISO_METRIC_COARSE.get(size)
    if coarse is None:
        supported = ", ".join(f"M{_plain(item)}" for item in _ISO_METRIC_COARSE)
        raise ValueError(f"thread size M{_plain(size)} is not supported ({supported})")
    pitch = coarse if match["pitch"] is None else Decimal(match["pitch"]).normalize()
    if pitch == coarse:
        series = thread_series_t.COARSE
    elif pitch in _ISO_METRIC_FINE[size]:
        series = thread_series_t.FINE
    else:
        registered = ", ".join(
            _plain(item) for item in (coarse, *_ISO_METRIC_FINE[size])
        )
        raise ValueError(
            f"pitch {_plain(pitch)} mm is not registered for M{_plain(size)} "
            f"(ISO 261: {registered} mm)"
        )
    return thread_designation_t(thread_family_t.ISO_METRIC, size, pitch, series)


def thread_geometry(designation: thread_designation_t) -> thread_geometry_t:
    major = designation.nominal_size
    minor = major - _BASIC_MINOR_FACTOR * designation.pitch_mm
    return thread_geometry_t(float(major), float(designation.pitch_mm), float(minor))


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f")
