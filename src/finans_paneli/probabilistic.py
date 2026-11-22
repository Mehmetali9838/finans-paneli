"""Olasılıksal getiri tahmini (model ``olasiliksal-v1``).

Hedef: y_t,h = ln(P_{t+h}/P_t) DAĞILIMI (19 kantil). Yön veya tek fiyat iddiası yoktur.

Üç bileşenin kantillerinin eşit ağırlıklı ortalaması (Wang, Hyndman, Li, Kang 2022: kestirilmiş ağırlık
eşit ağırlığı nadiren geçer):

* E — EWMA(0,94) oynaklık + süzülmüş tarihsel benzetim (Barone-Adesi ve ark.): son 1250 gözlemin
  ölçeklenmiş h adımlı artıklarının kantilleri.
* R — HExp (Bollerslev, Hood, Huss, Pedersen 2018): ağırlık merkezi 1/5/25/125 gün olan üstel varyans
  bileşenleri (r² ve gün içi aralık), uzun dönem varyans etrafında merkezli, varlıklar arası ortak
  katsayılı; aynı artık yöntemi.
* C — koşulsuz: son 1250 gözlemin h adımlı getirilerinin kantilleri.

Sızıntı kuralı: t anındaki tahmin yalnızca t'ye kadarki satırları ve sonucu t'de bilinen hedefleri
(köken ≤ t−h) kullanır. R'nin katsayıları 2022-12-31'e kadarki veriyle öğrenildi ve DONDURULDU
(``model_data/olasiliksal_v1.json``); panelde yeniden eğitim yoktur.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

MODEL_PATH = Path(__file__).parent / "model_data" / "olasiliksal_v1.json"
TAUS = np.round(np.arange(0.05, 0.951, 0.05), 2)
BANDS = {50: (4, 14), 80: (1, 17), 90: (0, 18)}   # kapsam → (alt, üst) kantil konumu
MEDIAN = 9
COMS = (1, 5, 25, 125)
WINDOW = 1250
MIN_RESIDUALS = 250
CLIP = 12.0
EWMA_ALPHA = 0.06
OPEN_STAMP_TOL = 5e-4
FEATURES = [f"r2_{k}" for k in COMS] + [f"aralik_{k}" for k in COMS]


class NotEnoughHistoryError(ValueError):
    pass


@lru_cache(maxsize=1)
def coefficients() -> dict:
    return json.loads(MODEL_PATH.read_text(encoding="utf-8"))


def open_stamped(df: pd.DataFrame) -> pd.Series:
    """Kapanışı açılışına eşit seri (Yahoo döviz: günlük "kapanış" aslında gün başı kurudur)."""
    c, o = df["close"].where(df["close"] > 0), df["open"].where(df["open"] > 0)
    # Henüz karar verilemeyen ilk günler de açılış damgalı sayılır (temkinli: aralık kullanılmaz)
    return ~(((c - o).abs() / c).rolling(250, min_periods=20).median() >= OPEN_STAMP_TOL)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """``cleaning.clean_prices`` çıktısından nedensel (yalnızca geçmişe bakan) durum değişkenleri."""
    r = np.log(df["price"]).diff()
    r2 = r ** 2
    o, h, lo, c = (df[k].where(df[k] > 0) for k in ("open", "high", "low", "close"))
    gk = 0.5 * np.log(h / lo) ** 2 - (2 * np.log(2) - 1) * np.log(c / o) ** 2
    ranged = gk.clip(lower=0) + np.log(o / c.shift()) ** 2
    # Kapanış = açılış ise gün içi aralık, fiyat damgasından SONRAKİ saatlere aittir: kullanılmaz
    usable = np.isfinite(ranged) & (h >= lo) & (h > lo) & ~open_stamped(df)
    ranged = ranged.where(usable, r2)

    f = pd.DataFrame({"r": r, "ewma": r2.ewm(alpha=EWMA_ALPHA, min_periods=20).mean(),
                      "uzun": r2.ewm(com=500, min_periods=250).mean()}, index=df.index)
    ranged_long = ranged.ewm(com=500, min_periods=250).mean()
    for k in COMS:
        f[f"r2_{k}"] = r2.ewm(com=k, min_periods=20).mean() / f["uzun"]
        f[f"aralik_{k}"] = ranged.ewm(com=k, min_periods=20).mean() / ranged_long
    return f


def hexp_variance(f: pd.DataFrame, h: int, beta: np.ndarray) -> pd.Series:
    ratio = 1 + (f[FEATURES].clip(upper=CLIP) - 1).to_numpy() @ np.asarray(beta, dtype=float)
    return pd.Series(h * f["uzun"].to_numpy() * np.maximum(ratio, 0.02), index=f.index)


def _scales(f: pd.DataFrame, h: int, model: dict) -> list[pd.Series | None]:
    return [np.sqrt(h * f["ewma"]), np.sqrt(hexp_variance(f, h, model["katsayilar"][str(h)])), None]


def forward(f: pd.DataFrame, h: int) -> pd.Series:
    return f["r"].rolling(h).sum().shift(-h)


def climatology(f: pd.DataFrame, h: int) -> pd.DataFrame:
    """Referans dağılım (C bileşeni): son 1250 gözlemin koşulsuz kantilleri."""
    roll = forward(f, h).rolling(WINDOW, min_periods=MIN_RESIDUALS)
    return pd.DataFrame({t: roll.quantile(t).shift(h) for t in TAUS}, index=f.index)


def historical(f: pd.DataFrame, h: int, model: dict | None = None) -> pd.DataFrame:
    """Her tarih için, o tarihte üretilebilecek olan tahmin kantilleri."""
    y = forward(f, h)
    parts = []
    for s in _scales(f, h, model or coefficients()):
        roll = (y if s is None else y / s).rolling(WINDOW, min_periods=MIN_RESIDUALS)
        q = pd.DataFrame({t: roll.quantile(t).shift(h) for t in TAUS}, index=f.index)
        parts.append(q if s is None else q.mul(s, axis=0))
    return sum(parts) / len(parts)


def latest(f: pd.DataFrame, h: int, model: dict | None = None) -> np.ndarray:
    """Son gözlemden h adım ileri kantiller; ``historical`` tablosunun son satırıyla aynıdır."""
    n = len(f)
    end = n - h                                  # hedefi bilinen son köken: n−1−h
    y = forward(f, h).to_numpy()
    parts = []
    for s in _scales(f, h, model or coefficients()):
        scale = np.ones(n) if s is None else s.to_numpy()
        past = (y / scale)[max(0, end - WINDOW):max(end, 0)]
        past = past[~np.isnan(past)]
        if len(past) < MIN_RESIDUALS or not np.isfinite(scale[-1]):
            raise NotEnoughHistoryError(
                f"Olasılıksal tahmin için yeterli geçmiş yok: {n} gözlem var, en az {500 + h + 2} gerekir.")
        parts.append(np.quantile(past, TAUS) * scale[-1])
    return np.mean(parts, axis=0)


@dataclass
class Forecast:
    horizon: int
    last_date: pd.Timestamp
    last_price: float
    quantiles: np.ndarray           # [adım 1..max_h, kantil]: log getiri
    generated_at: str
    state: float                    # son EWMA oynaklığı / uzun dönem oynaklık
    annual_vol: float
    open_stamped: bool

    def returns(self, h: int | None = None) -> np.ndarray:
        return self.quantiles[(h or self.horizon) - 1]

    def prices(self, h: int | None = None) -> np.ndarray:
        return self.last_price * np.exp(self.returns(h))


def forecast(df: pd.DataFrame, horizon: int, periods_per_year: float = 252.0,
             model: dict | None = None) -> Forecast:
    model = model or coefficients()
    if str(horizon) not in model["katsayilar"]:
        raise ValueError(f"Model {horizon} gözlem ufkunu desteklemiyor.")
    if len(df) < 3:
        raise NotEnoughHistoryError("Olasılıksal tahmin için veri yok.")
    f = prepare(df)
    last = f.iloc[-1]
    q = np.array([latest(f, h, model) for h in range(1, horizon + 1)])
    return Forecast(horizon=horizon, last_date=df.index[-1], last_price=float(df["price"].iloc[-1]),
                    quantiles=q, generated_at=pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
                    state=float(np.sqrt(last["ewma"] / last["uzun"])),
                    annual_vol=float(np.sqrt(last["ewma"] * periods_per_year)),
                    open_stamped=bool(open_stamped(df).iloc[-1]))


def pinball(y: np.ndarray, q: np.ndarray) -> np.ndarray:
    """19 kantilde ortalama pinball kaybı (CRPS'nin ayrık yaklaşığının yarısı)."""
    d = np.asarray(y)[:, None] - np.asarray(q)
    return np.maximum(TAUS * d, (TAUS - 1) * d).mean(axis=1)


@dataclass
class Backtest:
    horizon: int
    table: pd.DataFrame             # y + sınırlar + kayıplar
    n: int
    start: pd.Timestamp
    end: pd.Timestamp
    coverage: dict[int, float]
    skill: float                    # koşulsuz dağılıma göre, yüzde
    median_mae: float
    naive_mae: float


def backtest(df: pd.DataFrame, horizon: int, start: str | pd.Timestamp = "2023-01-01",
             model: dict | None = None) -> Backtest | None:
    """Katsayıların öğrenildiği dönemden SONRA, ilerleyen köken değerlendirmesi."""
    model = model or coefficients()
    f = prepare(df)
    y, q, ref = forward(f, horizon), historical(f, horizon, model), climatology(f, horizon)
    ok = (np.asarray(f.index >= pd.Timestamp(start)) & y.notna().to_numpy()
          & q.notna().all(axis=1).to_numpy() & ref.notna().all(axis=1).to_numpy())
    if ok.sum() < 60:
        return None
    yy, qq, rr = y.to_numpy()[ok], q.to_numpy()[ok], ref.to_numpy()[ok]
    cols = {"y": yy, "medyan": qq[:, MEDIAN], "kayip": pinball(yy, qq), "kayip_ref": pinball(yy, rr)}
    cover = {}
    for level, (a, b) in BANDS.items():
        cols[f"alt{level}"], cols[f"ust{level}"] = qq[:, a], qq[:, b]
        cover[level] = float(np.mean((yy >= qq[:, a]) & (yy <= qq[:, b])) * 100)
    table = pd.DataFrame(cols, index=f.index[ok])
    return Backtest(horizon=horizon, table=table, n=int(ok.sum()), start=table.index[0], end=table.index[-1],
                    coverage=cover, skill=float((1 - cols["kayip"].mean() / cols["kayip_ref"].mean()) * 100),
                    median_mae=float(np.abs(yy - qq[:, MEDIAN]).mean() * 100),
                    naive_mae=float(np.abs(yy).mean() * 100))
