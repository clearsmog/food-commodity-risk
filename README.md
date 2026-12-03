# Food commodity cost risk for a UK retailer

Two studies of the raw-material cost a UK food retailer carries in its private-label
ranges, built on public data:

1. **Dairy: how far EEX futures can go.** UK butter and cheddar are bought at UK
   wholesale prices, but the liquid dairy futures (EEX butter and skimmed milk powder)
   settle on a continental index in euros. Part 1 measures how closely the UK price moves
   with that index, what the UK–EU basis and the currency add, and what tracks cheddar,
   which has no futures contract. No futures curve is used: the figures are co-movement
   between spot series, an upper bound on what a futures hedge can remove. It ends with
   a desk note: a hedge plan for two illustrative lines and what the numbers mean in a
   supplier negotiation.
2. **Wheat: what the fundamentals explain.** Part 2 builds the USDA world wheat balance,
   measures stocks-to-use three ways (world, world excluding China, the traditional
   exporters), adds oil and fertiliser costs, and tests how much of the yearly move in
   the real wheat price they explain, in and out of sample. It ends with the 2026/27
   season and a supply-shock calculation.

Personal build on public data only. Built with AI coding agents (Claude Code).
31 pytest tests. Pack sizes and volumes in Part 1 are assumptions, not any retailer's
figures.

