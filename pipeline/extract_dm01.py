"""Download monthly DM01 diagnostics files (provider and commissioner)."""

from __future__ import annotations

from pipeline.common import BASE, download, get_links, log, year_pages

INDEX = (
    BASE + "diagnostics-waiting-times-and-activity/monthly-diagnostics-waiting-times-and-activity/"
)
YEAR_SLUG = r"monthly-diagnostics-data-20\d\d-\d\d/?$"
FILES = r"(provider|commissioner)(?!-cdc).*\.xlsx?$"  # skip Community Diagnostic Centre files


def main() -> None:
    pages = year_pages(INDEX, YEAR_SLUG)
    if not pages:
        raise SystemExit("No yearly DM01 pages found - check INDEX and YEAR_SLUG on the live site.")
    for page in pages:
        log.info("DM01 page: %s", page)
        for url in get_links(page, FILES):
            download(url, "dm01")


if __name__ == "__main__":
    main()
