"""Compute every number quoted in the README and write output/results.json plus charts."""
import json
import pathlib

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from food_commodity_risk.dairy import cost, data, hedge

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
IMG = ROOT / "docs" / "img"

# Illustrative private-label lines. Volumes are assumptions, not Tesco figures.
LINES = {
    "butter": cost.Line("250g block butter", 250, 1_000_000, "butter"),
    "cheddar": cost.Line("400g mild cheddar", 400, 1_500_000, "cheddar"),
}


def main():
    p = data.monthly_panel()
    fx = p["gbp_per_eur"]
    res = {"sample": {"start": p.index.min().strftime("%Y-%m"), "end": p.index.max().strftime("%Y-%m"), "months": len(p)}}

    # 1. Direct hedges: UK butter and SMP against the EU price in GBP (EEX settles on a DE/FR/NL index)
    for prod in ["butter", "smp"]:
        uk, eu_gbp = p[f"{prod}_gbp"], p[f"{prod}_eur"] * fx
        fit = hedge.min_variance_fit(uk, eu_gbp)
        oos = hedge.rolling_out_of_sample(uk, eu_gbp)
        res[prod] = {
            "ratio": fit.ratios[0], "in_sample_cut": fit.variance_cut, "n": fit.n,
            "oos": oos,
            "basis_vs_eu": hedge.basis_stats(uk, eu_gbp),
            "fx_share": hedge.fx_share_of_variance(p[f"{prod}_eur"], fx),
            "lag1_cut": hedge.min_variance_fit(uk, eu_gbp.shift(1)).variance_cut,
        }

    # 2. Cheddar: no cheddar future, so cross-hedge with butter (fat) and SMP (protein)
    uk_c = p["cheddar_gbp"]
    legs = pd.DataFrame({"butter": p["butter_eur"] * fx, "smp": p["smp_eur"] * fx})
    fit_c = hedge.min_variance_fit(uk_c, legs)
    res["cheddar"] = {
        "cross_ratios": dict(zip(legs.columns, fit_c.ratios)),
        "cross_in_sample_cut": fit_c.variance_cut,
        "cross_oos": hedge.rolling_out_of_sample(uk_c, legs),
        "eu_cheddar_oos": hedge.rolling_out_of_sample(uk_c, p["cheddar_eur"] * fx),
        "basis_vs_eu": hedge.basis_stats(uk_c, p["cheddar_eur"] * fx),
    }

    # 3. Check the EU series against the actual EEX final settlement prices
    fsp = data.load_eex_fsp()
    eu = data.load_eu_wholesale()
    fxa = data.load_gbp_per_eur()
    uk = data.load_uk_wholesale()
    full = pd.date_range(fsp.index.min(), fsp.index.max(), freq="MS")
    res["eex_check"] = {"notices": len(fsp), "first": fsp.index.min().strftime("%Y-%m"), "last": fsp.index.max().strftime("%Y-%m")}
    for prod, col in [("butter", "butter_fsp_eur"), ("smp", "smp_fsp_eur")]:
        gap = (fsp[col] / eu[f"{prod}_eur"] - 1).dropna()
        settle_gbp = (fsp[col] * fxa).reindex(full)
        fit = hedge.min_variance_fit(uk[f"{prod}_gbp"].reindex(full), settle_gbp)
        res["eex_check"][prod] = {"eu_proxy_gap_mean": float(gap.mean()), "eu_proxy_gap_sd": float(gap.std()), "n_gap": len(gap),
                                  "uk_vs_settlement_ratio": fit.ratios[0], "uk_vs_settlement_cut": fit.variance_cut, "n_pairs": fit.n}

    # 4. Market snapshot
    last = uk.index.max()
    yago = last - pd.DateOffset(years=1)
    res["snapshot"] = {"month": last.strftime("%Y-%m")}
    for prod in ["butter", "smp", "cheddar", "cream"]:
        res["snapshot"][prod] = {"gbp_t": float(uk.loc[last, f"{prod}_gbp"]), "yoy": float(uk.loc[last, f"{prod}_gbp"] / uk.loc[yago, f"{prod}_gbp"] - 1)}

    # 5. What it means for two illustrative private-label lines
    res["lines"] = {}
    for key, line in LINES.items():
        price = res["snapshot"][key]["gbp_t"]
        o = res[key]["oos"] if key == "butter" else res["cheddar"]["cross_oos"]
        res["lines"][key] = {
            "name": line.name, "tonnes_per_month": line.tonnes_per_month,
            "cost_per_pack": line.cost_per_pack(price),
            "scenario": cost.scenario(line, price),
            "monthly_risk": cost.monthly_cost_risk(line, o["rms_unhedged"], o["rms_hedged"]),
        }
    b = LINES["butter"]
    res["lines"]["butter"]["lots_60pct"] = cost.hedge_lots(b, res["butter"]["ratio"], 0.6)
    c = LINES["cheddar"]
    r = res["cheddar"]["cross_ratios"]
    res["lines"]["cheddar"]["lots_60pct"] = {k: cost.hedge_lots(c, v, 0.6) for k, v in r.items()}

    OUT.mkdir(exist_ok=True)
    (OUT / "dairy_results.json").write_text(json.dumps(res, indent=2, default=float))
    charts(p, res)
    print(json.dumps(res, indent=1, default=lambda x: round(float(x), 4))[:6000])


def charts(p, res):
    IMG.mkdir(parents=True, exist_ok=True)
    fx = p["gbp_per_eur"]
    for theme in ["light", "dark"]:
        fg, bg, grid = ("#1f2937", "#ffffff", "#e5e7eb") if theme == "light" else ("#e5e7eb", "#0d1117", "#30363d")
        c1, c2, c3 = ("#2563eb", "#d97706", "#059669")
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), facecolor=bg)
        for ax in axes:
            ax.set_facecolor(bg); ax.tick_params(colors=fg); ax.set_axisbelow(True); ax.grid(color=grid, lw=0.6)
            for s in ax.spines.values(): s.set_color(grid)
        a = axes[0]
        a.plot(p.index, p["butter_gbp"], color=c1, lw=1.6, label="UK butter (AHDB)")
        a.plot(p.index, p["butter_eur"] * fx, color=c2, lw=1.2, label="EU butter in GBP (hedge leg)")
        a.plot(p.index, p["cheddar_gbp"], color=c3, lw=1.6, label="UK mild cheddar (AHDB)")
        a.set_title("Wholesale prices, GBP/t", color=fg, fontsize=10, loc="left")
        a.legend(frameon=False, fontsize=8, labelcolor=fg)
        b = axes[1]
        names = ["Butter\n(EU butter)", "SMP\n(EU SMP)", "Cheddar\n(EU cheddar)", "Cheddar\n(butter + SMP)"]
        vals = [res["butter"]["oos"]["variance_cut"], res["smp"]["oos"]["variance_cut"],
                res["cheddar"]["eu_cheddar_oos"]["variance_cut"], res["cheddar"]["cross_oos"]["variance_cut"]]
        bars = b.bar(names, [v * 100 for v in vals], color=[c1, c1, c2, c3])
        for bar, v in zip(bars, vals):
            b.text(bar.get_x() + bar.get_width() / 2, v * 100 + 2, f"{v:.0%}", ha="center", color=fg, fontsize=9)
        b.set_ylim(0, 100)
        b.set_title("Monthly cost variance removed, out of sample (%)", color=fg, fontsize=10, loc="left")
        fig.tight_layout()
        fig.savefig(IMG / f"hedge-{theme}.svg", facecolor=bg)
        plt.close(fig)


if __name__ == "__main__":
    main()
