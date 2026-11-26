"""Find and download EEX monthly dairy final-settlement-price notices (free PDFs).

The notices sit at predictable URLs dated on the last trading day, which is not
published in advance, so every candidate date in the month's last 16 days is tried.
"""
import calendar
import datetime as dt
import pathlib
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / "dairy" / "raw" / "eex_fsp"
BASE = "https://www.eex.com/fileadmin/Global/News/EEX/EEX_Customer_Information"
UA = {"User-Agent": "Mozilla/5.0"}


def candidates(year: int, month: int):
    name = calendar.month_name[month]
    last = calendar.monthrange(year, month)[1]
    for day in range(last, max(last - 16, 0), -1):
        d = dt.date(year, month, day)
        if d.weekday() < 5:
            yield f"{BASE}/{year}/{d:%Y%m%d}_Customer_Information_FSP_Dairy_Futures_{name}_{year}.pdf"


def fetch(ym):
    year, month = ym
    target = OUT / f"{year}-{month:02d}.pdf"
    if target.exists():
        return ym, "cached"
    for url in candidates(year, month):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                body = r.read()
            if body[:4] == b"%PDF":
                target.write_bytes(body)
                return ym, url
        except Exception:
            continue
    return ym, None


def main(start: str, end: str):
    OUT.mkdir(parents=True, exist_ok=True)
    s = dt.date.fromisoformat(start + "-01")
    e = dt.date.fromisoformat(end + "-01")
    months = []
    while s <= e:
        months.append((s.year, s.month))
        s = (s.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    with ThreadPoolExecutor(max_workers=6) as ex:
        for ym, res in ex.map(fetch, months):
            print(f"{ym[0]}-{ym[1]:02d}", res or "MISSING")


if __name__ == "__main__":
    main(*sys.argv[1:3])
