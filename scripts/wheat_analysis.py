"""Compute every number quoted in the README; write output/results.json and the chart."""
import json
import pathlib

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from food_commodity_risk.wheat import data, model

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIRST, LAST = 1975, 2025   # last complete marketing year with prices for all 12 months


def build_panel():
    psd = data.load_psd_wheat()
    prices = data.to_real(data.load_wb_monthly(), data.load_cpi())
    my = data.marketing_year_mean(prices)
    panel = pd.concat([data.exporter_stocks_to_use(psd), data.world_stocks_to_use(psd),
                       data.world_stocks_to_use(psd, exclude=("China",)).rename("world_ex_china_stu"),
                       my], axis=1)
    return psd, prices, panel


def main():
    psd, prices, panel = build_panel()
    hist = panel.loc[FIRST:LAST]
    ch = model.log_changes(hist[["wheat_hrw", "exporter_stu", "world_stu", "world_ex_china_stu", "brent", "urea"]])
    specs = {
        "world_stu": ["world_stu"],
        "world_ex_china_stu": ["world_ex_china_stu"],
        "exporter_stu": ["exporter_stu"],
        "exporter_stu_brent": ["exporter_stu", "brent"],
        "exporter_stu_urea": ["exporter_stu", "urea"],
        "exporter_stu_brent_urea": ["exporter_stu", "brent", "urea"],
    }
    res = {"sample": {"first_change": int(ch.index.min()), "last": LAST, "years": len(ch)}, "fits": {}, "oos": {}}
    for k, f in specs.items():
        res["fits"][k] = model.fit(ch, "wheat_hrw", f).__dict__
        res["oos"][k] = model.expanding_out_of_sample(ch, "wheat_hrw", f)

    b = res["fits"]["exporter_stu"]["coefs"]["exporter_stu"]
    res["response"] = {f"stu_{int(s*100)}pct": model.price_response(b, s) for s in (-0.2, -0.1, 0.1)}

    # Current year: USDA's latest balance for the marketing year that began in June 2026
    cur = int(panel.index.max())
    eb = data.balance(psd, data.EXPORTERS)
    stocks, use = eb.loc[cur, "Ending Stocks"], eb.loc[cur, "Domestic Consumption"] + eb.loc[cur, "Exports"]
    shock = 0.05 * eb.loc[cur, "Production"]
    stu_after = model.supply_shock_to_stu(stocks, use, shock)
    # Same months in both years, so harvest-time seasonality does not bias the comparison
    months = prices.index[(prices.index >= f"{cur}-06-01")].intersection(prices.dropna().index)
    prev = months - pd.DateOffset(years=1)
    ytd = {k: float(prices.loc[months, k].mean() / prices.loc[prev, k].mean() - 1) for k in ["wheat_hrw", "brent", "urea"]}
    res["current"] = {
        "marketing_year": f"{cur}/{str(cur + 1)[-2:]}",
        "months_compared": f"{months.min():%b %Y}-{months.max():%b %Y} vs same months a year earlier",
        "exporter_stu": float(panel.loc[cur, "exporter_stu"]),
        "exporter_stu_prev": float(panel.loc[cur - 1, "exporter_stu"]),
        "price_change_ytd": ytd["wheat_hrw"],
        "brent_change_ytd": ytd["brent"],
        "urea_change_ytd": ytd["urea"],
        "exporter_production_kt": float(eb.loc[cur, "Production"]),
        "shock_5pct_kt": float(shock),
        "stu_after_shock": float(stu_after),
        "price_after_shock": model.price_response(b, stu_after / (stocks / use) - 1),
    }
    full = res["fits"]["exporter_stu_brent_urea"]["coefs"]
    c = res["current"]
    c["model_change"] = float(np.exp(full["const"]
                                     + full["exporter_stu"] * np.log(c["exporter_stu"] / c["exporter_stu_prev"])
                                     + full["brent"] * np.log(1 + c["brent_change_ytd"])
                                     + full["urea"] * np.log(1 + c["urea_change_ytd"])) - 1)
    (ROOT / "output").mkdir(exist_ok=True)
    (ROOT / "output" / "wheat_results.json").write_text(json.dumps(res, indent=2))
    chart(hist, ch, res)
    print(json.dumps({k: res[k] for k in ["sample", "response", "current"]}, indent=1))
    for k in specs:
        f, o = res["fits"][k], res["oos"][k]
        print(f"{k:26s} R2 {f['r2']:.2f} adj {f['adj_r2']:.2f} n {f['n']}  OOS R2 {o['oos_r2']:.2f} ({o['first_year']}+, n {o['n']})  coefs {({a: round(v, 2) for a, v in f['coefs'].items()})}")


def chart(hist, ch, res):
    img = ROOT / "docs" / "img"
    img.mkdir(parents=True, exist_ok=True)
    for theme in ["light", "dark"]:
        fg, bg, grid = ("#1f2937", "#ffffff", "#e5e7eb") if theme == "light" else ("#e5e7eb", "#0d1117", "#30363d")
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), facecolor=bg)
        for ax in axes:
            ax.set_facecolor(bg); ax.tick_params(colors=fg); ax.set_axisbelow(True); ax.grid(color=grid, lw=0.6)
            for s in ax.spines.values(): s.set_color(grid)
        a = axes[0]
        a.scatter(ch["exporter_stu"] * 100, ch["wheat_hrw"] * 100, s=16, color="#2563eb")
        x = np.linspace(ch["exporter_stu"].min(), ch["exporter_stu"].max(), 50)
        f = res["fits"]["exporter_stu"]["coefs"]
        a.plot(x * 100, (f["const"] + f["exporter_stu"] * x) * 100, color="#d97706", lw=1.5)
        a.set_xlabel("Change in exporter stocks-to-use (log %)", color=fg, fontsize=9)
        a.set_title("Real wheat price, yearly change (log %), 1976-2025", color=fg, fontsize=10, loc="left")
        b = axes[1]
        names = ["World", "World\nex China", "Exporters", "Exporters\n+ Brent", "Exporters\n+ urea", "Exporters\n+ both"]
        keys = ["world_stu", "world_ex_china_stu", "exporter_stu", "exporter_stu_brent", "exporter_stu_urea", "exporter_stu_brent_urea"]
        vals = [res["fits"][k]["r2"] for k in keys]
        bars = b.bar(names, vals, color=["#9ca3af", "#9ca3af", "#2563eb", "#059669", "#059669", "#059669"])
        for bar, v in zip(bars, vals):
            b.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.2f}", ha="center", color=fg, fontsize=9)
        b.set_ylim(0, 0.6); b.tick_params(axis="x", labelsize=8)
        b.set_title("Share of yearly price changes explained (R²)", color=fg, fontsize=10, loc="left")
        fig.tight_layout()
        fig.savefig(img / f"fundamentals-{theme}.svg", facecolor=bg)
        plt.close(fig)


if __name__ == "__main__":
    main()
