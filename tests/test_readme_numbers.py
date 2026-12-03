"""Every number the README quotes is rebuilt here from output/*.json, in the README's own
formatting, and looked up in the README text. A README that has gone stale against the
committed results fails. A bold number in the README that no phrase here covers also fails.
"""
import datetime as dt
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
README = " ".join((ROOT / "README.md").read_text().split())
D = json.loads((ROOT / "output" / "dairy_results.json").read_text())
W = json.loads((ROOT / "output" / "wheat_results.json").read_text())

MINUS = "−"


def pct(x, digits=0):
    return f"{x:.{digits}%}".replace("-", MINUS)


def spct(x, digits=0):
    return ("+" if x >= 0 else "") + pct(x, digits)


def num(x, digits=2):
    return f"{x:.{digits}f}".replace("-", MINUS)


def gbp(x):
    return f"£{abs(x):,.0f}"


def sgbp(x):
    return ("+" if x >= 0 else MINUS) + gbp(x)


def kgbp(x):
    return f"£{round(x, -3):,.0f}"


def month(ym):
    return dt.date.fromisoformat(ym + "-01").strftime("%b %Y")


def dairy_phrases():
    b, s, c, e, snap, lines = D["butter"], D["smp"], D["cheddar"], D["eex_check"], D["snapshot"], D["lines"]
    eb, es, ec = e["butter"], e["smp"], e["cheddar"]
    bb, sb, cb = b["basis_vs_eu"], s["basis_vs_eu"], c["basis_vs_eu"]
    co = c["cross_oos"]
    lb, lc = lines["butter"], lines["cheddar"]
    eex_span = f"{month(e['first'])} – {month(e['last'])}"
    cheddar_range = (f"butter {num(co['ratio_min'][0])} to {num(co['ratio_max'][0])}, "
                     f"SMP {num(co['ratio_min'][1])} to {num(co['ratio_max'][1])}")
    assert pct(s["in_sample_cut"]) == pct(s["in_sample_cut_fx_on_notional"]), "README says SMP is the same both ways"
    assert c["eu_cheddar_oos"]["variance_cut"] < 0.01, "README says under 1%"
    assert eb["n_pairs"] == es["n_pairs"] == ec["n_pairs"] == eb["n_pairs_proxy"] == es["n_pairs_proxy"]
    assert b["oos"]["n"] == s["oos"]["n"] == co["n"]
    assert bb["last_month"] == sb["last_month"] == cb["last_month"]
    return [
        # results table
        f"(rolling 36-month fit, {b['oos']['n']} months) the EU butter price accounts for "
        f"**{pct(b['oos']['variance_cut'])}** of the monthly variance in the UK butter price, at a ratio of "
        f"**{num(b['ratio'])}** t per tonne",
        f"| And SMP? | **{pct(s['oos']['variance_cut'])}**, ratio **{num(s['ratio'])}** |",
        f"{e['notices']} monthly notices, {eex_span}, giving {eb['n_pairs']} consecutive-month pairs. Fitted in "
        f"sample, the settlement price accounts for **{pct(eb['uk_vs_settlement_cut'])}** of UK butter and "
        f"**{pct(es['uk_vs_settlement_cut'])}** of UK SMP variance, ratio **{num(eb['uk_vs_settlement_ratio'])}** and "
        f"**{num(es['uk_vs_settlement_ratio'])}**. The EU series fitted in sample on the same {eb['n_pairs_proxy']} "
        f"months gives **{pct(eb['uk_vs_eu_proxy_same_months_cut'])}** and "
        f"**{pct(es['uk_vs_eu_proxy_same_months_cut'])}**, ratio **{num(eb['uk_vs_eu_proxy_same_months_ratio'])}** "
        f"and **{num(es['uk_vs_eu_proxy_same_months_ratio'])}**",
        f"Mean gap **{spct(eb['eu_proxy_gap_mean'], 1)}** (butter) and **{spct(es['eu_proxy_gap_mean'], 1)}** (SMP), "
        f"standard deviation **{pct(eb['eu_proxy_gap_sd'], 1)}** and **{pct(es['eu_proxy_gap_sd'], 1)}** over "
        f"{eb['n_gap']} months",
        f"changes the in-sample butter figure from **{pct(b['in_sample_cut'])}** to "
        f"**{pct(b['in_sample_cut_fx_on_notional'])}** (SMP: **{pct(s['in_sample_cut'])}** both ways)",
        f"The same month's EU price change accounts for **{pct(b['in_sample_cut'])}** of butter variance in sample, "
        f"the previous month's for **{pct(b['lag1_cut'])}** and the next month's for **{pct(b['lead1_cut'])}**",
        f"For SMP the three figures are **{pct(s['in_sample_cut'])}**, **{pct(s['lag1_cut'])}** and "
        f"**{pct(s['lead1_cut'])}**",
        f"the previous month's settlement accounts for **{pct(eb['uk_vs_settlement_lag1_cut'])}** "
        f"({eb['n_pairs_lag1']} pairs) and the next month's for **{pct(eb['uk_vs_settlement_lead1_cut'])}** "
        f"({eb['n_pairs_lead1']} pairs)",
        "No: under **1%** out of sample",
        f"**{num(c['cross_ratios']['butter'])} t butter + {num(c['cross_ratios']['smp'])} t SMP** per tonne of "
        f"cheddar accounts for **{pct(co['variance_cut'])}** of the variance out of sample "
        f"({pct(c['cross_in_sample_cut'])} in sample)",
        f"across the {co['n']} rolling 36-month fits the butter weight runs from **{num(co['ratio_min'][0])}** to "
        f"**{num(co['ratio_max'][0])}** and the SMP weight from **{num(co['ratio_min'][1])}** to "
        f"**{num(co['ratio_max'][1])}**",
        f"On the EEX settlement prices ({ec['n_pairs']} pairs, in sample) the fit is "
        f"**{num(ec['cross_ratios']['butter'])} t butter + {num(ec['cross_ratios']['smp'])} t SMP** and "
        f"**{pct(ec['cross_in_sample_cut'])}**",
        f"Butter: mean **{sgbp(bb['mean'])}/t**, s.d. **{gbp(bb['sd'])}**, half-life "
        f"**{num(bb['half_life_months'], 1)} months**. SMP: mean **{sgbp(sb['mean'])}/t**, s.d. **{gbp(sb['sd'])}**, "
        f"half-life **{num(sb['half_life_months'], 1)} months**. Cheddar: mean **{sgbp(cb['mean'])}/t**, s.d. "
        f"**{gbp(cb['sd'])}**, half-life **{num(cb['half_life_months'], 1)} months**, and **{sgbp(cb['last'])}/t** in "
        f"{month(cb['last_month'])}",
        # chart alt text
        f"is {pct(b['oos']['variance_cut'])} for butter, {pct(s['oos']['variance_cut'])} for SMP, under 1% for UK "
        f"cheddar against EU cheddar and {pct(co['variance_cut'])} for UK cheddar against butter and SMP",
        # data and method
        f"{e['missing_in_range']} of the {e['months_in_range']} months not found at the usual address) | {eex_span} |",
        f"The working sample is {month(D['sample']['start'])} – {month(D['sample']['end'])} "
        f"({D['sample']['months']} months)",
        f"roll forward. {b['oos']['n']} test months.",
        f"({num(eb['uk_vs_settlement_ratio'])} for butter)",
        f"It comes from {eb['n_pairs']} in-sample pairs. The EU series gives "
        f"{num(eb['uk_vs_eu_proxy_same_months_ratio'])} on the same months and {num(b['ratio'])} on the full sample",
        # desk note
        f"Prices are AHDB {month(snap['month'])}. Basis figures are {month(bb['last_month'])}",
        f"UK butter **{gbp(snap['butter']['gbp_t'])}/t**, down **{pct(-snap['butter']['yoy'])}** on a year ago; SMP "
        f"**{gbp(snap['smp']['gbp_t'])}/t**, up **{pct(snap['smp']['yoy'])}**; mild cheddar "
        f"**{gbp(snap['cheddar']['gbp_t'])}/t**, up **{pct(snap['cheddar']['yoy'])}**",
        f"UK SMP sits **{gbp(sb['last'])}/t** above the EU price against a 10-year average of {sgbp(sb['mean'])};",
        f"UK cheddar sits **{gbp(cb['last'])}/t** above EU cheddar, about {num(cb['last_z'], 1)} standard deviations",
        f"Raw material is **£{lb['cost_per_pack']:.2f}** a pack of butter and **£{lc['cost_per_pack']:.2f}** a pack "
        f"of cheddar. A 10% move in the wholesale price changes the monthly bill by "
        f"**{kgbp(lb['scenario'][3]['change_vs_base_gbp'])}** on butter and "
        f"**{kgbp(lc['scenario'][3]['change_vs_base_gbp'])}** on cheddar",
        f"the typical one-month swing in the butter bill falls from **{kgbp(lb['monthly_risk']['unhedged_gbp'])}** to "
        f"**{kgbp(lb['monthly_risk']['hedged_gbp'])}** at best. On cheddar, through butter and SMP, it falls from "
        f"**{kgbp(lc['monthly_risk']['unhedged_gbp'])}** to **{kgbp(lc['monthly_risk']['hedged_gbp'])}** at best",
        f"Butter: **{lb['lots_60pct']} lots** of EEX butter ({lb['tonnes_per_month']:.0f} t × 60% × "
        f"{num(eb['uk_vs_settlement_ratio'])} / 5 t). On the EU-series ratio of {num(b['ratio'])} it would be "
        f"{lb['lots_60pct_proxy_ratio']} lots",
        f"Cheddar: **{lc['lots_60pct']['butter']} lots** of EEX butter and **{lc['lots_60pct']['smp']} lots** of EEX "
        f"SMP ({lc['tonnes_per_month']:.0f} t × 60% × {num(ec['cross_ratios']['butter'])} and "
        f"{num(ec['cross_ratios']['smp'])} / 5 t). On the EU-series ratios of {num(c['cross_ratios']['butter'])} and "
        f"{num(c['cross_ratios']['smp'])} it would be {lc['lots_60pct_proxy_ratio']['butter']} and "
        f"{lc['lots_60pct_proxy_ratio']['smp']} lots",
        f"across the rolling fits ({cheddar_range})",
        f"shares {pct(eb['uk_vs_settlement_lag1_cut'])} of the butter variance and one priced a month after "
        f"{pct(eb['uk_vs_settlement_lead1_cut'])}, against {pct(eb['uk_vs_settlement_cut'])} in the same month",
        f"at least a fifth of the variance ({pct(1 - b['oos']['variance_cut'])}) stays with the buyer",
        f"The current UK cheddar premium over the EU ({gbp(cb['last'])}/t)",
        # limitations
        f"(gap s.d. {min(eb['eu_proxy_gap_sd'], es['eu_proxy_gap_sd']) * 100:.0f}–"
        f"{pct(max(eb['eu_proxy_gap_sd'], es['eu_proxy_gap_sd']))})",
        f"The direct EEX check has {eb['n_pairs']} monthly pairs",
        f"on a sample with {e['missing_in_range']} of {e['months_in_range']} months missing, the previous month's "
        f"price shares more of the UK butter variance ({pct(eb['uk_vs_settlement_lag1_cut'])}, "
        f"{eb['n_pairs_lag1']} pairs) than the next month's ({pct(eb['uk_vs_settlement_lead1_cut'])}, "
        f"{eb['n_pairs_lead1']} pairs)",
        f"For SMP the same two figures are {pct(es['uk_vs_settlement_lag1_cut'])} and "
        f"{pct(es['uk_vs_settlement_lead1_cut'])}",
        f"the butter ratio runs from {num(b['oos']['ratio_min'][0])} to {num(b['oos']['ratio_max'][0])} and the SMP "
        f"ratio from {num(s['oos']['ratio_min'][0])} to {num(s['oos']['ratio_max'][0])}",
    ]


