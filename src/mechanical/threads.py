"""Thread designations and basic geometry (docs/mechanical-fasteners.md §5.1, §17).

A designation (``M4``, ``M4x0.5``, ``1/4-20 UNC``) is parsed once at the
configuration boundary into one typed record. Nominal identity, physical
major diameter, pitch and threads per inch are separate values: ``#6`` is a
size name whose basic major diameter is 0.1380 in, and a pitch is never
inferred from a diameter or the reverse.

Millimetres are the canonical unit. Inch quantities convert exactly
(1 in = 25.4 mm) and are held as ``Fraction`` so that 13 TPI (pitch
25.4/13 mm) is not rounded during identity resolution; floats appear only in
the drawing geometry.

Families and their sources (docs/data-validation.md "Mechanical fasteners"):

- ISO metric: ISO 261 coarse and listed fine pitches, M2-M12; ISO 724 basic
  profile. Internal D1 = D - 1.082532 P; external design-profile root
  d3 = d - 1.226869 P.
- Unified inch (UNC, UNF): ASME B1.1-2003 (R2008) Table 1 standard series,
  #0-#12 and 1/4-1/2 in; Table 5 thread-form data. The series (UNC, UNF) and
  the thread form are separate: UNC and UNF use the UN basic profile, whose
  basic minor diameter, internal and external, is D - 1.082532 P
  (5H/8 each side, before any allowance or tolerance). The UNR external design
  profile (rounded root, d3 = d - 1.190785 P) is a different thread form,
  never resolved from a UNC or UNF designation; it applies only to a thread
  stated as UNRC or UNRF, and only to external threads.

Minor diameters are reference geometry for illustration, never measured or
toleranced manufacturing dimensions. Internal and external values are held
separately and selected by thread role; the metric values differ (ISO 724
design profile), the UN basic values coincide. Further families (UNEF, UNS,
BSW, BSF, BA, BSP, NPT) extend ``thread_family_t`` and ``thread_series_t``
with their own catalogue and are rejected until registered.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from fractions import Fraction

from src.mechanical.sources import dimensional_source_t

MM_PER_INCH = Fraction(254, 10)  # exact by definition


class thread_family_t(Enum):
    ISO_METRIC = "iso_metric"
    UNIFIED = "unified"

    @property
    def title(self) -> str:
        return "ISO metric" if self is thread_family_t.ISO_METRIC else "Unified inch"


class thread_role_t(Enum):
    EXTERNAL = "external"
    INTERNAL = "internal"


class thread_series_t(Enum):
    """Graded-pitch series. Unified coarse and fine are UNC and UNF."""

    COARSE = "coarse"
    FINE = "fine"


class thread_form_t(Enum):
    """Thread form, separate from the series: UNC and UNF are series of the
    UN basic form; UNRC and UNRF are the same series with the UNR external
    design profile (rounded root), which only an external thread can have."""

    UN = "UN"
    UNR = "UNR"


class thread_class_t(Enum):
    """Unified tolerance classes (ASME B1.1): A external, B internal.

    A product standard can supply the effective class when omitted. No
    toleranced geometry is derived from the class.
    """

    C1A = "1A"
    C2A = "2A"
    C3A = "3A"
    C1B = "1B"
    C2B = "2B"
    C3B = "3B"

    @property
    def role(self) -> thread_role_t:
        if self.value.endswith("A"):
            return thread_role_t.EXTERNAL
        return thread_role_t.INTERNAL


@dataclass(frozen=True, slots=True)
class nominal_size_t:
    """A nominal size identity: ``M6``, ``#6`` or ``1/4``.

    ``major_diameter_mm`` is the basic major diameter in millimetres, exact
    (Unified: 25.4 × the tabulated basic inch value). For ISO metric it equals
    the nominal size; for other families it is looked up, never parsed.
    """

    family: thread_family_t
    name: str
    major_diameter_mm: Decimal

    @property
    def text(self) -> str:
        """Display name: ``M6``, ``#6``, ``1/4″``."""
        if self.family is thread_family_t.UNIFIED and not self.numbered:
            return f"{self.name}″"
        return self.name

    @property
    def numbered(self) -> bool:
        return self.name.startswith("#")

    @property
    def imperial(self) -> bool:
        return self.family is thread_family_t.UNIFIED


