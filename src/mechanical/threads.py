"""Thread designations and basic geometry (docs/mechanical-fasteners.md §5.1).

A designation (``M4``, ``M4x0.5``) is parsed once at the configuration
boundary. Nominal designation and physical geometry are separate records: for
ISO metric threads the major diameter equals the nominal size, which is not
true of other families (pipe threads), so geometry is always looked up.

Sources (corroborated, docs/data-validation.md "Mechanical fasteners"):
ISO 261 coarse and listed fine pitches; ISO 724 basic profile
(H = 0.866025 P). Internal and external threads have different reference minor
diameters, so they are separate values and never interchanged:

- internal basic minor diameter D1 = D - 5/4 H = D - 1.082532 P (nuts);
- external design-profile minor diameter d3 = d - 17/12 H = d - 1.226869 P
  (screws, the root of the design profile before any tolerance or rounding).

Both are reference geometry for illustration, not measured or toleranced
manufacturing dimensions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from src.mechanical.sources import dimensional_source_t


class thread_family_t(Enum):
    ISO_METRIC = "iso_metric"


class thread_role_t(Enum):
    EXTERNAL = "external"
    INTERNAL = "internal"


class thread_series_t(Enum):
    COARSE = "coarse"
    FINE = "fine"


# ISO 261 coarse pitch and listed fine pitches, M2-M12 (series 1 versus
# series 2 status of each fine pitch is not corroborated).
# Fine pitches are thread catalogue entries, independent of whether any
# product standard admits them.
_ISO_METRIC_COARSE: dict[Decimal, Decimal] = {
    Decimal("2"): Decimal("0.4"),
    Decimal("2.5"): Decimal("0.45"),
    Decimal("3"): Decimal("0.5"),
    Decimal("4"): Decimal("0.7"),
    Decimal("5"): Decimal("0.8"),
    Decimal("6"): Decimal("1"),
    Decimal("8"): Decimal("1.25"),
    Decimal("10"): Decimal("1.5"),
    Decimal("12"): Decimal("1.75"),
}
_ISO_METRIC_FINE: dict[Decimal, tuple[Decimal, ...]] = {
    Decimal("2"): (Decimal("0.25"),),
    Decimal("2.5"): (Decimal("0.35"),),
    Decimal("3"): (Decimal("0.35"),),
    Decimal("4"): (Decimal("0.5"),),
    Decimal("5"): (Decimal("0.5"),),
    Decimal("6"): (Decimal("0.75"),),
    Decimal("8"): (Decimal("1"), Decimal("0.75")),
    Decimal("10"): (Decimal("1.25"), Decimal("1"), Decimal("0.75")),
    Decimal("12"): (Decimal("1.5"), Decimal("1.25"), Decimal("1")),
}
# ISO 724: D1 = D - 1.082532 P (internal), d3 = d - 1.226869 P (external).
_INTERNAL_MINOR_FACTOR = Decimal("1.082532")
_EXTERNAL_MINOR_FACTOR = Decimal("1.226869")
THREAD_SOURCE = dimensional_source_t(
    "iso-261-724-metric-thread",
    "ISO 261 coarse and listed fine pitches; ISO 724 basic profile "
    "(D1 = D - 1.082532 P, d3 = d - 1.226869 P).",
    "Reference geometry, not a measured or toleranced manufacturing dimension; "
    "ISO 724 formulae corroborated, no owner-held copy consulted.",
)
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
        return f"P = {_plain(self.pitch_mm)} mm"

    @property
    def identity_text(self) -> str:
        """Size, explicit pitch for fine series, e.g. ``M5 × 0.5``."""
        size = f"M{_plain(self.nominal_size)}"
        if self.series is thread_series_t.COARSE:
            return size
        return f"{size} × {_plain(self.pitch_mm)}"


@dataclass(frozen=True, slots=True)
class thread_geometry_t:
    """Reference geometry. Select the minor diameter by thread role."""

    major_diameter_mm: float
    pitch_mm: float
    internal_minor_diameter_mm: float  # D1, basic (nut, tapped hole)
    external_minor_diameter_mm: float  # d3, design profile (screw, stud)

    def minor_diameter_mm(self, role: thread_role_t) -> float:
        if role is thread_role_t.INTERNAL:
            return self.internal_minor_diameter_mm
        return self.external_minor_diameter_mm


def parse_thread(text: str) -> thread_designation_t:
    """Parse an ISO metric designation registered for M2–M12."""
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


def parse_nominal_size(text: str) -> Decimal:
    """Parse the nominal size of a compatible metric fastener (``M6``).

    A washer has no thread, so no pitch is accepted; the size must be one of
    the registered M2-M12 sizes.
    """
    match = _METRIC.match(text.strip())
    if match is None:
        raise ValueError(f"unsupported nominal size {text!r}; use a metric size, M6")
    if match["pitch"] is not None:
        raise ValueError(
            f"{text!r} includes a thread pitch; a washer has no thread, "
            "so give the nominal size alone, e.g. M6"
        )
    size = Decimal(match["size"]).normalize()
    if size not in _ISO_METRIC_COARSE:
        supported = ", ".join(f"M{_plain(item)}" for item in _ISO_METRIC_COARSE)
        raise ValueError(f"nominal size M{_plain(size)} is not supported ({supported})")
    return size


def thread_geometry(designation: thread_designation_t) -> thread_geometry_t:
    major = designation.nominal_size
    pitch = designation.pitch_mm
    return thread_geometry_t(
        float(major),
        float(pitch),
        float(major - _INTERNAL_MINOR_FACTOR * pitch),
        float(major - _EXTERNAL_MINOR_FACTOR * pitch),
    )


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f")
