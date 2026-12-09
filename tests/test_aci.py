"""aci-v1: sızıntı yok, kalibrasyona yakınsar, kantil sırası korunur; doğrulama özeti sentetik veride."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from finans_paneli import aci
from finans_paneli import probabilistic as pr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def _synthetic(n=3000, true_sd=1.3, seed=0):
    """Model %90 aralığı sd=1 varsayar, gerçek sd=1,3: aralık fazla dar (~%79 tutar)."""
    rng = np.random.default_rng(seed)
    from scipy.stats import norm
    q = np.tile(norm.ppf(pr.TAUS), (n, 1))
    y = rng.normal(0, true_sd, n)
    return q, y


def test_no_leak_scale_depends_only_on_known_outcomes():
    q, y = _synthetic()
    h = 5
    c = aci.scales(q, y, h)
    y2 = y.copy()
    t = 1500
    y2[t - h + 1:] = 999.0                 # t anında henüz bilinmeyen sonuçlar
    c2 = aci.scales(q, y2, h)
    assert np.array_equal(c[:t + 1], c2[:t + 1])


def test_converges_to_target_coverage():
    q, y = _synthetic(n=20000)
    for h in (1, 5):
        c = aci.scales(q, y, h)
        qa = aci.adjust(q, c)
        lo, hi = pr.BANDS[90]
        late = slice(5000, None)
        cov = np.mean((y[late] >= qa[late, lo]) & (y[late] <= qa[late, hi]))
        raw = np.mean((y >= q[:, lo]) & (y <= q[:, hi]))
        assert raw < 0.82 and abs(cov - 0.90) < 0.015, (h, raw, cov)


def test_order_preserved_and_bounds():
    q, y = _synthetic(n=500, true_sd=50)
    c = aci.scales(q, y, 1)
    assert c.max() <= np.exp(aci.LOG_C_SINIR) + 1e-12
    assert (np.diff(aci.adjust(q, c), axis=1) >= 0).all()
    assert aci.gamma(20) < aci.gamma(5) < aci.gamma(1)


def test_summary_detects_better_calibration():
    import aci as script
    rng = np.random.default_rng(1)
    dates = pd.bdate_range("2023-01-02", periods=400)
    rows = {}
    for j in range(6):
        off = 0.06 if j % 2 else -0.06          # v1: bazı paylar %84, bazıları %96
        r = {"tarih": dates, "durum": np.ones(400)}
        for m, p_hit in (("v1", 0.90 + off), ("aci", 0.90), ("ref", 0.9)):
            for lv in pr.BANDS:
                r[f"isabet{lv}_{m}"] = (rng.random(400) < p_hit).astype(float)
            r[f"kayip_{m}"] = np.ones(400)
        rows[f"P{j}.IS"] = r
    p = {"cikarim": {"tohum": 1, "blok_gun": 40, "tekrar": 200, "anlamlilik": 0.05, "hipotez_sayisi": 6},
         "rejim_esikleri": [0.6, 1.2]}
    res = script.summarize(rows, p, boot=True)
    assert res["D"] > 3 and res["D_aralik"][0] > 0 and abs(res["beceri_vs_v1"]) < 1e-9


def test_panel_apply_scales_forecast_and_reports_coverage():
    from finans_paneli import aci_uygula
    rng = np.random.default_rng(2)
    n = 2200
    idx = pd.bdate_range("2017-01-02", periods=n)
    p = 100 * np.exp(np.cumsum(rng.standard_t(4, n) * 0.015))
    df = pd.DataFrame({"open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "price": p}, index=idx)
    fc = pr.forecast(df, 5)
    new, info = aci_uygula.apply(df, fc)
    m = fc.quantiles[:, pr.MEDIAN:pr.MEDIAN + 1]
    np.testing.assert_allclose(new.quantiles, m + info.scale * (fc.quantiles - m))
    assert 0.3 < info.scale < 3 and info.cover_v1 is not None and info.misses_recent is not None
    assert aci_uygula.applies(5, True) == bool(aci_uygula.model()["kabul"]["5"])
    assert not aci_uygula.applies(5, False)
