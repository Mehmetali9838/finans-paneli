"""Klasik zaman serisi analizi: getiri, oynaklık, hareketli ortalama, otokorelasyon, durağanlık."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd


def log_returns(price: pd.Series) -> pd.Series:
    return np.log(price).diff().dropna()


def periods_per_year(index: pd.DatetimeIndex) -> float:
    """Verinin kendi takviminden yıllık gözlem sayısı (tam yılların medyanı)."""
    counts = pd.Series(1, index=index).groupby(index.year).sum()
    full = counts.iloc[1:-1] if len(counts) > 2 else counts
    return float(full.median()) if len(full) else 252.0


def rolling_volatility(ret: pd.Series, window: int, ppy: float) -> pd.Series:
    return ret.rolling(window).std() * np.sqrt(ppy)


def moving_averages(price: pd.Series, windows=(20, 50, 200)) -> pd.DataFrame:
    return pd.DataFrame({f"HO{w}": price.rolling(w).mean() for w in windows})


def summary_stats(ret: pd.Series, ppy: float) -> dict[str, float]:
    return {
        "Gözlem": float(len(ret)),
        "Ortalama günlük log getiri (%)": ret.mean() * 100,
        "Günlük std (%)": ret.std() * 100,
        "Yıllıklaştırılmış oynaklık (%)": ret.std() * np.sqrt(ppy) * 100,
        "Çarpıklık": float(ret.skew()),
        "Basıklık (fazla)": float(ret.kurt()),
        "En düşük günlük (%)": ret.min() * 100,
        "En yüksek günlük (%)": ret.max() * 100,
    }


def autocorrelation(ret: pd.Series, nlags: int = 20) -> pd.DataFrame:
    from statsmodels.tsa.stattools import acf

    nlags = int(min(nlags, max(1, len(ret) // 4)))
    a = acf(ret.to_numpy(), nlags=nlags, fft=True)
    b = acf(ret.abs().to_numpy(), nlags=nlags, fft=True)
    return pd.DataFrame({"gecikme": np.arange(1, nlags + 1), "acf_getiri": a[1:],
                         "acf_mutlak_getiri": b[1:], "bant": 1.96 / np.sqrt(len(ret))})


def stationarity_tests(series: pd.Series, name: str) -> dict[str, object]:
    """ADF (H0: birim kök var) ve KPSS (H0: durağan) testleri."""
    from statsmodels.tsa.stattools import adfuller, kpss

    x = series.dropna().to_numpy()
    out: dict[str, object] = {"Seri": name, "n": len(x)}
    try:
        adf = adfuller(x, autolag="AIC", result_object=False)
        out.update({"ADF istatistik": adf[0], "ADF p": adf[1]})
    except Exception as exc:
        out.update({"ADF istatistik": np.nan, "ADF p": np.nan, "ADF hata": str(exc)})
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # KPSS p tablo sınırı uyarıları
            k = kpss(x, regression="c", nlags="auto")
        out.update({"KPSS istatistik": k[0], "KPSS p (tablo sınırlı)": k[1]})
    except Exception as exc:
        out.update({"KPSS istatistik": np.nan, "KPSS p (tablo sınırlı)": np.nan,
                    "KPSS hata": str(exc)})
    adf_p, kpss_p = out.get("ADF p"), out.get("KPSS p (tablo sınırlı)")
    if adf_p is not None and kpss_p is not None and not np.isnan(adf_p) and not np.isnan(kpss_p):
        if adf_p < 0.05 and kpss_p > 0.05:
            out["Yorum (%5)"] = "durağanlıkla uyumlu"
        elif adf_p >= 0.05 and kpss_p <= 0.05:
            out["Yorum (%5)"] = "durağan değil (birim kök belirtisi)"
        else:
            out["Yorum (%5)"] = "testler çelişkili / kararsız"
    return out


def horizon_calendar(index: pd.DatetimeIndex, h: int) -> dict[str, float]:
    """h gözlem sonrasının bu varlığın geçmiş takviminde kaç takvim gününe denk geldiği."""
    if len(index) <= h:
        return {}
    days = pd.Series((index[h:] - index[:-h]).days)
    return {"medyan": float(days.median()), "min": float(days.min()),
            "p90": float(days.quantile(0.9)), "max": float(days.max())}
