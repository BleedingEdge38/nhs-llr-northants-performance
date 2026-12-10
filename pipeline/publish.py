"""Export tables and views to Parquet for Power BI, plus one Excel workbook for people."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from pipeline.common import log

OUT = Path("data/processed")
TABLES = [
    "fact_performance",
    "dim_org",
    "dim_metric",
    "dim_date",
    "dim_target",
    "dim_event",
    "v_series",
    "v_latest",
    "v_cluster",
    "v_benchmark",
]


def publish(con: duckdb.DuckDBPyConnection, dq_report: pd.DataFrame) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for t in TABLES:
        con.execute(f"COPY (SELECT * FROM {t}) TO '{OUT / t}.parquet' (FORMAT PARQUET)")
    dq_report.to_csv(OUT / "dq_report.csv", index=False)

    with pd.ExcelWriter(OUT / "nhs_performance_data.xlsx") as xw:
        pd.DataFrame(
            {
                "About": [
                    "LLR and Northamptonshire ICB performance - published NHS England data",
                    "Independent portfolio project; not affiliated with the NHS",
                    "Values are percentages; numerator and denominator are counts",
                    "See data_sources.md in the repository for definitions",
                ]
            }
        ).to_excel(xw, sheet_name="README", index=False)
        for t in ["v_latest", "v_cluster", "v_benchmark", "fact_performance", "dim_org"]:
            con.execute(f"SELECT * FROM {t}").df().to_excel(xw, sheet_name=t[:31], index=False)
        dq_report.to_excel(xw, sheet_name="dq_report", index=False)
    log.info("published %s tables to %s", len(TABLES), OUT)
