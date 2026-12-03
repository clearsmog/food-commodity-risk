"""Co-movement of monthly price changes: fitted ratios, variance matched, basis statistics.

The functions work on first differences (GBP/t per month). The reference series are
monthly-average spot prices (the EU wholesale series, or consecutive EEX final
settlement prices), not a futures curve. A futures hedge pays the settlement price
minus the price it was entered at; entry prices are not in the data. The variance
figures here therefore measure how closely the UK price moves with the index the
futures settle on, which is an upper bound on what a futures hedge can remove.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class HedgeFit:
    ratios: tuple[float, ...]   # tonnes of reference per tonne of exposure, one per leg
    variance_cut: float         # 1 - Var(exposure change - fitted legs) / Var(exposure change)
    n: int


def _aligned_changes(exposure: pd.Series, hedges: pd.DataFrame,
                     gbp_per_eur: pd.Series | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Monthly changes of the exposure and of each leg, on the months where all exist.

    With `gbp_per_eur`, the legs are EUR prices and each change is converted at the
    previous month's rate: fx[t-1] * (P[t] - P[t-1]). That is the sterling value of the
    price move on a euro-denominated futures position, which carries currency risk on
    its profit and loss only. Differencing P * fx instead would add P[t-1] * (fx[t] -
    fx[t-1]), the currency move on the full notional, which only a physical purchase has.
    """
    legs = hedges.diff()
    if gbp_per_eur is not None:
        legs = legs.mul(gbp_per_eur.shift(1).reindex(legs.index), axis=0)
    df = pd.concat([exposure.diff().rename("_y"), legs], axis=1).dropna()
    return df["_y"].to_numpy(), df.drop(columns="_y").to_numpy()


def min_variance_fit(exposure: pd.Series, hedges: pd.DataFrame | pd.Series,
                     gbp_per_eur: pd.Series | None = None) -> HedgeFit:
    """Minimum-variance ratios by least squares on monthly changes, no intercept.

    No intercept because a futures position has no drift term to fit: the ratio has to
    offset price changes, not explain an average trend.
    """
    if isinstance(hedges, pd.Series):
        hedges = hedges.to_frame()
    y, X = _aligned_changes(exposure, hedges, gbp_per_eur)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    return HedgeFit(tuple(float(b) for b in beta), float(1 - resid.var() / y.var()), len(y))


def rolling_out_of_sample(exposure: pd.Series, hedges: pd.DataFrame | pd.Series, window: int = 36,
                          gbp_per_eur: pd.Series | None = None) -> dict:
    """Fit on the previous `window` months, apply to the next month, roll forward.

    Returns the out-of-sample variance cut, the root-mean-square monthly change in
    the exposure before and after subtracting the fitted legs (GBP/t), and the lowest
    and highest fitted ratio per leg across the windows.
    """
    if isinstance(hedges, pd.Series):
        hedges = hedges.to_frame()
    y, X = _aligned_changes(exposure, hedges, gbp_per_eur)
    if len(y) <= window:
        raise ValueError(f"need more than {window} monthly changes, got {len(y)}")
    errors, raw, betas = [], [], []
    for i in range(window, len(y)):
        beta, *_ = np.linalg.lstsq(X[i - window:i], y[i - window:i], rcond=None)
        errors.append(y[i] - X[i] @ beta)
        raw.append(y[i])
        betas.append(beta)
    e, r, b = np.array(errors), np.array(raw), np.array(betas)
    return {
        "variance_cut": float(1 - e.var() / r.var()),
        "rms_unhedged": float(np.sqrt((r ** 2).mean())),
        "rms_hedged": float(np.sqrt((e ** 2).mean())),
        "n": len(e),
        "ratio_min": [float(v) for v in b.min(axis=0)],
        "ratio_max": [float(v) for v in b.max(axis=0)],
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
        "last_z": float((basis.iloc[-1] - basis.mean()) / basis.std()),
        "last_month": basis.index[-1].strftime("%Y-%m"),
        "ar1": float(phi),
        "half_life_months": half_life,
    }
