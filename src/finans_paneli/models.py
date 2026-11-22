"""Modeller: referans (rastgele yürüyüş), klasik AR(p), makine öğrenmesi (Ridge / GBM).

Hepsi aynı hedefi tahmin eder: h gözlem ileriye log getiri.
"""

from __future__ import annotations

import numpy as np

NAIVE = "Referans: rastgele yürüyüş"
AR = "Klasik: AR(p)"
ML_BASE = "ML (TDA'sız)"
ML_TDA = "ML (TDA'lı)"
ML_KINDS = {"ridge": "Ridge regresyon", "gbm": "Gradient boosting (HistGB)"}


# Referans model (NAIVE) eğitim gerektirmez: ŷ = 0, yani P̂_{t+h} = P_t (rastgele yürüyüş).
# Yön üretmez; yön doğruluğu bu model için tanımsız bırakılır (bkz. evaluation.DIRECTIONLESS).


class ARModel:
    """Günlük log getiriler üzerinde AR(p); p ∈ [0, max_lag] eğitim verisinde AIC ile seçilir.
    h adımlı tahminler özyinelemeli üretilip toplanır."""

    produces_direction = True

    def __init__(self, max_lag: int = 5):
        self.max_lag = max_lag
        self.params: np.ndarray | None = None
        self.p = 0

    def fit(self, r: np.ndarray) -> None:
        """OLS ile AR(p); tüm p adayları aynı örneklemde (ilk max_lag gözlem atlanarak)
        karşılaştırılır: AIC = n·ln(σ̂²) + 2(p+1)."""
        r = np.asarray(r, dtype=float)
        L = self.max_lag
        if len(r) <= L + 10:
            raise ValueError("AR modeli için yetersiz veri.")
        target = r[L:]
        n = len(target)
        best = (np.inf, 0, np.array([target.mean()]))
        for p in range(0, L + 1):
            X = np.column_stack([np.ones(n)] + [r[L - k: len(r) - k] for k in range(1, p + 1)])
            beta, *_ = np.linalg.lstsq(X, target, rcond=None)
            resid = target - X @ beta
            aic = n * np.log(max(np.mean(resid ** 2), 1e-300)) + 2 * (p + 1)
            if aic < best[0]:
                best = (aic, p, beta)
        _, self.p, self.params = best

    def forecast_sum(self, history: np.ndarray, h: int) -> float:
        c, phi = self.params[0], self.params[1:]
        buf = list(history[-self.p:]) if self.p else []
        total = 0.0
        for _ in range(h):
            nxt = c + (sum(phi[i] * buf[-1 - i] for i in range(self.p)) if self.p else 0.0)
            total += nxt
            if self.p:
                buf.append(nxt)
        return float(total)


def make_ml(kind: str, h: int):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    if kind == "ridge":
        # Alfa seçimi YALNIZCA verilen eğitim kümesinde, zaman sıralı iç CV ile yapılır.
        # Ölçekleyici pipeline'ın parçasıdır → her iç katta yalnızca o katın eğitim bölümüne
        # uydurulur (iç doğrulama satırları ölçeklemeye sızmaz). gap=h: iç eğitim hedefleri
        # (s+h) iç doğrulama başlangıcına taşmaz. Son model en iyi alfa ile tüm eğitim
        # kümesinde yeniden eğitilir (ölçekleyici dahil).
        pipe = Pipeline([("olcek", StandardScaler()), ("ridge", Ridge())])
        return GridSearchCV(pipe, {"ridge__alpha": np.logspace(-2, 4, 13)},
                            cv=TimeSeriesSplit(n_splits=4, gap=h),
                            scoring="neg_mean_squared_error", n_jobs=1, refit=True)
    if kind == "gbm":
        return HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=200,
                                             min_samples_leaf=30, l2_regularization=1.0,
                                             random_state=0)
    raise ValueError(f"Bilinmeyen ML türü: {kind}")
