"""Raw files -> one long table: org_code, metric_id, period, numerator, denominator, value."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from pipeline import config
from pipeline.common import RAW_DIR, log
from pipeline.readers import READERS, ROW_COLS

LONG_COLS = ["org_code", "metric_id", "period", "numerator", "denominator", "value"]


def read_all(settings: dict, raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Run every configured reader over its files. Unfilled sources are skipped with a warning."""
    frames = []
    for src in settings["sources"]:
        if config.unfilled(src):
            log.warning("source %s still has TO_FILL values - skipped", src["id"])
            continue
        files = sorted(raw_dir.glob(src["files"]))
        if not files:
            log.warning("source %s: no files match %s", src["id"], src["files"])
        for f in files:
            frames.append(READERS[src["reader"]](f, src))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=ROW_COLS)


def download_times(log_file: Path = RAW_DIR / "download_log.csv") -> dict[str, str]:
    """Latest download timestamp per file name, from the download log."""
    if not log_file.exists():
        return {}
    log_df = pd.read_csv(log_file, dtype=str)
    return log_df.groupby("file_name")["downloaded_utc"].max().to_dict()


def dedupe_revisions(rows: pd.DataFrame, downloaded: dict[str, str] | None = None) -> pd.DataFrame:
    """Where a month appears in several files, keep one file (see DECISIONS.md).

    Order of preference: Finalised/Final/Revised in the name, then the most recently
    downloaded file (download_log.csv), then the file name.
    """
    downloaded = download_times() if downloaded is None else downloaded
    files = rows[["level", "metric_id", "period", "source_file"]].drop_duplicates().copy()
    files["_final"] = files["source_file"].str.contains(r"(?i)final|revised")
    files["_dl"] = files["source_file"].map(lambda f: downloaded.get(f, ""))
    files = files.sort_values(["_final", "_dl", "source_file"])
    keep = files.groupby(["level", "metric_id", "period"])["source_file"].last().rename("_keep")
    rows = rows.merge(keep.reset_index(), on=["level", "metric_id", "period"])
    return rows[rows["source_file"] == rows["_keep"]].drop(columns="_keep")


def _sum(df: pd.DataFrame, org_code: str) -> pd.DataFrame:
    out = df.groupby(["metric_id", "period"], as_index=False)[["numerator", "denominator"]].sum()
    out["org_code"] = org_code
    return out


def build_long(
    rows: pd.DataFrame, orgs: pd.DataFrame, settings: dict, region_trusts: set[str]
) -> pd.DataFrame:
    """Aggregate provider/commissioner rows to trusts, ICBs, region and England."""
    start = pd.Timestamp(settings["start_period"])
    rows = dedupe_revisions(rows[rows["period"] >= start])
    prov = rows[rows["level"] == "provider"]
    comm = rows[rows["level"] == "commissioner"]
    out = []

    trusts = orgs[orgs["org_type"] == "Acute trust"]["org_code"]
    out.append(
        prov[prov["org_code"].isin(trusts)][
            ["org_code", "metric_id", "period", "numerator", "denominator"]
        ]
    )

    icbs = set(orgs[orgs["org_type"] == "ICB"]["org_code"])
    key = comm["parent_code"].where(comm["parent_code"].isin(icbs), comm["org_code"])
    c = comm.assign(icb=key)
    c = c[c["icb"].isin(icbs) & ~c["metric_id"].isin(settings["icb_from_providers"])]
    out.append(
        c.groupby(["icb", "metric_id", "period"], as_index=False)[["numerator", "denominator"]]
        .sum()
        .rename(columns={"icb": "org_code"})
    )

    mapped = orgs[
        orgs["org_type"].isin(settings["ae_icb_provider_types"]) & orgs["parent_icb"].isin(icbs)
    ][["org_code", "parent_icb"]]
    p = prov[prov["metric_id"].isin(settings["icb_from_providers"])].merge(mapped, on="org_code")
    out.append(
        p.groupby(["parent_icb", "metric_id", "period"], as_index=False)[
            ["numerator", "denominator"]
        ]
        .sum()
        .rename(columns={"parent_icb": "org_code"})
    )

    # Region: use the file's own region column where the source provides one (in_region),
    # otherwise the ODS trust list (etr.csv).
    in_region = prov["in_region"].astype("boolean")
    region_mask = in_region.fillna(prov["org_code"].isin(region_trusts)).astype(bool)
    out.append(_sum(prov[region_mask], settings["region_code"]))
    out.append(_sum(prov, "ENG"))

    long = pd.concat(out, ignore_index=True)
    long = long[long["denominator"] > 0]  # suppressed ("**") or empty: a gap, not 0 / 0
    long["value"] = (long["numerator"] / long["denominator"] * 100).round(4)
    return long[LONG_COLS].sort_values(["metric_id", "org_code", "period"]).reset_index(drop=True)


def region_trust_codes(settings: dict) -> set[str]:
    etr = pd.read_csv(settings["etr_path"], header=None, dtype=str, usecols=[0, 2])
    return set(etr.loc[etr[2] == settings["region_code"], 0])


def main() -> pd.DataFrame:
    s = config.settings()
    rows = read_all(s)
    long = build_long(rows, config.organisations(), s, region_trust_codes(s))
    log.info(
        "long table: %s rows, %s metrics, %s to %s",
        len(long),
        long["metric_id"].nunique(),
        long["period"].min().date(),
        long["period"].max().date(),
    )
    return long


if __name__ == "__main__":
    main()
