"""Download monthly A&E provider CSVs (4-hour) and supplementary ECDS files (12-hour)."""

from __future__ import annotations

from pipeline.common import BASE, download, get_links, log, year_pages

INDEX = BASE + "ae-waiting-times-and-activity/"
YEAR_SLUG = r"ae-attendances-and-emergency-admissions-20\d\d-\d\d/?$"
MONTHLY_CSV = r"\.csv$"  # monthly provider CSVs (incl. 'revised' versions)
ECDS_SUPP = r"(supplementary.?ecds|ecds.?performance).*\.xlsx?$"  # 12-hour tables


def main() -> None:
    pages = year_pages(INDEX, YEAR_SLUG)
    if not pages:
        raise SystemExit("No yearly A&E pages found - check YEAR_SLUG against the live page.")
    for page in pages:
        log.info("A&E page: %s", page)
        for url in get_links(page, MONTHLY_CSV):
            download(url, "ae")
        for url in get_links(page, ECDS_SUPP):
            download(url, "ae_ecds")


if __name__ == "__main__":
    main()
