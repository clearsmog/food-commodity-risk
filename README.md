# Hedging UK private-label dairy costs with EU dairy futures

A UK retailer buys butter and cheddar at UK wholesale prices, but the liquid dairy
futures (EEX butter and skimmed milk powder) settle on a continental price index in
euros. This repo measures how much of the UK cost risk those futures actually remove,
what the UK–EU basis and the currency add, and how to hedge cheddar, which has no
futures contract of its own. It ends with a one-page desk note: a hedge plan for two
illustrative private-label lines and what the numbers mean in a supplier negotiation.

Personal build on public data only. Built with AI coding agents (Claude Code).
12 pytest tests. Pack sizes and volumes are assumptions, not any retailer's figures.

## Results at a glance

| Question | Answer |
|---|---|
| Can EU butter hedge UK butter? | Yes. Out of sample (rolling 36-month fit, 93 months) it removes **77%** of the monthly variance in the UK butter price, hedge ratio **1.05** |
| And SMP? | **80%**, hedge ratio **1.05** |
| Against the real EEX final settlement prices? | 56 monthly notices, Feb 2021 – Nov 2026. On 46 consecutive-month pairs the settlement removes **86%** of UK butter and **86%** of UK SMP variance, ratio **0.90** |
| Is the EU (Milk Market Observatory) series a fair proxy for the EEX index? | Mean gap **+0.6%** (butter) and **+0.3%** (SMP), standard deviation **2.8%** and **2.1%** over 55 months |
| Does the currency matter? | Little. FX explains **5%** (butter) and **8%** (SMP) of the monthly variance of the EU price seen in sterling |
| Does timing matter? | Yes. Hedging with the previous month's EU price removes only **20%** of butter variance: the hedge has to price in the same month as the purchase |
| Can EU cheddar hedge UK cheddar? | No: **1%** out of sample. The UK and EU cheddar markets move apart |
| What hedges UK cheddar, then? | Its milk components. **0.32 t butter + 0.26 t SMP** per tonne of cheddar removes **53%** of the variance out of sample (57% in sample) |
| How wide is the UK–EU basis? | Butter: mean **−£28/t**, s.d. **£201**, half-life **1.9 months**. SMP: mean **−£24/t**, s.d. **£63**, half-life **1.5 months**. Cheddar: mean **+£209/t**, s.d. **£335**, half-life **6.0 months**, and **+£585/t** in Oct 2026 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/hedge-dark.svg">
  <img alt="UK and EU butter prices in GBP track each other closely from 2016 to 2026 while UK cheddar moves on its own path; out-of-sample variance removed is 77% for butter, 80% for SMP, 1% for cheddar hedged with EU cheddar and 53% for cheddar hedged with butter and SMP" src="docs/img/hedge-light.svg">
</picture>

## Data

| Series | Source | Coverage |
|---|---|---|
| UK wholesale butter, SMP, mild cheddar, bulk cream (GBP/t, monthly survey) | AHDB, *UK wholesale prices* dataset | Jul 2000 – Nov 2026 |
| EU (ex UK) wholesale butter, SMP, cheddar (EUR/t, monthly) | European Commission Milk Market Observatory, via AHDB | Jan 2016 – Oct 2026 |
| GBP per EUR, monthly average | ECB reference rate (`EXR.M.GBP.EUR.SP00.A`) | 2015 – 2026 |
| EEX butter (FABT) and SMP (FASM) final settlement prices | EEX monthly customer notices (free PDFs; 19 months not found at the usual address) | Feb 2021 – Nov 2026 |

The working sample for the hedge tests is Jan 2016 – Oct 2026 (130 months), where all
three monthly series overlap. EEX settles on its own European index (an unweighted
average of German, French and Dutch price assessments, monthly mean of the weekly index
since Oct 2020), not on the Commission series, which is why the proxy gap is measured.
EEX butter and SMP futures are 5 tonnes a lot.

## Method

- **Unit of risk.** The monthly change in the UK wholesale price, GBP per tonne. That is
  what moves a buyer's cost from one month's purchases to the next.
- **Hedge leg.** The EU price converted at the same month's GBP/EUR rate (FX left open),
  so the hedge result includes the currency.
