"""Run pytest with a private workspace under the repository's .tmp directory."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    workspace = ROOT / ".tmp" / "pytest"
    workspace.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="run-", dir=workspace) as run:
        # pytest can replace its own child directory without touching the
        # unique parent allocated for this invocation.
        return pytest.main([*sys.argv[1:], "--basetemp", str(Path(run) / "files")])


if __name__ == "__main__":
    raise SystemExit(main())
