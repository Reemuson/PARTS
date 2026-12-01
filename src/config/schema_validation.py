"""Schema-v1 validation boundary for raw JSON jobs."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from src.core.errors import config_error_t


SCHEMA_PATH = (
    Path(__file__).resolve().parents[2] / "schema" / "parts-job-v1.schema.json"
)


def validate_schema_v1(data: Any) -> None:
    """Raise the first schema error; the fail-first path used by the CLI."""
    errors = _sorted_errors(data)
    if errors:
        raise _config_error(errors[0])


def collect_schema_issues(data: Any) -> tuple[schema_issue_t, ...]:
    """Return one issue per independent failing part of ``data``.

    Errors under ``labels[N]`` are grouped by label and each group reports the
    same error the fail-first path would report for that label alone. All
    other errors are job-wide and are grouped together the same way. The
    first issue the fail-first path would raise is always among the result.
    """
    errors = _sorted_errors(data)
    groups: dict[int | None, list[Any]] = {}
    for error in errors:
        groups.setdefault(_label_index(error), []).append(error)
    issues = []
    for index, group in groups.items():
        failure = _config_error(group[0])
        issues.append(schema_issue_t(index, failure.message, failure.detail or ""))
    return tuple(issues)


@dataclass(frozen=True, slots=True)
class schema_issue_t:
    """One schema failure: its label index (``None`` if job-wide) and text."""

    label_index: int | None
    message: str
    detail: str


def _sorted_errors(data: Any) -> list[Any]:
    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise config_error_t("Unable to load schema-v1", detail=str(exc))

    validator = Draft202012Validator(schema)
    return sorted(validator.iter_errors(data), key=_error_sort_key)


def _config_error(first: Any) -> config_error_t:
    error = _deepest_error(first)
    path = _format_error_path(error.absolute_path)
    if error.validator == "additionalProperties":
        match = re.search(r"\('([^']+)' was unexpected", error.message)
        if match:
            path = f"{path}.{match.group(1)}" if path else match.group(1)
    detail = f"{path}: {error.message}" if path else error.message
    return config_error_t("Invalid schema-v1 configuration", detail=detail)


def _label_index(error: Any) -> int | None:
    path = list(error.absolute_path)
    if len(path) >= 2 and path[0] == "labels" and isinstance(path[1], int):
        return path[1]
    return None


def _error_sort_key(error: Any) -> tuple[str, str]:
    path = _format_error_path(error.absolute_path)
    return path, error.message


def _deepest_error(error: Any) -> Any:
    candidates = [error]
    for child in error.context:
        candidates.append(_deepest_error(child))
    return sorted(
        candidates,
        key=lambda candidate: (
            _validator_priority(candidate.validator),
            -len(candidate.absolute_path),
            _error_sort_key(candidate),
        ),
    )[0]


def _validator_priority(validator: str) -> int:
    return {
        "additionalProperties": 0,
        "minLength": 1,
        "pattern": 1,
        "type": 2,
        "required": 3,
        "const": 4,
    }.get(validator, 2)


def _format_error_path(path: Any) -> str:
    result = ""
    for part in path:
        if isinstance(part, int):
            result += f"[{part}]"
        else:
            result += "." if result else ""
            result += str(part)
    return result