**Contents:** [Part 1: Dairy](#part-1-dairy-how-closely-uk-costs-track-the-eex-settlement-index) · [Part 2: Wheat](#part-2-wheat-fundamentals-and-the-real-price) · [Run](#run) · [Licence](#licence) · [References](#references)

## Part 1. Dairy: how closely UK costs track the EEX settlement index

### Results at a glance

Every "variance" figure below is the share of the month-to-month change in the UK price
that moves with the reference price. It is the most a futures hedge could remove. It is
not a hedge backtest, because no futures entry prices are used.

| Question | Answer |
|---|---|
| Does UK butter move with EU butter? | Yes. Out of sample (rolling 36-month fit, 93 months) the EU butter price accounts for **79%** of the monthly variance in the UK butter price, at a ratio of **1.07** t per tonne |
| And SMP? | **80%**, ratio **1.07** |
| Against the real EEX final settlement prices? | 56 monthly notices, Feb 2021 – Nov 2026, giving 46 consecutive-month pairs. Fitted in sample, the settlement price accounts for **88%** of UK butter and **87%** of UK SMP variance, ratio **0.91** and **0.90**. The EU series fitted in sample on the same 46 months gives **83%** and **84%**, ratio **1.04** and **1.06** |
| Is the EU (Milk Market Observatory) series a fair proxy for the EEX index? | Mean gap **+0.6%** (butter) and **+0.3%** (SMP), standard deviation **2.8%** and **2.1%** over 55 months |
| Does the currency matter? | Little. A euro futures position carries currency risk on its profit and loss, not on the notional. Adding the currency move on the full notional, as a physical EU purchase carries, changes the in-sample butter figure from **74%** to **75%** (SMP: **79%** both ways) |
| Does timing matter? | Yes, more in one direction than the other. The same month's EU price change accounts for **74%** of butter variance in sample, the previous month's for **20%** and the next month's for **55%**: the UK butter price moves ahead of the EU series. For SMP the three figures are **79%**, **20%** and **26%**. Against the EEX settlement prices the butter lead is absent: the previous month's settlement accounts for **40%** (45 pairs) and the next month's for **27%** (46 pairs). The reference has to price in the same month as the purchase |
| Does EU cheddar track UK cheddar? | No: under **1%** out of sample. The UK and EU cheddar markets move apart |
| What tracks UK cheddar, then? | Its milk components. **0.33 t butter + 0.25 t SMP** per tonne of cheddar accounts for **57%** of the variance out of sample (57% in sample). The weights are unstable: across the 93 rolling 36-month fits the butter weight runs from **0.08** to **0.58** and the SMP weight from **−0.21** to **0.63**. On the EEX settlement prices (46 pairs, in sample) the fit is **0.32 t butter + 0.14 t SMP** and **65%** |
| How wide is the UK–EU basis? | Butter: mean **−£28/t**, s.d. **£201**, half-life **1.9 months**. SMP: mean **−£24/t**, s.d. **£63**, half-life **1.5 months**. Cheddar: mean **+£209/t**, s.d. **£335**, half-life **6.0 months**, and **+£585/t** in Oct 2026 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/hedge-dark.svg">
  <img alt="UK and EU butter prices in GBP track each other closely from 2016 to 2026 while UK cheddar moves on its own path; the share of UK monthly price variance shared with the EU series out of sample, an upper bound for a futures hedge, is 79% for butter, 80% for SMP, under 1% for UK cheddar against EU cheddar and 57% for UK cheddar against butter and SMP" src="docs/img/hedge-light.svg">
</picture>

### Data

| Series | Source | Coverage |
|---|---|---|
| UK wholesale butter, SMP, mild cheddar, bulk cream (GBP/t, monthly survey) | AHDB, *UK wholesale prices* dataset | Jul 2000 – Nov 2026 |
| EU (ex UK) wholesale butter, SMP, cheddar (EUR/t, monthly) | European Commission Milk Market Observatory, via AHDB | Jan 2016 – Oct 2026 |
| GBP per EUR, monthly average | ECB reference rate (`EXR.M.GBP.EUR.SP00.A`) | 2015 – 2026 |
| EEX butter (FABT) and SMP (FASM) final settlement prices | EEX monthly customer notices (free PDFs; 14 of the 70 months not found at the usual address) | Feb 2021 – Nov 2026 |

The working sample is Jan 2016 – Oct 2026 (130 months), where all three monthly series
overlap. EEX settles on its own indices, not on the Commission series, which is why the
proxy gap is measured. EEX's dairy product page describes them: price assessments for
Germany, France and the Netherlands are combined into an unweighted average, and the
final settlement price is the EEX Monthly Index, the arithmetic mean of the weekly index
values published in the month. EEX butter and SMP futures are 5 tonnes a lot. EEX's
notices, those of September 2026 included, give the butter future the product ID FABT;
the specification table on the product page showed FABM when read on 3 Dec 2026.

### Method

- **What is tested.** Whether the monthly change in the UK wholesale price moves with
  the monthly change in the index the futures settle on. Both are monthly-average spot
  series. A futures hedge pays the final settlement price minus the price at which the
  future was bought, and the history of those entry prices is not in the data. So this
  measures the basis risk a hedge cannot remove, and the variance figures are a ceiling
  for hedge effectiveness.
- **Unit of risk.** The monthly change in the UK wholesale price, GBP per tonne. That is
  what moves a buyer's cost from one month's purchases to the next.
- **Reference leg.** The change in the EUR price converted at the previous month's
  GBP/EUR rate. This is the sterling value of the price move on a euro futures position.
  A futures position has no euro notional, so the currency move on the full price is
  left out.
- **Ratio.** Minimum-variance least squares on monthly changes, no intercept: a futures
  position has no drift term to fit.
- **Out of sample.** Fit on the previous 36 months, apply the ratio to the next month,
  roll forward. 93 test months.
- **Which ratio sizes the lots.** The ratio fitted to the EEX settlement prices (0.91
  for butter), because that is the index the contract pays on. It comes from 46 in-sample
  pairs. The EU series gives 1.04 on the same months and 1.07 on the full sample; lot
  counts on that ratio are shown for comparison.
- **Basis.** UK price minus EU price in GBP at the same month's rate, with an AR(1)
  half-life for how fast a gap closes.
- **Cheddar.** Two-leg fit on EU butter (fat) and EU SMP (protein), the components the
  milk in a cheddar is valued on.

### Desk note: two private-label lines

*Illustrative volumes: 1 million 250 g butter blocks a month (250 t) and 1.5 million
400 g mild cheddar packs (600 t). Prices are AHDB Nov 2026. Basis figures are Oct 2026,
the last month of the EU series.*

**Market now.** UK butter **£3,120/t**, down **27%** on a year ago; SMP **£3,120/t**, up
**73%**; mild cheddar **£3,280/t**, up **11%**. Fat has fallen and protein has risen, so
butter and powder now price at parity, which is unusual. UK SMP sits **£134/t** above
the EU price against a 10-year average of −£24; that gap has closed with a half-life of
about six weeks. UK cheddar sits **£585/t** above EU cheddar, about 1.1 standard
deviations above its average premium, and gaps there take about six months to halve.

**What it costs.** Raw material is **£0.78** a pack of butter and **£1.31** a pack of
cheddar. A 10% move in the wholesale price changes the monthly bill by **£78,000** on
butter and **£197,000** on cheddar.

**What a hedge could remove.** At full cover, on the out-of-sample co-movement with the
EU series, the typical one-month swing in the butter bill falls from **£67,000** to
**£31,000** at best. On cheddar, through butter and SMP, it falls from **£78,000** to
**£51,000** at best. A real futures hedge would do no better than this.

**Hedge plan (one delivery month, 60% cover).**
- Butter: **27 lots** of EEX butter (250 t × 60% × 0.91 / 5 t). On the EU-series ratio
  of 1.07 it would be 32 lots.
- Cheddar: **23 lots** of EEX butter and **10 lots** of EEX SMP (600 t × 60% × 0.32 and
  0.14 / 5 t). On the EU-series ratios of 0.33 and 0.25 it would be 24 and 18 lots.
  Both weights have moved widely across the rolling fits (butter 0.08 to 0.58, SMP −0.21
  to 0.63), so refit them each time cover is added.
- Price the hedge in the month the purchase is priced. On the EEX settlement
  prices a reference priced a month before the purchase shares 40% of the butter
  variance and one priced a month after 27%, against 88% in the same month.
- No separate currency hedge is needed for the futures. They have no euro notional;
  only the profit and loss is in euros.

**Venue (as of 3 Dec 2026).** On 8 Sep 2026 EEX and CME Group announced that EEX will
phase out its dairy business and pass the indices behind its futures, the European
butter and SMP indices among them, to CME Group before the end of 2027, subject to
closing conditions. CME Group plans its own European dairy indices, futures and options.
EEX's customer notices of 8 and 30 Sep 2026 make December 2027 the last tradeable
maturity of both the butter and the SMP future. The plan above therefore holds on EEX
for delivery months up to December 2027. Later cover would sit on a CME contract, and
the ratios need refitting once CME publishes what its contracts settle on.

**In the supplier negotiation.**
- Index butter contracts to the EEX butter index and the buyer's price moves with the
  index the futures settle on. Indexed to the AHDB UK price instead, at least a fifth of
  the variance (21%) stays with the buyer as basis.
- Cheddar has no tradeable index. A formula built on butter and SMP (the fat and protein
  values) can be hedged with futures; a formula on a UK cheddar quotation cannot.
- The current UK cheddar premium over the EU (£585/t) is high by its own history:
  evidence for a price review, not a forecast that it will close.

### Limitations

- No futures prices. The test compares monthly-average spot series, so it shows how
  much basis risk is left after a hedge, not what a hedge entered on a given date at a
  given futures price would have paid. Monthly changes in these series are also partly
  predictable, and a futures curve would already price that part.
- Monthly averages only. Daily data would show the intra-month basis this misses.
- The EU series is a proxy for the EEX index (gap s.d. 2–3%). The direct EEX check has 46
  monthly pairs, fitted in sample, not the full sample.
- The AHDB survey reflects spot trade and excludes contracted sales; a retailer's
  supplier contracts may price on lagged or averaged formulas, which changes the
  timing result. The one-month lead of UK butter shows only against the EU series. Against
  the EEX settlement prices, on a sample with 14 of 70 months missing, the previous
  month's price shares more of the UK butter variance (40%, 45 pairs) than the next
  month's (27%, 46 pairs). The lead is therefore not a property of the index the futures
  settle on. For SMP the same two figures are 24% and 31%.
- No transaction costs, margining or liquidity limits. EEX dairy volumes are thin in
  deferred months.
- Ratios drift. Across the rolling 36-month fits the butter ratio runs from 0.96 to 1.16
  and the SMP ratio from 0.91 to 1.35, and the cheddar weights move far more (results
  table). The rolling fit is how this is handled, not solved.

## Part 2. Wheat: fundamentals and the real price

### Results at a glance

| Question | Answer |
|---|---|
| How much does stocks-to-use explain on its own? | Between **0.29** and **0.40** of yearly changes in the real price, depending on the measure (R², 1976–2025, 50 years) |
| Which stocks-to-use? | It depends on who counts as an exporter. The five traditional exporters give **0.40** in sample and **0.30** out of sample, against **0.29** and **0.29** for the world and **0.33** and **0.26** for the world ex China. Adding Russia, Ukraine and Kazakhstan from 2000/01 lowers the exporter figure to **0.32** and **0.20** (table below) |
| Price response | Five-exporter stocks-to-use: a **10%** fall goes with a **7.2%** rise in the real price, a **20%** fall with **15.8%** (elasticity −0.66) |
| Do input costs add anything? | Brent does. Adding Brent and urea lifts R² to **0.52** in sample and **0.43** out of sample (1996–2025, 30 years); the out-of-sample error falls from **20.5** log points (historical average) to **15.5** a year. Brent alone also gives **0.43** out of sample, so urea adds nothing once Brent is in |
| A 5% crop loss in the five exporters? | 13.3 Mt off their 2026/27 production cuts stocks-to-use from **15.2%** to **10.7%** if it all comes out of stocks, which the model prices at about **+26%**: an upper bound, because a price rise also cuts use |
| What about 2026/27 so far? | Jun–Oct 2026 against the same five months of 2025: real wheat **+31%**, Brent **+41%**, urea **−12%**. Five-exporter stocks-to-use falls from **20.3%** to **15.2%**, and the model predicts **+20%** against the actual +31%. With Russia, Ukraine and Kazakhstan included, stocks-to-use is flat at **18.0%**, so this reading depends on the exporter definition |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/fundamentals-dark.svg">
  <img alt="Scatter of yearly changes in five-exporter stocks-to-use against yearly changes in the real wheat price with a downward-sloping fit, and a bar chart of R²: 0.29 for world stocks-to-use, 0.33 for world ex China, 0.40 for the five exporters, rising to 0.52 with Brent and urea added" src="docs/img/fundamentals-light.svg">
</picture>

### Exporter definition

The exporter result is sensitive to the country set. Stocks-to-use alone, yearly log
changes, 1976–2025:

| Stocks-to-use measure | R² in sample | R² out of sample | Elasticity |
|---|---|---|---|
| Five traditional exporters, fixed set (headline) | 0.40 | 0.30 | −0.66 |
| Five plus Russia, Ukraine, Kazakhstan from 2000/01 | 0.32 | 0.20 | −0.60 |
| Five plus Russia, Ukraine, Kazakhstan and the USSR in every year | 0.25 | 0.18 | −0.50 |
| World | 0.29 | 0.29 | −0.87 |
| World ex China | 0.33 | 0.26 | −0.76 |

The headline set is fixed over the whole sample: United States, Canada, Australia,
Argentina and the EU. The USSR was a net wheat importer, and Russia, Ukraine and
Kazakhstan became large exporters only after 2000, so counting them as exporters in the
early years (third row) mixes an importer's balance into the measure. The second row
adds them from 2000/01, which puts a break in the series in that year. The five-exporter
set leads in sample. Out of sample it is level with the world measure (0.30 against
0.29), and the lead goes once the Black Sea exporters are added.

### Data

| Series | Source | Coverage |
|---|---|---|
| Wheat balance by country: production, stocks, domestic consumption, trade (1000 t) | USDA FAS, Production, Supply and Distribution (PSD) database, Nov 2026 release | Marketing years 1960/61 – 2026/27 |
| US hard red winter wheat, Brent crude, urea (monthly, nominal USD) | World Bank, *Commodity Price Data* ("Pink Sheet") | 1960 – Oct 2026 |
| US CPI, all urban consumers (CPIAUCSL) | US BLS via FRED | 1947 – Oct 2026 |

Exporters: United States, Canada, Australia, Argentina and the EU (USDA's EU-15 series
to 1998/99, its European Union series from 1999/2000). Stocks-to-use for exporters is
ending stocks over domestic use plus exports; for the world it is ending stocks over
consumption. Prices are deflated to Oct 2026 dollars and averaged over the June–May
marketing year. FRED has no CPI value for Oct 2025; it is interpolated.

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

- **Read the balance, but don't stop there.** Fundamentals explain about half of a
  year's move in sample and 0.43 out of sample. The rest (weather during the season,
  export policy, the dollar, freight) needs its own view.
