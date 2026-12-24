"""Check or intentionally regenerate the renderer-complete plan baseline."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import fields, is_dataclass, replace
from difflib import unified_diff
from enum import Enum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "tests" / "fixtures" / "plan_digests.tsv"
EXPECTED_LAYOUTS = ("AVERY_5260", "AVERY_L7144", "AVERY_L7157", "EJ_RANGE_24")
EXPECTED_PLAN_COUNT = 108
EXPECTED_JOBS = (
    "config/examples/capacitor_packages.json",
    "config/examples/electrical_coverage.json",
    "config/examples/fasteners_asme.json",
    "config/examples/fasteners_asme_nuts.json",
    "config/examples/fasteners_asme_washers.json",
    "config/examples/fasteners_imperial.json",
    "config/examples/fasteners_iso4762.json",
    "config/examples/fasteners_metric.json",
    "config/examples/fasteners_nuts.json",
    "config/examples/fasteners_set_screws.json",
    "config/examples/fasteners_washers.json",
    "config/examples/mixed_components.json",
    "config/examples/print_acceptance.json",
    "config/examples/smd_resistors.json",
    "config/examples/vacuum_tube_collection.json",
    "config/examples/vacuum_tubes.json",
    "config/fixtures/capacitors.json",
    "config/fixtures/diodes.json",
    "config/fixtures/leds.json",
    "config/fixtures/resistors_e12.json",
    "config/fixtures/transistors.json",
    "tests/fixtures/jobs/capacitors_config.json",
    "tests/fixtures/jobs/diodes_config.json",
    "tests/fixtures/jobs/example_config.json",
    "tests/fixtures/jobs/leds_config.json",
    "tests/fixtures/jobs/resistors_e12_config.json",
    "tests/fixtures/jobs/transistors_config.json",
)


def canonical_plan(value: object) -> object:
    """Encode type, field order and values independently of dataclass repr."""
    if isinstance(value, Enum):
        return [type(value).__name__, value.name]
    if is_dataclass(value) and not isinstance(value, type):
        return {
            "type": type(value).__name__,
            "fields": [
                [field.name, canonical_plan(getattr(value, field.name))]
                for field in fields(value)
            ],
        }
    if isinstance(value, tuple):
        return [canonical_plan(item) for item in value]
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("a plan contains a non-finite float")
        # Ignore sub-rendering-precision differences from platform math.
        # A tagged decimal string avoids JSON float formatting and signed zero.
        decimal = format(value, ".9f")
        return {
            "float": decimal.removeprefix("-") if decimal == "-0.000000000" else decimal
        }
    if value is None or isinstance(value, (str, int, bool)):
        return value
    raise TypeError(f"unsupported plan value {type(value).__name__}")


def job_paths(source_root: Path) -> tuple[Path, ...]:
    candidates = (
        *(source_root / "config").rglob("*.json"),
        *(source_root / "tests" / "fixtures" / "jobs").glob("*.json"),
    )
    expected = set(EXPECTED_JOBS)
    found: set[str] = set()
    for path in candidates:
        relative = path.relative_to(source_root).as_posix()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(
                f"{relative}: cannot read configuration JSON: {exc}"
            ) from exc
        if relative in expected or (
            isinstance(data, dict)
            and ("schema_version" in data or "labels" in data)
            and not path.is_relative_to(source_root / "config" / "fixtures")
        ):
            found.add(relative)
    missing, unexpected = sorted(expected - found), sorted(found - expected)
    if missing or unexpected:
        raise ValueError(
            f"plan job membership differs: missing {missing}, unexpected {unexpected}"
        )
    return tuple(source_root / relative for relative in EXPECTED_JOBS)


def manifest(source_root: Path) -> str:
    from src.config.config_loader import load_job_config
    from src.planning.paper_layouts import get_paper_layouts
    from src.planning.preflight import preflight_job

    layouts = tuple(sorted(get_paper_layouts()))
    if layouts != EXPECTED_LAYOUTS:
        raise ValueError(f"plan layout membership differs: {layouts}")
    lines = []
    for path in job_paths(source_root):
        relative = path.relative_to(source_root).as_posix()
        job = load_job_config(path)
        for layout in layouts:
            plan = preflight_job(replace(job, layout=layout))
            canonical = json.dumps(
                canonical_plan(plan),
                ensure_ascii=True,
                separators=(",", ":"),
                sort_keys=True,
            )
            digest = hashlib.sha256(canonical.encode("ascii")).hexdigest()
            lines.append(f"{relative}\t{layout}\t{digest}\n")
    if len(lines) != EXPECTED_PLAN_COUNT:
        raise ValueError(
            f"expected {EXPECTED_PLAN_COUNT} plans, generated {len(lines)}"
        )
    return "".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--regenerate", action="store_true", help="replace the committed baseline"
    )
    mode.add_argument(
        "--output", type=Path, help="write a candidate manifest for review"
    )
    args = parser.parse_args(argv)
    generated = manifest(ROOT)
    if args.regenerate:
        BASELINE.write_bytes(generated.encode("ascii"))
    elif args.output is not None:
        args.output.write_bytes(generated.encode("ascii"))
    else:
        expected = BASELINE.read_text(encoding="ascii")
        if generated != expected:
            sys.stderr.writelines(
                unified_diff(
                    expected.splitlines(keepends=True),
                    generated.splitlines(keepends=True),
                    fromfile=BASELINE.name,
                    tofile="generated",
                )
            )
            return 1
    print(f"{EXPECTED_PLAN_COUNT} plan digests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
