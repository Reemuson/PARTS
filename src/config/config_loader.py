"""Load schema-v1 jobs into the immutable production model."""

import json
from pathlib import Path
from typing import Any

from src.config.contract_checks import strictness_t
from src.config.models import decode_schema_v1, job_t
from src.core.errors import config_error_t, io_error_t


def load_job_config(
    path: str | Path, *, strictness: strictness_t = strictness_t.STRICT
) -> job_t:
    """Read, validate, and decode one job without adapting it to another model."""
    try:
        with Path(path).open("r", encoding="utf-8") as source:
            data: Any = json.load(source)
    except OSError as error:
        raise io_error_t("Failed to open config file", detail=str(error)) from error
    except json.JSONDecodeError as error:
        raise config_error_t(
            "Invalid JSON in config file", detail=str(error)
        ) from error
    return decode_schema_v1(data, strictness=strictness)
