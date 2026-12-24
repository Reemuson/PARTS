# file: main.py
#!/usr/bin/env python3

"""
@brief	PARTS label generator CLI entry point.
"""

import re
import sys
from datetime import datetime
import os
from pathlib import Path
import tempfile
from typing import List, Optional

from src.config.config_loader import load_job_config
from src.config.contract_checks import strictness_t
from src.core.cli_args import parse_args, print_help_to_stderr, resolve_config_path
from src.core.cli_exit_codes import exit_codes_t
from src.core.cli_output import print_error, print_success
from src.core.cli_result import error_report_t, render_result_t
from src.core.errors import (
    cli_usage_error_t,
    config_error_t,
    io_error_t,
    parts_error_t,
    render_error_t,
)
from src.drawing.replay import render_pdf
from src.planning.preflight import preflight_job
from src.planning.models import job_plan_t


def _slugify_filename(text: str) -> str:
    """
    @brief	Convert an arbitrary title string into a safe filename stem.
    @param text	Input title.
    @return	Sanitised filename stem.
    """
    s = text.strip().lower()
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^a-z0-9._-]", "", s)
    s = re.sub(r"_+", "_", s)
    s = s.strip("._-")
    if not s:
        return "component_labels"
    return s


def _resolve_output_path(
    job_title: str,
    override_output_path: Optional[str],
) -> str:
    """
    @brief			Resolve output PDF path with an optional override.
    @param job_title		Job title for filename stem.
    @param override_output_path	Explicit output PDF path, if any.
    @return			Output PDF path.
    """
    if override_output_path is not None:
        output_path = Path(override_output_path)
        if output_path.suffix.lower() != ".pdf":
            raise cli_usage_error_t(
                "Invalid output path",
                detail="Explicit output paths must end in .pdf",
            )
        return str(output_path)

    timestamp = datetime.now().strftime("%y%m%d_%H%M")
    title_stem = _slugify_filename(job_title)

    return str(Path("out") / "labels" / f"{timestamp}_{title_stem}.pdf")


def _render_atomically(plan: job_plan_t, output_path: str) -> None:
    destination = Path(output_path)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise io_error_t(
            "Failed to create output directory", detail=str(error)
        ) from error

    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=".pdf",
            prefix=f".{destination.stem}.",
            dir=destination.parent,
            delete=False,
        ) as temporary:
            temporary_path = temporary.name
        try:
            render_pdf(temporary_path, plan)
        except OSError as error:
            raise io_error_t("Failed to render PDF", detail=str(error)) from error
        except Exception as error:
            raise render_error_t("Failed to render PDF", detail=str(error)) from error
        os.replace(temporary_path, destination)
        temporary_path = None
    except OSError as error:
        raise io_error_t("Failed to publish PDF", detail=str(error)) from error
    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass


def main(argv: List[str]) -> int:
    """
    @brief	Entry point for label generation tool.
    @param argv	Command line arguments.
    @return	Exit status.
    """
    codes = exit_codes_t()

    try:
        args = parse_args(argv)

        try:
            config_path = resolve_config_path(args)
        except cli_usage_error_t as exc:
            if not args.json:
                print_help_to_stderr(argv)
            print_error(
                error_report_t(
                    exit_code=codes.usage_error,
                    message=exc.message,
                    detail=exc.detail,
                ),
                as_json=bool(args.json),
            )
            return codes.usage_error

        strictness = strictness_t.COMPAT if args.compat else strictness_t.STRICT
        job = load_job_config(config_path, strictness=strictness)
        plan = preflight_job(job)
        output_path = _resolve_output_path(job.title, args.output_path)

        _render_atomically(plan, output_path)
        labels_rendered = sum(label is not None for label in job.labels)

        print_success(
            render_result_t(
                labels_rendered=labels_rendered,
                pages_rendered=len(plan.pages),
                output_path=str(output_path),
                warnings=list(plan.warnings),
            ),
            is_quiet=bool(args.quiet),
            as_json=bool(args.json),
        )
        return codes.ok

    except cli_usage_error_t as exc:
        print_error(
            error_report_t(
                exit_code=codes.usage_error,
                message=exc.message,
                detail=exc.detail,
            ),
            as_json="--json" in argv,
        )
        return codes.usage_error

    except io_error_t as exc:
        print_error(
            error_report_t(
                exit_code=codes.io_error,
                message=exc.message,
                detail=exc.detail,
            ),
            as_json=bool(getattr(args, "json", False)),
        )
        return codes.io_error

    except config_error_t as exc:
        print_error(
            error_report_t(
                exit_code=codes.config_error,
                message=exc.message,
                detail=exc.detail,
            ),
            as_json=bool(getattr(args, "json", False)),
        )
        return codes.config_error

    except parts_error_t as exc:
        print_error(
            error_report_t(
                exit_code=codes.runtime_error,
                message=exc.message,
                detail=exc.detail,
            ),
            as_json=bool(getattr(args, "json", False)),
        )
        return codes.runtime_error

    except Exception as exc:
        print_error(
            error_report_t(
                exit_code=codes.runtime_error,
                message="Unhandled error",
                detail=str(exc),
            ),
            as_json=bool(getattr(args, "json", False)),
        )
        return codes.runtime_error


if __name__ == "__main__":
    sys.exit(main(sys.argv))
