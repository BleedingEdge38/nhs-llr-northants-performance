"""Tests for the cancer extract's link and month handling."""

import re

import pytest

from pipeline.extract_cancer import FILES, SUB_FILES, sub_page_month

SUB = "https://www.england.nhs.uk/statistics/.../cancer-waiting-times-for-{}-final/"


@pytest.mark.parametrize(
    "slug,expected",
    [("october-2023-24", "2023-10"), ("january-2023-24", "2024-01"), ("march-2024-25", "2025-03")],
)
def test_sub_page_month(slug: str, expected: str) -> None:
    assert sub_page_month(SUB.format(slug)) == expected


def test_sub_files_pick_only_all_cancers_tables() -> None:
    names = [
        "2.-28-Day-Faster-Diagnosis-All-Routes-Provider-Data-5.csv",
        "4.-31-Day-Combined-All-Cancers-Commissioner-Data-6.csv",
        "7.-62-Day-Combined-All-Cancers-Provider-Data-1.csv",
        "3.-28-Day-Faster-Diagnosis-By-Route-and-Suspected-Cancer-Provider-Data-5.csv",
        "8.-62-Day-Combined-By-Cancer-Provider-Data-5.csv",
        "1.-Supporting-Information-Provider-Data-5.csv",
        "OCTOBER-2023-CWT-CRS-PROVIDER-WORKBOOK-FINAL.xlsx",
    ]
    picked = [n for n in names if re.search(SUB_FILES, "/x/" + n, re.I)]
    assert picked == names[:3]


def test_files_skip_workbooks_and_old_icb() -> None:
    names = [
        "May-2026-Monthly-Combined-CSV-Provisional.csv",
        "April-2026-Monthly-Combined-CSV-Provisional-New-ICB-Structure.csv",
        "April-2026-Monthly-Combined-CSV-Provisional-Old-ICB-Structure.csv",
        "May-2026-Monthly-Combined-Workbook.xlsx",
    ]
    picked = [n for n in names if re.search(FILES, "/x/" + n, re.I)]
    assert picked == names[:2]


def test_files_skip_single_month_monthly_csv() -> None:
    assert not re.search(FILES, "/x/Monthly-CSV.csv", re.I)  # Sep 2025 duplicate, no month in name
