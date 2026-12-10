"""Run the whole pipeline: extract -> transform -> load -> checks -> publish.

python -m pipeline.run_all              # full run including downloads
python -m pipeline.run_all --no-extract # rebuild from files already in data/raw
"""

from __future__ import annotations

import sys

from pipeline import (
    check_events,
    config,
    extract_ae,
    extract_cancer,
    extract_dm01,
    extract_rtt,
    transform,
)
from pipeline.checks import run_checks
from pipeline.common import log
from pipeline.load import load
from pipeline.publish import OUT, publish


def main(extract: bool = True) -> None:
    check_events.main()
    if extract:
        for mod in (extract_ae, extract_rtt, extract_dm01, extract_cancer):
            mod.main()
    long = transform.main()
    report = run_checks(long, config.organisations(), config.settings())
    OUT.mkdir(parents=True, exist_ok=True)
    report.to_csv(OUT / "dq_report_latest_run.csv", index=False)
    print(report[["rule", "status", "detail"]].to_string(index=False))
    if (report["status"] == "FAIL").any():
        log.error("Data-quality check failed - not publishing. Last good data is unchanged.")
        sys.exit(1)
    con = load(long)
    publish(con, report)


if __name__ == "__main__":
    main(extract="--no-extract" not in sys.argv)
