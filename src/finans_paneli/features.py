"""Özellik ve hedef üretimi.

HEDEF (tek ve açık): ``y_t = ln(P_{t+h} / P_t)`` — t kapanışından h GÖZLEM (o varlığın kendi
işlem günü) sonraki kapanışa kadar olan ileriye dönük log getiri. Fiyat tahmini bundan
``P_t · exp(ŷ)`` olarak türetilir; yön ``sign(ŷ)`` ile ölçülür.

Tüm özellikler t tarihine kadar (t dahil) olan verilerden geriye dönük hesaplanır.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .tda import TDAParams, rolling_tda_features


def forward_log_return(price: pd.Series, h: int) -> pd.Series:
    return np.log(price.shift(-h) / price).rename(f"hedef_{h}")


def base_features(price: pd.Series) -> pd.DataFrame:
    r = np.log(price).diff()
    f = pd.DataFrame(index=price.index)
    for k in range(5):
        f[f"getiri_gecikme{k}"] = r.shift(k)
    f["getiri_5"] = r.rolling(5).sum()
    f["getiri_20"] = r.rolling(20).sum()
    f["oynaklik_5"] = r.rolling(5).std()
    f["oynaklik_20"] = r.rolling(20).std()
    f["oynaklik_orani"] = f["oynaklik_5"] / f["oynaklik_20"]
    f["ho20_sapma"] = price / price.rolling(20).mean() - 1
    f["ho50_sapma"] = price / price.rolling(50).mean() - 1
    return f.replace([np.inf, -np.inf], np.nan)


def build_dataset(price: pd.Series, h: int, tda_params: TDAParams,
                  progress=None) -> dict[str, pd.DataFrame | pd.Series]:
    """Temel özellikler, TDA özellikleri ve hedef — aynı tarih ekseninde."""
    r = np.log(price).diff()
    base = base_features(price)
    tda = rolling_tda_features(r, tda_params, progress=progress)
    y = forward_log_return(price, h)
    return {"base": base, "tda": tda, "y": y, "returns": r}
