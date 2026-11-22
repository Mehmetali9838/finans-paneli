"""İşlem olmayan günler (Yahoo'nun BIST tatil satırları) işlem günü sayılmaz."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli.cleaning import clean_fetched
from finans_paneli.providers.base import FetchResult, standardize

HOLIDAY = 50


def result(kind="EQUITY", volume=1000.0, flat=True, holiday_volume=0.0):
    idx = pd.bdate_range("2019-01-01", periods=100)
    c = 10 + np.sin(np.arange(100) / 5)
    c[HOLIDAY] = c[HOLIDAY - 1]
    high, low, vol = c + 0.1, c - 0.1, np.full(100, volume)
    if flat:
        high[HOLIDAY] = low[HOLIDAY] = c[HOLIDAY]
    vol[HOLIDAY] = holiday_volume
    data = standardize(pd.DataFrame({"open": c, "high": high, "low": low, "close": c, "adj_close": c,
                                     "volume": vol}, index=idx))
    return FetchResult(data, "yahoo", "sahte", "X", FetchResult.now(), meta={"instrumentType": kind})


@pytest.mark.parametrize("kind", ["EQUITY", "ETF"])
def test_holiday_placeholder_is_dropped_and_reported(kind):
    res = result(kind)
    df, rep = clean_fetched(res)
    assert len(df) == 99 and res.data.index[HOLIDAY] not in df.index and rep.no_trade_removed == 1


@pytest.mark.parametrize("res", [
    result("CURRENCY", volume=0.0),        # dövizde hacim hiç yok
    result("INDEX", volume=0.0),
    result("FUTURE"),                      # işlemsiz günde de uzlaşma fiyatı oluşur
    result("EQUITY", volume=0.0),          # hacim verisi olmayan hisse
    result("EQUITY", flat=False),          # fiyat hareketi var, hacim eksik
    result("EQUITY", holiday_volume=5.0),  # tavan/taban: düz ama işlem var
])
def test_real_observations_are_kept(res):
    df, rep = clean_fetched(res)
    assert len(df) == 100 and rep.no_trade_removed == 0
