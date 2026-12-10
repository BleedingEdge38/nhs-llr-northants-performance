"""Reader tests on small synthetic files shaped like NHS England's."""

from pathlib import Path

import pandas as pd
import pytest

from pipeline import readers
from pipeline.readers import clean_header, parse_period, read_ae, read_table, rtt_measures

AE_SRC = {
    "metric_id": "ae_4hr",
    "org_col": "Org Code",
    "period_col": "Period",
    "attend_regex": "^A&E attendances",
    "over4_regex": "^Attendances over 4hrs",
}


@pytest.mark.parametrize(
    "text,expected",
    [
        ("MSitAE-SEPTEMBER-2026", "2026-09-01"),
        ("RTT-September-2026", "2026-09-01"),
        ("Full-CSV-data-file-Aug26-ZIP-3M", "2026-08-01"),
        ("Supplementary-ECDS-Analysis-March-2025", "2025-03-01"),
        ("2026-08-01", "2026-08-01"),
        ("Monthly-Diagnostics-Web-File-Provider-Sept-2026", "2026-09-01"),
    ],
)
def test_parse_period(text: str, expected: str) -> None:
    assert parse_period(text) == pd.Timestamp(expected)


def test_parse_period_ignores_month_inside_words() -> None:
    assert parse_period("Summary-file") is None


def test_read_ae_all_types(tmp_path: Path) -> None:
    f = tmp_path / "Monthly-AE-September-2026.csv"
    pd.DataFrame(
        {
            "Period": ["MSitAE-SEPTEMBER-2026"] * 3,
            "Org Code": ["RWE", "RNS", "TOTAL"],
            "A&E attendances Type 1": [100, 50, 150],
            "A&E attendances Other A&E Department": [20, 0, 20],
            "Attendances over 4hrs Type 1": [40, 10, 50],
            "Attendances over 4hrs Other Department": [2, 0, 2],
        }
    ).to_csv(f, index=False)
    out = read_ae(f, AE_SRC).set_index("org_code")
    assert list(out.index) == ["RNS", "RWE"]  # 'TOTAL' row dropped
    assert out.loc["RWE", "denominator"] == 120
    assert out.loc["RWE", "numerator"] == 120 - 42
    assert out.loc["RWE", "period"] == pd.Timestamp("2026-09-01")


def test_rtt_band_logic() -> None:
    df = pd.DataFrame(
        {
            "Gt 00 To 01 Weeks SUM 1": [5],
            "Gt 17 To 18 Weeks SUM 1": [3],
            "Gt 18 To 19 Weeks SUM 1": [2],
            "Gt 52 To 53 Weeks SUM 1": [4],
            "Gt 104 Weeks SUM 1": [1],
            "Total": [15],
        }
    )
    m = rtt_measures(df, "Total").iloc[0]
    assert (m["under18"], m["over52"], m["den"]) == (8, 5, 15)


def test_read_table_excel_header_detection_and_filter(tmp_path: Path) -> None:
    f = tmp_path / "Monthly-Diagnostics-Web-File-Provider-September-2026.xlsx"
    rows = [
        ["Title text", None, None, None],
        [None, None, None, None],
        ["Provider Code", "Diagnostic Tests", "Number waiting 6+ Weeks", "Total Waiting List"],
        ["RWE", "MRI", "10", "100"],
        ["RWE", "TOTAL", "30", "300"],
        ["RNS", "TOTAL", "5", "50"],
    ]
    pd.DataFrame(rows).to_excel(f, sheet_name="Provider", header=False, index=False)
    src = {
        "metric_id": "dm01_6wk",
        "level": "provider",
        "sheet": "Provider",
        "header_marker": "Total Waiting List",
        "org_col": "Provider Code",
        "period": "filename",
        "filters": {"Diagnostic Tests": "(?i)^total"},
        "numerator": ["Number waiting 6+ Weeks"],
        "denominator": ["Total Waiting List"],
    }
    out = read_table(f, src).set_index("org_code")
    assert out.loc["RWE", "numerator"] == 30 and out.loc["RWE", "denominator"] == 300
    assert out.loc["RNS", "period"] == pd.Timestamp("2026-09-01")


def test_file_name_without_month_needs_override(tmp_path, monkeypatch) -> None:
    name = "ECDS_Performance_Finalised_2026-02-05_101332_7PCF6T.xlsx"
    assert parse_period(Path(name).stem) is None  # publication date is not the data month
    overrides = tmp_path / "period_overrides.csv"
    monkeypatch.setattr(readers, "PERIOD_OVERRIDES", overrides)
    with pytest.raises(ValueError, match="period_overrides"):
        readers.period_from_filename(Path(name))
    overrides.write_text(f"file_name,period\n{name},2025-12-01\n")
    assert readers.period_from_filename(Path(name)) == pd.Timestamp("2025-12-01")


def test_clean_header_removes_line_breaks() -> None:
    assert (
        clean_header("A&E Attendances\n12hr % Denominator") == "A&E Attendances 12hr % Denominator"
    )


