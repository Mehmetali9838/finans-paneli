"""Formasyon tespiti: geleceği görmez, ölçülmüş etki dosyası tam, Fiyat sekmesinde hata vermez."""

import numpy as np
import pandas as pd

from finans_paneli import formasyon as fm


def _series(n=400, seed=0):
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.02, n))), index=pd.bdate_range("2024-01-01", periods=n))


def test_detection_is_causal():
    s = _series()
    t = 300
    a = [x for x in fm.tara(s, 10**6) if x.tarih <= s.index[t]]
    s2 = s.copy()
    s2.iloc[t + 1:] *= 1.5
    b = [x for x in fm.tara(s2, 10**6) if x.tarih <= s.index[t]]
    assert [(x.tarih, x.kod, x.uc_tarihleri) for x in a] == [(x.tarih, x.kod, x.uc_tarihleri) for x in b]
    assert len(a) > 0


def test_head_and_shoulders_found_on_synthetic_shape():
    knots = [100, 108, 100, 115, 100.5, 108.5, 98]          # tepe-dip-BAŞ-dip-tepe, son 3 günde biter
    x = np.interp(np.linspace(0, 6, 38), np.arange(7), knots)
    s = pd.Series(np.r_[np.full(10, 100.0), x[:-2], [x[-2] - 0.5, x[-1] - 1]],
                  index=pd.bdate_range("2025-01-01", periods=48))
    assert "HS" in {z.kod for z in fm.tara(s, 30)}


def test_effects_file_complete():
    e = fm.etkiler()["etki"]
    assert set(e) == set(fm.ADLAR) and all(set(v) == {"1", "5", "20"} for v in e.values())
    assert sum(v[h]["p_holm"] < 0.05 for v in e.values() for h in v) == 2
