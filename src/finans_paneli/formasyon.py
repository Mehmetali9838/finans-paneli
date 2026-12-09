"""Klasik grafik formasyonlarının algoritmik tespiti (Lo, Mamaysky ve Wang 2000) ve BIST'te ölçülen etkileri.

Tespit kuralları ve sabitler araştırma deposunun kilitli 9. adımıyla AYNIDIR (bist-tda-erken-uyari,
src/bist_tda/formasyon.py, kilit 517c8c5): 38 günlük pencere, Nadaraya-Watson düzeltme (bant 0,3 × LOO-CV),
uç noktalar, on formasyon kuralı, formasyon son 3 günde tamamlanmış olmalı. T'deki tespit yalnız T'ye
kadarki kapanışları kullanır.

Panel formasyonu bir TAHMİN olarak sunmaz: 77 BIST payında 2005-2026 ölçümünde 30 hipotezden yalnız 2'si
(ters omuz-baş-omuz ve üçgen dip, 1 gün) anlamlıydı; etkileri ~10 baz puan ve sinyallerin yarısından azında
yön tutuyor. Gösterilen, tespit ve bu ölçümdür.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

PENCERE = 38
GECIKME = 3
BANT_IZGARA = np.array([round(0.5 * 1.1 ** k, 4) for k in range(40)])
BANT_CARPAN = 0.3
TOL = 0.015
TOL_DIKDORTGEN = 0.0075
IKILI_ARALIK = 22
ADLAR = {"HS": "Omuz-baş-omuz", "IHS": "Ters omuz-baş-omuz", "BTOP": "Genişleyen tepe", "BBOT": "Genişleyen dip",
         "TTOP": "Üçgen tepe", "TBOT": "Üçgen dip", "RTOP": "Dikdörtgen tepe", "RBOT": "Dikdörtgen dip",
         "DTOP": "İkili tepe", "DBOT": "İkili dip"}
YON = {"HS": -1, "IHS": 1, "BTOP": -1, "BBOT": 1, "TTOP": -1, "TBOT": 1, "RTOP": -1, "RBOT": 1, "DTOP": -1, "DBOT": 1}
ETKI_PATH = Path(__file__).parent / "model_data" / "formasyon_bist_etki.json"


@lru_cache(maxsize=1)
def etkiler() -> dict:
    return json.loads(ETKI_PATH.read_text(encoding="utf-8"))


def _agirlik(n: int, bantlar: np.ndarray) -> np.ndarray:
    d = np.arange(n)[:, None] - np.arange(n)[None, :]
    return np.exp(-0.5 * (d[None, :, :] / np.asarray(bantlar, float)[:, None, None]) ** 2)


def duzelt(Y: np.ndarray) -> np.ndarray:
    """Pencere matrisi (W × n) → çekirdek düzeltilmiş eğri (W × n); bant her pencerede LOO-CV ile."""
    Y = np.asarray(Y, float)
    n = Y.shape[1]
    K = _agirlik(n, BANT_IZGARA)
    satir = K.sum(axis=2)
    KY = np.einsum("hij,wj->whi", K, Y)
    loo = (KY - Y[:, None, :]) / (satir[None, :, :] - 1.0)
    secim = np.argmin(((Y[:, None, :] - loo) ** 2).mean(axis=2), axis=1)
    Ks = _agirlik(n, BANT_CARPAN * BANT_IZGARA)[secim]
    return np.einsum("wij,wj->wi", Ks, Y) / Ks.sum(axis=2)


def uclar(m: np.ndarray, p: np.ndarray) -> list[tuple[int, float, int]]:
    n, out = len(m), []
    for i in range(1, n - 1):
        if m[i] > m[i - 1] and m[i] >= m[i + 1]:
            tur = 1
        elif m[i] < m[i - 1] and m[i] <= m[i + 1]:
            tur = -1
        else:
            continue
        a, b = i - 1, i + 2
        k = a + (int(np.argmax(p[a:b])) if tur == 1 else int(np.argmin(p[a:b])))
        e = (k, float(p[k]), tur)
        if out and out[-1][2] == tur:
            if (tur == 1 and e[1] > out[-1][1]) or (tur == -1 and e[1] < out[-1][1]):
                out[-1] = e
            continue
        out.append(e)
    return out


def _yakin(x, tol: float) -> bool:
    x = np.asarray(x, float)
    return bool(np.max(np.abs(x - x.mean())) <= tol * x.mean())


def bul(ucl: list[tuple[int, float, int]], n: int) -> dict[str, tuple[int, ...]]:
    bulunan: dict[str, tuple[int, ...]] = {}
    if not ucl or ucl[-1][0] < n - GECIKME:
        return bulunan
    if len(ucl) >= 5:
        son = ucl[-5:]
        E1, E2, E3, E4, E5 = (e[1] for e in son)
        sira = tuple(e[0] for e in son)
        if son[0][2] == 1:
            if E3 > E1 and E3 > E5 and _yakin([E1, E5], TOL) and _yakin([E2, E4], TOL):
                bulunan["HS"] = sira
            if E1 < E3 < E5 and E2 > E4:
                bulunan["BTOP"] = sira
            if E1 > E3 > E5 and E2 < E4:
                bulunan["TTOP"] = sira
            if _yakin([E1, E3, E5], TOL_DIKDORTGEN) and _yakin([E2, E4], TOL_DIKDORTGEN) and min(E1, E3, E5) > max(E2, E4):
                bulunan["RTOP"] = sira
        else:
            if E3 < E1 and E3 < E5 and _yakin([E1, E5], TOL) and _yakin([E2, E4], TOL):
                bulunan["IHS"] = sira
            if E1 > E3 > E5 and E2 < E4:
                bulunan["BBOT"] = sira
            if E1 < E3 < E5 and E2 > E4:
                bulunan["TBOT"] = sira
            if _yakin([E1, E3, E5], TOL_DIKDORTGEN) and _yakin([E2, E4], TOL_DIKDORTGEN) and max(E1, E3, E5) < min(E2, E4):
                bulunan["RBOT"] = sira
    for ad, tur in (("DTOP", 1), ("DBOT", -1)):
        ayni = [e for e in ucl if e[2] == tur]
        if len(ayni) < 2:
            continue
        ilk, sonra = ayni[0], ayni[1:]
        ea = max(sonra, key=lambda e: e[1]) if tur == 1 else min(sonra, key=lambda e: e[1])
        if _yakin([ilk[1], ea[1]], TOL) and ea[0] - ilk[0] > IKILI_ARALIK:
            bulunan[ad] = (ilk[0], ea[0])
    return bulunan


@dataclass
class Sinyal:
    tarih: pd.Timestamp                 # formasyonun tamamlandığı (tespit edildiği) gün
    kod: str
    uc_tarihleri: tuple                 # kullanılan uç noktaların tarihleri
    uc_fiyatlari: tuple

    @property
    def ad(self) -> str:
        return ADLAR[self.kod]


def tara(fiyat: pd.Series, son_gun: int = 250) -> list[Sinyal]:
    """Son ``son_gun`` işlem gününde tespit edilen formasyonlar (tekrarlar atılır), eskiden yeniye."""
    s = fiyat.dropna()
    if len(s) < PENCERE:
        return []
    P = s.to_numpy(float)
    Y = sliding_window_view(P, PENCERE)
    bas = max(0, len(Y) - son_gun)
    m = duzelt(Y[bas:])
    out, gorulen = [], set()
    for k in range(len(m)):
        w = bas + k
        for kod, sira in bul(uclar(m[k], Y[w]), PENCERE).items():
            anahtar = (kod, tuple(s.index[w + i] for i in sira))
            if anahtar in gorulen:
                continue
            gorulen.add(anahtar)
            out.append(Sinyal(s.index[w + PENCERE - 1], kod, anahtar[1], tuple(float(Y[w][i]) for i in sira)))
    return out
