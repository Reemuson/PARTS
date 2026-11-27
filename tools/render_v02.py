"""Render one complete migrated job through the isolated v0.2 engine."""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

from src.config.config_loader import load_job_config
from src.drawing.replay import render_pdf
from src.planning.preflight_v02 import preflight_v02_job


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="schema-v1 JSON job")
    parser.add_argument("--output", "-o", required=True, type=Path)
    args = parser.parse_args()

    job = load_job_config(str(args.config)).typed_job
    plan = preflight_v02_job(job)
    destination: Path = args.output
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{destination.stem}.",
            suffix=".pdf",
            dir=destination.parent,
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
        render_pdf(temporary_path, plan)
        os.replace(temporary_path, destination)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    print(f"Rendered {len(job.labels)} cells to {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
