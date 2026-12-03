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
                (country, y, "Ending Stocks", 40.0 if country == "Russia" else 10 * scale),
                (country, y, "Domestic Consumption", 40 * scale),
                (country, y, "Exports", 10 * scale if country in ("United States", "Russia") else 0.0),
                (country, y, "Production", 50 * scale),
            ]
    return pd.DataFrame(rows, columns=["Country_Name", "Market_Year", "Attribute_Description", "Value"])


def test_exporter_stocks_to_use_uses_exports_and_only_the_fixed_set():
    stu = data.exporter_stocks_to_use(_psd())
    # United States only: 10 / (40 + 10). Russia exports in the fixture but is not in the set.
    assert stu.loc[1990] == pytest.approx(0.2)
    assert stu.loc[2020] == pytest.approx(0.2)


def test_default_exporters_exclude_ussr_and_former_soviet_states():
    assert data.USSR not in data.EXPORTERS
    assert not set(data.BLACK_SEA) & set(data.EXPORTERS)


def test_exporter_set_can_add_countries_from_a_year():
    stu = data.exporter_stocks_to_use(_psd(), also=("Russia",), also_from=2000)
    assert stu.loc[1999] == pytest.approx(0.2)
    # (10 + 40) / ((40 + 10) + (80 + 20))
    assert stu.loc[2000] == pytest.approx(50 / 150)


def test_world_stocks_to_use_ex_china():
    psd = _psd()
    world = data.world_stocks_to_use(psd).loc[2000]
    ex = data.world_stocks_to_use(psd, exclude=("China",)).loc[2000]
    assert world == pytest.approx((10 + 40 + 30 + 5) / (40 + 80 + 120 + 20))
    assert ex == pytest.approx((10 + 40 + 5) / (40 + 80 + 20))


def test_marketing_year_runs_june_to_may():
    idx = pd.date_range("2024-01-01", "2025-12-01", freq="MS")
    m = pd.DataFrame({"p": np.arange(len(idx), dtype=float)}, index=idx)
    my = data.marketing_year_mean(m)
    assert my.loc[2024, "months"] == 12          # Jun 2024 - May 2025
    assert my.loc[2024, "p"] == pytest.approx(np.mean(range(5, 17)))
    assert my.loc[2023, "months"] == 5           # Jan-May 2024 belong to 2023/24


def test_marketing_year_month_count_drops_missing_values():
    idx = pd.date_range("2024-06-01", "2025-05-01", freq="MS")
    m = pd.DataFrame({"p": 1.0, "q": 1.0}, index=idx)
    m.loc["2024-10-01", "q"] = np.nan
    assert data.marketing_year_mean(m).loc[2024, "months"] == 11


def test_cpi_gap_is_interpolated(tmp_path):
    path = tmp_path / "cpi.csv"
    path.write_text("observation_date,CPIAUCSL\n2025-09-01,100.0\n2025-10-01,\n2025-11-01,102.0\n")
    cpi = data.load_cpi(path)
    assert cpi.loc["2025-10-01"] == pytest.approx(101.0)
    assert cpi.notna().all()


def test_real_cpi_file_has_no_gap_in_the_sample():
    assert data.load_cpi().loc["1975-06-01":].notna().all()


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
