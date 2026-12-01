"""Repeatable timings for the public API (native CPython or Pyodide).

Run from the checkout root: ``python -m tools.benchmark_api [--sizes 100 1000]``.
Output is JSON. Each entry is the median of several runs after a warm-up and
states what it includes. Jobs repeat the labels of
``config/examples/mixed_components.json`` on layout ``EJ_RANGE_24`` (24 labels
per sheet), so job size changes the number of sheets.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable

import src.api as api
from src.config.schema_validation import collect_schema_issues

SOURCE = Path("config/examples/mixed_components.json")


def _job(base: list[dict], count: int) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "title": "benchmark",
        "layout": "EJ_RANGE_24",
        "labels": [base[index % len(base)] for index in range(count)],
    }


def _median_ms(action: Callable[[], object], repeats: int) -> float:
    action()
    samples = []
    for _ in range(repeats):
        started = time.perf_counter()
        action()
        samples.append((time.perf_counter() - started) * 1000.0)
    return round(statistics.median(samples), 2)


def run(sizes: list[int]) -> dict[str, Any]:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    base = [label for label in source["labels"] if label is not None]
    results: dict[str, Any] = {
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
        },
        "unit": "milliseconds, median",
        "labels_source": str(SOURCE),
        "layout": "EJ_RANGE_24 (24 labels per sheet)",
    }
    label = base[0]
    results["single_label"] = {
        "analyze_label: schema, decode, plan, 1 label": _median_ms(
            lambda: api.analyze_label(label), 20
        ),
        "render_label_pdf: validate, plan and PDF bytes, 1 label": _median_ms(
            lambda: api.render_label_pdf(label, reproducible=True), 20
        ),
    }
    jobs: dict[str, Any] = {}
    for size in sizes:
        data = _job(base, size)
        repeats = 5 if size <= 1000 else 3
        analysis = api.analyze_job(data)
        plan = analysis.plan
        assert plan is not None
        last = analysis.sheet_count - 1  # type: ignore[operator]
        jobs[str(size)] = {
            "sheets": analysis.sheet_count,
            "schema validation only (whole job)": _median_ms(
                lambda: collect_schema_issues(data), repeats
            ),
            "analyze_job: schema, decode and plan, all sheets": _median_ms(
                lambda: api.analyze_job(data), repeats
            ),
            "analyze_job(sheets=[0]): whole-job schema, decode and plan, 1 sheet": (
                _median_ms(lambda: api.analyze_job(data, sheets=[0]), repeats)
            ),
            "analyze_job(sheets=[last]): same, last sheet": _median_ms(
                lambda: api.analyze_job(data, sheets=[last]), repeats
            ),
            "render_job_pdf(plan): replay all sheets, plan given": _median_ms(
                lambda: api.render_job_pdf(plan, reproducible=True), repeats
            ),
            "render_job_pdf(data, sheets=[0]): analyze and render 1 sheet": (
                _median_ms(
                    lambda: api.render_job_pdf(data, sheets=[0], reproducible=True),
                    repeats,
                )
            ),
            "render_job_pdf(data): analyze and render all sheets": _median_ms(
                lambda: api.render_job_pdf(data, reproducible=True), repeats
            ),
        }
    results["jobs"] = jobs
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[50, 1000, 5000])
    arguments = parser.parse_args()
    print(json.dumps(run(arguments.sizes), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
