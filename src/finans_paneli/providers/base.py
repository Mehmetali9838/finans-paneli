"""Sağlayıcı arayüzü ve ortak veri yapıları."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Protocol

import pandas as pd

from ..catalog import Asset
from ..errors import FinansError

# Tüm sağlayıcıların döndürdüğü standart sütunlar
STANDARD_COLUMNS = ["open", "high", "low", "close", "adj_close", "volume", "dividends", "splits"]

# Geriye uyumluluk: tüm panel hataları (errors.py) DataProviderError olarak da yakalanabilir.
DataProviderError = FinansError


@dataclass
class FetchResult:
    data: pd.DataFrame
    provider: str
    provider_label: str
    symbol: str
    fetched_at: datetime
    meta: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    is_demo: bool = False
    cache_status: str = "çevrim içi çekildi"
    from_cache: bool = False
    is_stale: bool = False            # önbellek tazelik süresini aşmış
    refresh_error: str = ""           # yenileme denendi ve başarısız olduysa kısa neden
    refresh_error_detail: str = ""
    secondary: "FetchResult | None" = None   # birincil yerine geçebilecek kaynak (BIST payı: Yahoo)

    @property
    def age_hours(self) -> float:
        return (datetime.now(timezone.utc) - self.fetched_at).total_seconds() / 3600

    @staticmethod
    def now() -> datetime:
        return datetime.now(timezone.utc)


class DataProvider(Protocol):
    name: str
    label: str

    def fetch(self, symbol: str) -> FetchResult: ...

    def search(self, query: str, limit: int = 10) -> list[Asset]: ...


def standardize(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in STANDARD_COLUMNS:
        if col not in out.columns:
            out[col] = float("nan")
    return out[STANDARD_COLUMNS].astype(float)
