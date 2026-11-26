"""Year-on-year log-change regressions of the real wheat price on fundamentals.

Changes, not levels: real prices and stocks-to-use both drift for decades, so a
regression in levels picks up trend coincidence (it fits worse here and means less).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm


@dataclass(frozen=True)
class Fit:
    factors: tuple[str, ...]
    coefs: dict[str, float]
    pvalues: dict[str, float]
    r2: float
    adj_r2: float
    n: int
    first_year: int
    last_year: int


def log_changes(df: pd.DataFrame) -> pd.DataFrame:
    return np.log(df).diff().dropna()


def fit(changes: pd.DataFrame, y: str, factors: list[str]) -> Fit:
    d = changes[[y, *factors]].dropna()
    res = sm.OLS(d[y], sm.add_constant(d[factors])).fit()
    return Fit(
        tuple(factors),
        {k: float(v) for k, v in res.params.items()},
        {k: float(v) for k, v in res.pvalues.items()},
        float(res.rsquared), float(res.rsquared_adj), len(d),
        int(d.index.min()), int(d.index.max()),
    )


def expanding_out_of_sample(changes: pd.DataFrame, y: str, factors: list[str], min_years: int = 20) -> dict:
    """Fit on all earlier years, predict the next year's change from that year's
    (final) fundamentals. This tests the price response, not a forecast of the
    fundamentals themselves, which are only known with error during the year."""
    d = changes[[y, *factors]].dropna()
    errs, naive = [], []
    for i in range(min_years, len(d)):
        train, test = d.iloc[:i], d.iloc[i]
        res = sm.OLS(train[y], sm.add_constant(train[factors])).fit()
        pred = res.params["const"] + sum(res.params[f] * test[f] for f in factors)
        errs.append(test[y] - pred)
        naive.append(test[y] - train[y].mean())
    e, n = np.array(errs), np.array(naive)
    return {"rmse_model": float(np.sqrt((e ** 2).mean())), "rmse_naive": float(np.sqrt((n ** 2).mean())),
            "oos_r2": float(1 - (e ** 2).sum() / (n ** 2).sum()), "n": len(e),
            "first_year": int(d.index[min_years])}


def price_response(coef: float, pct_change_in_factor: float) -> float:
    """Percentage price change implied by a percentage change in one factor (log model)."""
    return float(np.exp(coef * np.log(1 + pct_change_in_factor)) - 1)


def supply_shock_to_stu(stocks: float, use: float, shock_tonnes: float) -> float:
    """Stocks-to-use after a production loss that comes out of ending stocks one-for-one.

    An upper bound on the stock drawdown: in practice part of a shortfall is met by
    lower use, which the price rise itself brings about.
    """
    return (stocks - shock_tonnes) / use