def wheat_phrases():
    fits, oos, sets, cur, resp = W["fits"], W["oos"], W["exporter_sets"], W["current"], W["response"]
    single = ["world_stu", "world_ex_china_stu", "exporter_stu"]
    r2 = {k: num(fits[k]["r2"]) for k in fits}
    o2 = {k: num(oos[k]["oos_r2"]) for k in oos}
    span = f"{W['sample']['first_change']}–{W['sample']['last']}"
    full, five, wide = "exporter_stu_brent_urea", sets["five_fixed"], sets["five_plus_black_sea_from_2000"]
    ussr = sets["with_black_sea_and_ussr_all_years"]
    elasticity = num(fits["exporter_stu"]["coefs"]["exporter_stu"])
    year = int(cur["marketing_year"][:4])
    first_m, last_m = cur["months_compared"].split(" vs ")[0].split("-")
    china = W["china_stock_share"]
    assert cur["months_this_year"] == cur["months_prior_year"] == 5, "README says five months"
    assert pct(cur["exporter_stu_with_black_sea"], 1) == pct(cur["exporter_stu_with_black_sea_prev"], 1), "README says flat"
    return [
        # results table
        f"Between **{min(r2[k] for k in single)}** and **{max(r2[k] for k in single)}** of yearly changes in the real "
        f"price, depending on the measure (R², {span}, {W['sample']['years']} years)",
        f"The five traditional exporters give **{r2['exporter_stu']}** in sample and **{o2['exporter_stu']}** out of "
        f"sample, against **{r2['world_stu']}** and **{o2['world_stu']}** for the world and "
        f"**{r2['world_ex_china_stu']}** and **{o2['world_ex_china_stu']}** for the world ex China. Adding Russia, "
        f"Ukraine and Kazakhstan from 2000/01 lowers the exporter figure to **{num(wide['r2'])}** and "
        f"**{num(wide['oos_r2'])}**",
        f"a **10%** fall goes with a **{pct(resp['stu_-10pct'], 1)}** rise in the real price, a **20%** fall with "
        f"**{pct(resp['stu_-20pct'], 1)}** (elasticity {elasticity})",
        f"Adding Brent and urea lifts R² to **{r2[full]}** in sample and **{o2[full]}** out of sample "
        f"({oos[full]['first_year']}–{W['sample']['last']}, {oos[full]['n']} years); the out-of-sample error falls "
        f"from **{num(oos[full]['rmse_naive'] * 100, 1)}** log points (historical average) to "
        f"**{num(oos[full]['rmse_model'] * 100, 1)}** a year. Brent alone also gives **{o2['exporter_stu_brent']}** "
        f"out of sample",
        f"{num(cur['shock_5pct_kt'] / 1000, 1)} Mt off their {cur['marketing_year']} production cuts stocks-to-use "
        f"from **{pct(cur['exporter_stu'], 1)}** to **{pct(cur['stu_after_shock'], 1)}** if it all comes out of "
        f"stocks, which the model prices at about **{spct(cur['price_after_shock'])}**",
        f"{first_m[:3]}–{last_m} against the same five months of {year - 1}: real wheat "
        f"**{spct(cur['price_change_ytd'])}**, Brent **{spct(cur['brent_change_ytd'])}**, urea "
        f"**{spct(cur['urea_change_ytd'])}**. Five-exporter stocks-to-use falls from "
        f"**{pct(cur['exporter_stu_prev'], 1)}** to **{pct(cur['exporter_stu'], 1)}**, and the model predicts "
        f"**{spct(cur['model_change'])}** against the actual {spct(cur['price_change_ytd'])}. With Russia, Ukraine "
        f"and Kazakhstan included, stocks-to-use is flat at **{pct(cur['exporter_stu_with_black_sea'], 1)}**",
        # chart alt text
        f"{r2['world_stu']} for world stocks-to-use, {r2['world_ex_china_stu']} for world ex China, "
        f"{r2['exporter_stu']} for the five exporters, rising to {r2[full]} with Brent and urea added",
        # exporter definition
        f"yearly log changes, {span}:",
        f"| Five traditional exporters, fixed set (headline) | {num(five['r2'])} | {num(five['oos_r2'])} | "
        f"{num(five['elasticity'])} |",
        f"| Five plus Russia, Ukraine, Kazakhstan from 2000/01 | {num(wide['r2'])} | {num(wide['oos_r2'])} | "
        f"{num(wide['elasticity'])} |",
        f"| Five plus Russia, Ukraine, Kazakhstan and the USSR in every year | {num(ussr['r2'])} | "
        f"{num(ussr['oos_r2'])} | {num(ussr['elasticity'])} |",
        f"| World | {r2['world_stu']} | {o2['world_stu']} | {num(fits['world_stu']['coefs']['world_stu'])} |",
        f"| World ex China | {r2['world_ex_china_stu']} | {o2['world_ex_china_stu']} | "
        f"{num(fits['world_ex_china_stu']['coefs']['world_ex_china_stu'])} |",
        f"level with the world measure ({o2['exporter_stu']} against {o2['world_stu']})",
        # for a buyer, limitations
        f"in sample and {o2[full]} out of sample. The rest",
        f"China holds {china['min'] * 100:.0f}–{pct(china['max'])} of the world's wheat stocks "
        f"({china['first_year']}/{(china['first_year'] + 1) % 100} – {china['last_year']}/"
        f"{(china['last_year'] + 1) % 100} on USDA's figures)",
        f"is worth up to about {spct(cur['price_after_shock'])} on the price",
        f"**{cur['marketing_year']}.** On the five-exporter balance",
        f"the model predicts {spct(cur['model_change'])} of the season's {spct(cur['price_change_ytd'])} rise so far",
        f"{W['sample']['years']} annual observations",
    ]


def test_readme_numbers_match_the_committed_results():
    phrases = dairy_phrases() + wheat_phrases()
    missing = [p for p in phrases if p not in README]
    assert not missing, "README does not contain (rerun the scripts and update the README):\n" + "\n".join(missing)


def test_every_bold_number_in_the_readme_is_checked():
    covered = [(m.start(), m.end()) for p in dairy_phrases() + wheat_phrases() for m in re.finditer(re.escape(p), README)]
    # a bold span that opens with a digit, a sign or a pound sign is a quoted result
    unchecked = [m.group(0) for m in re.finditer(rf"\*\*[\d+{MINUS}£][^*]*\*\*", README)
                 if not any(lo <= m.start() and m.end() <= hi for lo, hi in covered)]
    assert not unchecked, f"bold numbers in the README with no check in this file: {unchecked}"


def test_readme_test_count_matches_the_suite():
    # counts test functions, which equals the pytest count while no test is parametrised
    sources = "".join(f.read_text() for f in sorted((ROOT / "tests").glob("test_*.py")))
    n = len(re.findall(r"^def test_", sources, flags=re.M))
    assert f"{n} pytest tests" in README
