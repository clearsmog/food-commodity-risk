"""Find and download EEX monthly dairy final-settlement-price notices (free PDFs).

The notices sit at predictable URLs dated on the last trading day, which is not
published in advance, so every candidate date in the month's last 16 days is tried.
"""
import argparse
import calendar
import datetime as dt
import pathlib
import urllib.error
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
        except urllib.error.HTTPError as err:
            if err.code == 404:   # no notice dated that day: try the next candidate
                continue
            return ym, f"FAILED: HTTP {err.code} {url}"
        if body[:4] == b"%PDF":
            target.write_bytes(body)
            return ym, url
    return ym, None


def month(text: str) -> dt.date:
    try:
        return dt.date.fromisoformat(text + "-01")
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM, got {text!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("start", type=month, help="first expiry month, YYYY-MM")
    parser.add_argument("end", type=month, help="last expiry month, YYYY-MM")
    args = parser.parse_args()
    s, e = args.start, args.end
    OUT.mkdir(parents=True, exist_ok=True)
    months = []
    while s <= e:
        months.append((s.year, s.month))
        s = (s.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    with ThreadPoolExecutor(max_workers=6) as ex:
        for ym, res in ex.map(fetch, months):
            print(f"{ym[0]}-{ym[1]:02d}", res or "MISSING")


if __name__ == "__main__":
    main()
