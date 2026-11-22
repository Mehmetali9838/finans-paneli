"""DEMO sağlayıcısı: SENTETİK veri. Yalnızca arayüzde açıkça seçilen demo modunda kullanılır."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import FetchResult, standardize


class DemoProvider:
    name = "demo"
    label = "DEMO — sentetik veri (gerçek piyasa verisi DEĞİL)"

    def fetch(self, symbol: str = "DEMO", n: int = 1500, seed: int = 7) -> FetchResult:
        rng = np.random.default_rng(seed)
        idx = pd.bdate_range("2020-01-01", periods=n)
        vol = 0.012 * np.exp(0.3 * np.sin(np.arange(n) / 60))
        r = rng.standard_t(5, size=n) * vol / np.sqrt(5 / 3)
        close = 100 * np.exp(np.cumsum(r))
        df = pd.DataFrame({"open": close, "high": close, "low": close, "close": close,
                           "adj_close": close,
                           "volume": rng.integers(100_000, 1_000_000, size=n)}, index=idx)
        return FetchResult(data=standardize(df), provider=self.name, provider_label=self.label,
                           symbol="DEMO", fetched_at=FetchResult.now(), is_demo=True,
                           meta={"currency": "—"},
                           notes=["Bu seri rastgele üretilmiştir; gerçek piyasa verisi değildir."],
                           cache_status="bellekte üretildi")

    def search(self, query: str, limit: int = 10):
        return []
