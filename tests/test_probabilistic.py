"""Olasılıksal model: sızıntı yok, son tahmin = geçmiş tahmin yöntemi, kalibrasyon, dondurulmuş model."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli import probabilistic as pr


def frame(n=2200, seed=0, stamped=False, vol=None):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2017-01-02", periods=n)
    sigma = np.full(n, 0.015) if vol is None else vol
    r = rng.standard_normal(n) * sigma
    c = 100 * np.exp(np.cumsum(r))
    o = c if stamped else c * np.exp(-0.5 * r)
    spread = np.abs(rng.standard_normal(n)) * sigma * 0.5 + 1e-4
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * (1 + spread),
                         "low": np.minimum(o, c) * (1 - spread), "close": c, "price": c}, index=idx)


@pytest.mark.parametrize("h", [1, 5, 20])
def test_future_changes_never_move_past_forecasts(h):
    a = frame()
    b, t = a.copy(), 1700
    cols = ["open", "high", "low", "close", "price"]
    factor = np.exp(np.cumsum(np.random.default_rng(9).normal(0.01, 0.06, len(a) - t - 1)))
    b.iloc[t + 1:, [b.columns.get_loc(c) for c in cols]] = a.iloc[t + 1:][cols].to_numpy() * factor[:, None]
    qa, qb = pr.historical(pr.prepare(a), h), pr.historical(pr.prepare(b), h)
    pd.testing.assert_frame_equal(qa.iloc[: t + 1], qb.iloc[: t + 1])
    assert not np.allclose(qa.iloc[t + 60:].to_numpy(), qb.iloc[t + 60:].to_numpy())


@pytest.mark.parametrize("h", [1, 5, 20])
@pytest.mark.parametrize("n", [530, 900, 2200])
def test_displayed_forecast_is_the_backtested_method(h, n):
    f = pr.prepare(frame(n))
    np.testing.assert_allclose(pr.latest(f, h), pr.historical(f, h).iloc[-1].to_numpy(), rtol=1e-9)


def test_truncated_history_gives_the_same_forecast():
    df, t = frame(), 1500
    full = pr.historical(pr.prepare(df), 5).iloc[t].to_numpy()
    np.testing.assert_allclose(pr.latest(pr.prepare(df.iloc[: t + 1]), 5), full, rtol=1e-9)


def test_open_stamped_series_ignores_later_intraday_range():
    a = frame(stamped=True)
    b = a.copy()
    b["high"] *= 1.2
    b["low"] *= 0.8
    pd.testing.assert_frame_equal(pr.prepare(a), pr.prepare(b))
    assert pr.forecast(a, 5).open_stamped and not pr.forecast(frame(), 5).open_stamped


def test_quantiles_are_ordered_and_prices_follow_returns():
    fc = pr.forecast(frame(), 20)
    assert fc.quantiles.shape == (20, len(pr.TAUS))
    assert (np.diff(fc.quantiles, axis=1) >= 0).all()
    assert fc.prices()[pr.MEDIAN] == pytest.approx(fc.last_price * np.exp(fc.returns()[pr.MEDIAN]))
    for level, (lo, hi) in pr.BANDS.items():
        assert (pr.TAUS[hi] - pr.TAUS[lo]) * 100 == pytest.approx(level)


def test_calm_and_turbulent_markets_get_different_widths():
    calm, wild = np.full(2200, 0.015), np.full(2200, 0.015)
    calm[-120:] = 0.005
    wild[-120:] = 0.045
    width = lambda df: np.ptp(pr.forecast(df, 5).returns())  # noqa: E731
    assert width(frame(vol=wild)) > 1.5 * width(frame(vol=calm))


def test_coverage_is_calibrated_on_iid_returns():
    covers = [pr.backtest(frame(seed=s), 1, start="2020-01-01").coverage for s in range(6)]
    for level in pr.BANDS:
        assert np.mean([c[level] for c in covers]) == pytest.approx(level, abs=3.0)


def test_short_history_is_refused():
    with pytest.raises(pr.NotEnoughHistoryError):
        pr.forecast(frame(400), 5)


def test_missing_ohlc_falls_back_to_returns():
    df = frame()
    df[["open", "high", "low"]] = np.nan          # ör. türetilmiş gram altın
    assert np.isfinite(pr.forecast(df, 5).quantiles).all()


def test_frozen_model_is_complete_and_stationary():
    model = pr.coefficients()
    assert model["kesim"] == "2022-12-31" and set(model["katsayilar"]) == {str(h) for h in range(1, 21)}
    for beta in model["katsayilar"].values():
        assert min(beta) >= 0 and sum(beta) < 1     # varyans pozitif, uzun döneme döner
