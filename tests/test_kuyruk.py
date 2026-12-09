"""kuyruk-gbm-v1: FHS olasılığı yalnız bilinen sonuçları kullanır, olay tanımı doğru."""

import numpy as np
import pandas as pd

from finans_paneli import kuyruk as ky


def _df(n=1700, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2014-01-01", periods=n)
    p = 100 * np.exp(np.cumsum(rng.standard_t(4, n) * 0.02))
    return pd.DataFrame({"open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "price": p,
                         "volume": np.full(n, 1e4)}, index=idx)


def test_fhs_probability_no_lookahead_and_range():
    df = _df()
    rows = np.arange(1300, 1400)
    a = ky.fhs_probability(df, rows).iloc[rows]
    df2 = df.copy()
    t = 1350
    df2.iloc[t + 1:, :5] *= 0.5                                # t'den sonrası değişse de p_t aynı
    b = ky.fhs_probability(df2, rows).iloc[rows]
    keep = rows <= t
    np.testing.assert_array_equal(a.to_numpy()[keep], b.to_numpy()[keep])
    assert a.between(0, 1).all()


def test_event_definition():
    df = _df()
    m = pd.DataFrame(index=df.index, data={"m_lv5": 0.0, "m_lv20": 0.0, "m_lv60": 0.0, "m_ret20": 0.0})
    f = ky.frame(df, m, np.arange(1300, 1310))
    y = np.log(df["price"].shift(-5) / df["price"])
    exp = (y < np.log(0.9)).astype(float).where(y.notna())
    np.testing.assert_array_equal(f["e"].to_numpy(), exp.to_numpy())
    assert f["e"].iloc[-5:].isna().all()
