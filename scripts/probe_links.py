"""List the live year pages and data-file links for an extract script, and show which match FILES.

Usage:  python -m scripts.probe_links dm01
        python -m scripts.probe_links cancer 2025-26     # pick a year page (default: latest)
"""

from __future__ import annotations

import importlib
import re
import sys

from pipeline.common import get_links, year_pages

DATA_FILES = r"\.(csv|xlsx?|zip)$"


def _year(url: str) -> str:
    m = re.search(r"20\d\d-\d\d", url)
    return m.group(0) if m else ""


def main(name: str, year: str | None = None) -> None:
    mod = importlib.import_module(f"pipeline.extract_{name}")
    print(f"INDEX: {mod.INDEX}")
    pages = year_pages(mod.INDEX, mod.YEAR_SLUG)
    print("YEAR PAGES:", *pages, sep="\n  ")
    if not pages:
        print("\nNo year pages matched YEAR_SLUG. Links on the index page that mention a year:")
        for u in get_links(mod.INDEX, r"20\d\d-\d\d"):
            print("  ", u)
        return
    chosen = [p for p in pages if _year(p) == year] if year else []
    page = chosen[0] if chosen else max(pages, key=_year)
    files = get_links(page, DATA_FILES)
    print(f"\nDATA FILES on {page}  (* = matches FILES)")
    for u in files:
        mark = "*" if re.search(mod.FILES, u, re.IGNORECASE) else " "
        print(f" {mark} {u.rsplit('/', 1)[-1]}")
    if not files:
        print("  (none) - files may sit on monthly sub-pages. Links on this page:")
        for u in get_links(page, r"england\.nhs\.uk/statistics/"):
            print("  ", u)


if __name__ == "__main__":
    main(*sys.argv[1:3])
