"""Load the YAML/CSV configuration in one place."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

CONFIG = Path("config")


def settings() -> dict:
    return yaml.safe_load((CONFIG / "pipeline.yaml").read_text())


def organisations() -> pd.DataFrame:
    return pd.read_csv(CONFIG / "organisations.csv", dtype=str).fillna("")


def metrics() -> list[dict]:
    return yaml.safe_load((CONFIG / "metrics.yaml").read_text())


def events() -> pd.DataFrame:
    ev = pd.read_csv(CONFIG / "events.csv", dtype=str).fillna("")
    return ev[ev["verified"].str.lower() == "yes"]


def unfilled(src: dict) -> bool:
    """True if a source entry still has TO_FILL placeholders."""
    return "TO_FILL" in str(src)