@dataclass(frozen=True, slots=True)
class thread_designation_t:
    """One authoritative thread identity.

    ``pitch_mm`` is exact; ``tpi`` is the stated threads per inch (Unified
    only). ``thread_class`` is a supplied or standard-resolved Unified class,
    else ``None``.
    """

    size: nominal_size_t
    pitch_mm: Fraction
    series: thread_series_t
    tpi: int | None = None
    thread_class: thread_class_t | None = None
    thread_form: thread_form_t = thread_form_t.UN

    @property
    def family(self) -> thread_family_t:
        return self.size.family

    @property
    def series_symbol(self) -> str | None:
        """``UNC``/``UNF`` (``UNRC``/``UNRF`` for the UNR form); ISO metric
        has no series symbol."""
        if self.family is thread_family_t.ISO_METRIC:
            return None
        letter = "C" if self.series is thread_series_t.COARSE else "F"
        return f"UN{'R' if self.thread_form is thread_form_t.UNR else ''}{letter}"

    @property
    def text(self) -> str:
        """Full designation: ``M4``, ``M4×0.5``, ``1/4-20 UNC``, ``… UNC-2A``."""
        if self.family is thread_family_t.UNIFIED:
            designation = f"{self.identity_text} {self.series_symbol}"
            if self.thread_class is not None:
                designation += f"-{self.thread_class.value}"
            return designation
        if self.series is thread_series_t.COARSE:
            return self.size.name
        return f"{self.size.name}×{_plain(_decimal(self.pitch_mm))}"

    @property
    def pitch_text(self) -> str:
        """Pitch line: ``P = 0.7 mm``; for Unified the series (and class),
        since the TPI is already in the identity."""
        if self.family is thread_family_t.UNIFIED:
            assert self.series_symbol is not None
            if self.thread_class is None:
                return self.series_symbol
            return f"{self.series_symbol}-{self.thread_class.value}"
        return f"P = {_plain(_decimal(self.pitch_mm))} mm"

    @property
    def identity_text(self) -> str:
        """Size and pitch: ``M5``, ``M5 × 0.5``, ``#6-32``, ``1/4-20``."""
        if self.family is thread_family_t.UNIFIED:
            return f"{self.size.name}-{self.tpi}"
        if self.series is thread_series_t.COARSE:
            return self.size.name
        return f"{self.size.name} × {_plain(_decimal(self.pitch_mm))}"


@dataclass(frozen=True, slots=True)
class thread_geometry_t:
    """Reference geometry. Select the minor diameter by thread role."""

    major_diameter_mm: float
    pitch_mm: float
    internal_minor_diameter_mm: float  # D1, basic (nut, tapped hole)
    external_minor_diameter_mm: float  # d3, design profile (screw, stud)
    source: dimensional_source_t
    internal_basis: str
    external_basis: str

    def minor_diameter_mm(self, role: thread_role_t) -> float:
        if role is thread_role_t.INTERNAL:
            return self.internal_minor_diameter_mm
        return self.external_minor_diameter_mm


# --- ISO metric (ISO 261, ISO 724) -----------------------------------------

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


def metric_size(size: Decimal) -> nominal_size_t:
    """The registered ISO metric nominal size ``M<size>``."""
    size = size.normalize()
    return nominal_size_t(thread_family_t.ISO_METRIC, f"M{_plain(size)}", size)


# --- Unified inch (ASME B1.1) -----------------------------------------------