def test_ecds_sheet_splits_icb_and_provider_rows(tmp_path: Path) -> None:
    f = tmp_path / "Supplementary-ECDS-Analysis-September-2025-Final.xlsx"
    rows = [
        ["title"] + [None] * 5,
        [
            "Region",
            "Org Code",
            "Org Name",
            "A&E Attendances >12hrs From Arrival",
            "A&E Attendances\n12hr % Denominator",
            "12hr %",
        ],
        ["-", "-", "England", "144114", "1464620", "0.098"],
        ["Midlands", "QK1", "LLR ICB", "900", "10000", "0.09"],
        ["Midlands", "RWE", "UHL", "880", "9500", "0.093"],
        ["East of England", "QH8", "Essex ICB", "2640", "34365", "0.077"],
    ]
    pd.DataFrame(rows).to_excel(
        f, sheet_name="System & Provider Summary - T1", header=False, index=False
    )
    src = {
        "metric_id": "ae_12hr",
        "level": "provider",
        "icb_rows": True,
        "sheet": "System & Provider Summary - T1",
        "header_marker": "12hr % Denominator",
        "org_col": "Org Code",
        "period": "filename",
        "filters": {},
        "numerator": ["A&E Attendances >12hrs From Arrival"],
        "denominator": ["A&E Attendances 12hr % Denominator"],
        "region_col": "Region",
        "region_value": "^Midlands$",
    }
    out = read_table(f, src).set_index("org_code")
    assert out.loc["QK1", "level"] == "commissioner" and out.loc["RWE", "level"] == "provider"
    assert "-" not in out.index  # England summary row dropped
    assert bool(out.loc["RWE", "in_region"]) and not bool(out.loc["QH8", "in_region"])
    assert out.loc["RWE", "period"] == pd.Timestamp("2025-09-01")


def test_six_character_gp_codes_kept(tmp_path: Path) -> None:
    f = tmp_path / "x.csv"
    pd.DataFrame(
        {
            "Period": ["MSitAE-SEPTEMBER-2026"] * 2,
            "Org Code": ["C82009", "NNJ07"],
            "Parent Org": ["NHS ENGLAND MIDLANDS"] * 2,
            "A&E attendances Other A&E Department": [10, 20],
            "Attendances over 4hrs Other Department": [0, 1],
        }
    ).to_csv(f, index=False)
    out = read_ae(f, {**AE_SRC, "region_col": "Parent Org", "region_value": "MIDLANDS"})
    assert set(out["org_code"]) == {"C82009", "NNJ07"} and out["in_region"].all()


def test_ecds_performance_repeated_headers(tmp_path: Path) -> None:
    """Type 1 & 2 and All Type share header names; only the first pair may be used."""
    f = tmp_path / "ECDS_Performance_Finalised_Sept_2026-11-05_053925_GZE0Q8.xlsx"
    rows = [
        ["title"] + [None] * 8,
        [None] * 3 + ["Type 1 & 2 Attendances", None, None, "All Type Attendances", None, None],
        ["Parent Organisation", "Organisation", "Organisation Code", "Total", "Over 12 Hours",
         "Percentage Over 12 Hours", "Total", "Over 12 Hours", "Percentage Over 12 Hours"],
        ["England", "Midlands", "Y60", "300680", "35460", "0.118", "440360", "36155", "0.082"],
        ["Midlands", "NHS LLR ICB", "QK1", "26155", "1745", "0.067", "39205", "1800", "0.046"],
        ["University Hospitals of Leicester", "Total", "RWE", "26155", "1745", "0.067",
         "26155", "1745", "0.067"],
    ]  # fmt: skip
    pd.DataFrame(rows).to_excel(f, sheet_name="12 Hour Performance", header=False, index=False)
    src = {
        "metric_id": "ae_12hr",
        "level": "provider",
        "icb_rows": True,
        "sheet": "12 Hour Performance",
        "header_marker": "Percentage Over 12 Hours",
        "org_col": "Organisation Code",
        "period": "filename",
        "filters": {"Parent Organisation": "^(?!England$)"},
        "numerator": ["Over 12 Hours"],
        "denominator": ["Total"],
    }
    out = read_table(f, src).set_index("org_code")
    assert (out.loc["QK1", "numerator"], out.loc["QK1", "denominator"]) == (1745, 26155)
    assert out.loc["QK1", "level"] == "commissioner"
    assert "Y60" not in out.index  # region rows dropped


def test_csv_with_title_rows_finds_header(tmp_path: Path) -> None:
    f = tmp_path / "2023-10_2.-28-Day-Faster-Diagnosis-All-Routes-Provider-Data-5.csv"
    f.write_text(
        "FOUR WEEK WAIT,,,,,\nOct-23,,,,,\n,,,,,\n"
        ",ODS CODE (1),ACCOUNTABLE PROVIDER,REFERRAL ROUTE,TOTAL,WITHIN 28 DAYS\n"
        ",RWE,UHL,ALL ROUTES,4256,3229\n"
    )
    src = {
        "metric_id": "cancer_fds",
        "level": "provider",
        "header_marker": "^ODS CODE",
        "org_col": "ODS CODE (1)",
        "period": "filename",
        "filters": {"REFERRAL ROUTE": "^ALL ROUTES$"},
        "numerator": ["WITHIN 28 DAYS"],
        "denominator": ["TOTAL"],
    }
    out = read_table(f, src).set_index("org_code")
    assert (out.loc["RWE", "numerator"], out.loc["RWE", "denominator"]) == (3229, 4256)
    assert out.loc["RWE", "period"] == pd.Timestamp("2023-10-01")
