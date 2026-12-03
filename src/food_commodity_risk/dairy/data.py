"""Load the public price series: AHDB UK and EU wholesale dairy prices, ECB GBP/EUR,
and EEX dairy futures final settlement prices.

Every loader returns a monthly DataFrame indexed by month start (Timestamp), one
column per product, with the unit in the column name.
"""

from __future__ import annotations

import pathlib
import re

import pandas as pd
from pypdf import PdfReader

RAW = pathlib.Path(__file__).resolve().parents[3] / "data" / "dairy" / "raw"


def _month_index(col: pd.Series) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(pd.to_datetime(col)).to_period("M").to_timestamp()


def load_uk_wholesale(path: pathlib.Path = RAW / "uk-wholesale-prices.xlsx") -> pd.DataFrame:
    """AHDB UK wholesale prices, GBP/tonne, monthly average of the survey.

    Sheet layout: header rows 6-7, dates in column 1, averages in columns 2, 4, 6, 8
    (bulk cream, butter, SMP, mild cheddar). Bulk cream is GBP/tonne of cream.
    """
    raw = pd.read_excel(path, sheet_name="UK wholesale prices", header=None)
    body = raw.iloc[8:, [1, 2, 4, 6, 8]].copy()
    body.columns = ["month", "cream_gbp", "butter_gbp", "smp_gbp", "cheddar_gbp"]
    body = body[pd.to_datetime(body["month"], errors="coerce").notna()]
    body.index = _month_index(body.pop("month"))
    return body.apply(pd.to_numeric, errors="coerce").dropna(how="all")


def load_eu_wholesale(path: pathlib.Path = RAW / "eu-wholesale-prices.xlsx") -> pd.DataFrame:
    """EU (ex UK) wholesale prices from the EU Milk Market Observatory via AHDB, EUR/tonne."""
    raw = pd.read_excel(path, sheet_name="EU (ex UK) monthly prices", header=None)
    header = raw.iloc[8].tolist()
    body = raw.iloc[9:].copy()
    body = body[pd.to_datetime(body[1], errors="coerce").notna()]
    out = pd.DataFrame(index=_month_index(body[1]))
    for name, key in [("Butter", "butter_eur"), ("SMP", "smp_eur"), ("Cheddar", "cheddar_eur"),
                      ("WMP", "wmp_eur"), ("Whey", "whey_eur")]:
        out[key] = pd.to_numeric(body[header.index(name)], errors="coerce").to_numpy()
    return out.dropna(how="all")


def load_gbp_per_eur(path: pathlib.Path = RAW / "ecb-gbp-eur-monthly.csv") -> pd.Series:
    """ECB reference rate, monthly average, GBP per 1 EUR."""
    df = pd.read_csv(path, usecols=["TIME_PERIOD", "OBS_VALUE"])
    s = pd.Series(df["OBS_VALUE"].to_numpy(), index=pd.to_datetime(df["TIME_PERIOD"]), name="gbp_per_eur")
    return s.sort_index()


# Maturity is written "Jul26" from 2022 and "JUL 21" / "JUNE 21" in 2021 notices.
# Some pypdf versions break "Skimmed Milk Powder" across two lines, hence \s+ inside the names.
_FSP_ROW = re.compile(r"(Butter|Skimmed\s+Milk\s+Powder|Whey\s+Powder)\s+FA(BT|SM|WH)\s+([A-Za-z]{3,4}\s?\d{2})\s+EUR\s+([\d.,]+)")


def parse_fsp_text(text: str) -> dict[str, float]:
    """Pull the final settlement prices out of one EEX customer notice."""
    names = {"BT": "butter_fsp_eur", "SM": "smp_fsp_eur", "WH": "whey_fsp_eur"}
    out: dict[str, float] = {}
    for _, code, _, price in _FSP_ROW.findall(text):
        out[names[code]] = float(price.replace(",", ""))
    return out


def load_eex_fsp(folder: pathlib.Path = RAW / "eex_fsp") -> pd.DataFrame:
    """EEX dairy futures final settlement prices (EUR/tonne), one row per expiry month."""
    rows = {}
    for pdf in sorted(folder.glob("*.pdf")):
        text = " ".join(p.extract_text() or "" for p in PdfReader(pdf).pages)
        prices = parse_fsp_text(text)
        if prices:
            rows[pd.Timestamp(pdf.stem + "-01")] = prices
    return pd.DataFrame.from_dict(rows, orient="index").sort_index()


def monthly_panel() -> pd.DataFrame:
    """UK and EU prices with the EU side converted to GBP at the month's average rate."""
    uk = load_uk_wholesale()
    eu = load_eu_wholesale()
    fx = load_gbp_per_eur()
    df = uk.join(eu, how="inner").join(fx, how="inner")
    for p in ["butter", "smp", "cheddar"]:
        df[f"{p}_eu_gbp"] = df[f"{p}_eur"] * df["gbp_per_eur"]
    return df
