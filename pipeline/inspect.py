"""Show the sheets and header rows of a source's files so you can fill pipeline.yaml.

Usage:  python -m pipeline.inspect dm01_provider
        python -m pipeline.inspect path/to/file.xlsx
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from pipeline import config
from pipeline.common import RAW_DIR


def show(path: Path) -> None:
    print(f"\n=== {path.name} ===")
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path, nrows=5, dtype=str)
        print("columns:", df.columns.tolist())
        print(df.head(3).to_string())
        return
    xl = pd.ExcelFile(path)
    for s in xl.sheet_names:
        raw = xl.parse(s, header=None, nrows=25, dtype=str)
        print(f"\n--- sheet {s!r} (first 25 rows, non-empty cells) ---")
        for i, row in raw.iterrows():
            cells = [c for c in row.tolist() if isinstance(c, str) and c.strip()]
            if cells:
                print(f"row {i:>2}: {cells[:12]}")


def main(arg: str) -> None:
    p = Path(arg)
    if p.exists():
        show(p)
        return
    src = next((s for s in config.settings()["sources"] if s["id"] == arg), None)
    if src is None:
        sys.exit(f"Unknown source id or path: {arg}")
    files = sorted(RAW_DIR.glob(src["files"].replace("TO_FILL", "")))
    for f in files[:1] + files[-1:]:
        show(f)


if __name__ == "__main__":
    main(sys.argv[1])
