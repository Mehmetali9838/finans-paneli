"""Kısa geçmişli BIST payları (yeni halka arz) için olasılıksal getiri tahmini: model ``genc-pay-v1``.

Olasılıksal v1, aralığın ŞEKLİNİ payın kendi ~500 günlük geçmiş hatalarından öğrenir; yeni payda bu
yoktur. Burada şekil, başka payların halka arzdan sonraki İLK ``YAS_SINIRI`` gözlemindeki
standartlaştırılmış hatalarından ödünç alınır (havuzlu süzülmüş tarihsel benzetim); DÜZEY payın
kendi kısa geçmişinden gelir:

    σ²_t     = EWMA(0,94) r²  (olasılıksal v1'in ``prepare`` çıktısıyla aynı; en az 20 gözlem)
    z_{t,h}  = ln(P_{t+h}/P_t) / (σ_t √h)
    q_τ      = σ_t √h · Q_τ(havuz)

Havuz: genç (ilk ``YAS_SINIRI`` gözlem, yeni listelenmiş) payların, sonucu bilinen z'leri; son
``HAVUZ_YIL`` yıl. Kantiller her ayın ilk günü, o tarihten ÖNCE sonucu bilinen gözlemlerle güncellenir
(doğrulamada aylık, panelde dondurulmuş son ay). Yön iddiası yoktur.

Doğrulama: ``config/protokol_genc_pay_v1.json`` (sonuçlardan önce kilitli), ``scripts/genc_pay.py``.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from . import probabilistic as pr
from .kisa_gecmis import min_history

AD = "genc-pay-v1"
MODEL_PATH = Path(__file__).parent / "model_data" / "genc_pay_v1.json"
YAS_SINIRI = 504          # "genç": listelenmeden sonraki ilk 504 gözlem (~2 yıl)
EN_AZ_GOZLEM = 20         # σ için (EWMA min_periods ile aynı)
HAVUZ_YIL = 5
EN_AZ_HAVUZ = 2000
YENI_LISTE_PAYI = pd.Timedelta(days=60)   # veri başlangıcından en az bu kadar sonra başlayan seri "yeni listelenmiş"


def table(df: pd.DataFrame, h: int, yeni: bool) -> pd.DataFrame:
    """Bir payın her kökeni için: yaş, σ√h, hedef y, z ve sonucun bilindiği tarih.

    ``df``: ``cleaning.clean_fetched`` çıktısı. ``yeni``: seri listelenmeyle mi başlıyor (veri
    başlangıcıyla değil); değilse yaşı bilinmez ve hiçbir gözlemi genç sayılmaz."""
    f = pr.prepare(df)
    scale = np.sqrt(h * f["ewma"])
    y = pr.forward(f, h)
    idx = f.index.tz_localize(None) if f.index.tz is not None else f.index
    known = pd.Series(idx, index=f.index).shift(-h)
    age = np.arange(len(f))
    out = pd.DataFrame({"tarih": idx, "bilinen": known.to_numpy(), "yas": age, "olcek": scale.to_numpy(),
                        "y": y.to_numpy(), "genc": yeni & (age < YAS_SINIRI)})
    out["z"] = out["y"] / out["olcek"]
    return out


def pool_quantiles(tables: list[pd.DataFrame], months: pd.DatetimeIndex, kind: str) -> pd.DataFrame:
    """Her ay başı m için havuz kantilleri; yalnız ``bilinen < m`` ve ``tarih ≥ m − HAVUZ_YIL`` satırlar.

    kind: ``genc_z`` (model), ``olgun_z`` (genç olmayan gözlemlerin z'si), ``genc_y`` (ham getiri)."""
    col = "y" if kind == "genc_y" else "z"
    young = kind != "olgun_z"
    parts = [t.loc[(t["genc"] == young) & t[col].notna() & np.isfinite(t[col]) & t["olcek"].notna(),
                   ["tarih", "bilinen", col]] for t in tables]
    p = pd.concat(parts, ignore_index=True).sort_values("bilinen")
    known, start, val = p["bilinen"].to_numpy(), p["tarih"].to_numpy(), p[col].to_numpy()
    rows = []
    for m in months:
        sel = (known < np.datetime64(m)) & (start >= np.datetime64(m - pd.DateOffset(years=HAVUZ_YIL)))
        v = val[sel]
        rows.append([len(v), *(np.quantile(v, pr.TAUS) if len(v) >= EN_AZ_HAVUZ else [np.nan] * len(pr.TAUS))])
    return pd.DataFrame(rows, index=months, columns=["n", *pr.TAUS])


def month_of(dates: pd.Series | pd.DatetimeIndex) -> np.ndarray:
    return pd.DatetimeIndex(dates).to_period("M").to_timestamp().to_numpy()


# ----------------------------------------------------------------------------------------- panel
@lru_cache(maxsize=1)
def frozen() -> dict | None:
    try:
        return json.loads(MODEL_PATH.read_text(encoding="utf-8"))
    except OSError:
        return None


def applies(n: int, h: int, is_bist_share: bool) -> bool:
    """Panel bu modeli ne zaman kullanır: BIST payı, v1 için kısa, σ için yeterli."""
    return is_bist_share and EN_AZ_GOZLEM + 1 <= n < min_history(h)


def forecast(df: pd.DataFrame, horizon: int, periods_per_year: float = 252.0,
             model: dict | None = None) -> pr.Forecast:
    """Dondurulmuş havuz kantilleriyle 1..horizon adım; ``probabilistic.Forecast`` ile aynı biçim."""
    model = model or frozen()
    if model is None or not model.get("kabul", {}).get(str(horizon)):
        raise pr.NotEnoughHistoryError("Kısa geçmiş modeli bu ufukta doğrulanmadı.")
    f = pr.prepare(df)
    s2 = float(f["ewma"].iloc[-1])
    if not np.isfinite(s2) or s2 <= 0:
        raise pr.NotEnoughHistoryError("Oynaklık için en az 20 gözlem gerekir.")
    q = np.array([np.sqrt(h * s2) * np.asarray(model["kantiller"][str(h)], dtype=float)
                  for h in range(1, horizon + 1)])
    return pr.Forecast(horizon=horizon, last_date=df.index[-1], last_price=float(df["price"].iloc[-1]),
                       quantiles=q, generated_at=pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
                       state=float("nan"), annual_vol=float(np.sqrt(s2 * periods_per_year)),
                       open_stamped=bool(pr.open_stamped(df).iloc[-1]))
