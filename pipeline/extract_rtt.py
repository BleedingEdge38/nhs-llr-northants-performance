"""Download RTT full CSV extracts (zipped) and provide a memory-safe reader."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from pipeline.common import BASE, download, get_links, log, year_pages

INDEX = BASE + "rtt-waiting-times/"
YEAR_SLUG = r"rtt-data-20\d\d-\d\d/?$"
FULL_EXTRACT = r"full.?csv.*\.zip$"


def read_rtt(zip_path: Path) -> pd.DataFrame:
    """Read one full extract in chunks, keeping incomplete pathways (Part_2), Total (C_999).

    All organisations are kept so England can be re-summed for reconciliation.
    """
    keep = []
    for chunk in pd.read_csv(zip_path, chunksize=250_000, dtype=str):
        mask = (chunk["RTT Part Type"] == "Part_2") & (chunk["Treatment Function Code"] == "C_999")
        keep.append(chunk.loc[mask])
    return pd.concat(keep, ignore_index=True)


def main() -> None:
    pages = year_pages(INDEX, YEAR_SLUG)
    if not pages:
        raise SystemExit("No yearly RTT pages found - check YEAR_SLUG against the live page.")
    for page in pages:
        log.info("RTT page: %s", page)
        for url in get_links(page, FULL_EXTRACT):
            download(url, "rtt")


if __name__ == "__main__":
    main()
