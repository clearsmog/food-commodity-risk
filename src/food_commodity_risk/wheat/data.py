"""Load the public inputs: USDA PSD wheat balances, World Bank monthly prices, US CPI.

The PSD file is 50 MB for all grains, so `scripts/wheat_fetch_data.py` keeps a wheat-only
extract (`data/wheat/psd_wheat.csv`) and only that is committed.
"""

from __future__ import annotations

import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "wheat"
RAW = DATA / "raw"

# Major exporters, with the earlier aggregates USDA reports in their place
# (EU-15 before the European Union series, the USSR before Russia, Ukraine, Kazakhstan).
EXPORTERS = (
    "United States", "Canada", "Australia", "Argentina",
    "European Union", "EU-15",
    "Russia", "Ukraine", "Kazakhstan", "Union of Soviet Socialist Repu",
)

WB_COLUMNS = {"wheat_hrw": "Wheat, US HRW", "brent": "Crude oil, Brent", "urea": "Urea"}


def load_psd_wheat(path: pathlib.Path = DATA / "psd_wheat.csv") -> pd.DataFrame:
    return pd.read_csv(path)


def balance(psd: pd.DataFrame, countries: tuple[str, ...] | None = None) -> pd.DataFrame:
    """Marketing-year balance (1000 t) summed over `countries` (all countries if None)."""
    keep = ["Production", "Ending Stocks", "Domestic Consumption", "Exports"]
    rows = psd[psd["Attribute_Description"].isin(keep)]
    if countries is not None:
        rows = rows[rows["Country_Name"].isin(countries)]
    return rows.groupby(["Market_Year", "Attribute_Description"])["Value"].sum().unstack()


def exporter_stocks_to_use(psd: pd.DataFrame) -> pd.Series:
    """Ending stocks of the major exporters over their domestic use plus exports."""
    b = balance(psd, EXPORTERS)
    return (b["Ending Stocks"] / (b["Domestic Consumption"] + b["Exports"])).rename("exporter_stu")


def world_stocks_to_use(psd: pd.DataFrame, exclude: tuple[str, ...] = ()) -> pd.Series:
    b = balance(psd)
    if exclude:
        b = b - balance(psd, exclude).reindex(b.index).fillna(0)
    return (b["Ending Stocks"] / b["Domestic Consumption"]).rename("world_stu")


def load_wb_monthly(path: pathlib.Path = RAW / "wb-cmo-monthly.xlsx") -> pd.DataFrame:
    """World Bank Pink Sheet monthly nominal prices, USD (wheat and urea per tonne, Brent per barrel)."""
    raw = pd.read_excel(path, sheet_name="Monthly Prices", header=None)
    header = [str(h).strip() for h in raw.iloc[4].tolist()]
    body = raw.iloc[6:]
    body = body[body[0].astype(str).str.match(r"^\d{4}M\d{2}$")]
    idx = pd.to_datetime(body[0].str.replace("M", "-") + "-01")
    out = pd.DataFrame(index=idx)
    for key, name in WB_COLUMNS.items():
        out[key] = pd.to_numeric(body[header.index(name)], errors="coerce").to_numpy()
    return out


def load_cpi(path: pathlib.Path = RAW / "fred-cpiaucsl.csv") -> pd.Series:
    s = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
    return s.rename("cpi")


def to_real(prices: pd.DataFrame, cpi: pd.Series) -> pd.DataFrame:
    """Deflate to the last CPI month's dollars."""
    c = cpi.reindex(prices.index)
    return prices.div(c, axis=0) * cpi.dropna().iloc[-1]


def marketing_year_mean(monthly: pd.DataFrame, first_month: int = 6) -> pd.DataFrame:
    """Average over the marketing year that starts in `first_month` (June for wheat),
    labelled by its starting year, with the month count kept for partial years."""
    year = [d.year if d.month >= first_month else d.year - 1 for d in monthly.index]
    g = monthly.groupby(year)
    out = g.mean()
    out["months"] = g.size()
    return out
