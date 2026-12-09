"""Uyarlanır kalibrasyon (model ``aci-v1``): olasılıksal v1 dağılımını varlığın kendi geçmiş isabetine göre
genişletir ya da daraltır.

Matematik (Gibbs ve Candès 2021'in uyarlanır uyumlu çıkarımının ölçek biçimi):

    q'_τ,t = m_t + c_t · (q_τ,t − m_t)          m_t: v1 medyanı, c_t > 0 ölçek
    log c_{t+1} = log c_t + γ_h · (e_s − α)       α = 0,10, e_s = 1{y_s, köken s'nin %90 aralığının dışında}

Köken s'nin sonucu s+h'de bilinir; t anında yalnızca s ≤ t−h olan hatalar kullanılır (sızıntı yok). e_s,
s'de GERÇEKTEN kullanılan c_s ile hesaplanır. Aralık sık kaçıyorsa c büyür, fazla tutuyorsa küçülür; uzun
vadede kaçma oranı α'ya yaklaşır. Kantil sırası korunur (c > 0, medyan sabit).

γ_h = γ / √h: h günlük hedeflerde ardışık kökenlerin hataları üst üste biner; tek bir şok h ardışık kaçış
üretir, adım küçültülmezse ölçek aşırı sıçrar. log c, [−1, 1] aralığında tutulur.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import probabilistic as pr

AD = "aci-v1"
ALPHA = 0.10
GAMMA = 0.05
LOG_C_SINIR = 1.0


def gamma(h: int, base: float = GAMMA) -> float:
    return base / np.sqrt(h)


def scales(q: np.ndarray, y: np.ndarray, h: int, base: float = GAMMA) -> np.ndarray:
    """Her köken için kullanılacak c_t. q: [köken, 19 kantil] v1 (NaN = tahmin yok), y: hedef (NaN = henüz
    bilinmiyor). Döndürülen c[t] yalnızca y[:t−h+1]'e bağlıdır."""
    n, g = len(q), gamma(h, base)
    ok = np.isfinite(q).all(axis=1)
    logc = np.zeros(n)
    err = np.full(n, np.nan)
    cur = 0.0
    lo_i, hi_i = pr.BANDS[90]
    for t in range(n):
        s = t - h                                 # sonucu t'de bilinen en yeni köken
        if s >= 0 and ok[s] and np.isfinite(y[s]):
            m = q[s, pr.MEDIAN]
            c = np.exp(logc[s])
            lo, hi = m + c * (q[s, lo_i] - m), m + c * (q[s, hi_i] - m)
            err[s] = float(y[s] < lo or y[s] > hi)
            cur = float(np.clip(cur + g * (err[s] - ALPHA), -LOG_C_SINIR, LOG_C_SINIR))
        logc[t] = cur
    return np.exp(logc)


def adjust(q: np.ndarray, c: np.ndarray | float) -> np.ndarray:
    m = q[..., pr.MEDIAN:pr.MEDIAN + 1]
    return m + np.asarray(c).reshape(-1, 1) * (q - m) if np.ndim(q) == 2 else m + c * (q - m)


def history(f: pd.DataFrame, h: int, base: float = GAMMA) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """v1 geçmiş kantilleri, uyarlanmış kantiller ve ölçek (her köken için, o köken anında üretilebilecek)."""
    q = pr.historical(f, h)
    y = pr.forward(f, h)
    c = scales(q.to_numpy(), y.to_numpy(), h, base)
    qa = pd.DataFrame(adjust(q.to_numpy(), c), index=q.index, columns=q.columns)
    return q, qa, pd.Series(c, index=q.index)


def current_scale(f: pd.DataFrame, h: int) -> float:
    """Son gözlemde (bugünkü tahmin için) kullanılacak c."""
    return float(history(f, h)[2].iloc[-1])
