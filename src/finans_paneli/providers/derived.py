"""Türetilmiş seriler. Gram altın = GC=F (USD/troy ons) × USDTRY=X (TRY/USD) ÷ 31,1034768."""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from ..cleaning import is_incomplete_last_bar
from .base import DataProviderError, FetchResult, standardize

TROY_OUNCE_GRAMS = 31.1034768
GOLD_SYMBOL = "GC=F"
FX_SYMBOL = "USDTRY=X"


def _daily_close(res: FetchResult) -> tuple[pd.Series, str]:
    """Bileşenin tamamlanmış günlük kapanışları ve çıkarılan yarım günün tarihi (yoksa boş)."""
    idx = res.data.index
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    s = pd.Series(res.data["close"].to_numpy(), index=pd.DatetimeIndex(idx).normalize())
    s = s[~s.index.duplicated(keep="last")].dropna()
    if len(s) and is_incomplete_last_bar(s.index[-1], res.meta.get("exchangeTimezoneName"),
                                         res.meta.get("session_end"), res.fetched_at):
        return s.iloc[:-1], f"{s.index[-1]:%Y-%m-%d}"
    return s, ""


def gram_gold(gold: FetchResult, fx: FetchResult) -> FetchResult:
    (g, g_dropped), (f, f_dropped) = _daily_close(gold), _daily_close(fx)
    joined = pd.concat({"gold": g, "fx": f}, axis=1, join="inner").dropna()
    if joined.empty:
        raise DataProviderError("Gram altın türetilemedi: GC=F ve USDTRY=X ortak tarih içermiyor.")
    close = joined["gold"] * joined["fx"] / TROY_OUNCE_GRAMS
    df = pd.DataFrame({"close": close, "adj_close": close, "volume": np.nan})
    notes = [
        f"Formül: gram (TRY) = GC=F kapanış (USD/troy ons) × USDTRY=X kapanış (TRY/USD) "
        f"÷ {TROY_OUNCE_GRAMS} (1 troy ons = {TROY_OUNCE_GRAMS} g).",
        "GC=F COMEX sürekli ön vade vadeli işlem fiyatıdır, spot değildir; vade geçişlerinde "
        "sıçrama olabilir. Kuyumcu/banka gram altın fiyatı değildir.",
        "Kapanış saatleri farklıdır (COMEX New York; Yahoo FX günlük kaydı Londra saatine göre). "
        "Yalnızca iki serinin ortak takvim günleri kullanılır, eksikler doldurulmaz.",
        f"Ortak gün sayısı: {len(joined)}; yalnız GC=F'de olan {len(g.index.difference(f.index))}, "
        f"yalnız USDTRY'de olan {len(f.index.difference(g.index))} gün dışarıda kaldı.",
        "Açılış/yüksek/düşük ve hacim türetilmez.",
    ]
    for sym, day in ((GOLD_SYMBOL, g_dropped), (FX_SYMBOL, f_dropped)):
        if day:
            notes.append(f"{sym}: çekildiği anda tamamlanmamış {day} günü türetmeye alınmadı.")
    errs = [f"{r.symbol}: {r.refresh_error}" for r in (gold, fx) if r.refresh_error]
    return FetchResult(
        is_stale=gold.is_stale or fx.is_stale, from_cache=gold.from_cache and fx.from_cache,
        refresh_error="; ".join(errs),
        refresh_error_detail="; ".join(r.refresh_error_detail for r in (gold, fx) if r.refresh_error_detail),
        data=standardize(df), provider="derived",
        provider_label="Türetilmiş (Yahoo GC=F × Yahoo USDTRY=X)",
        symbol="GRAM_ALTIN", fetched_at=min(gold.fetched_at, fx.fetched_at),
        meta={"currency": "TRY", "instrumentType": "DERIVED",
              "sources": f"{GOLD_SYMBOL} ({gold.cache_status}); {FX_SYMBOL} ({fx.cache_status})"},
        notes=notes, cache_status=f"GC=F: {gold.cache_status}; USDTRY: {fx.cache_status}")


class DerivedProvider:
    name = "derived"
    label = "Türetilmiş seriler"

    def __init__(self, fetch_base: Callable[[str], FetchResult]):
        self.fetch_base = fetch_base

    def fetch(self, symbol: str) -> FetchResult:
        if symbol != "GRAM_ALTIN":
            raise DataProviderError(f"Türetilmiş seri desteklenmiyor: {symbol}")
        return gram_gold(self.fetch_base(GOLD_SYMBOL), self.fetch_base(FX_SYMBOL))

    def search(self, query: str, limit: int = 10):
        return []
