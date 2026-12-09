"""oynaklik-gbm-v1: girdiler geleceği görmez, QLIKE doğru varyansta en küçük, HAR sınaması sızıntısız."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from finans_paneli import oynaklik_gbm as og

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def _df(n=1500, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2015-01-01", periods=n)
    p = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    return pd.DataFrame({"open": p * 0.999, "high": p * 1.01, "low": p * 0.99, "close": p, "price": p,
                         "volume": rng.integers(1000, 5000, n).astype(float)}, index=idx)


def test_features_do_not_look_ahead():
    df = _df()
    m = og.market_frame(_df(seed=1))
    a = og.features(df, m)
    df2 = df.copy()
    t = 1000
    df2.iloc[t + 1:, :5] *= 3.0                       # gelecek değişse de t'deki girdiler aynı kalmalı
    b = og.features(df2, m)
    pd.testing.assert_frame_equal(a[og.FEATURES].iloc[:t + 1], b[og.FEATURES].iloc[:t + 1])
    assert np.isnan(a["y"].iloc[-1]) and np.isfinite(a["y"].iloc[t - 25])


def test_qlike_minimised_at_true_variance():
    rv = np.array([2.0])
    grid = np.linspace(0.5, 5, 451)
    assert abs(grid[np.argmin([og.qlike(rv, np.array([g]))[0] for g in grid])] - 2.0) < 0.02


def test_har_walk_uses_only_known_targets():
    import oynaklik as script
    df = _df(n=1400)
    origins = df.index[1100:1300]
    a = script.har_walk(df, origins, 63)
    df2 = df.copy()
    cut = 1200
    df2.iloc[cut + 1:, :5] *= np.exp(np.random.default_rng(3).normal(0, 0.2, (len(df2) - cut - 1, 1)))
    b = script.har_walk(df2, origins, 63)
    keep = origins <= df.index[cut]
    pd.testing.assert_frame_equal(a[keep], b[keep])
    assert a["har_y"].notna().all()
