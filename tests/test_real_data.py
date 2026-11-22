"""GERÇEK veri erişim kontrolleri (Yahoo Finance). Varsayılan test çalışmasında atlanır.

Çalıştırma:  uv run pytest -m network -v
"""

import pandas as pd
import pytest

from finans_paneli.catalog import search_local
from finans_paneli.cleaning import clean_fetched
from finans_paneli.data import DataService

pytestmark = pytest.mark.network

CASES = [("FROTO.IS", "TRY"), ("XU100.IS", "TRY"), ("THYAO.IS", "TRY"), ("GARAN.IS", "TRY"), ("AAPL", "USD"),
         ("GC=F", "USD"), ("GLD", "USD"), ("USDTRY=X", "TRY")]


@pytest.fixture(scope="module")
def service():
    return DataService()


@pytest.mark.parametrize("symbol,currency", CASES)
def test_real_series(service, symbol, currency):
    asset = next(a for a in search_local(symbol) if a.symbol == symbol)
    res = service.fetch(asset)
    assert not res.is_demo
    assert res.meta.get("currency") == currency
    df, rep = clean_fetched(res)
    assert rep.rows_clean > 500
    age = (pd.Timestamp.now() - df.index[-1]).days
    assert age < 10, f"son gözlem {df.index[-1]:%Y-%m-%d}"
    print(f"{symbol}: {rep.rows_clean} gözlem, {df.index[0]:%Y-%m-%d} → {df.index[-1]:%Y-%m-%d}, "
          f"{res.cache_status}")


def test_gram_gold_derived(service):
    asset = next(a for a in search_local("gram altın") if a.symbol == "GRAM_ALTIN")
    res = service.fetch(asset)
    assert any("31.1034768" in n for n in res.notes)
    last = res.data["close"].dropna().iloc[-1]
    assert 500 < last < 50_000          # TRY/gram için makul aralık


def test_online_search(service):
    results = service.online_search("garanti")
    assert any(a.symbol == "GARAN.IS" for a in results)
