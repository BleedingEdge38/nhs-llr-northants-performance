"""Download monthly cancer waiting times Combined CSVs (all standards, provider + commissioner)."""

from __future__ import annotations

from pipeline.common import BASE, download, get_links, log, year_pages

INDEX = BASE + "cancer-waiting-times/"
YEAR_SLUG = r"cancer-waiting-times-statistics/?$"
FILES = r"monthly(-combined)?-csv(?!.*old-icb)[^/]*\.csv$"  # combined CSV; skip Old-ICB April 2026
# 2023-24 and 2024-25 put each month on its own sub-page (…-for-october-2023-24-final/)
SUB_PAGE = r"cancer-waiting-times-for-[a-z]+-20\d\d-\d\d-(final|provisional)/?$"


def file_links(page: str) -> list[str]:
    """Data files on a year page, plus those on its monthly sub-pages (older years)."""
    links = set(get_links(page, FILES))
    subs = {s.rstrip("/") + "/" for s in get_links(page, SUB_PAGE)}
    for sub in sorted(subs):
        links |= set(get_links(sub, FILES))
    return sorted(links)


def main() -> None:
    pages = year_pages(INDEX, YEAR_SLUG)
    if not pages:
        raise SystemExit("No yearly cancer pages found - check INDEX and YEAR_SLUG.")
    for page in pages:
        log.info("Cancer page: %s", page)
        for url in file_links(page):
            download(url, "cancer")


if __name__ == "__main__":
    main()
