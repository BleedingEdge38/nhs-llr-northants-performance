"""Validate config/events.csv against config/metrics.yaml."""

import sys

import pandas as pd
import yaml

events_path = sys.argv[1] if len(sys.argv) > 1 else "config/events.csv"
metrics_path = sys.argv[2] if len(sys.argv) > 2 else "config/metrics.yaml"

ev = pd.read_csv(events_path, dtype=str, keep_default_na=False)
metric_ids = {m["id"] for m in yaml.safe_load(open(metrics_path))}
errors = []

expected = ["date", "end_date", "label", "metrics_affected", "source_url", "verified"]
if list(ev.columns) != expected:
    errors.append(f"columns are {list(ev.columns)}, expected {expected}")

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

if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"events.csv OK: {len(ev)} rows, {(ev.verified == 'yes').sum()} verified")
