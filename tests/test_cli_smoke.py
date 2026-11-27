import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid


REPOSITORY_ROOT = Path(__file__).parents[1]
JOBS = REPOSITORY_ROOT / "tests" / "fixtures" / "jobs"
MAIN_SCRIPT = REPOSITORY_ROOT / "main.py"
VALID_CONFIG = JOBS / "leds_config.json"


def test_cli_renders_from_outside_repository_with_bundled_font():
    working_directory = Path(tempfile.gettempdir())
    output_path = working_directory / f"parts-smoke-{uuid.uuid4().hex}.pdf"
    try:
        command = [
            sys.executable,
            str(MAIN_SCRIPT),
            str(VALID_CONFIG),
            "--output",
            str(output_path),
        ]
        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)

        result = subprocess.run(
            command,
            cwd=working_directory,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        assert result.returncode == 0, result.stderr
        assert output_path.stat().st_size > 0
        assert b"Arimo-Bold" in output_path.read_bytes()
    finally:
        output_path.unlink(missing_ok=True)
