"""genc-pay-v1: nedensellik (ölçek ve havuz geleceği görmez), ölçekleme, kapsam ve panel koşulu."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli import genc_pay as gp
from finans_paneli import probabilistic as pr
from test_probabilistic import frame


def _young(n, seed, vol, start="2016-01-04"):
    df = frame(n, seed=seed, vol=np.full(n, vol))
    return df.set_axis(pd.bdate_range(start, periods=n))


def test_scale_is_causal():
    a = gp.table(frame(300), 5, True)
    df = frame(300)
    df.iloc[200:, :] *= 1.7
    b = gp.table(df, 5, True)
    assert np.allclose(a["olcek"].iloc[:200], b["olcek"].iloc[:200], equal_nan=True)
    assert a["bilinen"].iloc[10] == a["tarih"].iloc[15]                    # sonuç h gözlem sonra bilinir


def test_young_flag_and_age():
    t = gp.table(frame(700), 1, True)
    assert t["genc"].iloc[gp.YAS_SINIRI - 1] and not t["genc"].iloc[gp.YAS_SINIRI]
    assert not gp.table(frame(700), 1, False)["genc"].any()               # yaşı bilinmeyen seri hiç genç değil


def test_pool_uses_only_outcomes_known_before_month():
    tabs = [gp.table(_young(400, s, 0.02), 5, True) for s in range(8)]
    m = pd.DatetimeIndex(["2016-09-01"])
    base = gp.pool_quantiles(tabs, m, "genc_z")
    for t in tabs:                                                         # ay başından sonra bilinenleri boz
        late = t["bilinen"] >= m[0]
        t.loc[late, "z"] = 1e6
        t.loc[late, "y"] = 1e6
    assert np.allclose(gp.pool_quantiles(tabs, m, "genc_z").to_numpy(), base.to_numpy(), equal_nan=True)


def test_pool_needs_minimum_size():
    tabs = [gp.table(_young(60, 0, 0.02), 1, True)]
    q = gp.pool_quantiles(tabs, pd.DatetimeIndex(["2016-06-01"]), "genc_z")
    assert q["n"].iloc[0] < gp.EN_AZ_HAVUZ and q[pr.TAUS].isna().all(axis=None)


def test_forecast_scales_frozen_quantiles_by_own_volatility():
    z = np.quantile(np.random.default_rng(0).standard_normal(100000), pr.TAUS)
    model = {"kabul": {"5": True}, "kantiller": {str(h): list(z) for h in range(1, 21)}}
    calm, wild = _young(120, 1, 0.01), _young(120, 1, 0.04)
    qc, qw = gp.forecast(calm, 5, model=model), gp.forecast(wild, 5, model=model)
    assert qc.quantiles.shape == (5, len(pr.TAUS))
    s2 = pr.prepare(calm)["ewma"].iloc[-1]
    assert np.allclose(qc.quantiles[4], np.sqrt(5 * s2) * z)
    assert np.allclose(qw.quantiles / qc.quantiles, qw.quantiles[0, 0] / qc.quantiles[0, 0])
    assert qw.quantiles[4, -1] > 3 * qc.quantiles[4, -1]


def test_forecast_refuses_unaccepted_horizon():
    model = {"kabul": {"5": False}, "kantiller": {str(h): [0.0] * 19 for h in range(1, 21)}}
    with pytest.raises(pr.NotEnoughHistoryError):
        gp.forecast(_young(120, 1, 0.02), 5, model=model)


def test_coverage_on_synthetic_young_stocks():
    """Farklı oynaklıklı iid paylar: genç havuzdan ödünç alınan şekil, yeni payda %90'ı tutturur."""
    vols = [0.01, 0.02, 0.03, 0.05]
    tabs = [gp.table(_young(500, s, vols[s % 4], "2014-01-01"), 5, True) for s in range(24)]
    q = gp.pool_quantiles(tabs, pd.DatetimeIndex(["2016-01-01"]), "genc_z").drop(columns="n").to_numpy()[0]
    hits = []
    for s in range(100, 112):
        t = gp.table(_young(300, s, vols[s % 4], "2016-01-04"), 5, True)
        t = t[(t["yas"] >= gp.EN_AZ_GOZLEM) & t["y"].notna()]
        a, b = pr.BANDS[90]
        hits.append(((t["y"] >= t["olcek"] * q[a]) & (t["y"] <= t["olcek"] * q[b])).mean())
    assert np.mean(hits) == pytest.approx(0.90, abs=0.03)


@pytest.mark.parametrize("n,h,bist,expected", [(21, 5, True, True), (20, 5, True, False),
                                               (504, 5, True, True), (505, 5, True, False),
                                               (100, 5, False, False)])
def test_applies(n, h, bist, expected):
    assert gp.applies(n, h, bist) is expected
