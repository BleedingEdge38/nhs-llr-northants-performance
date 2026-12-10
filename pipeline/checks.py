"""Data-quality rules. Any FAIL stops the pipeline before publishing."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

EXPECTED_TYPES = ["ICB", "Acute trust", "Region", "National"]


def _res(rule: str, status: str, detail: str) -> dict:
    return {"rule": rule, "status": status, "detail": detail}


def completeness(long: pd.DataFrame, orgs: pd.DataFrame) -> dict:
    """Every expected org has every metric for every month up to that metric's latest month."""
    expected_orgs = orgs[orgs["org_type"].isin(EXPECTED_TYPES)]["org_code"].tolist()
    missing = []
    for metric, g in long.groupby("metric_id"):
        months = pd.date_range(long["period"].min(), g["period"].max(), freq="MS")
        have = set(zip(g["org_code"], g["period"], strict=True))
        missing += [
            f"{metric}/{o}/{m:%Y-%m}" for o in expected_orgs for m in months if (o, m) not in have
        ]
    status = "PASS" if not missing else "FAIL"
    return _res("completeness", status, f"{len(missing)} missing: {missing[:10]}")


def duplicates(long: pd.DataFrame) -> dict:
    n = int(long.duplicated(["org_code", "metric_id", "period"]).sum())
    return _res("no_duplicates", "PASS" if n == 0 else "FAIL", f"{n} duplicate rows")


def valid_ranges(long: pd.DataFrame) -> dict:
    bad = long[(long["denominator"] <= 0) | (long["value"] < 0) | (long["value"] > 100)]
    detail = f"{len(bad)} rows: {bad.head(5).to_dict('records')}"
    return _res("valid_ranges", "PASS" if bad.empty else "FAIL", detail)


def month_on_month(long: pd.DataFrame, points: float) -> dict:
    d = long.sort_values("period").groupby(["org_code", "metric_id"])["value"].diff().abs()
    big = long.loc[d > points, ["org_code", "metric_id", "period"]]
    detail = f"{len(big)} jumps > {points} pts: {big.head(5).to_dict('records')}"
    return _res("month_on_month", "PASS" if big.empty else "WARN", detail)


def reconcile_england(long: pd.DataFrame, published: pd.DataFrame, tol: float) -> dict:
    """Recalculated England must match the published figure for every metric checked."""
    if published.empty:
        return _res("reconcile_england", "FAIL", "published_england.csv is empty - add figures")
    pub = published.assign(period=pd.to_datetime(published["period"]))
    eng = long[long["org_code"] == "ENG"][["metric_id", "period", "value"]]
    m = pub.merge(eng, on=["metric_id", "period"], how="left")
    m["diff"] = (m["value"] - m["published_value"].astype(float)).abs()
    bad = m[m["value"].isna() | (m["diff"] > tol)]
    unchecked = set(long["metric_id"]) - set(pub["metric_id"])
    status = "PASS" if bad.empty and not unchecked else "FAIL"
    detail = (
        f"{len(m) - len(bad)}/{len(m)} within {tol}; mismatches: "
        f"{bad[['metric_id', 'period', 'value', 'published_value']].to_dict('records')}; "
        f"metrics with no published figure: {sorted(unchecked)}"
    )
    return _res("reconcile_england", status, detail)


def run_checks(long: pd.DataFrame, orgs: pd.DataFrame, settings: dict) -> pd.DataFrame:
    c = settings["checks"]
    pub_path = Path(c["published_england"])
    published = pd.read_csv(pub_path) if pub_path.exists() else pd.DataFrame()
    results = [
        completeness(long, orgs),
        duplicates(long),
        valid_ranges(long),
        month_on_month(long, c["mom_warn_points"]),
        reconcile_england(long, published, c["reconcile_tolerance"]),
    ]
    report = pd.DataFrame(results)
    report["checked_at"] = pd.Timestamp.now(tz="Europe/London").strftime("%Y-%m-%d %H:%M")
    return report
