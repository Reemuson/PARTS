"""Public programmatic API for validating, planning and rendering PARTS jobs.

This module is the supported entry point for applications that embed PARTS.
Everything listed in ``__all__`` is covered by the compatibility guarantees in
``docs/api.md``; other modules are internal and may change without notice.

The functions reuse the engine's own decode, preflight and replay stages. They
never write files, and they never change ReportLab's global configuration.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from src.capabilities import CAPABILITIES_VERSION, capabilities
from src.config.contract_checks import strictness_t
from src.config.models import decode_job_settings, decode_label_checked
from src.config.schema_validation import collect_schema_issues, schema_issue_t
from src.core.diagnostics import (
    STAGE_DECODE,
    STAGE_SCHEMA,
    diagnostic_from_error,
    diagnostic_t,
    shift_label_index,
    validation_error_t,
    validation_report_t,
)
from src.core.errors import config_error_t
from src.drawing.replay import render_label_pdf_bytes, render_pdf_bytes
from src.families.vacuum_tube.models import tube_job_settings_t
from src.families.vacuum_tube.presets import (
    label_from_vacuum_tube_preset,
    vacuum_tube_preset_t,
    vacuum_tube_presets,
)
from src.planning.models import job_plan_t, label_plan_t
from src.planning.paper_layouts import get_paper_layouts
from src.planning.preflight import (
    plan_context_t,
    plan_label_in_context,
    plan_labels,
    progress_callback_t,
    make_plan_context,
)

API_VERSION = 2
DEFAULT_LAYOUT = "AVERY_L7144"
STRICTNESS_MODES = tuple(item.value for item in strictness_t)
DEFAULT_STRICTNESS = strictness_t.STRICT.value

__all__ = [
    "API_VERSION",
    "CAPABILITIES_VERSION",
    "DEFAULT_LAYOUT",
    "DEFAULT_STRICTNESS",
    "STRICTNESS_MODES",
    "analyze_job",
    "analyze_label",
    "capabilities",
    "diagnostic_t",
    "job_analysis_t",
    "job_plan_t",
    "label_analysis_t",
    "label_from_vacuum_tube_preset",
    "label_plan_t",
    "plan_job",
    "plan_label",
    "render_job_pdf",
    "render_label_pdf",
    "validate_job",
    "vacuum_tube_preset_t",
    "vacuum_tube_presets",
    "validate_label",
    "validation_error_t",
    "validation_report_t",
]


@dataclass(frozen=True, slots=True)
class job_analysis_t:
    """Result of one validation-and-planning pass over a job.

    ``plan`` is ``None`` when the report has errors. ``sheet_count`` and
    ``labels_per_sheet`` are ``None`` when the job's layout is unusable.
    ``sheets`` lists the zero-based sheets that were planned.
    """

    report: validation_report_t
    plan: job_plan_t | None
    sheet_count: int | None = None
    labels_per_sheet: int | None = None
    sheets: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class label_analysis_t:
    """Result of one validation-and-planning pass over a single label."""

    report: validation_report_t
    plan: label_plan_t | None


def analyze_job(
    data: Any,
    *,
    sheets: Sequence[int] | None = None,
    progress: progress_callback_t | None = None,
    strictness: str = DEFAULT_STRICTNESS,
) -> job_analysis_t:
    """Validate and plan a raw schema-v1 job in one pass, collecting all errors.

    Schema errors are grouped per label; each label that passes the schema is
    decoded and planned independently, so one invalid label never hides
    another and never produces follow-on errors. Job-wide errors (``label_index``
    ``None``) are reported once.

    ``sheets`` (zero-based) restricts decoding and planning to those sheets.
    Errors in labels on other sheets are then not reported, because those
    labels are not examined; job-wide errors always are. ``progress`` is
    called as ``progress("plan", done, total)`` while labels are planned.

    ``strictness`` is ``"strict"`` or ``"compat"``. Strict mode rejects a value
    whose unit category, sign or order is wrong, a field that does not apply to
    the subtype, a package that does not suit it and an unknown terminal role.
    Compatibility mode reports the same findings as warnings and still renders
    every job that version 0.5.0 rendered.

    Raises ``ValueError`` when ``sheets`` is empty or names a sheet outside the
    job, or ``strictness`` is unknown. Other problems with the job are reported,
    not raised.
    """
    mode = strictness_t(strictness)
    issues = collect_schema_issues(data)
    labels = data.get("labels") if isinstance(data, Mapping) else None
    context = _context_for(data)
    in_scope: set[int] | None = None
    count = None
    if context is not None and isinstance(labels, list) and labels:
        count = context.sheet_count(len(labels))
        selected = _select_sheets(sheets, count)
        capacity = context.capacity
        if sheets is not None:
            in_scope = {
                index
                for sheet in selected
                for index in range(
                    sheet * capacity, min((sheet + 1) * capacity, len(labels))
                )
            }
    else:
        _reject_sheets_without_layout(sheets)
    diagnostics: list[diagnostic_t] = []
    label_failures: set[int] = set()
    for issue in issues:
        if (
            issue.label_index is not None
            and in_scope is not None
            and issue.label_index not in in_scope
        ):
            continue
        diagnostics.append(
            diagnostic_from_error(
                config_error_t(issue.message, detail=issue.detail),
                stage=STAGE_SCHEMA,
                label_index=issue.label_index,
            )
        )
        if issue.label_index is not None:
            label_failures.add(issue.label_index)
    if count is None or context is None or not isinstance(labels, list):
        return job_analysis_t(validation_report_t(tuple(diagnostics)), None)
    settings = _decode_settings(data, issues, diagnostics)
    decoded: list[Any] = [None] * len(labels)
    for sheet in selected:
        for index in range(sheet * capacity, min((sheet + 1) * capacity, len(labels))):
            raw = labels[index]
            if raw is None or index in label_failures:
                continue
            if settings is None and raw["kind"] == "vacuum_tube":
                label_failures.add(index)  # the job-wide error is reported once
                continue
            try:
                decoded[index] = decode_label_checked(
                    raw, index, mode, settings or tube_job_settings_t()
                )
            except (config_error_t, ValueError, TypeError) as error:
                label_failures.add(index)
                diagnostics.extend(_decode_diagnostics(error, index))
    title = data.get("title")
    plan, planned = plan_labels(
        decoded,
        title if isinstance(title, str) and title.strip() else "PARTS labels",
        context,
        fail_first=False,
        sheets=selected,
        skip=frozenset(label_failures),
        progress=progress,
    )
    diagnostics.extend(planned)
    report = validation_report_t(tuple(diagnostics))
    return job_analysis_t(
        report,
        plan if report.ok else None,
        count,
        capacity,
        tuple(selected),
    )


def validate_job(
    data: Any,
    *,
    sheets: Sequence[int] | None = None,
    strictness: str = DEFAULT_STRICTNESS,
) -> validation_report_t:
    """Validate a raw schema-v1 job without producing a PDF.

    Equivalent to ``analyze_job(data, sheets=sheets).report``.
    """
    return analyze_job(data, sheets=sheets, strictness=strictness).report


def plan_job(
    data: Any,
    *,
    sheets: Sequence[int] | None = None,
    progress: progress_callback_t | None = None,
    strictness: str = DEFAULT_STRICTNESS,
) -> job_plan_t:
    """Return the immutable plan for a job, or raise ``validation_error_t``.

    With ``sheets`` the plan holds only those sheets, in ascending order, each
    with the geometry and label positions it has in the full job.
    """
    analysis = analyze_job(
        data, sheets=sheets, progress=progress, strictness=strictness
    )
    if analysis.plan is None:
        raise validation_error_t(analysis.report)
    return analysis.plan


def analyze_label(
    label: Any,
    *,
    layout: str = DEFAULT_LAYOUT,
    options: Mapping[str, bool] | None = None,
    index: int = 0,
    vacuum_tube: Mapping[str, Any] | None = None,
    strictness: str = DEFAULT_STRICTNESS,
) -> label_analysis_t:
    """Validate and plan one raw label independently of any job.

    ``layout`` and ``options`` give the physical label size and settings;
    ``index`` is the label's position in its job, which fixes its cell and the
    ``labels[index]`` attribution in diagnostics. The label plan equals the
    plan the same label receives inside a full job. ``vacuum_tube`` is the job's
    ``vacuum_tube`` object, when the label uses its defaults or named bases.
    """
    if index < 0:
        raise ValueError("index must not be negative")
    mode = strictness_t(strictness)
    wrapper: dict[str, Any] = {
        "schema_version": 1,
        "title": "PARTS label",
        "layout": layout,
        "labels": [label],
    }
    if options is not None:
        wrapper["options"] = dict(options)
    if vacuum_tube is not None:
        wrapper["vacuum_tube"] = dict(vacuum_tube)
    diagnostics: list[diagnostic_t] = []
    failed = False
    issues = collect_schema_issues(wrapper)
    for issue in issues:
        failed = failed or issue.label_index is not None
        diagnostics.append(
            diagnostic_from_error(
                config_error_t(issue.message, detail=issue.detail),
                stage=STAGE_SCHEMA,
                label_index=issue.label_index,
            )
        )
    context = _context_for(wrapper)
    decoded = None
    settings = _decode_settings(wrapper, issues, diagnostics)
    if (
        settings is not None
        and context is not None
        and not failed
        and label is not None
    ):
        try:
            decoded = decode_label_checked(label, 0, mode, settings)
        except (config_error_t, ValueError, TypeError) as error:
            diagnostics.extend(_decode_diagnostics(error, 0))
    plan = None
    if decoded is not None and context is not None:
        plan, planned = plan_label_in_context(context, decoded, index)
        diagnostics.extend(planned)
    report = validation_report_t(
        shift_label_index(diagnostics, index) if index else tuple(diagnostics)
    )
    return label_analysis_t(report, plan if report.ok else None)


def validate_label(
    label: Any,
    *,
    layout: str = DEFAULT_LAYOUT,
    options: Mapping[str, bool] | None = None,
    index: int = 0,
    vacuum_tube: Mapping[str, Any] | None = None,
    strictness: str = DEFAULT_STRICTNESS,
) -> validation_report_t:
    """Validate one raw label without producing a PDF."""
    return analyze_label(
        label,
        layout=layout,
        options=options,
        index=index,
        vacuum_tube=vacuum_tube,
        strictness=strictness,
    ).report


def plan_label(
    label: Any,
    *,
    layout: str = DEFAULT_LAYOUT,
    options: Mapping[str, bool] | None = None,
    index: int = 0,
    vacuum_tube: Mapping[str, Any] | None = None,
    strictness: str = DEFAULT_STRICTNESS,
) -> label_plan_t:
    """Return the immutable plan for one label, or raise ``validation_error_t``."""
    analysis = analyze_label(
        label,
        layout=layout,
        options=options,
        index=index,
        vacuum_tube=vacuum_tube,
        strictness=strictness,
    )
    if analysis.plan is None:
        raise validation_error_t(analysis.report)
    return analysis.plan


def render_job_pdf(
    source: Any,
    *,
    sheets: Sequence[int] | None = None,
    reproducible: bool = False,
    progress: progress_callback_t | None = None,
    strictness: str = DEFAULT_STRICTNESS,
) -> bytes:
    """Return PDF bytes for a raw job or an existing ``job_plan_t``.

    A raw job is validated and planned first (raising ``validation_error_t``
    on errors); ``sheets`` then selects zero-based sheets. A ``job_plan_t`` is
    rendered as given and cannot be combined with ``sheets``. With
    ``reproducible`` the bytes depend only on the plan. ``progress`` receives
    ``("plan", done, total)`` and ``("render", done, total)`` calls.
    """
    if isinstance(source, job_plan_t):
        if sheets is not None:
            raise ValueError("sheets applies to a raw job, not to a plan")
        plan = source
    else:
        plan = plan_job(source, sheets=sheets, progress=progress, strictness=strictness)
    return render_pdf_bytes(plan, reproducible=reproducible, progress=progress)


def render_label_pdf(
    label: Any,
    *,
    layout: str = DEFAULT_LAYOUT,
    options: Mapping[str, bool] | None = None,
    index: int = 0,
    vacuum_tube: Mapping[str, Any] | None = None,
    reproducible: bool = False,
    strictness: str = DEFAULT_STRICTNESS,
) -> bytes:
    """Return a one-page PDF whose page is exactly the label's physical size.

    ``label`` is a raw label or a ``label_plan_t``. The artwork is the label's
    plan from a sheet, moved to the page origin.
    """
    plan = (
        label
        if isinstance(label, label_plan_t)
        else plan_label(
            label,
            layout=layout,
            options=options,
            index=index,
            vacuum_tube=vacuum_tube,
            strictness=strictness,
        )
    )
    return render_label_pdf_bytes(plan, reproducible=reproducible)


def _decode_settings(
    data: Any, issues: Sequence[schema_issue_t], diagnostics: list[diagnostic_t]
) -> tube_job_settings_t | None:
    """Decode job settings, or report why they are unusable and return ``None``."""
    if "vacuum_tube" not in data:
        return tube_job_settings_t()
    if any(
        issue.label_index is None and issue.detail.startswith("vacuum_tube")
        for issue in issues
    ):
        return None
    try:
        return decode_job_settings(data)
    except (config_error_t, AttributeError, KeyError, TypeError, ValueError) as error:
        # A second schema error hidden behind the first can leave bad settings.
        if not any(issue.label_index is None for issue in issues):
            if not isinstance(error, config_error_t):
                error = config_error_t("Invalid job content", detail=str(error))
            diagnostics.append(diagnostic_from_error(error, stage=STAGE_DECODE))
        return None


def _context_for(data: Any) -> plan_context_t | None:
    """Return the planning context for a job's layout and options, if usable."""
    if not isinstance(data, Mapping):
        return None
    name = data.get("layout")
    options = data.get("options")
    if not isinstance(name, str) or name not in get_paper_layouts():
        return None
    outlines = options.get("draw_outlines") if isinstance(options, Mapping) else None
    return make_plan_context(name, {"draw_outlines": outlines is True})


def _select_sheets(sheets: Sequence[int] | None, count: int) -> list[int]:
    if sheets is None:
        return list(range(count))
    chosen = sorted(set(sheets))
    if not chosen:
        raise ValueError("at least one sheet must be selected")
    if chosen[0] < 0 or chosen[-1] >= count:
        raise ValueError(f"sheet index out of range for {count} sheets")
    return chosen


def _reject_sheets_without_layout(sheets: Sequence[int] | None) -> None:
    if sheets is not None and not list(sheets):
        raise ValueError("at least one sheet must be selected")


def _decode_diagnostics(error: Exception, index: int) -> tuple[diagnostic_t, ...]:
    """All findings of a label that could not be decoded."""
    if isinstance(error, validation_error_t):
        return error.report.diagnostics
    if not isinstance(error, config_error_t):
        error = config_error_t("Invalid job content", detail=str(error))
    return (diagnostic_from_error(error, stage=STAGE_DECODE, label_index=index),)
