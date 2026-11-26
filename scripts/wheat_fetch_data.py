"""Download the public inputs into data/raw and keep a wheat-only PSD extract in data/."""
import io
import pathlib
import urllib.request
import zipfile

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "wheat" / "raw"
UA = {"User-Agent": "Mozilla/5.0"}
SOURCES = {
    "wb-cmo-monthly.xlsx": "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx",
    "fred-cpiaucsl.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL",
}
PSD = "https://apps.fas.usda.gov/psdonline/downloads/psd_grains_pulses_csv.zip"


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        return r.read()


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        (RAW / name).write_bytes(get(url))
        print("saved", name)
    with zipfile.ZipFile(io.BytesIO(get(PSD))) as z:
        member = next(n for n in z.namelist() if n.endswith(".csv"))
        psd = pd.read_csv(z.open(member))
    keep = ["Production", "Beginning Stocks", "Ending Stocks", "Domestic Consumption", "Exports", "Imports"]
    wheat = psd[(psd["Commodity_Description"] == "Wheat") & psd["Attribute_Description"].isin(keep)]
    wheat = wheat[["Country_Name", "Market_Year", "Attribute_Description", "Value"]]
    wheat.to_csv(ROOT / "data" / "wheat" / "psd_wheat.csv", index=False)
    print("saved data/wheat/psd_wheat.csv", len(wheat), "rows")


if __name__ == "__main__":
    main()
