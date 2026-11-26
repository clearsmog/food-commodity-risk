"""Hedge ratios, hedge effectiveness and basis statistics on monthly price changes.

All inputs are price levels in the same currency per tonne; the functions work on
first differences (GBP/t per month), which is what a cost hedge has to offset.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class HedgeFit:
    ratios: tuple[float, ...]   # tonnes of hedge per tonne of exposure, one per hedge leg
    variance_cut: float         # 1 - Var(hedged) / Var(unhedged)
    n: int


def _aligned_changes(exposure: pd.Series, hedges: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    df = pd.concat([exposure.diff().rename("_y"), hedges.diff()], axis=1).dropna()
    return df["_y"].to_numpy(), df.drop(columns="_y").to_numpy()


def min_variance_fit(exposure: pd.Series, hedges: pd.DataFrame | pd.Series) -> HedgeFit:
    """Minimum-variance hedge ratios by least squares on monthly changes, no intercept.

    No intercept because a futures hedge has no drift term to fit: the ratio has to
    offset price changes, not explain an average trend.
    """
    if isinstance(hedges, pd.Series):
        hedges = hedges.to_frame()
    y, X = _aligned_changes(exposure, hedges)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    return HedgeFit(tuple(float(b) for b in beta), float(1 - resid.var() / y.var()), len(y))


def rolling_out_of_sample(exposure: pd.Series, hedges: pd.DataFrame | pd.Series, window: int = 36) -> dict:
    """Fit on the previous `window` months, apply to the next month, roll forward.

    Returns the out-of-sample variance cut and the root-mean-square monthly cost
    change before and after hedging (GBP/t).
    """
    if isinstance(hedges, pd.Series):
        hedges = hedges.to_frame()
    y, X = _aligned_changes(exposure, hedges)
    if len(y) <= window:
        raise ValueError(f"need more than {window} monthly changes, got {len(y)}")
    errors, raw = [], []
    for i in range(window, len(y)):
        beta, *_ = np.linalg.lstsq(X[i - window:i], y[i - window:i], rcond=None)
        errors.append(y[i] - X[i] @ beta)
        raw.append(y[i])
    e, r = np.array(errors), np.array(raw)
    return {
        "variance_cut": float(1 - e.var() / r.var()),
        "rms_unhedged": float(np.sqrt((r ** 2).mean())),
        "rms_hedged": float(np.sqrt((e ** 2).mean())),
        "n": len(e),
    }


def basis_stats(exposure: pd.Series, reference: pd.Series) -> dict:
    """Level basis (exposure minus reference) with an AR(1) half-life in months."""
    basis = (exposure - reference).dropna()
    lagged, change = basis.shift(1).dropna(), basis.diff().dropna()
    slope = np.polyfit(lagged.to_numpy(), change.loc[lagged.index].to_numpy(), 1)[0]
    phi = 1 + slope
    half_life = float(np.log(0.5) / np.log(phi)) if 0 < phi < 1 else float("inf")
    return {
        "mean": float(basis.mean()),
        "sd": float(basis.std()),
        "last": float(basis.iloc[-1]),
        "last_month": basis.index[-1].strftime("%Y-%m"),
        "ar1": float(phi),
        "half_life_months": half_life,
    }


def fx_share_of_variance(price_eur: pd.Series, gbp_per_eur: pd.Series) -> float:
    """Share of the monthly variance of a EUR price, seen in GBP, that comes from FX alone."""
    in_gbp = (price_eur * gbp_per_eur).diff()
    fx_part = price_eur.shift(1) * gbp_per_eur.diff()
    df = pd.concat([in_gbp, fx_part], axis=1).dropna()
    return float(df.iloc[:, 1].var() / df.iloc[:, 0].var())
