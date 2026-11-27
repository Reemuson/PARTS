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
from typing import List, Optional, Sequence

from reportlab.pdfgen.canvas import Canvas

from src.config.config_loader import load_job_config
from src.core.cli_args import parse_args, print_help_to_stderr, resolve_config_path
from src.core.cli_exit_codes import exit_codes_t
from src.core.cli_output import print_error, print_success
from src.core.cli_result import error_report_t, render_result_t
from src.core.errors import cli_usage_error_t, config_error_t, io_error_t, parts_error_t
from src.core.fonts import load_font_family
from src.packages.schema_v1 import resolve_schema_package
from src.render_engine import render_labels
from src.preflight import preflight_job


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

    out_dir = Path("out")
    out_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%y%m%d_%H%M")
    title_stem = _slugify_filename(job_title)

    return str(out_dir / f"{timestamp}_{title_stem}.pdf")


def _collect_warnings(labels: Sequence[object]) -> list[str]:
    warnings: list[str] = []
    for index, label in enumerate(labels):
        package = getattr(label, "package", None)
        if not package:
            continue
        package_id = package if isinstance(package, str) else package.get("id")
        resolved = resolve_schema_package(
            {"id": package_id}, path=f"labels[{index}].package"
        )
        for warning in resolved.warnings:
            warnings.append(
                f"W_PACKAGE_TEXT_ONLY {warning.path}: {resolved.package.printable_id}"
            )
    return warnings


def _render_atomically(job_config, output_path: str, font_family: str, plan=None):
    destination = Path(output_path)
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise io_error_t("Failed to create output directory", detail=str(exc))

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

        canvas = Canvas(temporary_path, pagesize=job_config.layout.pagesize)
        counts = render_labels(
            canvas,
            job_config.layout,
            job_config.labels,
            job_config.options,
            font_family,
            plan,
        )
        canvas.save()
        os.replace(temporary_path, destination)
        temporary_path = None
        return counts
    except OSError as exc:
        raise io_error_t("Failed to publish PDF", detail=str(exc))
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

        font_family = load_font_family()

        job_config = load_job_config(config_path)
        plan = preflight_job(
            job_config.typed_job, font_family=font_family, layout=job_config.layout
        )
        output_path = _resolve_output_path(job_config.title, args.output_path)

        counts = _render_atomically(job_config, output_path, font_family, plan)
        warnings = _collect_warnings(job_config.labels)

        print_success(
            render_result_t(
                labels_rendered=int(counts.labels_rendered),
                pages_rendered=int(counts.pages_rendered),
                output_path=str(output_path),
                warnings=warnings,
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
