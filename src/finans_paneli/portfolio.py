"""Çoklu varlık karşılaştırma ve portföy riski.

Veri: varlıklar tek temel para birimine çevrilir (TL ya da USD; P_temel = P × aynı günün USDTRY
kapanışı ya da bölümü). Yalnız tüm varlıkların gözlemi olan günler kullanılır; tatil farkında getiri
sonraki ortak güne kadar uzanır, hiçbir gün doldurulmaz.

Portföy: ağırlıklar w (Σw = 1, açığa satış yok), günlük basit getiri r_p = Σ wᵢ Rᵢ. Bu, ağırlıkların her
gün sabit tutulduğu (günlük yeniden dengeleme) varsayımıdır. Portföy değeri V_t = Π(1 + r_p) bir fiyat
serisi gibi ``risk.report``'a verilir (oynaklık, VaR/ES, geriye dönük test, düşüş).

Risk katkısı (son ``COV_WINDOW`` gün, basit getiri kovaryansı Σ, yıllıklaştırılmış):
σ_p = √(wᵀΣw); marjinal katkı MCᵢ = (Σw)ᵢ / σ_p; bileşen katkısı CCᵢ = wᵢ·MCᵢ, ΣCCᵢ = σ_p.
Çeşitlendirme oranı DR = Σ wᵢσᵢ / σ_p ≥ 1 (1: hiç çeşitlendirme yok).

Stres korelasyonu: eşit ağırlıklı sepetin en kötü ``STRESS_Q`` dilimindeki günlerde hesaplanan
korelasyon. Not: koşullu korelasyonda seçim etkisi vardır (yalnız uç günlerde oynaklık yüksek olduğundan
korelasyon mekanik olarak da yükselebilir); "krizde çeşitlendirme zayıflar" bulgusunun yaklaşık ölçüsüdür.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

MAX_ASSETS = 8
MIN_COMMON = 250
COV_WINDOW = 252
STRESS_Q = 0.10
BASES = ("TRY", "USD")


class PortfolioError(ValueError):
    pass


def to_base(price: pd.Series, currency: str, base: str, usdtry: pd.Series | None) -> pd.Series:
    """Fiyatı temel para birimine çevirir (yalnız TRY ve USD). Kur yalnız ortak günlerde kullanılır."""
    if currency == base:
        return price
    if {currency, base} != {"TRY", "USD"}:
        raise PortfolioError(f"{currency} → {base} çevrimi desteklenmiyor")
    if usdtry is None:
        raise PortfolioError("Dolar/TL kuru alınamadı")
    fx = usdtry.reindex(price.index)
    out = price * fx if currency == "USD" else price / fx
    return out.dropna()


def align(prices: dict[str, pd.Series]) -> pd.DataFrame:
    df = pd.concat(prices, axis=1, join="inner").dropna()
    df = df[(df > 0).all(axis=1)]
    if len(df) < MIN_COMMON:
        raise PortfolioError(f"Ortak gözlem {len(df)}; en az {MIN_COMMON} gerekir.")
    return df


def compare(P: pd.DataFrame, ppy: float) -> pd.DataFrame:
    """Her varlık: yıllık bileşik getiri, yıllık oynaklık, oran, en büyük düşüş, en kötü gün."""
    rows = {}
    years = len(P) / ppy
    for c in P.columns:
        p = P[c]
        r = np.log(p).diff().dropna()
        cagr = (p.iloc[-1] / p.iloc[0]) ** (1 / years) - 1
        vol = r.std() * np.sqrt(ppy)
        dd = p / p.cummax() - 1
        simple = np.exp(r) - 1
        rows[c] = {"getiri": cagr * 100, "oynaklik": vol * 100, "oran": cagr / vol if vol > 0 else np.nan,
                   "dusus": dd.min() * 100, "en_kotu": simple.min() * 100, "en_kotu_gun": simple.idxmin()}
    return pd.DataFrame(rows).T


def correlations(P: pd.DataFrame, window: int = COV_WINDOW, q: float = STRESS_Q
                 ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int]:
    """(son ``window`` gün, normal günler, stres günleri korelasyonu, stres günü sayısı). Log getiri.
    Normal ve stres aynı dönemden (tüm ortak geçmiş): stres = eşit ağırlıklı sepetin en kötü q dilimi."""
    r = np.log(P).diff().dropna()
    recent = r.iloc[-window:].corr()
    basket = r.mean(axis=1)
    hit = basket <= basket.quantile(q)
    return recent, r[~hit].corr(), r[hit].corr(), int(hit.sum())


def normalize_weights(w: dict[str, float]) -> pd.Series:
    s = pd.Series(w, dtype=float).clip(lower=0)
    if s.sum() <= 0:
        raise PortfolioError("Ağırlıkların toplamı sıfırdan büyük olmalı.")
    return s / s.sum()


def portfolio_value(P: pd.DataFrame, w: pd.Series) -> pd.Series:
    R = P.pct_change().dropna()
    rp = R[w.index] @ w
    v = (1 + rp).cumprod()
    return pd.concat([pd.Series([1.0], index=[P.index[0]]), v]) * 100


@dataclass
class Contribution:
    table: pd.DataFrame          # ağırlık, oynaklık, marjinal katkı, bileşen katkısı, risk payı (yüzde)
    sigma_p: float               # yıllık, yüzde
    diversification: float       # DR
    window_start: pd.Timestamp
    window_end: pd.Timestamp


def contributions(P: pd.DataFrame, w: pd.Series, ppy: float, window: int = COV_WINDOW) -> Contribution:
    R = P[w.index].pct_change().dropna().iloc[-window:]
    cov = R.cov().to_numpy() * ppy
    wv = w.to_numpy(float)
    sigma_p = float(np.sqrt(wv @ cov @ wv))
    if sigma_p <= 0:
        raise PortfolioError("Portföy oynaklığı sıfır.")
    mc = cov @ wv / sigma_p
    cc = wv * mc
    vol = np.sqrt(np.diag(cov))
    table = pd.DataFrame({"agirlik": wv * 100, "oynaklik": vol * 100, "marjinal": mc * 100,
                          "katki": cc * 100, "risk_payi": cc / sigma_p * 100}, index=w.index)
    return Contribution(table, sigma_p * 100, float(wv @ vol / sigma_p), R.index[0], R.index[-1])


PERIODS = {"1 yıl": 1, "3 yıl": 3, "5 yıl": 5, "Tüm ortak geçmiş": None}


@dataclass
class Result:
    base: str
    names: dict[str, str]
    P: pd.DataFrame                      # temel para biriminde, hizalı, tüm ortak geçmiş
    period: str
    table: pd.DataFrame                  # karşılaştırma (seçilen dönem)
    rebased: pd.DataFrame                # seçilen dönem, 100'e endekslenmiş (portföy dahil)
    corr_recent: pd.DataFrame
    corr_normal: pd.DataFrame
    corr_stress: pd.DataFrame
    n_stress: int
    weights: pd.Series
    contrib: Contribution
    value: pd.Series                     # portföy değeri, tüm ortak geçmiş
    risk: object | None                  # risk.RiskReport
    risk_error: str
    skipped: list[str]


def analyze(prices: dict[str, pd.Series], currencies: dict[str, str], names: dict[str, str], base: str,
            usdtry: pd.Series | None, weights: dict[str, float], period: str, skipped: list[str] | None = None
            ) -> Result:
    from . import analysis, risk
    skipped = list(skipped or [])
    conv = {}
    for s, p in prices.items():
        try:
            conv[s] = to_base(p, currencies[s], base, usdtry)
        except PortfolioError as exc:
            skipped.append(f"{names.get(s, s)}: {exc}")
    if len(conv) < 2:
        raise PortfolioError("Karşılaştırma için en az iki kullanılabilir varlık gerekir.")
    P = align(conv)
    ppy = analysis.periods_per_year(P.index)
    years = PERIODS[period]
    Pp = P if years is None else P[P.index >= P.index[-1] - pd.DateOffset(years=years)]
    if len(Pp) < 60:
        Pp = P
    w = normalize_weights({s: weights.get(s, 0.0) for s in P.columns})
    value = portfolio_value(P, w)
    table = compare(Pp, ppy)
    port = value.reindex(Pp.index)
    table.loc["__portfoy__"] = compare(port.to_frame("__portfoy__"), ppy).iloc[0]
    rebased = pd.concat([Pp / Pp.iloc[0] * 100, (port / port.iloc[0] * 100).rename("__portfoy__")], axis=1)
    recent, normal, stress, n_stress = correlations(P)
    try:
        rep, err = risk.report(value, ppy), ""
    except risk.NotEnoughHistoryError as exc:
        rep, err = None, str(exc)
    return Result(base, {**names, "__portfoy__": "Portföy"}, P, period, table, rebased, recent, normal, stress, n_stress,
                  w, contributions(P, w, ppy), value, rep, err, skipped)
