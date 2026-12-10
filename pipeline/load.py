"""Load the long table and config into DuckDB and build the star schema and views."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pandas as pd

from pipeline import config
from pipeline.common import log

if TYPE_CHECKING:
    import duckdb

DB_PATH = Path("data/nhs.duckdb")
SQL_DIR = Path("sql")


TARGET_COLS = ["metric_id", "fin_year", "applies_to", "target_value", "target_basis", "target_note"]
METRIC_COLS = ["metric_id", "name", "unit", "direction", "source", "note"]


def _target_value(t: object) -> float | None:
    """metrics.yaml allows a plain number, null, or {value: x, note: y}."""
    if isinstance(t, dict):
        t = t.get("value")
    return None if t is None else float(t)


def targets_table(metrics: list[dict]) -> pd.DataFrame:
    """One row per metric x financial year x scope.

    targets:          apply to every organisation (applies_to = 'all')
    england_targets:  optional national-only targets (applies_to = 'National'), e.g. DM01 14%
    target_basis:     march_value | annual_average | beat_prior_year (per year, optional)
    """
    rows = []
    for m in metrics:
        basis = m.get("target_basis") or {}
        for key, scope in (("targets", "all"), ("england_targets", "National")):
            for fy, t in (m.get(key) or {}).items():
                rows.append(
                    {
                        "metric_id": m["id"],
                        "fin_year": str(fy),
                        "applies_to": scope,
                        "target_value": _target_value(t),
                        "target_basis": basis.get(fy, "march_value" if t is not None else None),
                        "target_note": m.get("note"),
                    }
                )
    return pd.DataFrame(rows, columns=TARGET_COLS)


def metrics_table(metrics: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(metrics).rename(columns={"id": "metric_id"})
    for c in METRIC_COLS:
        if c not in df:
            df[c] = None
    return df[METRIC_COLS]


def load(long: pd.DataFrame, db_path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    import duckdb  # imported here so config helpers can be tested without DuckDB

    metrics = config.metrics()
    con = duckdb.connect(str(db_path))
    con.register("stg_long", long)
    con.register("stg_orgs", config.organisations())
    con.register("stg_metrics", metrics_table(metrics))
    con.register("stg_targets", targets_table(metrics))
    con.register("stg_events", config.events())
    for sql_file in sorted(SQL_DIR.glob("*.sql")):
        con.execute(sql_file.read_text())
        log.info("ran %s", sql_file.name)
    return con
