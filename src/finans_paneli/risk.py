r"""Risk sekmesinin hesapları: oynaklık tahmini (HAR), GJR-GARCH + FHS ile VaR/ES, geriye dönük VaR testi,
Markov rejim olasılığı ve düşüş (drawdown). Streamlit kullanmaz; test edilebilir.

Seçimler, bist-tda-erken-uyari deposunun kilitli 7. ve 8. adımlarından gelir (BIST, 2018–2026 test):
* 20 günlük oynaklıkta HAR; LSTM, Transformer ve haber verisi HAR'ı geçemedi.
* Bir gün sonrası VaR'da pinball kaybı en düşük olan FHS (GARCH σ × geçmiş standart hataların niceliği).
  Uyarlanabilir konformal VaR kapsamayı tutturdu ama aşırı temkinliydi; panele alınmadı.
* Markov rejim modeli ertesi günü GARCH'tan iyi öngörmedi, kriz tahmini yapmadı (AUC ≈ 0,51); yalnızca
  "piyasa şu an hangi oynaklık durumunda" göstergesidir.

Birimler: getiriler yüzde log getiri (r = 100·ln(P_t/P_{t−1})).
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.special import xlogy
from scipy.stats import chi2

MIN_OBS = 750            # yaklaşık 3 yıl: GARCH ve HAR için alt sınır
HAR_LAGS = (5, 20, 60)
HAR_HORIZON = 20
ALPHAS = (0.01, 0.05)
BACKTEST_DAYS = 750      # geriye dönük VaR testi: son ~3 yıl
REFIT_EVERY = 126        # yarım yılda bir yeniden kestirim
REGIME_WINDOW = 2520     # rejim modeli son ~10 yılla kurulur
SEED = 20261208


class NotEnoughHistoryError(ValueError):
    pass


def pct_returns(price: pd.Series) -> pd.Series:
    r = 100 * np.log(price.astype(float)).diff()
    return r.replace([np.inf, -np.inf], np.nan).dropna()


# --------------------------------------------------------------------------------------------- oynaklık (HAR)

def log_rv(r: pd.Series, d: int) -> pd.Series:
    """log √((1/d) Σ_{k=0..d−1} r²_{t−k}): t dahil geçmiş d günün gerçekleşen oynaklığı (günlük, %)."""
    return 0.5 * np.log((r ** 2).rolling(d).mean() + 1e-12)


def har_frame(r: pd.Series, h: int = HAR_HORIZON) -> pd.DataFrame:
    f = pd.DataFrame({f"rv{d}": log_rv(r, d) for d in HAR_LAGS})
    f["y"] = log_rv(r, h).shift(-h)        # gelecek h günün log oynaklığı
    return f


def _ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    A = np.column_stack([np.ones(len(X)), X])
    return np.linalg.lstsq(A, y, rcond=None)[0]


def _ols_predict(b: np.ndarray, X: np.ndarray) -> np.ndarray:
    return b[0] + X @ b[1:]


@dataclass
class VolForecast:
    daily: float                  # beklenen günlük oynaklık (%), gelecek 20 gün
    annual: float                 # yıllık (%)
    low: float                    # %80 aralığı (yıllık %)
    high: float
    current_annual: float         # son 20 günün gerçekleşen oynaklığı (yıllık %)
    long_run_annual: float        # tüm geçmişin oynaklığı (yıllık %)
    test_gain: float              # örneklem dışı MSE kazancı, "son 20 gün sürer"e göre (%)
    test_n: int
    history: pd.DataFrame         # tarih × [tahmin, gerçekleşen] (yıllık %), örneklem dışı


def har_forecast(r: pd.Series, ppy: float, h: int = HAR_HORIZON) -> VolForecast:
    f = har_frame(r, h)
    cols = [f"rv{d}" for d in HAR_LAGS]
    train = f.dropna()
    if len(train) < MIN_OBS - h:
        raise NotEnoughHistoryError("HAR için en az ~3 yıllık günlük veri gerekir.")
    b = _ols(train[cols].to_numpy(), train["y"].to_numpy())
    resid = train["y"].to_numpy() - _ols_predict(b, train[cols].to_numpy())
    x_last = f[cols].iloc[[-1]].to_numpy()
    yhat = float(_ols_predict(b, x_last)[0])
    lo_q, hi_q = np.quantile(resid, [0.10, 0.90])
    ann = np.sqrt(ppy)

    # örneklem dışı: son %30, 63 günde bir genişleyen pencereyle yeniden kestirim (h gün boşlukla)
    n = len(train)
    start = int(n * 0.7)
    pred = np.full(n, np.nan)
    for s in range(start, n, 63):
        fit_end = s - h                                   # hedefi s'den önce bilinen satırlar
        bb = _ols(train[cols].to_numpy()[:fit_end], train["y"].to_numpy()[:fit_end])
        e = min(s + 63, n)
        pred[s:e] = _ols_predict(bb, train[cols].to_numpy()[s:e])
    oos = slice(start, n)
    y = train["y"].to_numpy()[oos]
    naive = train["rv20"].to_numpy()[oos]
    mse_har = float(np.mean((y - pred[oos]) ** 2))
    mse_naive = float(np.mean((y - naive) ** 2))
    hist = pd.DataFrame({"tahmin": np.exp(pred[oos]) * ann, "gerceklesen": np.exp(y) * ann},
                        index=train.index[oos])
    return VolForecast(daily=float(np.exp(yhat)), annual=float(np.exp(yhat) * ann),
                       low=float(np.exp(yhat + lo_q) * ann), high=float(np.exp(yhat + hi_q) * ann),
                       current_annual=float(np.exp(f["rv20"].iloc[-1]) * ann),
                       long_run_annual=float(r.std() * ann),
                       test_gain=(1 - mse_har / mse_naive) * 100, test_n=len(y), history=hist)


# --------------------------------------------------------------------------------------------- VaR / ES (FHS)

@dataclass
class GarchFit:
    mu: float
    nu: float
    params: pd.Series
    sigma_next: float             # yarın için σ (%)
    z: np.ndarray                 # standart artıklar


def garch_fit(r: np.ndarray) -> GarchFit:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        from arch import arch_model                 # ağır (statsmodels/matplotlib): yalnız gerektiğinde
        res = arch_model(r, mean="Constant", vol="GARCH", p=1, o=1, q=1, dist="t").fit(disp="off")
        fc = res.forecast(horizon=1, reindex=False)
    sigma = np.asarray(res.conditional_volatility)
    z = (r - res.params["mu"]) / sigma
    return GarchFit(float(res.params["mu"]), float(res.params["nu"]), res.params,
                    float(np.sqrt(fc.variance.values[-1, 0])), z[np.isfinite(z)])


def fhs_var_es(mu: float, sigma: float, z: np.ndarray, alpha: float) -> tuple[float, float]:
    """VaR = μ + σ·Q_α(ẑ);  ES = μ + σ·E[ẑ | ẑ ≤ Q_α(ẑ)]  (ikisi de getiri, negatif = kayıp)."""
    q = float(np.quantile(z, alpha))
    tail = z[z <= q]
    return mu + sigma * q, mu + sigma * float(tail.mean() if len(tail) else q)


@dataclass
class RiskNow:
    sigma_next: float             # yarın beklenen günlük oynaklık (%)
    var: dict[float, float]       # α → VaR (getiri %, negatif)
    es: dict[float, float]
    persistence: float            # α₁ + γ/2 + β: şokların kalıcılığı
    half_life: float              # şokun yarıya inme süresi (gün)


def risk_now(r: pd.Series) -> RiskNow:
    if len(r) < MIN_OBS:
        raise NotEnoughHistoryError("VaR için en az ~3 yıllık günlük veri gerekir.")
    g = garch_fit(r.to_numpy(float))
    var, es = {}, {}
    for a in ALPHAS:
        var[a], es[a] = fhs_var_es(g.mu, g.sigma_next, g.z, a)
    p = g.params
    pers = float(p["alpha[1]"] + 0.5 * p["gamma[1]"] + p["beta[1]"])
    half = float(np.log(0.5) / np.log(pers)) if 0 < pers < 1 else float("inf")
    return RiskNow(g.sigma_next, var, es, pers, half)


# --------------------------------------------------------------------------------------------- geriye dönük test

def kupiec(e: np.ndarray, alpha: float) -> float:
    T, x = len(e), int(np.sum(e))
    pi = x / T
    lr = -2 * ((T - x) * np.log(1 - alpha) + x * np.log(alpha) - xlogy(T - x, 1 - pi) - xlogy(x, pi))
    return float(chi2.sf(lr, 1))


def christoffersen(e: np.ndarray, alpha: float) -> float:
    """Koşullu kapsama p-değeri (oran doğru mu + aşımlar kümeleniyor mu), χ²(2)."""
    e = np.asarray(e, int)
    a, b = e[:-1], e[1:]
    n00, n01 = np.sum((a == 0) & (b == 0)), np.sum((a == 0) & (b == 1))
    n10, n11 = np.sum((a == 1) & (b == 0)), np.sum((a == 1) & (b == 1))
    p01, p11 = n01 / max(n00 + n01, 1), n11 / max(n10 + n11, 1)
    p = (n01 + n11) / max(len(a), 1)
    ll0 = xlogy(n00 + n10, 1 - p) + xlogy(n01 + n11, p)
    ll1 = xlogy(n00, 1 - p01) + xlogy(n01, p01) + xlogy(n10, 1 - p11) + xlogy(n11, p11)
    T, x = len(e), int(e.sum())
    pi = x / T
    lr_uc = -2 * ((T - x) * np.log(1 - alpha) + x * np.log(alpha) - xlogy(T - x, 1 - pi) - xlogy(x, pi))
    return float(chi2.sf(lr_uc - 2 * (ll0 - ll1), 2))


@dataclass
class VarBacktest:
    table: pd.DataFrame           # tarih × [r, VaR_α…]
    rows: list[dict]              # α başına: beklenen, gerçekleşen, Kupiec p, Christoffersen p


def var_backtest(r: pd.Series, days: int = BACKTEST_DAYS) -> VarBacktest:
    """Son ``days`` gün: her gün VaR, yalnız o günden önceki veriyle (parametreler REFIT_EVERY günde bir,
    σ her gün GARCH filtresiyle)."""
    x = r.to_numpy(float)
    n = len(x)
    if n < MIN_OBS + 250:
        raise NotEnoughHistoryError("Geriye dönük VaR testi için en az ~4 yıllık veri gerekir.")
    days = min(days, n - MIN_OBS)
    start = n - days
    out = {a: np.full(days, np.nan) for a in ALPHAS}
    for s in range(start, n, REFIT_EVERY):
        e = min(s + REFIT_EVERY, n)
        g = garch_fit(x[:s])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from arch import arch_model
            fixed = arch_model(x[:e], mean="Constant", vol="GARCH", p=1, o=1, q=1, dist="t").fix(g.params)
        sig = np.asarray(fixed.conditional_volatility)[s:e]   # σ_i, r_{i−1}'e kadar bilinir
        for a in ALPHAS:
            out[a][s - start: e - start] = g.mu + sig * np.quantile(g.z, a)
    t = pd.DataFrame({"r": x[start:], **{f"VaR_{a}": v for a, v in out.items()}}, index=r.index[start:])
    rows = []
    for a in ALPHAS:
        hit = (t["r"] < t[f"VaR_{a}"]).to_numpy(int)
        rows.append({"alpha": a, "n": len(hit), "expected": a * len(hit), "hits": int(hit.sum()),
                     "kupiec_p": kupiec(hit, a), "cc_p": christoffersen(hit, a)})
    return VarBacktest(t, rows)


# --------------------------------------------------------------------------------------------- rejim

@dataclass
class Regime:
    prob_tense: pd.Series         # filtrelenmiş P(gergin | o güne kadarki veri)
    sigma_calm: float             # günlük %
    sigma_tense: float
    stay_calm: float              # P(yarın da sakin | bugün sakin)
    stay_tense: float
    now: float


def regime(r: pd.Series, window: int = REGIME_WINDOW) -> Regime:
    """İki rejimli Markov değişimli model (Hamilton 1989): r_t | S_t=k ~ N(μ_k, σ²_k), sabit geçişler.
    Parametreler son ``window`` günle kestirilir; olasılık filtrelenmiştir (yalnız geçmiş veri)."""
    from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression

    x = r.iloc[-window:]
    if len(x) < MIN_OBS:
        raise NotEnoughHistoryError("Rejim modeli için en az ~3 yıllık veri gerekir.")
    np.random.seed(SEED)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = MarkovRegression(x.to_numpy(float), k_regimes=2, switching_variance=True)
        res = m.fit(search_reps=10, disp=False)
    names = m.param_names
    p = np.asarray(res.params)
    s2 = np.array([p[names.index(f"sigma2[{k}]")] for k in range(2)])
    tense = int(np.argmax(s2))
    P = np.asarray(res.regime_transition)[:, :, 0]          # P[i, j] = P(S_t = i | S_{t−1} = j)
    prob = np.clip(np.asarray(res.filtered_marginal_probabilities)[:, tense], 0, 1)
    return Regime(pd.Series(prob, index=x.index), float(np.sqrt(s2[1 - tense])), float(np.sqrt(s2[tense])),
                  float(P[1 - tense, 1 - tense]), float(P[tense, tense]), float(prob[-1]))


# --------------------------------------------------------------------------------------------- düşüş

@dataclass
class Drawdown:
    series: pd.Series             # zirveden uzaklık (%, ≤ 0)
    current: float
    worst: float
    worst_date: pd.Timestamp
    peak_date: pd.Timestamp       # en kötü düşüşten önceki zirve
    recovered: pd.Timestamp | None


def drawdown(price: pd.Series) -> Drawdown:
    p = price.astype(float)
    dd = (p / p.cummax() - 1) * 100
    worst_date = dd.idxmin()
    peak_date = p.loc[:worst_date].idxmax()
    after = p.loc[worst_date:]
    rec = after[after >= p.loc[peak_date]]
    return Drawdown(dd, float(dd.iloc[-1]), float(dd.min()), worst_date, peak_date,
                    rec.index[0] if len(rec) else None)


def worst_days(r: pd.Series, k: int = 5) -> pd.Series:
    """En kötü k gün, basit getiri (%)."""
    return (np.exp(r.nsmallest(k) / 100) - 1) * 100


@dataclass
class RiskReport:
    vol: VolForecast
    now: RiskNow
    backtest: VarBacktest | None
    regime: Regime | None
    dd: Drawdown
    worst: pd.Series
    messages: list[str]


def report(price: pd.Series, ppy: float) -> RiskReport:
    r = pct_returns(price)
    if len(r) < MIN_OBS:
        raise NotEnoughHistoryError(f"Risk hesapları için en az {MIN_OBS} günlük getiri gerekir; "
                                    f"bu varlıkta {len(r)} var.")
    msgs = []
    try:
        bt = var_backtest(r)
    except NotEnoughHistoryError as exc:
        bt, _ = None, msgs.append(str(exc))
    try:
        rg = regime(r)
    except Exception as exc:              # kestirim yakınsamazsa sekmenin geri kalanı çalışsın
        rg, _ = None, msgs.append(f"Rejim modeli kurulamadı: {type(exc).__name__}")
    return RiskReport(har_forecast(r, ppy), risk_now(r), bt, rg, drawdown(price), worst_days(r), msgs)