# ASME B1.1-2003 (R2008) Table 1: name -> (basic major diameter in, UNC TPI,
# UNF TPI). None: the size has no thread in that series (#0 is fine only).
# #1, #3 and #12 are secondary sizes; #7, #9 and #11 are not defined.
_UNIFIED: dict[str, tuple[Decimal, int | None, int | None]] = {
    "#0": (Decimal("0.0600"), None, 80),
    "#1": (Decimal("0.0730"), 64, 72),
    "#2": (Decimal("0.0860"), 56, 64),
    "#3": (Decimal("0.0990"), 48, 56),
    "#4": (Decimal("0.1120"), 40, 48),
    "#5": (Decimal("0.1250"), 40, 44),
    "#6": (Decimal("0.1380"), 32, 40),
    "#8": (Decimal("0.1640"), 32, 36),
    "#10": (Decimal("0.1900"), 24, 32),
    "#12": (Decimal("0.2160"), 24, 28),
    "1/4": (Decimal("0.2500"), 20, 28),
    "5/16": (Decimal("0.3125"), 18, 24),
    "3/8": (Decimal("0.3750"), 16, 24),
    "7/16": (Decimal("0.4375"), 14, 20),
    "1/2": (Decimal("0.5000"), 13, 20),
}
UNIFIED_SECONDARY_SIZES = frozenset({"#1", "#3", "#12"})
# ASME B1.1 UN basic profile: the basic minor diameter of an internal and of an
# external thread is D - 2 (5H/8) = D - 1.082532 P (H = 0.866025 P); Table 5
# tabulates 2hn = 1.08253175 P. The UNR external design profile (para 10.1,
# d3 = d - 2hs, 2hs = 1.19078493 P in B1.1-2003) is a separate thread form,
# selected only by an explicit UNRC or UNRF designation, never by UNC or UNF.
# B1.1-2024 states 2hs = 1.22686932 P; that edition was not read (§18.1).
_UN_BASIC_FACTOR = Fraction("1.08253175")
_UNR_EXTERNAL_FACTOR = Fraction("1.19078493")
UNIFIED_THREAD_SOURCE = dimensional_source_t(
    "asme-b1.1-2003-unified-thread",
    "ASME B1.1-2003 (R2008) Table 1 standard series UNC/UNF and Table 5 UN "
    "basic thread form (minor diameter D - 1.08253175 P, internal and "
    "external), corroborated by flangeboltchart.com and machiningdoctor.com "
    "basic tables.",
    "Basic reference geometry before allowance and tolerance, not a measured "
    "or toleranced dimension, and not a claim about actual manufactured "
    "dimensions or class; the 2003 edition seen is superseded. ASME "
    "B1.1:2019 and B1.1:2024 are listed by resellers; B1.1:2024 verification "
    "is outstanding (primary text not obtained). The UNR external constant "
    "1.19078493 P is the 2003 value; the 2024 change list states 1.22686932 "
    "P. No owner-held copy.",
)
_SIZE_FORM = r"#\d+|\d+\s+\d+/\d+|\d+/\d+|\d*\.\d+|\d+"
_UNIFIED_THREAD = re.compile(
    rf"^(?P<size>{_SIZE_FORM})\s*(?:in|″|\")?\s*-\s*(?P<tpi>\d+)"
    r"(?:\s*(?P<series>[A-Z]+))?(?:\s*-\s*(?P<cls>\w+))?$"
)
_NUMBERED_WITH_UNIT = re.compile(r"^#\d+\s*(?:in|″|\")")
_INCH_SIZE = re.compile(rf"^(?P<size>{_SIZE_FORM})\s*(?P<unit>in|″|\")?$")
_UNREGISTERED_SERIES = {
    "UNEF": "UNEF (extra fine)",
    "UNS": "UNS (special)",
    "UN": "constant-pitch UN",
    "UNR": "constant-pitch UNR",
}


def unified_size(name: str) -> nominal_size_t:
    major_in, _, _ = _UNIFIED[name]
    return nominal_size_t(
        thread_family_t.UNIFIED,
        name,
        (major_in * Decimal("25.4")).normalize(),
    )


def unified_sizes() -> tuple[nominal_size_t, ...]:
    return tuple(unified_size(name) for name in _UNIFIED)


def unified_pitches(size: nominal_size_t) -> dict[thread_series_t, int]:
    """The UNC and UNF TPI that ASME B1.1 Table 1 defines for ``size``."""
    _, coarse, fine = _UNIFIED[size.name]
    pitches: dict[thread_series_t, int] = {}
    if coarse is not None:
        pitches[thread_series_t.COARSE] = coarse
    if fine is not None:
        pitches[thread_series_t.FINE] = fine
    return pitches


# --- Parsing ----------------------------------------------------------------


