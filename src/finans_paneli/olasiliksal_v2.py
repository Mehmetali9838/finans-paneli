"""olasiliksal-v2 adayları: v1'in E bileşeni (EWMA-FHS) değiştirilir; R (HExp-FHS, v1'in dondurulmuş
katsayıları) ve C (koşulsuz) aynen kalır, üçü eşit ağırlıkla ortalanır. v1 dosyasına dokunulmaz.

* A, GJR-GARCH-FHS: ölçek GJR-GARCH(1,1) h adım varyans toplamı; parametreler 63 işlem gününde bir yalnız
  o güne kadarki (en çok son 2500) getirilerle kestirilir, σ² süzmesi doğrusal özyineleme:
      σ²_t = ω + β σ²_{t-1} + (α + γ 1[ε_{t-1} < 0]) ε²_{t-1}
      E[σ²_{t+k}] = ω + φ E[σ²_{t+k-1}],  φ = α + γ/2 + β;  ölçek = √(Σ_{k=1..h} E[σ²_{t+k}])
  Kuyruk yine FHS'den (geçmiş standart artıkların kantilleri).
* B, hızlı EWMA-FHS: λ = 0,90 (v1: 0,94); şokun etkisi ~6,6 günde yarılanır (v1: ~11,2).
* C, Student-t: ölçek v1'in EWMA'sı; kantiller standart artıklara 21 günde bir (son 1250 bilinen) yeniden
  kestirilen Student-t dağılımından (konum, ölçek, ν), FHS'nin ampirik kantilleri yerine.

Sızıntı kuralı v1 ile aynı: t'deki tahmin yalnız t'ye kadarki getiriler ve sonucu t'de bilinen hedefler
(köken ≤ t−h).
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy import stats
from scipy.signal import lfilter

from . import probabilistic as pr

ADAYLAR = ("A", "B", "C")
GARCH_YENILE = 63
GARCH_PENCERE = 2500
GARCH_EN_AZ = 500
T_YENILE = 21
EWMA_HIZLI = 0.10


def _garch_params(r: np.ndarray) -> tuple[float, float, float, float, float] | None:
    """(μ, ω, α, γ, β), getiri % ölçeğinde. Yakınsamazsa None."""
    from arch import arch_model
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            res = arch_model(r, mean="Constant", vol="GARCH", p=1, o=1, q=1, dist="t").fit(disp="off")
        except Exception:
            return None
    p = res.params
    vals = (float(p["mu"]), float(p["omega"]), float(p["alpha[1]"]), float(p["gamma[1]"]), float(p["beta[1]"]))
    return vals if np.all(np.isfinite(vals)) and vals[1] > 0 else None


def garch_scales(f: pd.DataFrame, hs=(1, 5, 20)) -> dict[int, pd.Series]:
    """A adayının ölçekleri (log getiri ondalık), her ufuk için; parametreler bir kez kestirilir. t'de yalnız
    r[:t+1] ve t'den önceki verilerle kestirilmiş parametreler kullanılır."""
    r = (f["r"].to_numpy() * 100)
    n = len(r)
    out = {h: np.full(n, np.nan) for h in hs}
    rr = np.where(np.isfinite(r), r, 0.0)
    for start in range(GARCH_EN_AZ, n, GARCH_YENILE):
        past = r[max(0, start - GARCH_PENCERE):start]
        past = past[np.isfinite(past)]
        if len(past) < GARCH_EN_AZ:
            continue
        prm = _garch_params(past)
        if prm is None:
            continue
        mu, om, al, ga, be = prm
        end = min(start + GARCH_YENILE, n)
        e = rr[:end] - mu
        x = (al + ga * (e < 0)) * e ** 2              # x_t: t'deki şokun ertesi güne katkısı
        # σ²_{t+1} = ω + β σ²_t + x_t  (t'de bilinen); başlangıç σ² = geçmiş varyans
        nxt = lfilter([1.0], [1.0, -be], om + x, zi=[be * np.var(past)])[0]
        phi = al + ga / 2 + be
        v = nxt[start:end].copy()
        tot = v.copy()
        for k in range(1, max(hs) + 1):
            if k in out:
                out[k][start:end] = np.sqrt(np.maximum(tot, 1e-12)) / 100
            v = om + phi * v
            tot = tot + v
    return {h: pd.Series(o, index=f.index) for h, o in out.items()}


def fast_scale(f: pd.DataFrame, h: int) -> pd.Series:
    r2 = f["r"] ** 2
    return np.sqrt(h * r2.ewm(alpha=EWMA_HIZLI, min_periods=20).mean())


def _fhs(y: pd.Series, s: pd.Series, h: int) -> pd.DataFrame:
    roll = (y / s).rolling(pr.WINDOW, min_periods=pr.MIN_RESIDUALS)
    q = pd.DataFrame({t: roll.quantile(t).shift(h) for t in pr.TAUS}, index=y.index)
    return q.mul(s, axis=0)


def _student(y: pd.Series, s: pd.Series, h: int) -> pd.DataFrame:
    z = (y / s).to_numpy()
    n = len(z)
    out = np.full((n, len(pr.TAUS)), np.nan)
    sv = s.to_numpy()
    params = None
    for t in range(n):
        if t % T_YENILE == 0 or params is None:
            end = t - h + 1
            past = z[max(0, end - pr.WINDOW):max(end, 0)]
            past = past[np.isfinite(past)]
            if len(past) >= pr.MIN_RESIDUALS:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    params = stats.t.fit(past)
            else:
                params = None
        if params is not None and np.isfinite(sv[t]):
            out[t] = stats.t.ppf(pr.TAUS, *params) * sv[t]
    return pd.DataFrame(out, index=y.index, columns=pr.TAUS)


def historical(f: pd.DataFrame, h: int, aday: str, model: dict | None = None,
               garch: dict[int, pd.Series] | None = None) -> pd.DataFrame:
    """Aday için her kökende üretilebilecek kantiller (v1'in ``historical``i ile aynı düzen). ``garch``:
    önceden hesaplanmış ``garch_scales`` (A için; verilmezse hesaplanır)."""
    model = model or pr.coefficients()
    y = pr.forward(f, h)
    s_e = np.sqrt(h * f["ewma"])
    if aday == "A":
        e_part = _fhs(y, (garch or garch_scales(f, (h,)))[h], h)
    elif aday == "B":
        e_part = _fhs(y, fast_scale(f, h), h)
    elif aday == "C":
        e_part = _student(y, s_e, h)
    else:
        raise ValueError(aday)
    r_part = _fhs(y, np.sqrt(pr.hexp_variance(f, h, model["katsayilar"][str(h)])), h)
    c_part = pr.climatology(f, h)
    return (e_part + r_part + c_part) / 3
