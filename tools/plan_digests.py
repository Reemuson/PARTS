"""Deterministic plan digests for regression comparison across revisions.

The manifest is discovery-based and documented in docs/development.md
("Plan regression manifest"):

- ``shipped``: every ``config/**/*.json`` job (examples and workshop);
- ``fixtures``: every frozen ``tests/fixtures/jobs/*.json`` job;

each planned on every supported paper layout, sorted by path then layout.
The WP-04e record compared the ten electrical shipped jobs (40 plans); the
v0.2.0 electrical baseline including the six fixtures is 64 plans.

A digest is SHA-256 over ``repr`` of the immutable ``job_plan_t``, which is
fully determined by frozen dataclasses, tuples, enums and floats.

``--source-root`` plans with the ``src`` package of another checkout (for
example a detached worktree of ``v0.2.0``), so historical revisions are
compared with the same manifest and digest rule.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def manifest(source_root: Path) -> list[tuple[str, Path]]:
    """(set name, job path) sorted deterministically."""
    shipped = sorted((source_root / "config").rglob("*.json"))
    fixtures = sorted((source_root / "tests" / "fixtures" / "jobs").glob("*.json"))
    return [("shipped", path) for path in shipped] + [
        ("fixtures", path) for path in fixtures
    ]


def digests(source_root: Path) -> list[tuple[str, str, str, str]]:
    """(set, relative job path, layout, sha256) for the whole manifest."""
    sys.path.insert(0, str(source_root))
    from src.config.config_loader import load_job_config
    from src.planning.paper_layouts import get_paper_layouts
    from src.planning.preflight import preflight_job

    layouts = sorted(get_paper_layouts())
    rows: list[tuple[str, str, str, str]] = []
    for set_name, path in manifest(source_root):
        if not _is_job(path):
            continue
        job = load_job_config(path)
        for layout in layouts:
            plan = preflight_job(replace(job, layout=layout))
            digest = hashlib.sha256(repr(plan).encode("utf-8")).hexdigest()
            relative = path.relative_to(source_root).as_posix()
            rows.append((set_name, relative, layout, digest))
    return rows


def _is_job(path: Path) -> bool:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and "labels" in data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    lines = ["\t".join(row) for row in digests(args.source_root.resolve())]
    text = "\n".join(lines) + "\n"
    if args.output is None:
        sys.stdout.write(text)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
