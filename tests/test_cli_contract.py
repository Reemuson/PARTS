import json
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

import pytest

import main as cli
from src.core.errors import render_error_t


ROOT = Path(__file__).parents[1]
JOBS = ROOT / "tests" / "fixtures" / "jobs"
PYTHON = sys.executable
CONFIG = JOBS / "leds_config.json"
EXAMPLE_CONFIG = JOBS / "example_config.json"


def _temporary_path(suffix: str) -> Path:
    return Path(tempfile.gettempdir()) / f"parts-cli-{uuid.uuid4().hex}{suffix}"


def _run(
    *arguments: str, cwd: str | Path | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [PYTHON, str(ROOT / "main.py"), *arguments],
        cwd=cwd if cwd is not None else tempfile.gettempdir(),
        capture_output=True,
        text=True,
        check=False,
    )


def test_success_human_output_and_missing_parent_directory():
    output = _temporary_path(".pdf")
    nested_output = output.parent / f"parts-cli-{uuid.uuid4().hex}" / output.name
    try:
        result = _run(str(CONFIG), "--output", str(nested_output))
        assert result.returncode == 0
        assert result.stdout.startswith("OK: wrote PDF ->")
        assert result.stderr == ""
        assert nested_output.stat().st_size > 0
    finally:
        nested_output.unlink(missing_ok=True)
        nested_output.parent.rmdir()


def test_default_pdf_is_written_under_labels_directory(tmp_path: Path):
    result = _run(str(CONFIG), "--json", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    output = Path(json.loads(result.stdout)["result"]["output_path"])
    assert output.parent == Path("out/labels")
    assert (tmp_path / output).read_bytes().startswith(b"%PDF-")


def test_quiet_suppresses_success_but_not_warnings():
    output = _temporary_path(".pdf")
    try:
        result = _run(str(EXAMPLE_CONFIG), "--output", str(output), "--quiet")
        assert result.returncode == 0
        assert result.stdout == ""
        assert result.stderr == ""
    finally:
        output.unlink(missing_ok=True)


def test_json_success_contains_ordered_warnings():
    output = _temporary_path(".pdf")
    try:
        result = _run(str(EXAMPLE_CONFIG), "--output", str(output), "--json")
        assert result.returncode == 0
        assert result.stderr == ""
        payload = json.loads(result.stdout)
        assert payload["ok"] is True
        assert payload["result"]["warnings"] == []
    finally:
        output.unlink(missing_ok=True)


@pytest.mark.parametrize(
    ("arguments", "exit_code"),
    [
        ((), 2),
        (("--quiet", "--json"), 2),
        ((str(ROOT / "missing.json"),), 4),
        ((str(CONFIG), "--output", "labels.txt"), 2),
    ],
)
def test_usage_and_input_output_errors(arguments, exit_code):
    result = _run(*arguments)
    assert result.returncode == exit_code


def test_json_argument_error_is_one_json_object():
    result = _run("--json")
    assert result.returncode == 2
    assert result.stdout == ""
    payload = json.loads(result.stderr)
    assert payload == {
        "ok": False,
        "error": {
            "exit_code": 2,
            "message": "Missing config path",
            "detail": "Provide <config.json> or --config <config.json>",
        },
    }


def test_configuration_error_is_json_and_does_not_publish():
    config = _temporary_path(".json")
    output = _temporary_path(".pdf")
    config.write_text("{ malformed", encoding="utf-8")
    output.write_bytes(b"existing")
    try:
        result = _run(str(config), "--output", str(output), "--json")
        assert result.returncode == 3
        assert json.loads(result.stderr)["error"]["exit_code"] == 3
        assert output.read_bytes() == b"existing"
    finally:
        config.unlink(missing_ok=True)
        output.unlink(missing_ok=True)


def test_runtime_failure_preserves_existing_output(monkeypatch, capsys):
    output = _temporary_path(".pdf")
    output.write_bytes(b"existing")

    def fail(*_args, **_kwargs):
        raise render_error_t("render failed")

    monkeypatch.setattr(cli, "_render_atomically", fail)
    assert cli.main(["main.py", str(CONFIG), "--output", str(output)]) == 1
    assert output.read_bytes() == b"existing"
    assert "ERROR[1]: render failed" in capsys.readouterr().err
    output.unlink(missing_ok=True)
