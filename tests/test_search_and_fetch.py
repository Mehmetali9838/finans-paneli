"""Arama ve fiyat servislerinin ayrılığı, hata sınıflandırması, önbellek ve tekrar engelleme.
Tümü sahte sağlayıcılarla, ağsız."""

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from finans_paneli.catalog import Asset, resolve
from finans_paneli.data import DataService, save_cache
from finans_paneli.errors import (CooldownActiveError, DataValidationError, EmptyDataError,
                                  PriceNetworkError, RateLimitedError, SearchUnavailableError)
from finans_paneli.providers import yahoo as yh
from finans_paneli.providers.base import FetchResult, standardize
from finans_paneli.search_service import (ONLINE_COOLDOWN, ONLINE_EMPTY, ONLINE_OK,
                                          ONLINE_RATE_LIMITED, ONLINE_SKIPPED_EXACT,
                                          ONLINE_UNAVAILABLE, SymbolSearchService)


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class FakeSearch:
    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.calls = 0

    def search(self, q):
        self.calls += 1
        b = self.behaviour
        if isinstance(b, Exception):
            raise b
        return b


def _frame(n=300, start="2024-01-01"):
    idx = pd.bdate_range(start, periods=n, tz="Europe/Istanbul")
    close = 100 * np.exp(np.cumsum(np.random.default_rng(0).normal(0, 0.01, n)))
    return standardize(pd.DataFrame({"close": close, "adj_close": close, "volume": 1.0}, index=idx))


class FakePriceProvider:
    name = "yahoo"
    label = "Sahte"

    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.calls = 0

    def fetch(self, symbol):
        self.calls += 1
        b = self.behaviour
        if isinstance(b, Exception):
            raise b
        return FetchResult(data=b, provider="yahoo", provider_label="Sahte", symbol=symbol,
                           fetched_at=FetchResult.now(),
                           meta={"currency": "TRY", "exchangeName": "IST", "instrumentType": "EQUITY"})

    def search(self, q):
        return []


@pytest.fixture
def cache_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("FINANS_CACHE_DIR", str(tmp_path))
    return tmp_path


FROTO = resolve("froto").auto_selectable


# ----------------------------------------------------------------- arama servisi
def test_online_timeout_does_not_block_local_exact_match():
    prov = FakeSearch(SearchUnavailableError("curl: (28) Connection timed out after 6014 ms"))
    svc = SymbolSearchService(prov)
    r = svc.search("froto", online=True)
    assert r.auto_selected.symbol == "FROTO.IS"
    assert r.online_status == ONLINE_SKIPPED_EXACT and prov.calls == 0   # kullanıcı bekletilmez


def test_online_timeout_with_partial_local_results_is_not_not_found():
    prov = FakeSearch(SearchUnavailableError("timeout"))
    r = SymbolSearchService(prov).search("ford", online=True)
    assert r.online_status == ONLINE_UNAVAILABLE
    assert {"F", "FROTO.IS"} <= {m.asset.symbol for m in r.candidates}
    assert r.not_found is False


def test_network_error_without_local_match_is_not_reported_as_not_found():
    r = SymbolSearchService(FakeSearch(SearchUnavailableError("timeout"))).search("Bilinmeyen Holding")
    assert r.online_status == ONLINE_UNAVAILABLE and r.not_found is False


def test_empty_online_result_is_not_found():
    r = SymbolSearchService(FakeSearch([])).search("Bilinmeyen Holding")
    assert r.online_status == ONLINE_EMPTY and r.not_found is True


def test_online_results_are_returned_and_deduplicated():
    online = [Asset("FROTO.IS", "Ford Otomotiv", "Hisse", "IST", "Türkiye", "bilinmiyor"),
              Asset("FMCC", "Ford Motor Credit", "Hisse", "NYQ", "ABD", "bilinmiyor")]
    r = SymbolSearchService(FakeSearch(online)).search("ford", online=True)
    syms = [m.asset.symbol for m in r.candidates]
    assert syms.count("FROTO.IS") == 1 and "FMCC" in syms and r.online_status == ONLINE_OK


def test_failed_search_is_not_repeated_within_ttl_but_retry_works():
    clock = Clock()
    prov = FakeSearch(SearchUnavailableError("timeout"))
    svc = SymbolSearchService(prov, clock=clock, failure_ttl=60)
    svc.search("ford")
    r2 = svc.search("ford")
    assert prov.calls == 1 and r2.online_status == ONLINE_COOLDOWN and r2.retry_in_s > 0
    svc.search("ford", retry=True)
    assert prov.calls == 2
    clock.t += 61
    svc.search("ford")
    assert prov.calls == 3


def test_rate_limit_respects_cooldown():
    clock = Clock()
    prov = FakeSearch(RateLimitedError("429", retry_after=120))
    svc = SymbolSearchService(prov, clock=clock, failure_ttl=10)
    assert svc.search("ford").online_status == ONLINE_RATE_LIMITED
    clock.t += 60
    assert svc.search("ford").online_status == ONLINE_RATE_LIMITED and prov.calls == 1
    clock.t += 61
    svc.search("ford")
    assert prov.calls == 2


def test_successful_search_is_cached():
    prov = FakeSearch([])
    svc = SymbolSearchService(prov)
    svc.search("Bilinmeyen Holding")
    svc.search("bilinmeyen holding ")
    assert prov.calls == 1


