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
    assert len(links) == 1 and links[0].endswith("Monthly-AE-September-2026.csv")
    assert links[0].startswith("https://www.england.nhs.uk/")  # relative link made absolute


def test_finds_ecds_file() -> None:
    assert len(common.get_links(PAGE, ECDS_SUPP)) == 1


def test_finds_rtt_zip_only() -> None:
    links = common.get_links(PAGE, FULL_EXTRACT)
    assert len(links) == 1 and links[0].endswith(".zip")
