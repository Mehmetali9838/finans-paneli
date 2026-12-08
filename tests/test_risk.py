"""Risk sekmesi hesapları: ileriye bakmama, VaR/ES tutarlılığı, rejim yönü, düşüş, sözlük."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli import risk
from finans_paneli.ui.glossary import TERMS


def _price(n=2500, seed=0, regimes=True):
    rng = np.random.default_rng(seed)
    s = np.zeros(n, int)
    for t in range(1, n):
        s[t] = s[t - 1] if rng.random() < (0.98 if s[t - 1] == 0 else 0.95) else 1 - s[t - 1]
    sd = np.where(s == 1, 0.03, 0.01) if regimes else np.full(n, 0.012)
    r = rng.standard_t(6, n) * sd / np.sqrt(1.5)
    return pd.Series(100 * np.exp(np.cumsum(r)), index=pd.bdate_range("2015-01-01", periods=n)), s


def test_var_backtest_ileriye_bakmaz():
    p, _ = _price()
    r = risk.pct_returns(p)
    a = risk.var_backtest(r, days=300).table
    r2 = r.copy()
    i = r2.index[-150]
    r2.loc[i] = -40.0                                      # test içindeki bir güne şok
    b = risk.var_backtest(r2, days=300).table
    assert np.allclose(a.loc[:i, "VaR_0.01"], b.loc[:i, "VaR_0.01"])   # o günün VaR'ı şoku görmez
    nxt = b.index[b.index.get_loc(i) + 1]
    assert b.loc[nxt, "VaR_0.01"] < a.loc[nxt, "VaR_0.01"]            # ertesi gün görür


def test_var_es_sirasi_ve_kapsama():
    p, _ = _price(regimes=False, seed=1)
    r = risk.pct_returns(p)
    now = risk.risk_now(r)
    assert now.es[0.01] < now.var[0.01] < now.var[0.05] < 0 and now.es[0.05] < now.var[0.05]
    bt = risk.var_backtest(r)
    for row in bt.rows:                                    # doğru kurulmuş modelde aşım beklenene yakın
        assert abs(row["hits"] - row["expected"]) < 4 * np.sqrt(row["expected"]) + 2


def test_har_ornekdisi_ve_aralik():
    p, _ = _price(seed=2)
    v = risk.har_forecast(risk.pct_returns(p), 252)
    assert v.low < v.annual < v.high
    assert v.history.index[-1] <= p.index[-1] and v.test_n == len(v.history)
    assert v.test_gain > 0                                 # kalıcı rejimlerde HAR "son 20 gün"den iyi


def test_rejim_dogru_yonde():
    p, s = _price(seed=3)
    g = risk.regime(risk.pct_returns(p))
    assert g.sigma_tense > 2 * g.sigma_calm
    assert 0.9 < g.stay_calm <= 1 and 0.8 < g.stay_tense <= 1
    gercek = pd.Series(s[1:], index=p.index[1:]).reindex(g.prob_tense.index)
    assert np.corrcoef(g.prob_tense, gercek)[0, 1] > 0.6


def test_dusus():
    p = pd.Series([100, 120, 90, 60, 130, 117.0], index=pd.bdate_range("2020-01-01", periods=6))
    d = risk.drawdown(p)
    assert d.worst == pytest.approx(-50.0) and d.peak_date == p.index[1] and d.worst_date == p.index[3]
    assert d.recovered == p.index[4] and d.current == pytest.approx(-10.0)


def test_kisa_gecmis_aciklayici_hata():
    p, _ = _price(n=400)
    with pytest.raises(risk.NotEnoughHistoryError):
        risk.report(p, 252)


def test_sozluk_dolu():
    terimler = [t for g in TERMS.values() for t in g]
    for gerekli in ("VaR (Riske Maruz Değer)", "ES (Beklenen Açık)", "Oynaklık (volatilite)", "Kupiec testi",
                    "Rejim (Markov modeli)", "Düşüş (drawdown)"):
        assert gerekli in terimler
    assert all(len(a) > 20 and len(b) > 20 for g in TERMS.values() for a, b in g.values())
