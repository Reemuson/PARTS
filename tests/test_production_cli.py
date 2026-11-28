"""Production CLI smoke tests for every shipped job configuration."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.planning.paper_layouts import get_paper_layouts

ROOT = Path(__file__).resolve().parents[1]
SHIPPED_JOBS = sorted((ROOT / "config").rglob("*.json"))


def _name(path: Path) -> str:
    return f"{path.parent.name}/{path.name}"


def _render(job: Path, output: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "main.py"), str(job), "--output", str(output)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("job", SHIPPED_JOBS, ids=_name)
@pytest.mark.parametrize("layout", get_paper_layouts())
def test_every_shipped_job_renders_through_production_cli(
    job: Path, layout: str, tmp_path: Path
):
    config = job
    data = json.loads(job.read_text(encoding="utf-8"))
    if data["layout"] != layout:
        # Keep the original config in the test when it already names this stock.
        data["layout"] = layout
        config = tmp_path / job.name
        config.write_text(json.dumps(data), encoding="utf-8")
    output = tmp_path / "labels.pdf"
    output.write_bytes(b"previous")
    result = _render(config, output)
    assert result.returncode == 0, result.stderr
    assert output.read_bytes().startswith(b"%PDF-")
    assert not list(tmp_path.glob(".labels.*"))


def test_shipped_job_set_is_nonempty():
    assert SHIPPED_JOBS
