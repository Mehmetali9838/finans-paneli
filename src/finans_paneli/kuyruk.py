"""Sert düşüş olasılığı (model ``kuyruk-gbm-v1``): önümüzdeki 5 işlem gününde payın %10'dan fazla düşme
olasılığı.

Olay: E_t = 1{ ln(P_{t+5} / P_t) < ln(0,90) }.

Karşılaştırma (FHS): EWMA oynaklıklı süzülmüş tarihsel benzetim, olasılıksal v1'in bir bileşeni:
    z_s = y_s / √(5 σ²_s),   p_FHS,t = ortalama_{s ∈ son 1250 bilinen köken} 1{ z_s < ln(0,90) / √(5 σ²_t) }

Model: tüm paylarla eğitilen gradient boosting sınıflandırıcı; girdiler oynaklık modelinin girdileri ve
p_FHS. 2021-11 sonuna kadar bilinen olaylarla eğitilip dondurulur.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import oynaklik_gbm as og
from . import probabilistic as pr

AD = "kuyruk-gbm-v1"
H = 5
ESIK = float(np.log(0.90))
FEATURES = og.FEATURES + ["p_fhs"]
PARAMS = dict(loss="log_loss", learning_rate=0.05, max_iter=300, max_leaf_nodes=15, min_samples_leaf=1000,
              l2_regularization=1.0, early_stopping=False, random_state=20261211)


def fhs_probability(df: pd.DataFrame, rows: np.ndarray | None = None) -> pd.Series:
    """p_FHS her köken için (yalnız t−5'e kadar sonucu bilinen kökenler). ``rows``: hesaplanacak konumlar."""
    f = pr.prepare(df)
    s = np.sqrt(H * f["ewma"]).to_numpy()
    y = pr.forward(f, H).to_numpy()
    z = y / s
    n = len(f)
    out = np.full(n, np.nan)
    for t in (range(n) if rows is None else rows):
        end = t - H + 1                          # z[:end] bilinen: köken ≤ t−5
        past = z[max(0, end - pr.WINDOW):max(end, 0)]
        past = past[np.isfinite(past)]
        if len(past) >= pr.MIN_RESIDUALS and np.isfinite(s[t]) and s[t] > 0:
            out[t] = np.mean(past < ESIK / s[t])
    return pd.Series(out, index=og._naive(df).index)


def frame(df: pd.DataFrame, market: pd.DataFrame, rows: np.ndarray | None = None) -> pd.DataFrame:
    """Girdiler + olay ``e`` (sonucu bilinmeyen son 5 satırda NaN)."""
    f = og.features(df, market).drop(columns="y")
    f["p_fhs"] = fhs_probability(df, rows).to_numpy()
    y = pr.forward(pr.prepare(df), H).to_numpy()
    f["e"] = np.where(np.isfinite(y), (y < ESIK).astype(float), np.nan)
    return f


def brier(p: np.ndarray, e: np.ndarray) -> np.ndarray:
    return (np.asarray(p) - np.asarray(e)) ** 2
