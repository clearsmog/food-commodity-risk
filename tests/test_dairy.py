import numpy as np
import pandas as pd
import pytest

from food_commodity_risk.dairy import cost, hedge
from food_commodity_risk.dairy.data import RAW, load_eex_fsp, parse_fsp_text

IDX = pd.date_range("2016-01-01", periods=120, freq="MS")


def _walk(seed, scale=100.0):
    rng = np.random.default_rng(seed)
    return pd.Series(3000 + rng.normal(0, scale, len(IDX)).cumsum(), index=IDX)


def test_perfect_hedge_has_ratio_one_and_full_cut():
    ref = _walk(1)
    fit = hedge.min_variance_fit(ref, ref)
    assert fit.ratios[0] == pytest.approx(1.0)
    assert fit.variance_cut == pytest.approx(1.0)


def test_scaled_exposure_recovers_scale():
    ref = _walk(2)
    fit = hedge.min_variance_fit(1.3 * ref, ref)
    assert fit.ratios[0] == pytest.approx(1.3)


def test_noise_lowers_cut_to_signal_share():
    ref = _walk(3)
    rng = np.random.default_rng(4)
    noisy = ref + pd.Series(rng.normal(0, 100, len(IDX)).cumsum(), index=IDX)
    fit = hedge.min_variance_fit(noisy, ref)
    # equal-variance independent noise in the changes: about half the variance is hedgeable
    assert 0.35 < fit.variance_cut < 0.65


def test_unrelated_series_gives_no_cut():
    fit = hedge.min_variance_fit(_walk(5), _walk(6))
    assert fit.variance_cut < 0.1


def test_two_leg_fit_recovers_both_weights():
    a, b = _walk(7), _walk(8)
    fit = hedge.min_variance_fit(0.3 * a + 0.25 * b, pd.DataFrame({"a": a, "b": b}))
    assert fit.ratios == pytest.approx((0.3, 0.25))


def test_out_of_sample_matches_in_sample_on_stable_relation():
    ref = _walk(9)
    res = hedge.rolling_out_of_sample(1.1 * ref, ref, window=36)
    assert res["variance_cut"] == pytest.approx(1.0)
    assert res["n"] == len(IDX) - 1 - 36
    assert res["rms_hedged"] == pytest.approx(0.0, abs=1e-9)
    assert res["ratio_min"] == pytest.approx([1.1])
    assert res["ratio_max"] == pytest.approx([1.1])


def test_out_of_sample_reports_the_range_of_rolling_ratios():
    # the ratio steps from 1.0 to 2.0 halfway: windows on either side of the break fit each exactly
    ref = _walk(19)
    d = ref.diff()
    d.iloc[60:] *= 2
    res = hedge.rolling_out_of_sample(ref.iloc[0] + d.fillna(0).cumsum(), ref, window=36)
    assert res["ratio_min"] == pytest.approx([1.0])
    assert res["ratio_max"] == pytest.approx([2.0])


def test_out_of_sample_uses_only_past_data():
    # the relation flips sign halfway: a look-ahead fit would still hedge well,
    # an honest rolling fit must be hurt right after the break
    ref = _walk(10)
    exp = ref.copy()
    d = ref.diff()
    d.iloc[60:] *= -1
    exp = ref.iloc[0] + d.fillna(0).cumsum()
    res = hedge.rolling_out_of_sample(exp, ref, window=36)
    assert res["variance_cut"] < 0.5


def test_out_of_sample_needs_enough_data():
    with pytest.raises(ValueError):
        hedge.rolling_out_of_sample(_walk(11).iloc[:30], _walk(12).iloc[:30], window=36)


def test_basis_half_life_of_ar1():
    rng = np.random.default_rng(13)
    phi, x = 0.7, [0.0]
    for _ in range(4000):
        x.append(phi * x[-1] + rng.normal())
    idx = pd.date_range("1700-01-01", periods=len(x), freq="MS")
    stats = hedge.basis_stats(pd.Series(x, index=idx), pd.Series(0.0, index=idx))
    assert stats["ar1"] == pytest.approx(0.7, abs=0.03)
    assert stats["half_life_months"] == pytest.approx(np.log(0.5) / np.log(0.7), rel=0.1)


