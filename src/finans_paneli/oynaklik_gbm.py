"""Ortak BIST oynaklık modeli (``oynaklik-gbm-v1``): tüm payların geçmişinden birlikte öğrenilen gradient
boosting ile önümüzdeki 20 işlem gününün oynaklığı.

Hedef (paneldeki HAR ile aynı): y_t = log √( (1/20) Σ_{k=1..20} r²_{t+k} ). Tahmin edilen varyans
σ̂²_t = exp(2 ŷ_t) · κ; κ = ort(exp(2 e)) eğitim artıklarından (log ölçekten varyansa yanlılık düzeltmesi).

Girdiler t anında bilinir (t dahil, sonrası yok):
* payın gerçekleşen oynaklığı: log_rv 1, 5, 20, 60, 250 gün; gün içi aralık (Parkinson: yalnız en yüksek ve
  en düşük; İş Yatırım verisinde açılış yok) 5 ve 20 gün
* geçmiş getiriler 5, 20, 60 gün (düşüşte oynaklığın artması: kaldıraç etkisi)
* hacim: son 5 günün son 60 güne oranı (log)
* yaş: o güne kadarki gözlem sayısı (log)
* piyasa (BIST 100): log_rv 5, 20, 60 ve 20 günlük getiri; payın 20 günlük oynaklığının piyasaya farkı

Model 2022 sonuna kadar bilinen hedeflerle eğitilip dondurulur; panelde yeniden eğitim yoktur.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .risk import log_rv

AD = "oynaklik-gbm-v1"
H = 20
FEATURES = ["lv1", "lv5", "lv20", "lv60", "lv250", "pk5", "pk20", "ret5", "ret20", "ret60", "hacim",
            "yas", "m_lv5", "m_lv20", "m_lv60", "m_ret20", "goreli20"]
PARAMS = dict(loss="squared_error", learning_rate=0.05, max_iter=400, max_leaf_nodes=31, min_samples_leaf=500,
              l2_regularization=1.0, early_stopping=False, random_state=20261209)


def _naive(df: pd.DataFrame) -> pd.DataFrame:
    idx = pd.DatetimeIndex(df.index)
    return df.set_axis(idx.tz_localize(None).normalize() if idx.tz is not None else idx.normalize())


def market_frame(index_df: pd.DataFrame) -> pd.DataFrame:
    """BIST 100 fiyat tablosundan piyasa girdileri (tarih → değer)."""
    m = _naive(index_df)
    r = np.log(m["price"]).diff()
    return pd.DataFrame({"m_lv5": log_rv(r, 5), "m_lv20": log_rv(r, 20), "m_lv60": log_rv(r, 60),
                         "m_ret20": r.rolling(20).sum()})


def features(df: pd.DataFrame, market: pd.DataFrame) -> pd.DataFrame:
    """``cleaning.clean_prices`` çıktısı → girdiler + hedef ``y`` (son 20 satırda NaN)."""
    df = _naive(df)
    r = np.log(df["price"]).diff()
    h, lo = (df[k].where(df[k] > 0) for k in ("high", "low"))
    pk = np.log(h / lo) ** 2 / (4 * np.log(2))           # Parkinson (1980) günlük varyans
    pk = pk.where((h > lo) & np.isfinite(pk))
    f = pd.DataFrame({f"lv{d}": log_rv(r, d) for d in (1, 5, 20, 60, 250)}, index=df.index)
    for d in (5, 20):
        f[f"pk{d}"] = 0.5 * np.log(pk.rolling(d, min_periods=max(2, d // 2)).mean() + 1e-12)
    for d in (5, 20, 60):
        f[f"ret{d}"] = r.rolling(d).sum()
    if "volume" in df and df["volume"].notna().any():
        v = df["volume"].where(df["volume"] > 0)
        f["hacim"] = np.log(v.rolling(5, min_periods=3).mean() / v.rolling(60, min_periods=20).mean())
    else:
        f["hacim"] = np.nan
    f["yas"] = np.log(np.arange(1, len(f) + 1))
    f = f.join(market.reindex(f.index))
    f["goreli20"] = f["lv20"] - f["m_lv20"]
    f["y"] = log_rv(r, H).shift(-H)
    return f[FEATURES + ["y"]]


def variance(model, kappa: float, X: pd.DataFrame) -> np.ndarray:
    """Günlük varyans tahmini (log getiri², ondalık)."""
    return np.exp(2 * model.predict(X[FEATURES])) * kappa


def qlike(rv: np.ndarray, var: np.ndarray) -> np.ndarray:
    """Patton (2011): gürültülü oynaklık ölçüsüne karşı sağlam kayıp; en küçüğü doğru varyanstadır."""
    x = rv / var
    return x - np.log(x) - 1
