"""Read raw NHS England files into one standard row shape.

Every reader returns ROW_COLS:
    level        provider | commissioner
    org_code     ODS code as published
    parent_code  ICB code when the published code is a sub-ICB location (else empty)
    period       first day of the data month
    metric_id    id from config/metrics.yaml
    numerator    count meeting the metric's definition
    denominator  count of the whole population
    source_file  file the row came from (used to choose between versions)
    in_region    True/False when the file says which region a provider is in, else NA
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd

ROW_COLS = [
    "level",
    "org_code",
    "parent_code",
    "period",
    "metric_id",
    "numerator",
    "denominator",
    "source_file",
    "in_region",
]
ORG_CODE_RX = r"^(?!TOTAL$)[A-Z0-9]{3,6}$"  # ODS codes incl. 6-char GP sites; drops totals
ICB_CODE_RX = r"^Q[A-Z0-9]{2}$"  # ICB codes (QK1, QPM, ...)
PERIOD_OVERRIDES = Path("config/period_overrides.csv")

_MONTHS = [
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
]  # fmt: skip
_MONTH_RX = re.compile(
    r"(?i)(?<![a-z])("
    + "|".join(sorted(_MONTHS + [m[:3] for m in _MONTHS] + ["sept"], key=len, reverse=True))
    + r")[\s_\-]{0,3}(\d{4}|\d{2})(?!\d)"
)


def parse_period(text: Any) -> pd.Timestamp | None:
    """Month start from text like 'MSitAE-SEPTEMBER-2026', 'Feb_26' or '2026-08-01'."""
    s = str(text).strip()
    iso = re.match(r"^(\d{4})-(\d{2})", s)
    if iso:
        return pd.Timestamp(int(iso.group(1)), int(iso.group(2)), 1)
    m = _MONTH_RX.search(s)
    if not m:
        return None
    month = [x[:3] for x in _MONTHS].index(m.group(1).lower()[:3]) + 1
    year = int(m.group(2))
    return pd.Timestamp(year + 2000 if year < 100 else year, month, 1)


def clean_header(name: Any) -> str:
    """Collapse line breaks and repeated spaces in a column header."""
    return re.sub(r"\s+", " ", str(name)).strip()


def _num(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    """Sum columns as numbers; suppressed values ('**', '-') count as 0."""
    return df[cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)


def _require(df: pd.DataFrame, cols: list[str], path: Path) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise KeyError(f"{path.name}: columns {missing} not found. Available: {list(df.columns)}")


def _overrides() -> dict[str, pd.Timestamp]:
    if not PERIOD_OVERRIDES.exists():
        return {}
    o = pd.read_csv(PERIOD_OVERRIDES, dtype=str)
    return {r.file_name: pd.Timestamp(r.period) for r in o.itertuples()}


def period_from_filename(path: Path) -> pd.Timestamp:
    """Data month from the file name, else from config/period_overrides.csv."""
    p = parse_period(path.stem)
    if p is None:
        p = _overrides().get(path.name)
    if p is None:
        raise ValueError(
            f"No data month in file name {path.name!r}. Open the file, find its data month, "
            f"and add a row to {PERIOD_OVERRIDES}: file_name,period (YYYY-MM-01)."
        )
    return p


def _period_for(df: pd.DataFrame, path: Path, period: str) -> pd.Series:
    if period == "filename":
        return pd.Series(period_from_filename(path), index=df.index)
    return df[period].map(parse_period)


def _finish(df: pd.DataFrame, **const: Any) -> pd.DataFrame:
    for k, v in const.items():
        if k not in df:
            df[k] = v
    for col, default in (("parent_code", ""), ("in_region", pd.NA)):
        if col not in df:
            df[col] = default
    df["parent_code"] = df["parent_code"].fillna("")
    df = df[df["org_code"].astype(str).str.match(ORG_CODE_RX)]
    keys = ["level", "org_code", "parent_code", "period", "metric_id", "source_file", "in_region"]
    out = df.groupby(keys, dropna=False, as_index=False)[["numerator", "denominator"]].sum()
    return out[ROW_COLS]


def _region_flag(raw: pd.DataFrame, src: dict) -> pd.Series | None:
    """True where the file's own region column matches src['region_value']."""
    col, rx = src.get("region_col"), src.get("region_value")
    if not col or not rx:
        return None
    return raw[col].astype(str).str.contains(rx, regex=True, case=False, na=False)


def read_ae(path: Path, src: dict) -> pd.DataFrame:
    """A&E monthly provider CSV -> 4-hour rows (numerator = seen within 4 hours)."""
    raw = pd.read_csv(path, dtype=str)
    raw.columns = [clean_header(c) for c in raw.columns]
    att_cols = [c for c in raw.columns if re.search(src["attend_regex"], c)]
    over_cols = [c for c in raw.columns if re.search(src["over4_regex"], c)]
    if not att_cols or not over_cols:
        raise ValueError(f"{path.name}: attendance/over-4h columns not found - check pipeline.yaml")
    att, over = _num(raw, att_cols), _num(raw, over_cols)
    df = pd.DataFrame(
        {
            "org_code": raw[src["org_col"]].str.strip(),
            "period": _period_for(raw, path, src.get("period_col", "filename")),
            "numerator": att - over,
            "denominator": att,
        }
    )
    flag = _region_flag(raw, src)
    if flag is not None:
        df["in_region"] = flag
    return _finish(df, level="provider", metric_id=src["metric_id"], source_file=path.name)


