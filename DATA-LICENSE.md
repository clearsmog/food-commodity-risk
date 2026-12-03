# Data licence

The MIT licence in `LICENSE` covers the code and the text and charts written for this
repository. It does not cover the files under `data/`. Those are copies of third-party
publications, kept so that the results can be reproduced. They remain the copyright of
their publishers, and this repository grants no licence to them. To reuse any of the
data, take it from the publisher and follow the publisher's terms.

| Files | Publisher | Source | Terms |
|---|---|---|---|
| `data/dairy/raw/eex_fsp/*.pdf` (56 customer notices) | European Energy Exchange AG (EEX) | `https://www.eex.com/fileadmin/Global/News/EEX/EEX_Customer_Information/<year>/` (file name pattern in `scripts/dairy_fetch_eex_fsp.py`) | [eex.com/en/disclaimer](https://www.eex.com/en/disclaimer) |
| `data/dairy/raw/uk-wholesale-prices.xlsx`, `data/dairy/raw/eu-wholesale-prices.xlsx` | Agriculture and Horticulture Development Board (AHDB). The EU file is AHDB's compilation of European Commission Milk Market Observatory prices | ahdb.org.uk/dairy, *UK wholesale prices* and *EU wholesale prices* | [ahdb.org.uk/terms-and-conditions](https://ahdb.org.uk/terms-and-conditions) |
| `data/dairy/raw/ecb-gbp-eur-monthly.csv` | European Central Bank | ECB Data Portal, series `EXR.M.GBP.EUR.SP00.A` | see the source |
| `data/wheat/psd_wheat.csv` (wheat rows of the grains file) | USDA Foreign Agricultural Service | `https://apps.fas.usda.gov/psdonline/downloads/psd_grains_pulses_csv.zip` | see the source |
| `data/wheat/raw/wb-cmo-monthly.xlsx` | World Bank | `https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx` | see the source |
| `data/wheat/raw/fred-cpiaucsl.csv` | US Bureau of Labor Statistics, via FRED | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL` | see the source |

What the two dairy publishers' terms say, as read on 3 Dec 2026 (a summary, not legal
advice):

- **EEX.** The disclaimer states that the website's content is owned by EEX AG and may
  not be copied, published or distributed without EEX AG's prior written approval. It
  permits a single copy for personal, non-commercial use.
- **AHDB.** Clause 5 of the terms states that AHDB or its licensors own the copyright
  and database rights in the site's content, all rights reserved. It permits downloading
  and use for personal or internal business purposes with AHDB acknowledged as the
  source. Republishing the content, or storing it on another website, needs AHDB's prior
  written permission. Both spreadsheets carry the line "©Agriculture and Horticulture
  Development Board 2026. All rights reserved."

The terms of the other four sources have not been reviewed here.
