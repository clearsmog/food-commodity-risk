# Food commodity cost risk for a UK retailer

Two studies of the raw-material cost a UK food retailer carries in its private-label
ranges, built on public data:

1. **Dairy: what a hedge removes.** UK butter and cheddar are bought at UK wholesale
   prices, but the liquid dairy futures (EEX butter and skimmed milk powder) settle on a
   continental index in euros. Part 1 measures how much of the UK cost risk those
   futures remove, what the UK–EU basis and the currency add, and how to hedge cheddar,
   which has no futures contract. It ends with a desk note: a hedge plan for two
   illustrative lines and what the numbers mean in a supplier negotiation.
2. **Wheat: what the fundamentals explain.** Part 2 builds the USDA world wheat balance,
   measures stocks-to-use three ways (world, world excluding China, the major
   exporters), adds oil and fertiliser costs, and tests how much of the yearly move in
   the real wheat price they explain, in and out of sample. It ends with the 2026/27
   season and a supply-shock calculation.

Personal build on public data only. Built with AI coding agents (Claude Code).
19 pytest tests. Pack sizes and volumes in Part 1 are assumptions, not any retailer's
figures.

**Contents:** [Part 1: Dairy](#part-1-dairy-hedging-uk-costs-with-eu-futures) · [Part 2: Wheat](#part-2-wheat-fundamentals-and-the-real-price) · [Run](#run) · [References](#references)

## Part 1. Dairy: hedging UK costs with EU futures

### Results at a glance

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

### Data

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

### Method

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

### Desk note: hedging two private-label lines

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

### Limitations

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

## Part 2. Wheat: fundamentals and the real price

### Results at a glance

| Question | Answer |
|---|---|
| How much does stocks-to-use explain on its own? | A quarter to a third of yearly changes in the real price (R² **0.25–0.33**, 1976–2025, 50 years) |
| Which stocks-to-use? | Not the one the desk usually quotes. In yearly changes, world (**0.29**) and world ex China (**0.33**) beat the major exporters (**0.25**). Out of sample the order holds: **0.29**, **0.26**, **0.18** |
| Price response | Exporter stocks-to-use: a **10%** fall goes with a **5.4%** rise in the real price, a **20%** fall with **11.8%** (elasticity −0.50) |
| Do input costs add anything? | Yes. Adding Brent and urea lifts R² to **0.41** in sample and **0.37** out of sample (1996–2025, 30 years); the out-of-sample error falls from **20.5%** (historical average) to **16.2%** a year |
| A 5% crop loss in the exporters? | 19.9 Mt off 2026/27 exporter production cuts stocks-to-use from **18.0%** to **13.2%** if it all comes out of stocks, which the model prices at about **+17%**: an upper bound, because a price rise also cuts use |
| What about 2026/27 so far? | Jun–Oct 2026 against the same months of 2025: real wheat **+30%**, Brent **+39%**, urea **−15%**, exporter stocks-to-use flat. The model explains under **1%** of the rise. Most of this season's move is outside these fundamentals |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/fundamentals-dark.svg">
  <img alt="Scatter of yearly changes in exporter stocks-to-use against yearly changes in the real wheat price with a downward-sloping fit, and a bar chart of R² rising from 0.25 for exporter stocks-to-use alone to 0.41 with Brent and urea added" src="docs/img/fundamentals-light.svg">
</picture>

### Data

| Series | Source | Coverage |
|---|---|---|
| Wheat balance by country: production, stocks, domestic consumption, trade (1000 t) | USDA FAS, Production, Supply and Distribution (PSD) database, Nov 2026 release | Marketing years 1960/61 – 2026/27 |
| US hard red winter wheat, Brent crude, urea (monthly, nominal USD) | World Bank, *Commodity Price Data* ("Pink Sheet") | 1960 – Oct 2026 |
| US CPI, all urban consumers (CPIAUCSL) | US BLS via FRED | 1947 – Oct 2026 |

Major exporters: United States, Canada, Australia, Argentina, the EU (EU-15 in the
early years), Russia, Ukraine and Kazakhstan (the USSR before 1987/88). Stocks-to-use
for exporters is ending stocks over domestic use plus exports; for the world it is
ending stocks over consumption. Prices are deflated to Oct 2026 dollars and averaged
over the June–May marketing year.

### Method

- **Changes, not levels.** Real prices and stocks-to-use both trend over decades, so a
  levels regression picks up coincident trends. Every model here is the year-on-year
  log change of the real price on log changes of the factors.
- **Out of sample.** For each year from 1996, fit on all earlier years and predict that
  year. The benchmark is the historical average change. Each year's *final*
  fundamentals are used, so this tests how the price responds to a known balance, not
  how well the balance itself can be forecast during the season.
- **Input costs.** Brent and urea enter as same-year changes. They co-move with grain
  prices through farm costs and biofuel demand, and also through the general commodity
  cycle; the regression does not separate those.

### For a buyer

- **Read the balance, but don't stop there.** Fundamentals explain about two-fifths of
  a year's move at best. The rest (weather during the season, export policy, the dollar,
  freight) needs its own view.
- **World stocks matter more than the textbook says.** China holds 42–51% of the
  world's wheat stocks in recent years (2020/21 – 2026/27 on USDA's figures) and rarely exports them, which is why the ex-China measure is
  usually preferred to the world total. In this sample it explains the most of the
  three in sample, but not out of sample.
- **Size a supply scare.** A 5% crop loss in the exporters is worth up to about +17% on
  the price on this model; that is a ceiling for a scenario, not a forecast.
- **2026/27.** The season's rise is not in the balance sheet or input costs as measured
  here. That is a reason to look at what is moving the price this year before treating
  it as a new level.

### Limitations

- 50 annual observations: wide confidence bands, and the coefficients drift across
  decades.
- One price: US HRW. European milling wheat (Euronext) and UK feed wheat are not tested
  here.
- Final USDA balances, not the estimates available during each season. A real-time test
  would need the monthly WASDE vintages.
- No dollar index, freight or policy variables.

## Run

```bash
uv sync
uv run pytest -q
uv run python scripts/dairy_analysis.py        # writes output/dairy_results.json and docs/img/hedge-*.svg
uv run python scripts/wheat_analysis.py        # writes output/wheat_results.json and docs/img/fundamentals-*.svg
uv run python scripts/dairy_fetch_eex_fsp.py 2021-01 2026-11   # optional: re-download the EEX notices
uv run python scripts/wheat_fetch_data.py                      # optional: re-download USDA, World Bank and FRED inputs
```

Inputs are in `data/dairy/` and `data/wheat/` as downloaded on 26 Nov 2026.
`data/wheat/psd_wheat.csv` is the wheat-only extract of the USDA file (the full grains
file is 50 MB and is not committed).

## References

- AHDB, *UK wholesale prices* and *EU wholesale prices* datasets, ahdb.org.uk/dairy.
- European Central Bank, Data Portal, series EXR.M.GBP.EUR.SP00.A.
- EEX, *Final Settlement Prices for Dairy Futures*, monthly customer information, eex.com.
- EEX, customer information on the revised final settlement methodology for butter,
  SMP and whey powder futures (2019, 2020).
- USDA Foreign Agricultural Service, *Production, Supply and Distribution Online*, apps.fas.usda.gov/psdonline.
- World Bank, *Commodity Markets: Pink Sheet monthly historical data*, worldbank.org/en/research/commodity-markets.
- US Bureau of Labor Statistics, *CPI for All Urban Consumers*, via FRED series CPIAUCSL.
