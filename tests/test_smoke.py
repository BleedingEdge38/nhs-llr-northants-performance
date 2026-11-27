"""Smoke test so CI has something to run from day one."""

from pathlib import Path


def test_repo_layout() -> None:
    for folder in ["config", "data/processed", "pipeline", "sql", "analysis", "tests"]:
        assert Path(folder).is_dir(), f"missing folder: {folder}"
