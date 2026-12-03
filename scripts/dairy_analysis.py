"""Compute every dairy number quoted in the README; write output/dairy_results.json and the charts.

What is measured is co-movement between the UK wholesale price and the index EEX dairy
futures settle on (the EU wholesale series as a proxy, and the EEX final settlement
prices directly). No futures curve is used, so the variance figures are an upper bound
on what a futures hedge can remove, not a hedge backtest.
"""
import json
import pathlib

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from food_commodity_risk.dairy import cost, data, hedge

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
IMG = ROOT / "docs" / "img"

NOTE = ("Co-movement of monthly-average spot series (UK wholesale price against the EU wholesale "
        "series and the EEX final settlement prices). No futures curve is used: variance_cut is an "
        "upper bound on what a futures hedge can remove, not a hedge backtest.")

# Illustrative private-label lines. Volumes are assumptions, not any retailer's figures.
LINES = {
    "butter": cost.Line("250g block butter", 250, 1_000_000, "butter"),
    "cheddar": cost.Line("400g mild cheddar", 400, 1_500_000, "cheddar"),
}
COVER = 0.6


def main():
    p = data.monthly_panel()
    fx = p["gbp_per_eur"]
    res = {"note": NOTE,
           "sample": {"start": p.index.min().strftime("%Y-%m"), "end": p.index.max().strftime("%Y-%m"), "months": len(p)}}

    # 1. UK butter and SMP against the EU price (the proxy for the index EEX settles on).
    #    Leg: EUR price change at the previous month's GBP/EUR rate, as a futures position pays.
    for prod in ["butter", "smp"]:
        uk, eur = p[f"{prod}_gbp"], p[f"{prod}_eur"]
        fit = hedge.min_variance_fit(uk, eur, gbp_per_eur=fx)
        res[prod] = {
            "ratio": fit.ratios[0], "in_sample_cut": fit.variance_cut, "n": fit.n,
            "oos": hedge.rolling_out_of_sample(uk, eur, gbp_per_eur=fx),
            "basis_vs_eu": hedge.basis_stats(uk, eur * fx),
            # same fit with the currency move on the full notional included, as a physical EU purchase has
            "in_sample_cut_fx_on_notional": hedge.min_variance_fit(uk, eur * fx).variance_cut,
            # timing, both directions: UK change against the EU change one month earlier (lag1)
            # and one month later (lead1)
            "lag1_cut": hedge.min_variance_fit(uk, eur.shift(1), gbp_per_eur=fx.shift(1)).variance_cut,
            "lead1_cut": hedge.min_variance_fit(uk, eur.shift(-1), gbp_per_eur=fx.shift(-1)).variance_cut,
        }

    # 2. Cheddar: no cheddar future, so a two-leg fit on butter (fat) and SMP (protein)
    uk_c = p["cheddar_gbp"]
    legs = p[["butter_eur", "smp_eur"]].rename(columns={"butter_eur": "butter", "smp_eur": "smp"})
    fit_c = hedge.min_variance_fit(uk_c, legs, gbp_per_eur=fx)
    res["cheddar"] = {
        "cross_ratios": dict(zip(legs.columns, fit_c.ratios)),
        "cross_in_sample_cut": fit_c.variance_cut,
        "cross_oos": hedge.rolling_out_of_sample(uk_c, legs, gbp_per_eur=fx),
        "eu_cheddar_oos": hedge.rolling_out_of_sample(uk_c, p["cheddar_eur"], gbp_per_eur=fx),
        "basis_vs_eu": hedge.basis_stats(uk_c, p["cheddar_eur"] * fx),
    }

    # 3. The actual EEX final settlement prices: proxy gap, and the same in-sample fit on the
    #    settlement and on the EU proxy over identical months
    fsp = data.load_eex_fsp()
    eu = data.load_eu_wholesale()
    fxa = data.load_gbp_per_eur()
    uk = data.load_uk_wholesale()
    full = pd.date_range(fsp.index.min(), fsp.index.max(), freq="MS")
    fsp_full = fsp.reindex(full)
    res["eex_check"] = {"notices": len(fsp), "first": fsp.index.min().strftime("%Y-%m"), "last": fsp.index.max().strftime("%Y-%m"),
                        "months_in_range": len(full), "missing_in_range": len(full) - len(fsp)}
    for prod, col in [("butter", "butter_fsp_eur"), ("smp", "smp_fsp_eur")]:
        gap = (fsp[col] / eu[f"{prod}_eur"] - 1).dropna()
        uk_full = uk[f"{prod}_gbp"].reindex(full)
        fit = hedge.min_variance_fit(uk_full, fsp_full[col], gbp_per_eur=fxa)
        proxy = eu[f"{prod}_eur"].reindex(full).where(fsp_full[col].notna())
        fit_proxy = hedge.min_variance_fit(uk_full, proxy, gbp_per_eur=fxa)
        res["eex_check"][prod] = {"eu_proxy_gap_mean": float(gap.mean()), "eu_proxy_gap_sd": float(gap.std()), "n_gap": len(gap),
                                  "uk_vs_settlement_ratio": fit.ratios[0], "uk_vs_settlement_cut": fit.variance_cut, "n_pairs": fit.n,
                                  "uk_vs_eu_proxy_same_months_ratio": fit_proxy.ratios[0],
                                  "uk_vs_eu_proxy_same_months_cut": fit_proxy.variance_cut, "n_pairs_proxy": fit_proxy.n}
        # the timing test of section 1 on the settlement prices; the months missing from the notices shorten it
        for name, k in [("lag1", 1), ("lead1", -1)]:
            f = hedge.min_variance_fit(uk_full, fsp_full[col].shift(k), gbp_per_eur=fxa.shift(k))
            res["eex_check"][prod][f"uk_vs_settlement_{name}_cut"] = f.variance_cut
            res["eex_check"][prod][f"n_pairs_{name}"] = f.n
    settle_legs = fsp_full[["butter_fsp_eur", "smp_fsp_eur"]].rename(columns={"butter_fsp_eur": "butter", "smp_fsp_eur": "smp"})
    fit_cs = hedge.min_variance_fit(uk["cheddar_gbp"].reindex(full), settle_legs, gbp_per_eur=fxa)
    res["eex_check"]["cheddar"] = {"cross_ratios": dict(zip(settle_legs.columns, fit_cs.ratios)),
                                   "cross_in_sample_cut": fit_cs.variance_cut, "n_pairs": fit_cs.n}

    # 4. Market snapshot
    last = uk.index.max()
    yago = last - pd.DateOffset(years=1)
    res["snapshot"] = {"month": last.strftime("%Y-%m")}
    for prod in ["butter", "smp", "cheddar", "cream"]:
        res["snapshot"][prod] = {"gbp_t": float(uk.loc[last, f"{prod}_gbp"]), "yoy": float(uk.loc[last, f"{prod}_gbp"] / uk.loc[yago, f"{prod}_gbp"] - 1)}

    # 5. What it means for two illustrative private-label lines.
    #    monthly_risk is at full cover with the rolling proxy ratios (section 1 and 2).
    #    Lots are sized on the ratios fitted to the EEX settlement prices (section 3),
    #    because that is the index the contracts pay out on.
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
    res["lines"]["butter"]["lots_60pct"] = cost.hedge_lots(b, res["eex_check"]["butter"]["uk_vs_settlement_ratio"], COVER)
    res["lines"]["butter"]["lots_60pct_proxy_ratio"] = cost.hedge_lots(b, res["butter"]["ratio"], COVER)
    c = LINES["cheddar"]
    res["lines"]["cheddar"]["lots_60pct"] = {k: cost.hedge_lots(c, v, COVER) for k, v in res["eex_check"]["cheddar"]["cross_ratios"].items()}
    res["lines"]["cheddar"]["lots_60pct_proxy_ratio"] = {k: cost.hedge_lots(c, v, COVER) for k, v in res["cheddar"]["cross_ratios"].items()}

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
        a.plot(p.index, p["butter_eur"] * fx, color=c2, lw=1.2, label="EU butter in GBP (proxy for the EEX index)")
        a.plot(p.index, p["cheddar_gbp"], color=c3, lw=1.6, label="UK mild cheddar (AHDB)")
        a.set_title("Wholesale prices, GBP/t", color=fg, fontsize=10, loc="left")
        a.legend(frameon=False, fontsize=8, labelcolor=fg)
        b = axes[1]
        names = ["Butter\n(EU butter)", "SMP\n(EU SMP)", "Cheddar\n(EU cheddar)", "Cheddar\n(butter + SMP)"]
        vals = [res["butter"]["oos"]["variance_cut"], res["smp"]["oos"]["variance_cut"],
                res["cheddar"]["eu_cheddar_oos"]["variance_cut"], res["cheddar"]["cross_oos"]["variance_cut"]]
        bars = b.bar(names, [v * 100 for v in vals], color=[c1, c1, c2, c3])
        for bar, v in zip(bars, vals):
            b.text(bar.get_x() + bar.get_width() / 2, max(v, 0) * 100 + 2, f"{v:.0%}", ha="center", color=fg, fontsize=9)
        b.set_ylim(0, 100)
        b.set_title("UK monthly price variance shared with the EU series,\nout of sample (%): upper bound for a futures hedge",
                    color=fg, fontsize=10, loc="left")
        fig.tight_layout()
        # fixed id salt and no creation date: unchanged inputs give byte-identical files
        with plt.rc_context({"svg.hashsalt": "food-commodity-risk"}):
            fig.savefig(IMG / f"hedge-{theme}.svg", facecolor=bg, metadata={"Date": None})
        plt.close(fig)


if __name__ == "__main__":
    main()
