"""Smoke tests for the v0.2 render tool over every shipped job."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SHIPPED_JOBS = sorted((ROOT / "config").rglob("*.json"))
# Jobs that still contain a kind the v0.2 route does not yet render. WP-02
# empties this set; a job listed here must keep failing explicitly.
PENDING_JOBS: frozenset[str] = frozenset(
    {"workshop/capacitors.json", "examples/mixed_components.json"}
)


def _name(path: Path) -> str:
    return f"{path.parent.name}/{path.name}"


def _render(job: Path, output: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "tools.render_v02", str(job), "--output", str(output)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("job", SHIPPED_JOBS, ids=_name)
def test_every_shipped_job_renders_or_fails_explicitly(job, tmp_path):
    output = tmp_path / "labels.pdf"
    output.write_bytes(b"previous")
    result = _render(job, output)
    if _name(job) in PENDING_JOBS:
        assert result.returncode != 0
        assert "component kind is not migrated" in result.stderr
        assert output.read_bytes() == b"previous"
        return
    assert result.returncode == 0, result.stderr
    assert output.read_bytes().startswith(b"%PDF-")
    assert not list(tmp_path.glob(".labels.*"))


def test_pending_jobs_exist():
    assert PENDING_JOBS <= {_name(path) for path in SHIPPED_JOBS}