- **Ask which stocks-to-use is being quoted.** China holds 42–51% of the world's wheat
  stocks (2020/21 – 2026/27 on USDA's figures) and rarely exports them. Here the
  five-exporter measure explains the most, but the ranking changes with the exporter
  definition, so no single measure should be treated as settled.
- **Size a supply scare.** A 5% crop loss in the five exporters is worth up to about
  +26% on the price on this model; that is a ceiling for a scenario, not a forecast.
- **2026/27.** On the five-exporter balance, Brent and urea the model predicts +20% of
  the season's +31% rise so far. The balance with the Black Sea exporters included shows
  no tightening, so check which exporters are short before treating the rise as
  explained.

### Limitations

- 50 annual observations: wide confidence bands, and the coefficients drift across
  decades.
- The headline exporter set leaves out Russia, now the largest exporter, to keep the
  set fixed. The results move with that choice (table above).
- The EU series changes from EU-15 to the enlarged EU at 1999/2000.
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

## Licence

The code is under the MIT licence (`LICENSE`). The files under `data/` are not: they are
copies of the publishers' own files (56 EEX notices, two AHDB spreadsheets, and the ECB,
USDA, World Bank and FRED downloads), kept so the results can be reproduced, and they
remain their publishers' copyright. `DATA-LICENSE.md` lists each file's publisher, source
and terms.

