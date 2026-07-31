"""Schema-v1 validation boundary for raw JSON jobs."""

import json
import re
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from src.core.errors import config_error_t


SCHEMA_PATH = (
    Path(__file__).resolve().parents[2] / "schema" / "parts-job-v1.schema.json"
)


def validate_schema_v1(data: Any) -> None:
    """Validate one raw schema-v1 job and raise a stable configuration error."""
    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise config_error_t("Unable to load schema-v1", detail=str(exc))

    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=_error_sort_key)
    if not errors:
        return

    error = _deepest_error(errors[0])
    path = _format_error_path(error.absolute_path)
    if error.validator == "additionalProperties":
        match = re.search(r"\('([^']+)' was unexpected", error.message)
        if match:
            path = f"{path}.{match.group(1)}" if path else match.group(1)
    detail = f"{path}: {error.message}" if path else error.message
    raise config_error_t("Invalid schema-v1 configuration", detail=detail)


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
