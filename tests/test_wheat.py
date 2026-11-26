import numpy as np
import pandas as pd
import pytest

from food_commodity_risk.wheat import data, model

YEARS = range(1975, 2026)


def _psd():
    rows = []
    for y in YEARS:
        for country, scale in [("United States", 1.0), ("Russia", 2.0), ("China", 3.0), ("Egypt", 0.5)]:
            rows += [
                (country, y, "Ending Stocks", 10 * scale),
                (country, y, "Domestic Consumption", 40 * scale),
                (country, y, "Exports", 10 * scale if country in ("United States", "Russia") else 0.0),
                (country, y, "Production", 50 * scale),
            ]
    return pd.DataFrame(rows, columns=["Country_Name", "Market_Year", "Attribute_Description", "Value"])


def test_exporter_stocks_to_use_uses_exports_and_only_exporters():
    stu = data.exporter_stocks_to_use(_psd())
    # (10 + 20) / ((40 + 10) + (80 + 20)) = 0.2
    assert stu.loc[2000] == pytest.approx(0.2)


def test_world_stocks_to_use_ex_china():
    psd = _psd()
    world = data.world_stocks_to_use(psd).loc[2000]
    ex = data.world_stocks_to_use(psd, exclude=("China",)).loc[2000]
    assert world == pytest.approx((10 + 20 + 30 + 5) / (40 + 80 + 120 + 20))
    assert ex == pytest.approx((10 + 20 + 5) / (40 + 80 + 20))


def test_marketing_year_runs_june_to_may():
    idx = pd.date_range("2024-01-01", "2025-12-01", freq="MS")
    m = pd.DataFrame({"p": np.arange(len(idx), dtype=float)}, index=idx)
    my = data.marketing_year_mean(m)
    assert my.loc[2024, "months"] == 12          # Jun 2024 - May 2025
    assert my.loc[2024, "p"] == pytest.approx(np.mean(range(5, 17)))
    assert my.loc[2023, "months"] == 5           # Jan-May 2024 belong to 2023/24


def test_to_real_uses_last_cpi():
    idx = pd.date_range("2020-01-01", periods=3, freq="MS")
    prices = pd.DataFrame({"p": [100.0, 100.0, 100.0]}, index=idx)
    cpi = pd.Series([50.0, 100.0, 200.0], index=idx)
    assert data.to_real(prices, cpi)["p"].tolist() == [400.0, 200.0, 100.0]


def test_fit_recovers_known_elasticity():
    rng = np.random.default_rng(0)
    x = pd.Series(np.exp(rng.normal(0, 0.2, len(YEARS)).cumsum()), index=YEARS)
    y = np.exp(-0.6 * np.log(x) + 5)
    ch = model.log_changes(pd.DataFrame({"price": y, "stu": x}))
    f = model.fit(ch, "price", ["stu"])
    assert f.coefs["stu"] == pytest.approx(-0.6)
    assert f.r2 == pytest.approx(1.0)


def test_out_of_sample_beats_naive_only_with_signal():
    rng = np.random.default_rng(1)
    n = len(YEARS)
    ch = pd.DataFrame({"stu": rng.normal(0, 0.1, n), "noise": rng.normal(0, 0.1, n)}, index=YEARS)
    ch["price"] = -0.5 * ch["stu"] + rng.normal(0, 0.01, n)
    good = model.expanding_out_of_sample(ch, "price", ["stu"])
    bad = model.expanding_out_of_sample(ch, "price", ["noise"])
    assert good["oos_r2"] > 0.9
    assert bad["oos_r2"] < 0.1
    assert good["n"] == n - 20


def test_price_response_and_supply_shock():
    assert model.price_response(-0.5, -0.19) == pytest.approx(0.81 ** -0.5 - 1)
    assert model.supply_shock_to_stu(stocks=30, use=150, shock_tonnes=6) == pytest.approx(0.16)
