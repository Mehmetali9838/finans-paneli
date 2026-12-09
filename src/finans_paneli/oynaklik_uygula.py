"""oynaklik-gbm-v1'in panelde uygulanması: yalnız kilitli doğrulamada kabul edildiyse ve Borsa İstanbul
paylarında (protokol ``kabulde_panel``). Piyasa girdisi BIST 100 (eğitimdeki gibi Yahoo serisi)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from . import oynaklik_gbm as og

DIR = Path(__file__).parent / "model_data"
MARKET_SYMBOL = "XU100.IS"


@lru_cache(maxsize=1)
def meta() -> dict:
    p = DIR / "oynaklik_gbm_v1.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"kabul": False}


@lru_cache(maxsize=1)
def model():
    import joblib
    return joblib.load(DIR / "oynaklik_gbm_v1.joblib")


def applies(is_bist_share: bool) -> bool:
    return is_bist_share and bool(meta().get("kabul"))


@dataclass
class GbmVol:
    daily: float          # beklenen günlük oynaklık, % (gelecek 20 gün)
    annual: float         # yıllık %
    market_date: pd.Timestamp


def forecast(df: pd.DataFrame, market_df: pd.DataFrame, ppy: float) -> GbmVol:
    market = og.market_frame(market_df)
    f = og.features(df, market)
    last = f.iloc[[-1]]
    if last[["lv20", "lv60"]].isna().any(axis=None) or last[["m_lv20"]].isna().any(axis=None):
        raise ValueError("Ortak oynaklık modeli için son günün girdileri eksik (piyasa verisi bu tarihi kapsamıyor).")
    var = float(og.variance(model(), meta()["kappa"], last)[0])
    daily = np.sqrt(var) * 100
    return GbmVol(daily=float(daily), annual=float(daily * np.sqrt(ppy)), market_date=market.index[-1])
