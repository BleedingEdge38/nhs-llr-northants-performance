"""Tests for the link finder, using a saved HTML page so no network is needed."""

from pathlib import Path

import pytest

from pipeline import common
from pipeline.extract_ae import ECDS_SUPP, MONTHLY_CSV
from pipeline.extract_rtt import FULL_EXTRACT

PAGE = "https://www.england.nhs.uk/statistics/statistical-work-areas/example/"
HTML = (Path(__file__).parent / "fixtures" / "sample_year_page.html").read_text()


class _Resp:
    text = HTML


@pytest.fixture(autouse=True)
def _offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(common, "_get", lambda url, **kw: _Resp())


def test_finds_monthly_csv() -> None:
    links = common.get_links(PAGE, MONTHLY_CSV)
    assert len(links) == 1 and links[0].endswith("Monthly-AE-Nov-25-CSV-revised.csv")


def test_finds_ecds_12hr_files_only() -> None:
    links = common.get_links(PAGE, ECDS_SUPP)
    names = [u.rsplit("/", 1)[-1] for u in links]
    assert len(links) == 2  # Supplementary (to Sep 2025) + Performance (from Oct 2025)
    assert not any("Activity" in n for n in names)  # ECDS Activity files must be skipped


def test_relative_link_made_absolute() -> None:
    links = common.get_links(PAGE, FULL_EXTRACT)
    assert links[0].startswith("https://www.england.nhs.uk/statistics/")


def test_finds_rtt_zip_only() -> None:
    links = common.get_links(PAGE, FULL_EXTRACT)
    assert len(links) == 1 and links[0].endswith(".zip")
