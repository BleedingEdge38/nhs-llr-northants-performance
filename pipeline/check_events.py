"""Validate config/events.csv against config/metrics.yaml."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

EVENTS = Path("config/events.csv")
METRICS = Path("config/metrics.yaml")
COLUMNS = ["date", "end_date", "label", "metrics_affected", "source_url", "verified"]


def find_errors(events_path: Path = EVENTS, metrics_path: Path = METRICS) -> list[str]:
    """Return a list of problems in events.csv (empty list = file is valid)."""
    ev = pd.read_csv(events_path, dtype=str, keep_default_na=False)
    with open(metrics_path, encoding="utf-8") as f:
        metric_ids = {m["id"] for m in yaml.safe_load(f)}
    if list(ev.columns) != COLUMNS:
        return [f"columns are {list(ev.columns)}, expected {COLUMNS}"]
    errors = []
    for i, r in ev.iterrows():
        row = i + 2  # line number in the file (header is line 1)
        start = pd.to_datetime(r["date"], format="%Y-%m-%d", errors="coerce")
        if pd.isna(start):
            errors.append(f"line {row}: bad date '{r['date']}'")
        if r["end_date"]:
            end = pd.to_datetime(r["end_date"], format="%Y-%m-%d", errors="coerce")
            if pd.isna(end) or (not pd.isna(start) and end < start):
                errors.append(f"line {row}: bad end_date '{r['end_date']}'")
        unknown = set(r["metrics_affected"].split(";")) - metric_ids
        if unknown:
            errors.append(f"line {row}: unknown metric ids {sorted(unknown)}")
        if r["verified"] not in ("yes", "no"):
            errors.append(f"line {row}: verified must be yes or no")
        if r["verified"] == "yes" and not r["source_url"].startswith("https://"):
            errors.append(f"line {row}: verified = yes but no source URL")
    return errors


def main(events_path: Path = EVENTS, metrics_path: Path = METRICS) -> None:
    """Exit with an error if events.csv is invalid, so the pipeline stops early."""
    errors = find_errors(events_path, metrics_path)
    if errors:
        print("events.csv has problems:\n" + "\n".join(errors))
        sys.exit(1)
    n = len(pd.read_csv(events_path, dtype=str))
    print(f"events.csv OK: {n} rows")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:3]))
