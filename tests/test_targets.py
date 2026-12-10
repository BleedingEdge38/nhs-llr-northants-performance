"""Targets parsed from the metrics.yaml layout used in this repo."""

import pandas as pd

from pipeline.load import metrics_table, targets_table

METRICS = [
    {
        "id": "dm01_6wk",
        "name": "DM01",
        "unit": "pct",
        "direction": "lower",
        "source": "x",
        "targets": {"2026/27": 20, "2028/29": 1},
        "england_targets": {"2026/27": 14},
        "target_basis": {"2026/27": "march_value", "2028/29": "march_value"},
        "note": "n",
    },
    {
        "id": "ae_12hr",
        "name": "12h",
        "unit": "pct",
        "direction": "lower",
        "source": "x",
        "targets": {"2026/27": None},
        "target_basis": {"2026/27": "beat_prior_year"},
    },
    {
        "id": "rtt_52wk",
        "name": "52w",
        "unit": "pct",
        "direction": "lower",
        "source": "x",
        "targets": {"2026/27": None},
    },
]


def test_targets_table() -> None:
    t = targets_table(METRICS).set_index(["metric_id", "fin_year", "applies_to"])
    assert t.loc[("dm01_6wk", "2026/27", "all"), "target_value"] == 20
    assert t.loc[("dm01_6wk", "2026/27", "National"), "target_value"] == 14
    assert t.loc[("ae_12hr", "2026/27", "all"), "target_basis"] == "beat_prior_year"
    assert pd.isna(t.loc[("rtt_52wk", "2026/27", "all"), "target_basis"])


def test_metrics_table_has_note_column() -> None:
    assert list(metrics_table(METRICS).columns) == [
        "metric_id",
        "name",
        "unit",
        "direction",
        "source",
        "note",
    ]