def parse_thread(text: str) -> thread_designation_t:
    """Parse ISO metric (``M4``, ``M4x0.5``) or Unified (``1/4-20 UNC``)."""
    stripped = text.strip()
    if stripped.upper().startswith("M"):
        return _parse_metric(stripped)
    match = _UNIFIED_THREAD.match(stripped)
    if match is None:
        raise ValueError(
            f"unsupported thread designation {text!r}; use ISO metric (M4, "
            "M4x0.5) or Unified inch (#6-32 UNC, 1/4-28 UNF)"
        )
    if match["size"].startswith("#") and _NUMBERED_WITH_UNIT.match(stripped):
        raise ValueError(
            f"numbered size {match['size']} takes no inch unit; "
            f"write {match['size']}-{match['tpi']}"
        )
    return _parse_unified(stripped, match)


def parse_nominal_size(text: str) -> nominal_size_t:
    """The nominal size of a compatible fastener (washer): ``M6``, ``1/4 in``,
    ``#10``. A washer has no thread, so a pitch or TPI is rejected."""
    stripped = text.strip()
    if stripped.upper().startswith("M"):
        match = _METRIC.match(stripped)
        if match is None:
            raise ValueError(
                f"unsupported nominal size {text!r}; use a metric size (M6) or an "
                "inch size (1/4 in, #10)"
            )
        if match["pitch"] is not None:
            raise ValueError(
                f"{text!r} includes a thread pitch; a washer has no thread, "
                "so give the nominal size alone, e.g. M6"
            )
        size = Decimal(match["size"]).normalize()
        if size not in _ISO_METRIC_COARSE:
            supported = ", ".join(f"M{_plain(item)}" for item in _ISO_METRIC_COARSE)
            raise ValueError(
                f"nominal size M{_plain(size)} is not supported ({supported})"
            )
        return metric_size(size)
    if _UNIFIED_THREAD.match(stripped):
        raise ValueError(
            f"{text!r} includes threads per inch; a washer has no thread, so "
            "give the nominal size alone, e.g. 1/4 in or #10"
        )
    match = _INCH_SIZE.match(stripped)
    if match is None:
        raise ValueError(
            f"unsupported nominal size {text!r}; use a metric size (M6) or an "
            "inch size (1/4 in, #10)"
        )
    raw = match["size"]
    if raw.startswith("#") and match["unit"] is not None:
        raise ValueError(f"numbered size {raw} takes no inch unit; write {raw}")
    if not raw.startswith("#") and match["unit"] is None:
        raise ValueError(
            f"nominal size {text!r} has no unit; write {raw} in for inches, "
            "#<n> for a numbered size or M<n> for metric"
        )
    return _unified_size(raw, text)


def _parse_metric(text: str) -> thread_designation_t:
    match = _METRIC.match(text)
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
    return thread_designation_t(metric_size(size), Fraction(pitch), series)


def _parse_unified(text: str, match: re.Match[str]) -> thread_designation_t:
    size = _unified_size(match["size"], text)
    tpi = int(match["tpi"])
    pitches = unified_pitches(size)
    defined = ", ".join(
        f"{size.name}-{count} {'UNC' if series is thread_series_t.COARSE else 'UNF'}"
        for series, count in pitches.items()
    )
    symbol = match["series"]
    if symbol is None:
        raise ValueError(
            f"thread {text!r} has no series; state UNC or UNF explicitly "
            f"(ASME B1.1 defines {defined})"
        )
    if symbol in _UNREGISTERED_SERIES:
        raise ValueError(
            f"{_UNREGISTERED_SERIES[symbol]} threads are not supported yet; "
            "UNC and UNF are registered"
        )
    series_by_symbol = {
        "UNC": (thread_series_t.COARSE, thread_form_t.UN),
        "UNF": (thread_series_t.FINE, thread_form_t.UN),
        "UNRC": (thread_series_t.COARSE, thread_form_t.UNR),
        "UNRF": (thread_series_t.FINE, thread_form_t.UNR),
    }
    if symbol not in series_by_symbol:
        raise ValueError(
            f"unknown thread series {symbol!r}; use UNC or UNF (UNRC or UNRF "
            "for the UNR external form)"
        )
    series, form = series_by_symbol[symbol]
    expected = pitches.get(series)
    if expected is None:
        raise ValueError(
            f"ASME B1.1 defines no {symbol} thread for {size.name}; it defines "
            f"{defined}"
        )
    if tpi != expected:
        match_series = [item for item, count in pitches.items() if count == tpi]
        other = ""
        if match_series:
            symbol_of = "UNC" if match_series[0] is thread_series_t.COARSE else "UNF"
            other = f"; {size.name}-{tpi} is {symbol_of}"
        raise ValueError(
            f"{size.name} {symbol} is {expected} threads per inch, not {tpi}"
            f"{other} (ASME B1.1 defines {defined})"
        )
    thread_class = None
    if match["cls"] is not None:
        try:
            thread_class = thread_class_t(match["cls"])
        except ValueError:
            raise ValueError(
                f"unknown Unified thread class {match['cls']!r}; use 1A, 2A or 3A "
                "for external and 1B, 2B or 3B for internal threads"
            ) from None
    return thread_designation_t(
        size,
        MM_PER_INCH / tpi,
        series,
        tpi=tpi,
        thread_class=thread_class,
        thread_form=form,
    )


