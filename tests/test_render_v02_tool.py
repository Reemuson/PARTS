"""Smoke tests for the v0.2 render tool over every shipped job."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MIGRATED_JOBS = (
    "resistors_e12_config.json",
    "diodes_config.json",
    "leds_config.json",
    "transistors_config.json",
)
UNMIGRATED_JOBS = ("capacitors_config.json", "example_config.json")


def _render(job: str, output: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "tools.render_v02",
            str(ROOT / "config" / job),
            "--output",
            str(output),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("job", MIGRATED_JOBS)
def test_migrated_shipped_job_renders_a_pdf(job, tmp_path):
    output = tmp_path / "labels.pdf"
    result = _render(job, output)
    assert result.returncode == 0, result.stderr
    assert output.read_bytes().startswith(b"%PDF-")
    assert not list(tmp_path.glob(".labels.*"))


@pytest.mark.parametrize("job", UNMIGRATED_JOBS)
def test_unmigrated_job_fails_and_preserves_existing_output(job, tmp_path):
    output = tmp_path / "labels.pdf"
    output.write_bytes(b"previous")
    result = _render(job, output)
    assert result.returncode != 0
    assert "component kind is not migrated" in result.stderr
    assert output.read_bytes() == b"previous"
