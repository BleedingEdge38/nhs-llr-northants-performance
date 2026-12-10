"""Shared helpers: find file links on NHS England pages and download them with a log."""

from __future__ import annotations

import csv
import hashlib
import logging
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urljoin

import requests
from bs4 import BeautifulSoup

RAW_DIR = Path("data/raw")
LOG_FILE = RAW_DIR / "download_log.csv"
BASE = "https://www.england.nhs.uk/statistics/statistical-work-areas/"
# Financial years to collect: 36+ months back to October 2023.
YEARS = ("2023-24", "2024-25", "2025-26", "2026-27")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pipeline")

_session = requests.Session()
_session.headers.update({"User-Agent": "nhs-portfolio-pipeline/1.0 (personal analytics project)"})


def _get(url: str, stream: bool = False, retries: int = 3) -> requests.Response:
    """GET with retries and exponential back-off."""
    for attempt in range(retries):
        try:
            resp = _session.get(url, timeout=120, stream=stream)
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:
            if attempt == retries - 1:
                raise
            wait = 5 * 2**attempt
            log.warning("GET failed (%s), retrying in %ss: %s", exc, wait, url)
            time.sleep(wait)
    raise RuntimeError("unreachable")


def get_links(page_url: str, pattern: str) -> list[str]:
    """Return absolute URLs of <a href> links on page_url whose href matches pattern."""
    soup = BeautifulSoup(_get(page_url).text, "html.parser")
    rx = re.compile(pattern, re.IGNORECASE)
    links = {
        urljoin(page_url, a["href"]) for a in soup.find_all("a", href=True) if rx.search(a["href"])
    }
    return sorted(links)


def year_pages(index_url: str, slug_pattern: str) -> list[str]:
    """Find the yearly sub-pages on a work-area index page, limited to YEARS."""
    pages = {p.rstrip("/") + "/" for p in get_links(index_url, slug_pattern)}  # one per page
    return sorted(p for p in pages if any(y in p for y in YEARS))


def _log_download(dataset: str, url: str, path: Path, sha256: str, status: str) -> None:
    new = not LOG_FILE.exists()
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(
                ["downloaded_utc", "dataset", "file_name", "url", "bytes", "sha256", "status"]
            )
        size = path.stat().st_size if path.exists() else 0
        w.writerow(
            [
                datetime.now(UTC).isoformat(timespec="seconds"),
                dataset,
                path.name,
                url,
                size,
                sha256,
                status,
            ]
        )


def download(url: str, dataset: str, name: str | None = None) -> Path:
    """Download url into data/raw/<dataset>/ unless already present. Returns the local path.

    name: file name to save as (default: the last part of the URL).
    """
    dest_dir = RAW_DIR / dataset
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / (name or unquote(url.rsplit("/", 1)[-1].split("?")[0]))
    if dest.exists():
        log.info("skip (exists): %s", dest.name)
        return dest
    tmp = dest.with_suffix(dest.suffix + ".part")
    digest = hashlib.sha256()
    with _get(url, stream=True) as resp, tmp.open("wb") as f:
        for chunk in resp.iter_content(chunk_size=1 << 20):
            f.write(chunk)
            digest.update(chunk)
    tmp.rename(dest)
    _log_download(dataset, url, dest, digest.hexdigest(), "downloaded")
    log.info("downloaded: %s (%.1f MB)", dest.name, dest.stat().st_size / 1e6)
    time.sleep(1)  # be polite to the server
    return dest
