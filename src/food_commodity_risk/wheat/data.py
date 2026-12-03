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

# The five traditional exporters, a fixed set over the whole sample. USDA reports the EU as
# "EU-15" to 1998/99 and "European Union" from 1999/2000, so the two rows never overlap.
EXPORTERS = (
    "United States", "Canada", "Australia", "Argentina",
    "European Union", "EU-15",
)
# Not in the headline set. Russia, Ukraine and Kazakhstan became large exporters only after
# 2000, and the USSR was the largest wheat importer (1986/87: exports 0.5 Mt, domestic use
# 96 Mt). Counting them as exporters in the early years changes the result; the analysis
# script reports that as a sensitivity.
BLACK_SEA = ("Russia", "Ukraine", "Kazakhstan")
USSR = "Union of Soviet Socialist Repu"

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


def exporter_balance(psd: pd.DataFrame, countries: tuple[str, ...] = EXPORTERS,
                     also: tuple[str, ...] = (), also_from: int | None = None) -> pd.DataFrame:
    """Balance of `countries`, plus `also` from marketing year `also_from` onwards."""
    keep = psd["Country_Name"].isin(countries)
    if also:
        keep |= psd["Country_Name"].isin(also) & (psd["Market_Year"] >= also_from)
    return balance(psd[keep])


def exporter_stocks_to_use(psd: pd.DataFrame, countries: tuple[str, ...] = EXPORTERS,
                           also: tuple[str, ...] = (), also_from: int | None = None) -> pd.Series:
    """Ending stocks of the exporters over their domestic use plus exports."""
    b = exporter_balance(psd, countries, also, also_from)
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
    """US CPI, with months FRED leaves blank filled by linear interpolation.

    Oct 2025 has no published value. Left blank, every real price for that month is
    missing and averages silently skip it.
    """
    s = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
    return s.interpolate(limit_area="inside").rename("cpi")


def to_real(prices: pd.DataFrame, cpi: pd.Series) -> pd.DataFrame:
    """Deflate to the last CPI month's dollars."""
    c = cpi.reindex(prices.index)
    return prices.div(c, axis=0) * cpi.dropna().iloc[-1]


def marketing_year_mean(monthly: pd.DataFrame, first_month: int = 6) -> pd.DataFrame:
    """Average over the marketing year that starts in `first_month` (June for wheat),
    labelled by its starting year. `months` is the number of months with a value in
    every column, so a partial or gapped year shows up as fewer than 12."""
    year = [d.year if d.month >= first_month else d.year - 1 for d in monthly.index]
    g = monthly.groupby(year)
    out = g.mean()
    out["months"] = g.count().min(axis=1)
    return out