def _unified_size(raw: str, text: str) -> nominal_size_t:
    """Map a size form to the one registered name; never round."""
    raw = " ".join(raw.split())
    names = ", ".join(_UNIFIED)
    if raw.startswith("#"):
        if raw in _UNIFIED:
            return unified_size(raw)
        raise ValueError(
            f"numbered size {raw} is not defined in ASME B1.1 UNC/UNF "
            f"(registered: {names})"
        )
    if re.fullmatch(r"\d+", raw) and int(raw) <= 12:
        hint = ""
        if f"#{raw}" in _UNIFIED and text.strip().split("-")[0].strip() == raw:
            hint = f"; for numbered size {raw} write #{raw}"
        raise ValueError(
            f"size {raw!r} in {text!r} reads as {raw} inch, which is not registered"
            f"{hint}"
        )
    if "/" in raw:
        whole, _, fraction = raw.rpartition(" ")
        numerator, denominator = (int(item) for item in fraction.split("/"))
        if denominator == 0:
            raise ValueError(f"size {raw!r} has a zero denominator")
        if whole and (int(whole) == 0 or not 0 < numerator < denominator):
            raise ValueError(f"size {raw!r} is not a proper mixed fraction")
        value = Fraction(numerator, denominator) + int(whole or 0)
        if Fraction(numerator, denominator).denominator != denominator:
            raise ValueError(f"size {raw!r} is not in lowest terms; write {value} in")
    else:
        value = Fraction(Decimal(raw))
    for name, (major_in, _, _) in _UNIFIED.items():
        if not name.startswith("#") and Fraction(major_in) == value:
            return unified_size(name)
    raise ValueError(
        f"inch size {raw} is not a registered UNC/UNF size (registered: {names})"
    )


# --- Geometry ---------------------------------------------------------------


def thread_geometry(designation: thread_designation_t) -> thread_geometry_t:
    if designation.family is thread_family_t.UNIFIED:
        major_f = Fraction(designation.size.major_diameter_mm)
        pitch_f = designation.pitch_mm
        unr = designation.thread_form is thread_form_t.UNR
        external = _UNR_EXTERNAL_FACTOR if unr else _UN_BASIC_FACTOR
        return thread_geometry_t(
            float(major_f),
            float(pitch_f),
            float(major_f - _UN_BASIC_FACTOR * pitch_f),
            float(major_f - external * pitch_f),
            UNIFIED_THREAD_SOURCE,
            "ASME B1.1 UN basic internal minor diameter D1 = D - 1.082532 P",
            "ASME B1.1 UNR external design profile minor diameter "
            "d3 = d - 1.190785 P (effective UNRC/UNRF form)"
            if unr
            else "ASME B1.1 UN basic external minor diameter d1 = d - 1.082532 P "
            "(UN basic profile, not the UNR design profile)",
        )
    major = designation.size.major_diameter_mm
    pitch = _decimal(designation.pitch_mm)
    return thread_geometry_t(
        float(major),
        float(pitch),
        float(major - _INTERNAL_MINOR_FACTOR * pitch),
        float(major - _EXTERNAL_MINOR_FACTOR * pitch),
        THREAD_SOURCE,
        "ISO 724 basic internal minor diameter D1 = D - 1.082532 P",
        "ISO 724 design-profile d3 = d - 1.226869 P",
    )


def _decimal(value: Fraction) -> Decimal:
    """Exact Decimal of a terminating fraction (metric pitches)."""
    return Decimal(value.numerator) / Decimal(value.denominator)


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f")