## References

- AHDB, *UK wholesale prices* and *EU wholesale prices* datasets, ahdb.org.uk/dairy.
- European Central Bank, Data Portal, series EXR.M.GBP.EUR.SP00.A.
- EEX, *Final Settlement Prices for Dairy Futures*, monthly customer information, eex.com.
- EEX, *Dairy Products* (index description and contract specifications),
  eex.com/en/markets/agricultural-markets/dairy-products, read 3 Dec 2026.
- EEX and CME Group, press release *CME Group to Enter European Dairy Market with
  Transition of EEX Dairy Products*, 8 Sep 2026,
  eex.com/fileadmin/Global/News/EEX/EEX_Press_Release/2026/20260908_DairyMarket_Final.pdf.
- EEX, customer information *Reduction of Tradeable Maturities for Dairy Futures*,
  8 Sep 2026, and *Reactivation of tradeable maturities in EEX Butter contracts*,
  30 Sep 2026, eex.com/fileadmin/Global/News/EEX/EEX_Customer_Information/2026/.
- USDA Foreign Agricultural Service, *Production, Supply and Distribution Online*, apps.fas.usda.gov/psdonline.
- World Bank, *Commodity Markets: Pink Sheet monthly historical data*, worldbank.org/en/research/commodity-markets.
- US Bureau of Labor Statistics, *CPI for All Urban Consumers*, via FRED series CPIAUCSL.