# ----------------------------------------------------------------- arama kapalıyken fiyat
def test_price_service_works_while_search_is_down(cache_tmp):
    search = SymbolSearchService(FakeSearch(SearchUnavailableError("timeout")))
    asset = search.search("froto").auto_selected
    ds = DataService()
    ds.providers["yahoo"] = FakePriceProvider(_frame())
    res = ds.fetch(asset)
    assert res.symbol == "FROTO.IS" and len(res.data) == 300 and not res.from_cache


# ----------------------------------------------------------------- hata sınıflandırması
def test_classification_of_provider_errors():
    from yfinance.exceptions import YFPricesMissingError, YFRateLimitError

    assert isinstance(yh.classify(Exception("Failed to perform, curl: (28) Connection timed out")),
                      PriceNetworkError)
    assert isinstance(yh.classify(Exception("curl: (28) timed out"), search=True), SearchUnavailableError)
    rl = yh.classify(YFRateLimitError())
    assert isinstance(rl, RateLimitedError) and rl.retry_after >= 60
    assert isinstance(yh.classify(YFPricesMissingError("FROTOX.IS", "")), EmptyDataError)
    nf = yh.classify(Exception("HTTPError: HTTP Error 404: "))      # 2026-11-21 KOZAL.IS'te gözlendi
    assert isinstance(nf, EmptyDataError) and not nf.transient


def test_corrupt_data_rejected():
    with pytest.raises(DataValidationError):
        yh.validate_price_frame(pd.DataFrame({"close": [np.nan, np.nan]},
                                             index=pd.bdate_range("2024-01-01", periods=2)))
    with pytest.raises(DataValidationError):
        yh.validate_price_frame(pd.DataFrame({"close": [1.0, 2.0]}, index=[0, 1]))
    with pytest.raises(EmptyDataError):
        yh.validate_price_frame(pd.DataFrame())


def _provider_with(sequence, monkeypatch):
    p = yh.YahooProvider(retries=3, backoff=(0.0, 0.0), attempt_timeout=5, total_budget=30)
    calls = {"n": 0}

    def fake_history(symbol, **kw):
        calls["n"] += 1
        item = sequence[min(calls["n"] - 1, len(sequence) - 1)]
        if isinstance(item, Exception):
            raise item
        return item, {"currency": "TRY"}

    monkeypatch.setattr(p, "_history", fake_history)
    return p, calls


def test_only_transient_errors_are_retried(monkeypatch):
    raw = _frame().rename(columns={"close": "Close", "adj_close": "Adj Close", "volume": "Volume"})
    p, calls = _provider_with([Exception("curl: (28) Connection timed out"),
                               Exception("curl: (28) Connection timed out"), raw], monkeypatch)
    res = p.fetch("FROTO.IS")
    assert calls["n"] == 3 and len(res.data) == 300 and "3. denemede" in " ".join(res.notes)

    from yfinance.exceptions import YFRateLimitError
    p, calls = _provider_with([YFRateLimitError()], monkeypatch)
    with pytest.raises(RateLimitedError):
        p.fetch("FROTO.IS")
    assert calls["n"] == 1                                   # 429 yeniden denenmez

    p, calls = _provider_with([pd.DataFrame()], monkeypatch)
    with pytest.raises(EmptyDataError):
        p.fetch("NOPE.IS")
    assert calls["n"] == 1                                   # boş veri yeniden denenmez


def test_total_deadline_is_enforced(monkeypatch):
    import time as _t

    p = yh.YahooProvider(retries=3, backoff=(0.0,), attempt_timeout=0.5, total_budget=1.2)
    monkeypatch.setattr(p, "_history", lambda symbol, **kw: _t.sleep(1.5))
    t0 = _t.monotonic()
    with pytest.raises(PriceNetworkError):
        p.fetch("SLOW.IS")
    assert _t.monotonic() - t0 < 2.5


# ----------------------------------------------------------------- önbellek ve tekrar engelleme
def test_stale_cache_is_labelled_when_refresh_fails(cache_tmp):
    old = FetchResult(data=_frame(), provider="yahoo", provider_label="Sahte", symbol="FROTO.IS",
                      fetched_at=datetime.now(timezone.utc) - timedelta(days=3), meta={"currency": "TRY"})
    save_cache(old)
    ds = DataService()
    ds.providers["yahoo"] = FakePriceProvider(PriceNetworkError("timeout"))
    res = ds.fetch(FROTO)
    assert res.from_cache and res.is_stale and "ESKİ" in res.cache_status
    assert res.refresh_error and res.age_hours > 70


def test_failed_fetch_not_repeated_within_ttl(cache_tmp):
    ds = DataService(failure_ttl=60)
    prov = FakePriceProvider(PriceNetworkError("timeout"))
    ds.providers["yahoo"] = prov
    with pytest.raises(PriceNetworkError):
        ds.fetch(FROTO)
    with pytest.raises(CooldownActiveError):
        ds.fetch(FROTO)
    assert prov.calls == 1
    with pytest.raises(PriceNetworkError):
        ds.fetch(FROTO, force=True)                          # "Tekrar dene"
    assert prov.calls == 2


def test_fresh_cache_avoids_network_and_cache_only_mode(cache_tmp):
    ds = DataService()
    prov = FakePriceProvider(_frame())
    ds.providers["yahoo"] = prov
    ds.fetch(FROTO)
    ds.fetch(FROTO)
    assert prov.calls == 1
    prov.behaviour = PriceNetworkError("down")
    res = ds.fetch(FROTO, cache_only=True)
    assert res.from_cache and prov.calls == 1
    with pytest.raises(EmptyDataError):
        ds.fetch(resolve("thyao").auto_selectable, cache_only=True)
