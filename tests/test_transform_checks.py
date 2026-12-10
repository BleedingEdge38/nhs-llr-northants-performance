"""Aggregation and data-quality rule tests."""

import pandas as pd

from pipeline import checks
from pipeline.transform import build_long, dedupe_revisions

ORGS = pd.DataFrame(
    {
        "org_code": ["QK1", "QPM", "RWE", "RNQ", "RNS", "Y60", "ENG"],
        "org_type": [
            "ICB",
            "ICB",
            "Acute trust",
            "Acute trust",
            "Acute trust",
            "Region",
            "National",
        ],
        "parent_icb": ["QK1", "QPM", "QK1", "QPM", "QPM", "", ""],
    }
)
SETTINGS = {
    "start_period": "2023-10-01",
    "region_code": "Y60",
    "icb_from_providers": ["ae_4hr"],
    "ae_icb_provider_types": ["Acute trust"],
}
P = pd.Timestamp("2026-09-01")


def _row(level, org, metric, num, den, parent="", f="file.csv", period=P, in_region=pd.NA):
    return {
        "in_region": in_region,
        "level": level,
        "org_code": org,
        "parent_code": parent,
        "period": period,
        "metric_id": metric,
        "numerator": num,
        "denominator": den,
        "source_file": f,
    }


def test_build_long_aggregates_icb_region_england() -> None:
    rows = pd.DataFrame(
        [
            _row("provider", "RWE", "ae_4hr", 70, 100),
            _row("provider", "RNQ", "ae_4hr", 30, 50),
            _row("provider", "RNS", "ae_4hr", 40, 50),
            _row("provider", "RXX", "ae_4hr", 90, 100),  # trust outside the region
            _row("commissioner", "04C", "rtt_18wk", 60, 100, parent="QK1"),
            _row("commissioner", "QPM", "rtt_18wk", 50, 100),
        ]
    )
    long = build_long(rows, ORGS, SETTINGS, region_trusts={"RWE", "RNQ", "RNS"})
    v = long.set_index(["org_code", "metric_id"])["value"]
    assert v[("QPM", "ae_4hr")] == 70.0  # (30+40)/(50+50)
    assert v[("QK1", "ae_4hr")] == 70.0
    assert v[("Y60", "ae_4hr")] == 70.0  # excludes RXX
    assert v[("ENG", "ae_4hr")] == 76.6667  # 230/300 incl. RXX
    assert v[("QK1", "rtt_18wk")] == 60.0  # sub-ICB rolled up via parent code


def test_region_uses_file_flag_when_present() -> None:
    rows = pd.DataFrame(
        [
            _row("provider", "RWE", "ae_4hr", 70, 100, in_region=True),
            _row("provider", "NNJ07", "ae_4hr", 95, 100, in_region=True),  # not in etr.csv
            _row("provider", "RXX", "ae_4hr", 10, 100, in_region=False),
        ]
    )
    long = build_long(rows, ORGS, SETTINGS, region_trusts={"RWE"})
    assert long.set_index("org_code").loc["Y60", "value"] == 82.5  # 165/200


def test_dedupe_prefers_final_then_latest_download() -> None:
    rows = pd.DataFrame(
        [
            _row(
                "provider", "QK1", "ae_12hr", 5, 100, f="ECDS_Performance_Provisional_Oct-26.xlsx"
            ),
            _row("provider", "QK1", "ae_12hr", 6, 100, f="ECDS_Performance_Finalised_Oct-26.xlsx"),
            _row("provider", "RWE", "ae_4hr", 70, 100, f="September-2026-CSV-AAA.csv"),
            _row("provider", "RWE", "ae_4hr", 71, 100, f="September-2026-CSV-BBB.csv"),
        ]
    )
    log = {
        "September-2026-CSV-AAA.csv": "2026-12-02T10:00:00+00:00",
        "September-2026-CSV-BBB.csv": "2026-11-01T10:00:00+00:00",
    }
    out = dedupe_revisions(rows, log).set_index("metric_id")["numerator"]
    assert out["ae_12hr"] == 6  # finalised beats provisional
    assert out["ae_4hr"] == 70  # most recently downloaded wins


def test_dedupe_prefers_revised() -> None:
    rows = pd.DataFrame(
        [
            _row("provider", "RWE", "ae_4hr", 70, 100, f="AE-Sep-2026.csv"),
            _row("provider", "RWE", "ae_4hr", 72, 100, f="AE-Sep-2026-revised.csv"),
        ]
    )
    out = dedupe_revisions(rows, {})
    assert len(out) == 1 and out.iloc[0]["numerator"] == 72


def _long(values):
    return pd.DataFrame(
        [
            {
                "org_code": o,
                "metric_id": "ae_4hr",
                "period": pd.Timestamp(p),
                "numerator": v,
                "denominator": 100,
                "value": v,
            }
            for o, p, v in values
        ]
    )


def test_checks_catch_problems() -> None:
    long = _long(
        [("ENG", "2026-08-01", 74.0), ("ENG", "2026-09-01", 95.0), ("ENG", "2026-09-01", 95.0)]
    )
    assert checks.duplicates(long)["status"] == "FAIL"
    assert checks.month_on_month(long.drop_duplicates(), 15)["status"] == "WARN"
    orgs = pd.DataFrame({"org_code": ["ENG", "QK1"], "org_type": ["National", "ICB"]})
    assert checks.completeness(long, orgs)["status"] == "FAIL"  # QK1 missing


def test_reconcile_england() -> None:
    long = _long([("ENG", "2026-09-01", 74.43)])
    pub_ok = pd.DataFrame(
        {"metric_id": ["ae_4hr"], "period": ["2026-09-01"], "published_value": [74.4]}
    )
    assert checks.reconcile_england(long, pub_ok, 0.1)["status"] == "PASS"
    pub_bad = pub_ok.assign(published_value=[74.0])
    assert checks.reconcile_england(long, pub_bad, 0.1)["status"] == "FAIL"
    assert checks.reconcile_england(long, pd.DataFrame(), 0.1)["status"] == "FAIL"
