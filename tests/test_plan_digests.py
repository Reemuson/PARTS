from pathlib import Path

import pytest

from src.core.errors import config_error_t
from tools import plan_digests


def test_canonical_plan_ignores_float_noise_but_detects_geometry_changes():
    assert plan_digests.canonical_plan((0.0, 1.0)) == plan_digests.canonical_plan(
        (-0.0, 1.0 + 1e-12)
    )
    assert plan_digests.canonical_plan((0.0, 1.0)) != plan_digests.canonical_plan(
        (0.0, 1.001)
    )


def test_job_membership_ignores_non_job_json_and_rejects_missing_or_extra_jobs(
    tmp_path, monkeypatch
):
    listed = "config/expected.json"
    monkeypatch.setattr(plan_digests, "EXPECTED_JOBS", (listed,))
    config = tmp_path / "config"
    config.mkdir()
    extra = config / "metadata.json"
    extra.write_text('{"description": "metadata"}', encoding="utf-8")
    with pytest.raises(ValueError, match="missing.*expected.json"):
        plan_digests.job_paths(tmp_path)
    expected = tmp_path / listed
    expected.write_text('{"labels": []}', encoding="utf-8")
    assert plan_digests.job_paths(tmp_path) == (expected,)
    extra.write_text('{"schema_version": 1}', encoding="utf-8")
    with pytest.raises(ValueError, match="unexpected.*metadata.json"):
        plan_digests.job_paths(tmp_path)
    extra.unlink()
    expected.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="expected.json.*cannot read"):
        plan_digests.job_paths(tmp_path)


def test_configured_json_without_job_fields_reaches_the_loader(tmp_path, monkeypatch):
    relative = "config/expected.json"
    monkeypatch.setattr(plan_digests, "EXPECTED_JOBS", (relative,))
    config = tmp_path / relative
    config.parent.mkdir()
    config.write_text("{}", encoding="utf-8")
    from src.config.config_loader import load_job_config

    expected: Path = plan_digests.job_paths(tmp_path)[0]
    with pytest.raises(config_error_t):
        load_job_config(expected)


def test_workshop_jobs_are_outside_manifest_unless_already_curated(
    tmp_path, monkeypatch
):
    relative = "config/workshop/curated.json"
    monkeypatch.setattr(plan_digests, "EXPECTED_JOBS", (relative,))
    curated = tmp_path / relative
    curated.parent.mkdir(parents=True)
    curated.write_text('{"labels": []}', encoding="utf-8")
    new = curated.with_name("new.json")
    new.write_text('{"labels": []}', encoding="utf-8")
    assert plan_digests.job_paths(tmp_path) == (curated,)
    curated.unlink()
    with pytest.raises(ValueError, match="missing.*curated.json"):
        plan_digests.job_paths(tmp_path)