def rtt_measures(df: pd.DataFrame, denominator_col: str) -> pd.DataFrame:
    """Under-18-week and 52+-week counts from the 'Gt xx To yy Weeks' band columns."""
    bands = [c for c in df.columns if c.startswith("Gt ")]
    lower = {c: int(c.split()[1]) for c in bands}
    out = pd.DataFrame(index=df.index)
    out["under18"] = _num(df, [c for c in bands if lower[c] < 18])
    out["over52"] = _num(df, [c for c in bands if lower[c] >= 52])
    out["den"] = pd.to_numeric(df[denominator_col], errors="coerce").fillna(0)
    return out


def read_rtt(path: Path, src: dict) -> pd.DataFrame:
    """RTT full extract -> 18-week and 52-week rows at provider and commissioner level."""
    from pipeline.extract_rtt import read_rtt as read_filtered  # chunked Part_2 / C_999 reader

    raw = read_filtered(path)
    _require(raw, [src["provider_col"], src["commissioner_col"], src["denominator_col"]], path)
    m = rtt_measures(raw, src["denominator_col"])
    period = _period_for(raw, path, src.get("period_col", "filename"))
    flag = _region_flag(raw, src)
    frames = []
    levels = (("provider", src["provider_col"]), ("commissioner", src["commissioner_col"]))
    for level, col in levels:
        for metric, num in (("rtt_18wk", m["under18"]), ("rtt_52wk", m["over52"])):
            df = pd.DataFrame(
                {
                    "org_code": raw[col].str.strip(),
                    "period": period,
                    "numerator": num,
                    "denominator": m["den"],
                }
            )
            if flag is not None and level == "provider":
                df["in_region"] = flag
            frames.append(_finish(df, level=level, metric_id=metric, source_file=path.name))
    return pd.concat(frames, ignore_index=True)


def load_frame(path: Path, src: dict) -> pd.DataFrame:
    """Load a CSV or the matching Excel sheet; find the header row by src['header_marker'].

    A CSV without a header_marker is read with its first row as the header.
    """
    if path.suffix.lower() == ".csv":
        if not src.get("header_marker"):
            df = pd.read_csv(path, dtype=str, encoding_errors="replace")
            df.columns = _unique([clean_header(c) for c in df.columns])
            return df
        raw = pd.read_csv(path, header=None, dtype=str, encoding_errors="replace")
    else:
        xl = pd.ExcelFile(path)
        sheets = [s for s in xl.sheet_names if re.search(src.get("sheet", ".*"), s.strip(), re.I)]
        if not sheets:
            raise ValueError(
                f"{path.name}: no sheet matches {src.get('sheet')!r}: {xl.sheet_names}"
            )
        raw = pd.read_excel(xl, sheet_name=sheets[0], header=None, dtype=str)
    marker = re.compile(src["header_marker"], re.I)
    hits = raw.apply(lambda r: r.map(clean_header).str.contains(marker).any(), axis=1)
    if not hits.any():
        raise ValueError(f"{path.name}: header row containing {src['header_marker']!r} not found")
    h = int(hits.idxmax())
    df = raw.iloc[h + 1 :].reset_index(drop=True)
    df.columns = _unique([clean_header(c) for c in raw.iloc[h]])
    return df


def _unique(names: list[str]) -> list[str]:
    """Make repeated headers unique: the 2nd 'Total' becomes 'Total.1', like pandas does."""
    seen: dict[str, int] = {}
    out = []
    for n in names:
        k = seen.get(n, 0)
        out.append(n if k == 0 else f"{n}.{k}")
        seen[n] = k + 1
    return out


def read_table(path: Path, src: dict) -> pd.DataFrame:
    """Generic reader for ECDS, DM01 and cancer files, driven entirely by pipeline.yaml.

    If src['icb_rows'] is true, rows whose code looks like an ICB (Qxx) are tagged
    'commissioner' and all other rows 'provider', so a sheet holding both is not double counted.
    """
    raw = load_frame(path, src)
    raw = raw.rename(columns=src.get("rename") or {})  # header spelling changed over time
    needed = [src["org_col"], *src["numerator"], *src["denominator"], *(src.get("filters") or {})]
    _require(raw, needed, path)
    for col, rx in (src.get("filters") or {}).items():
        raw = raw[raw[col].astype(str).str.contains(rx, regex=True, na=False)]
    codes = raw[src["org_col"]].astype(str).str.strip()
    df = pd.DataFrame(
        {
            "org_code": codes,
            "period": _period_for(raw, path, src.get("period", "filename")),
            "numerator": _num(raw, src["numerator"]),
            "denominator": _num(raw, src["denominator"]),
        }
    )
    if src.get("icb_rows"):
        df["level"] = codes.str.match(ICB_CODE_RX).map({True: "commissioner", False: "provider"})
    if src.get("parent_col"):
        df["parent_code"] = raw[src["parent_col"]].astype(str).str.strip()
    flag = _region_flag(raw, src)
    if flag is not None:
        df["in_region"] = flag
    return _finish(df, level=src["level"], metric_id=src["metric_id"], source_file=path.name)


READERS = {"ae": read_ae, "rtt": read_rtt, "table": read_table}