- **Hedge ratio.** Minimum-variance least squares on monthly changes, no intercept: a
  futures position has no drift term to fit.
- **Out of sample.** Fit on the previous 36 months, apply the ratio to the next month,
  roll forward. 93 test months.
- **Basis.** UK price minus EU price in GBP, with an AR(1) half-life for how fast a gap
  closes.
- **Cheddar.** Two-leg fit on EU butter (fat) and EU SMP (protein), the components the
  milk in a cheddar is valued on.

## Desk note: hedging two private-label lines

*Illustrative volumes: 1 million 250 g butter blocks a month (250 t) and 1.5 million
400 g mild cheddar packs (600 t). Prices are AHDB Nov 2026.*

**Market now.** UK butter **£3,120/t**, down **27%** on a year ago; SMP **£3,120/t**, up
**73%**; mild cheddar **£3,280/t**, up **11%**. Fat has fallen and protein has risen, so
butter and powder now price at parity, which is unusual. UK SMP sits **£134/t** above
the EU price against a 10-year average of −£24; that gap has closed with a half-life of
about six weeks. UK cheddar sits **£585/t** above EU cheddar, about 1.1 standard
deviations above its average premium, and gaps there take about six months to halve.

**What it costs.** Raw material is **£0.78** a pack of butter and **£1.31** a pack of
cheddar. A 10% move in the wholesale price changes the monthly bill by **£78,000** on
butter and **£197,000** on cheddar.

**What a hedge removes.** On the out-of-sample figures, the typical one-month swing in
the butter bill falls from **£67,000** to **£32,000**. On cheddar, hedged through butter
and SMP, it falls from **£78,000** to **£53,000**.

**Hedge plan (one delivery month, 60% cover).**
- Butter: **31 lots** of EEX butter (250 t × 60% × 1.05 / 5 t).
- Cheddar: **23 lots** of EEX butter and **19 lots** of EEX SMP (600 t × 60% × 0.32 and 0.26 / 5 t).
- Price the hedge in the month the purchase is priced. A one-month mismatch leaves most
  of the risk in place.
- Leave the currency open unless the euro exposure is large for other reasons: it
  carries under a tenth of the risk.

**In the supplier negotiation.**
- Index butter contracts to the EEX butter index and the buyer can hedge them almost
  completely. Indexed to the AHDB UK price instead, about a quarter of the variance (23%)
  stays with the buyer as basis.
- Cheddar has no tradeable index. A formula built on butter and SMP (the fat and protein
  values) is hedgeable; a formula on a UK cheddar quotation is not.
- The current UK cheddar premium over the EU (£585/t) is high by its own history:
  evidence for a price review, not a forecast that it will close.

## Limitations

- Monthly averages only. A real hedge is placed on specific dates against specific
  futures months; daily data would show the intra-month basis this misses.
- The EU series is a proxy for the EEX index (gap s.d. 2–3%). The direct EEX check has 46
  monthly pairs, not the full sample.
- The AHDB survey reflects spot trade and excludes contracted sales; a retailer's
  supplier contracts may price on lagged or averaged formulas, which changes the
  timing result.
- No transaction costs, margining or liquidity limits. EEX dairy volumes are thin in
  deferred months.
- Hedge ratios drift: the rolling fit is how this is handled, not solved.

## Run

```bash
uv sync
uv run pytest -q
uv run python scripts/fetch_eex_fsp.py 2021-01 2026-11   # optional: re-download the EEX notices
uv run python scripts/run_analysis.py                    # writes output/results.json and docs/img/
```

The AHDB workbooks, the ECB rate file and the EEX notices are in `data/raw/`, as
downloaded on 26 Nov 2026.

## References

- AHDB, *UK wholesale prices* and *EU wholesale prices* datasets, ahdb.org.uk/dairy.
- European Central Bank, Data Portal, series EXR.M.GBP.EUR.SP00.A.
- EEX, *Final Settlement Prices for Dairy Futures*, monthly customer information, eex.com.
- EEX, customer information on the revised final settlement methodology for butter,
  SMP and whey powder futures (2019, 2020).
