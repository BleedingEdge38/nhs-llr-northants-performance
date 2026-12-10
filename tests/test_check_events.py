"""Tests for the events.csv validator."""

from pathlib import Path

import pytest

from pipeline import check_events

HEADER = "date,end_date,label,metrics_affected,source_url,verified\n"


@pytest.fixture
def metrics(tmp_path: Path) -> Path:
    p = tmp_path / "metrics.yaml"
    p.write_text("- id: rtt_18wk\n- id: cancer_62d\n")
    return p


def test_valid_file_passes(tmp_path: Path, metrics: Path) -> None:
    ev = tmp_path / "events.csv"
    ev.write_text(
        HEADER + "2024-01-03,2024-01-09,Strike,rtt_18wk,https://www.england.nhs.uk/x,yes\n"
    )
    assert check_events.find_errors(ev, metrics) == []


def test_bad_rows_are_reported(tmp_path: Path, metrics: Path) -> None:
    ev = tmp_path / "events.csv"
    ev.write_text(
        HEADER
        + "2024-01-09,2024-01-03,End before start,rtt_18wk,https://x,yes\n"
        + "2024-01-03,,Wrong id,cwt_62d,https://x,yes\n"
        + "2024-01-03,,No URL,rtt_18wk,,yes\n"
    )
    errors = check_events.find_errors(ev, metrics)
    assert len(errors) == 3
    assert "cwt_62d" in errors[1]


def test_main_stops_pipeline_on_error(tmp_path: Path, metrics: Path) -> None:
    ev = tmp_path / "events.csv"
    ev.write_text(HEADER + "not-a-date,,x,rtt_18wk,https://x,yes\n")
    with pytest.raises(SystemExit):
        check_events.main(ev, metrics)