def _fx(seed=15):
    rng = np.random.default_rng(seed)
    return pd.Series(0.85 + rng.normal(0, 0.01, len(IDX)).cumsum(), index=IDX)


def test_futures_leg_converts_the_price_change_at_last_months_rate():
    eur, fx = _walk(14), _fx()
    # exposure moves one-for-one with fx[t-1] * (P[t] - P[t-1]), the sterling P&L of a futures position
    exposure = (fx.shift(1) * eur.diff()).fillna(0).cumsum()
    fit = hedge.min_variance_fit(exposure, eur, gbp_per_eur=fx)
    assert fit.ratios[0] == pytest.approx(1.0)
    assert fit.variance_cut == pytest.approx(1.0)
    assert fit.n == len(IDX) - 1


def test_futures_leg_leaves_out_the_currency_move_on_notional():
    eur, fx = _walk(16), _fx(17)
    # a physical EU purchase in sterling also carries P[t-1] * (fx[t] - fx[t-1]); a futures leg cannot match it fully
    physical = eur * fx
    assert hedge.min_variance_fit(physical, physical).variance_cut == pytest.approx(1.0)
    assert hedge.min_variance_fit(physical, eur, gbp_per_eur=fx).variance_cut < 0.99


def test_futures_leg_with_flat_fx_is_a_rescaled_price():
    eur = _walk(18)
    fx = pd.Series(0.85, index=IDX)
    fit = hedge.min_variance_fit(eur, eur, gbp_per_eur=fx)
    assert fit.ratios[0] == pytest.approx(1 / 0.85)
    oos = hedge.rolling_out_of_sample(eur, eur, window=36, gbp_per_eur=fx)
    assert oos["variance_cut"] == pytest.approx(1.0)


def test_fsp_parser_reads_both_notice_formats():
    new = "Butter FABT Jul26 EUR 3966 Skimmed Milk Powder FASM Jul26 EUR 2743 Whey Powder FAWH Jul26 EUR 1331"
    old = "Butter FABT JUNE 21 EUR 4117 Skimmed Milk Powder FASM JUNE 21 EUR 2599 Whey Powder FAWH JUNE 21 EUR 1017"
    assert parse_fsp_text(new) == {"butter_fsp_eur": 3966, "smp_fsp_eur": 2743, "whey_fsp_eur": 1331}
    assert parse_fsp_text(old)["butter_fsp_eur"] == 4117
    wrapped = "Butter FABT Dec24 EUR 7585 \n Skimmed Milk \nPowder FASM Dec24 EUR 2610 \n Whey Powder FAWH Dec24 EUR 875"
    assert parse_fsp_text(wrapped) == {"butter_fsp_eur": 7585, "smp_fsp_eur": 2610, "whey_fsp_eur": 875}


def test_every_committed_notice_parses_to_a_butter_and_smp_price():
    # text extraction differs between pypdf versions; a notice that stops matching must fail here
    fsp = load_eex_fsp()
    assert len(fsp) == len(list((RAW / "eex_fsp").glob("*.pdf")))
    assert fsp[["butter_fsp_eur", "smp_fsp_eur"]].notna().all().all()
    assert fsp.loc["2021-02-01", "butter_fsp_eur"] == 3601
    assert fsp.loc["2026-11-01", "smp_fsp_eur"] == 3725


def test_line_cost_and_lots():
    butter = cost.Line("250g butter", 250, 1_000_000, "butter")
    assert butter.tonnes_per_month == 250
    assert butter.cost_per_pack(3120) == pytest.approx(0.78)
    assert cost.hedge_lots(butter, ratio=1.0, coverage=0.6) == 30
    rows = cost.scenario(butter, 3120)
    assert rows[2]["change_vs_base_gbp"] == 0
    assert rows[-1]["change_vs_base_gbp"] == pytest.approx(0.2 * 3120 * 250)
