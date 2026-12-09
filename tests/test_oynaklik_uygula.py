"""Panelde ortak oynaklık modeli: dondurulmuş model yüklenir, makul bir yıllık oynaklık üretir."""

import numpy as np
import pandas as pd

from finans_paneli import oynaklik_uygula as ou


def _df(n=1500, sd=0.02, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2019-01-01", periods=n)
    p = 100 * np.exp(np.cumsum(rng.normal(0, sd, n)))
    return pd.DataFrame({"open": np.nan, "high": p * 1.012, "low": p * 0.988, "close": p, "price": p,
                         "volume": rng.integers(1000, 5000, n).astype(float)}, index=idx)


def test_forecast_scales_with_volatility():
    if not ou.meta().get("kabul"):
        return
    m = _df(seed=9, sd=0.012)
    low = ou.forecast(_df(sd=0.01), m, 252)
    high = ou.forecast(_df(sd=0.04), m, 252)
    assert 5 < low.annual < high.annual < 150
    assert ou.applies(True) and not ou.applies(False)
