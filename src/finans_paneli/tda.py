"""Topolojik veri analizi: kayan pencere + gecikmeli (Takens) gömme + Vietoris–Rips kalıcı homoloji.

Kalıcı homoloji ``ripser`` kütüphanesiyle hesaplanır (Graphify ile ilgisi yoktur).

Sonsuz kalıcılık kuralı
-----------------------
* Rips filtrasyonunda H0 her zaman tam olarak bir adet sonsuz ölümlü çubuk içerir
  (tüm noktaların birleştiği bileşen). Bu çubuk TÜM özetlerden DIŞLANIR; sayısı ayrıca
  ``h0_sonsuz`` olarak raporlanır (her zaman 1).
* H1'de sonsuz çubuk eşiksiz (threshold=inf) Rips'te oluşmaz; oluşursa özetlerden dışlanır
  ve ``h1_sonsuz`` ile sayılır.
* Diyagram çiziminde sonsuz noktalar, sonlu en büyük ölüm değerinin %10 üstünde ayrı bir
  "∞" çizgisinde gösterilir.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

MIN_POINTS = 15
MAX_WINDOW = 250
MAX_WINDOWS_DEFAULT = 4000

MAX_HOMOLOGY_DIM = 1  # H0 ve H1; daha yüksek boyut hesaplanmaz (maliyet)

# Hesap profilleri: yöntem AYNI, yalnızca hesaplanan pencere sayısı (en son tarihler) sınırlanır.
# Sınırın dışındaki erken tarihlerde TDA özelliği NaN kalır ve model değerlendirmesi de bu
# tarihlerle sınırlanır (kullanıcıya gösterilir).
PROFILES = {
    "hafif": {"label": "Hafif (varsayılan)", "max_windows": 1000},
    "standart": {"label": "Standart", "max_windows": 2500},
    "kapsamli": {"label": "Kapsamlı", "max_windows": 4000},
}

FEATURE_NAMES = ["h0_toplam", "h0_maks", "h0_entropi", "h1_sayi", "h1_toplam", "h1_maks",
                 "h1_entropi"]


@dataclass(frozen=True)
class TDAParams:
    window: int = 40
    delay: int = 1
    dim: int = 3

    @property
    def n_points(self) -> int:
        return self.window - (self.dim - 1) * self.delay

    def validate(self) -> None:
        if self.dim < 2:
            raise ValueError("Gömme boyutu en az 2 olmalı.")
        if self.delay < 1:
            raise ValueError("Gecikme en az 1 olmalı.")
        if self.window > MAX_WINDOW:
            raise ValueError(f"Pencere uzunluğu en fazla {MAX_WINDOW} olabilir (hesap maliyeti).")
        if self.n_points < MIN_POINTS:
            raise ValueError(
                f"Geçersiz birleşim: pencere − (boyut−1)×gecikme = {self.n_points} nokta; "
                f"en az {MIN_POINTS} nokta gerekir. Pencereyi büyütün ya da boyut/gecikmeyi azaltın.")


def takens_embedding(x: np.ndarray, dim: int, delay: int) -> np.ndarray:
    """x[t], x[t+τ], …, x[t+(d−1)τ] vektörlerinden nokta bulutu (yalnızca verilen x'i kullanır)."""
    n = len(x) - (dim - 1) * delay
    if n <= 0:
        raise ValueError("Seri gömme için çok kısa.")
    return np.column_stack([x[i * delay: i * delay + n] for i in range(dim)])


def persistence_diagrams(cloud: np.ndarray, maxdim: int = 1) -> list[np.ndarray]:
    from ripser import ripser

    return ripser(cloud, maxdim=min(maxdim, MAX_HOMOLOGY_DIM))["dgms"]


def _entropy(lifetimes: np.ndarray) -> float:
    total = lifetimes.sum()
    if len(lifetimes) == 0 or total <= 0:
        return 0.0
    p = lifetimes / total
    return float(-(p * np.log(p)).sum())


def diagram_features(dgms: list[np.ndarray]) -> dict[str, float]:
    h0 = dgms[0]
    h1 = dgms[1] if len(dgms) > 1 else np.empty((0, 2))
    h0_fin = h0[np.isfinite(h0[:, 1])]
    h1_fin = h1[np.isfinite(h1[:, 1])]
    l0 = h0_fin[:, 1] - h0_fin[:, 0]
    l1 = h1_fin[:, 1] - h1_fin[:, 0]
    return {
        "h0_toplam": float(l0.sum()), "h0_maks": float(l0.max()) if len(l0) else 0.0,
        "h0_entropi": _entropy(l0),
        "h1_sayi": float(len(l1)), "h1_toplam": float(l1.sum()),
        "h1_maks": float(l1.max()) if len(l1) else 0.0, "h1_entropi": _entropy(l1),
        "h0_sonsuz": float((~np.isfinite(h0[:, 1])).sum()),
        "h1_sonsuz": float((~np.isfinite(h1[:, 1])).sum()),
    }


def window_cloud(window_values: np.ndarray, params: TDAParams) -> np.ndarray | None:
    """Pencere içinde z-standartlaştırma (yalnızca pencerenin kendi değerleri) + gömme."""
    sd = window_values.std()
    if not np.isfinite(sd) or sd <= 0:
        return None
    z = (window_values - window_values.mean()) / sd
    return takens_embedding(z, params.dim, params.delay)


def rolling_tda_features(series: pd.Series, params: TDAParams,
                         max_windows: int = MAX_WINDOWS_DEFAULT,
                         progress=None) -> pd.DataFrame:
    """t tarihindeki özellik yalnızca series[t−window+1 … t] değerlerinden hesaplanır.

    Seri getiri serisidir (t gününün getirisi t kapanışında bilinir). Maliyet sınırı için en
    fazla ``max_windows`` son tarih hesaplanır; öncekiler NaN kalır.
    """
    params.validate()
    x = series.to_numpy(dtype=float)
    n, w = len(x), params.window
    out = np.full((n, len(FEATURE_NAMES)), np.nan)
    ends = list(range(w - 1, n))[-max_windows:]
    for k, end in enumerate(ends):
        win = x[end - w + 1: end + 1]
        if np.isnan(win).any():
            continue
        cloud = window_cloud(win, params)
        if cloud is None:
            continue
        f = diagram_features(persistence_diagrams(cloud))
        out[end] = [f[c] for c in FEATURE_NAMES]
        if progress is not None and k % 100 == 0:
            progress(k / max(1, len(ends)))
    if progress is not None:
        progress(1.0)
    return pd.DataFrame(out, index=series.index, columns=[f"tda_{c}" for c in FEATURE_NAMES])
