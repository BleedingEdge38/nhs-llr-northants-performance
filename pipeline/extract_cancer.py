"""Download monthly cancer waiting times files (all standards, provider + commissioner).

Two layouts on NHS England's site:
- 2025-26 onwards: one Monthly Combined CSV per month on the year page.
- 2023-24 and 2024-25: each month has its own sub-page with one CSV per table. File names
  carry no month and repeat across months, so they are saved as '<YYYY-MM>_<name>'.
"""

from __future__ import annotations

import re

from pipeline.common import BASE, download, get_links, log, year_pages

INDEX = BASE + "cancer-waiting-times/"
YEAR_SLUG = r"cancer-waiting-times-statistics/?$"
FILES = r"monthly(-combined)?-csv(?!.*old-icb)[^/]*\.csv$"  # combined CSV; skip Old-ICB April 2026
SUB_PAGE = r"cancer-waiting-times-for-([a-z]+)-(20\d\d)-\d\d-final/?$"  # older years, Final only
SUB_FILES = (
    r"/(2\.-28-day-faster-diagnosis-all-routes|4\.-31-day-combined-all-cancers"
    r"|7\.-62-day-combined-all-cancers)-(provider|commissioner)-data[^/]*\.csv$"
)
_MONTHS = ["january", "february", "march", "april", "may", "june", "july",
           "august", "september", "october", "november", "december"]  # fmt: skip


def sub_page_month(url: str) -> str:
    """'...-for-january-2023-24-final/' -> '2024-01' (Jan-Mar fall in the second year)."""
    m = re.search(SUB_PAGE, url, re.IGNORECASE)
    if not m:
        raise ValueError(f"Not a monthly cancer sub-page: {url}")
    month = _MONTHS.index(m.group(1).lower()) + 1
    year = int(m.group(2)) + (1 if month <= 3 else 0)
    return f"{year}-{month:02d}"


def file_links(page: str) -> list[tuple[str, str | None]]:
    """(url, save-as name) for files on a year page and its monthly sub-pages."""
    out: list[tuple[str, str | None]] = [(u, None) for u in get_links(page, FILES)]
    subs = sorted({s.rstrip("/") + "/" for s in get_links(page, SUB_PAGE)})
    for sub in subs:
        prefix = sub_page_month(sub)
        out += [(u, f"{prefix}_{u.rsplit('/', 1)[-1]}") for u in get_links(sub, SUB_FILES)]
    return out


def main() -> None:
    pages = year_pages(INDEX, YEAR_SLUG)
    if not pages:
        raise SystemExit("No yearly cancer pages found - check INDEX and YEAR_SLUG.")
    for page in pages:
        log.info("Cancer page: %s", page)
        for url, name in file_links(page):
            download(url, "cancer", name=name)


if __name__ == "__main__":
    main()
