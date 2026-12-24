"""Structured diagnostics for job validation and planning.

A diagnostic is one reportable finding: a stable ``code``, a severity, the
pipeline ``stage`` that found it, an optional field ``path`` and
``label_index``, and a human-readable ``message``. The CLI keeps raising the
first ``parts_error_t``; diagnostics are the collect-all view of the same
checks and reuse their wording.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from src.core.errors import config_error_t, parts_error_t

SEVERITY_ERROR = "error"
SEVERITY_WARNING = "warning"
SEVERITY_INFO = "info"

STAGE_SCHEMA = "schema"
STAGE_DECODE = "decode"
STAGE_PREFLIGHT = "preflight"

# Stable diagnostic codes. Codes are never renumbered or reused.
E_SCHEMA_INVALID = "E_SCHEMA_INVALID"
E_VALUE_INVALID = "E_VALUE_INVALID"
E_SEMANTIC_INVALID = "E_SEMANTIC_INVALID"
E_FASTENER_SPEC_INVALID = "E_FASTENER_SPEC_INVALID"
E_FAMILY_UNSUPPORTED = "E_FAMILY_UNSUPPORTED"
E_LAYOUT_UNSUPPORTED = "E_LAYOUT_UNSUPPORTED"
E_JOB_EMPTY = "E_JOB_EMPTY"
E_LABEL_CONTENT_INVALID = "E_LABEL_CONTENT_INVALID"
E_INVALID = "E_INVALID"
E_FIELD_NOT_APPLICABLE = "E_FIELD_NOT_APPLICABLE"
E_PACKAGE_INCOMPATIBLE = "E_PACKAGE_INCOMPATIBLE"
E_PINOUT_ROLE_UNKNOWN = "E_PINOUT_ROLE_UNKNOWN"
E_TUBE_BASE_INVALID = "E_TUBE_BASE_INVALID"
E_TUBE_PINOUT_INVALID = "E_TUBE_PINOUT_INVALID"
E_TUBE_SPEC_INVALID = "E_TUBE_SPEC_INVALID"
E_ILLUSTRATION_UNFIT = "E_ILLUSTRATION_UNFIT"
W_PACKAGE_TEXT_ONLY = "W_PACKAGE_TEXT_ONLY"
W_TEXT_REDUCED = "W_TEXT_REDUCED"
W_FIELD_NOT_PRINTED = "W_FIELD_NOT_PRINTED"
# Compatibility-mode forms of the strict errors above.
W_VALUE_CONSTRAINT = "W_VALUE_CONSTRAINT"
W_FIELD_NOT_APPLICABLE = "W_FIELD_NOT_APPLICABLE"
W_PACKAGE_INCOMPATIBLE = "W_PACKAGE_INCOMPATIBLE"
W_PINOUT_ROLE_UNKNOWN = "W_PINOUT_ROLE_UNKNOWN"
W_ILLUSTRATION_TEXT_ONLY = "W_ILLUSTRATION_TEXT_ONLY"
I_ILLUSTRATION_RESOLVED = "I_ILLUSTRATION_RESOLVED"
I_PINS_OMITTED = "I_PINS_OMITTED"
I_DETAIL_NOT_PRINTED = "I_DETAIL_NOT_PRINTED"

ERROR_CODES = (
    E_SCHEMA_INVALID,
    E_VALUE_INVALID,
    E_SEMANTIC_INVALID,
    E_FASTENER_SPEC_INVALID,
    E_FAMILY_UNSUPPORTED,
    E_LAYOUT_UNSUPPORTED,
    E_JOB_EMPTY,
    E_LABEL_CONTENT_INVALID,
    E_INVALID,
    E_TUBE_BASE_INVALID,
    E_TUBE_PINOUT_INVALID,
    E_TUBE_SPEC_INVALID,
    E_ILLUSTRATION_UNFIT,
    E_FIELD_NOT_APPLICABLE,
    E_PACKAGE_INCOMPATIBLE,
    E_PINOUT_ROLE_UNKNOWN,
)
WARNING_CODES = (
    W_PACKAGE_TEXT_ONLY,
    W_TEXT_REDUCED,
    W_FIELD_NOT_PRINTED,
    W_VALUE_CONSTRAINT,
    W_FIELD_NOT_APPLICABLE,
    W_PACKAGE_INCOMPATIBLE,
    W_PINOUT_ROLE_UNKNOWN,
    W_ILLUSTRATION_TEXT_ONLY,
)
INFO_CODES = (I_ILLUSTRATION_RESOLVED, I_PINS_OMITTED, I_DETAIL_NOT_PRINTED)

_CODE_BY_TITLE = {
    "Unsupported component family": E_FAMILY_UNSUPPORTED,
    "Unsupported paper layout": E_LAYOUT_UNSUPPORTED,
    "Invalid fastener specification": E_FASTENER_SPEC_INVALID,
    "Invalid schema-v1 semantic data": E_SEMANTIC_INVALID,
    "Invalid job content": E_LABEL_CONTENT_INVALID,
    "Invalid vacuum tube base": E_TUBE_BASE_INVALID,
    "Invalid vacuum tube pinout": E_TUBE_PINOUT_INVALID,
    "Invalid vacuum tube specification": E_TUBE_SPEC_INVALID,
    "Illustration does not fit": E_ILLUSTRATION_UNFIT,
    "Field does not apply": E_FIELD_NOT_APPLICABLE,
    "Unsuitable package": E_PACKAGE_INCOMPATIBLE,
    "Unknown terminal role": E_PINOUT_ROLE_UNKNOWN,
}

_PATH_RE = re.compile(
    r"^(?P<path>[A-Za-z_$][\w$]*(?:\[\d+\]|\.[\w$]+)*): (?P<rest>.*)$", re.DOTALL
)
_LABEL_RE = re.compile(r"^labels\[(\d+)\]")


@dataclass(frozen=True, slots=True)
class diagnostic_t:
    """One validation or planning finding.

    ``label_index`` is ``None`` for job-wide findings. ``path`` is a field
    path such as ``labels[3].spec.resistance`` when the engine reported one.
    ``message`` is the human-readable text without the path prefix.
    """

    code: str
    severity: str
    stage: str
    message: str
    path: str | None = None
    label_index: int | None = None

    @property
    def is_error(self) -> bool:
        return self.severity == SEVERITY_ERROR

    @property
    def legacy_text(self) -> str:
        """The single-line form used in plan warnings and CLI output."""
        if self.path:
            return f"{self.code} {self.path}: {self.message}"
        return f"{self.code} {self.message}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "severity": self.severity,
            "stage": self.stage,
            "message": self.message,
            "path": self.path,
            "label_index": self.label_index,
        }


@dataclass(frozen=True, slots=True)
class validation_report_t:
    """All diagnostics found by one validation run, in discovery order."""

    diagnostics: tuple[diagnostic_t, ...] = ()

    @property
    def errors(self) -> tuple[diagnostic_t, ...]:
        return tuple(item for item in self.diagnostics if item.is_error)

    @property
    def warnings(self) -> tuple[diagnostic_t, ...]:
        return tuple(
            item for item in self.diagnostics if item.severity == SEVERITY_WARNING
        )

    @property
    def infos(self) -> tuple[diagnostic_t, ...]:
        """Choices the engine reports, such as a resolved illustration."""
        return tuple(
            item for item in self.diagnostics if item.severity == SEVERITY_INFO
        )

    @property
    def ok(self) -> bool:
        return not any(item.is_error for item in self.diagnostics)

    @property
    def job_errors(self) -> tuple[diagnostic_t, ...]:
        """Errors that are not attributable to one label."""
        return tuple(item for item in self.errors if item.label_index is None)

    @property
    def label_errors(self) -> Mapping[int, tuple[diagnostic_t, ...]]:
        """Errors grouped by label index; labels fail independently."""
        grouped: dict[int, list[diagnostic_t]] = {}
        for item in self.errors:
            if item.label_index is not None:
                grouped.setdefault(item.label_index, []).append(item)
        return {index: tuple(items) for index, items in sorted(grouped.items())}

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }


class validation_error_t(config_error_t):
    """Raised when a job or label has errors, with the full report.

    ``report`` holds every diagnostic found; ``message``/``detail`` carry the
    first error so existing handlers behave as for the fail-first path.
    """

    def __init__(self, report: validation_report_t) -> None:
        first = report.errors[0] if report.errors else None
        super().__init__(
            "Invalid job" if first is None else _title_for(first),
            detail=None if first is None else _legacy_detail(first),
        )
        self.report = report

    def __reduce__(self) -> tuple[Any, ...]:
        return (type(self), (self.report,))


def _title_for(item: diagnostic_t) -> str:
    if item.code == E_JOB_EMPTY:
        return "Invalid job"
    return {v: k for k, v in _CODE_BY_TITLE.items()}.get(
        item.code, "Invalid schema-v1 configuration"
    )


def _legacy_detail(item: diagnostic_t) -> str:
    return f"{item.path}: {item.message}" if item.path else item.message


def error_title(code: str) -> str:
    """The ``config_error_t`` title that maps back to ``code``."""
    return next(title for title, item in _CODE_BY_TITLE.items() if item == code)


def label_index_of(path: str | None) -> int | None:
    match = _LABEL_RE.match(path or "")
    return int(match.group(1)) if match else None


def diagnostic_from_error(
    error: parts_error_t,
    *,
    stage: str,
    label_index: int | None = None,
) -> diagnostic_t:
    """Convert a raised ``parts_error_t`` into an error diagnostic.

    The engine reports a path inside ``detail`` as ``<path>: <text>``; it is
    split out when present. ``label_index`` is the caller's attribution and is
    used when the path does not name a label.
    """
    detail = error.detail or ""
    match = _PATH_RE.match(detail)
    path = match["path"] if match else None
    message = match["rest"] if match else (detail or error.message)
    code = _CODE_BY_TITLE.get(error.message)
    if code is None:
        if error.message == "Invalid schema-v1 configuration":
            code = E_SCHEMA_INVALID if stage == STAGE_SCHEMA else E_VALUE_INVALID
        elif error.message == "Invalid job":
            code = E_JOB_EMPTY if "at least one" in detail else E_INVALID
        else:
            code = E_INVALID
    index = label_index_of(path)
    return diagnostic_t(
        code,
        SEVERITY_ERROR,
        stage,
        message,
        path,
        index if index is not None else label_index,
    )


def shift_label_index(
    items: Iterable[diagnostic_t], index: int
) -> tuple[diagnostic_t, ...]:
    """Re-attribute single-label diagnostics (index 0) to ``index``."""
    shifted = []
    for item in items:
        path = item.path
        if path and _LABEL_RE.match(path):
            path = _LABEL_RE.sub(f"labels[{index}]", path, count=1)
        shifted.append(
            diagnostic_t(
                item.code,
                item.severity,
                item.stage,
                item.message,
                path,
                index if item.label_index is not None else None,
            )
        )
    return tuple(shifted)
