"""Regresyon testleri (ağsız, sahte fiyatlar, geçici önbellek).

1) Önbellek kimliği: farklı semboller birbirinin verisini okuyamaz/ezemez; eski dosyalar korunur.
2) Tamamlanmamış son gün: karar verinin ÇEKİLDİĞİ ana göre verilir, bakıldığı ana göre değil.
"""

import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from finans_paneli.catalog import Asset, get_catalog
from finans_paneli.data import DataService, load_cache, save_cache
from finans_paneli.errors import PriceNetworkError
from finans_paneli.providers import yahoo
from finans_paneli.providers.base import FetchResult, standardize
from finans_paneli.providers.derived import gram_gold
from ui_helpers import field, search

APP = str(Path(__file__).resolve().parents[1] / "app.py")
IST, NY, LON = "Europe/Istanbul", "America/New_York", "Europe/London"
IST_END = "2026-11-20T18:00:00+03:00"


@pytest.fixture(autouse=True)
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv("FINANS_CACHE_DIR", str(tmp_path))
    return tmp_path


def result(symbol, price=100.0, currency="TRY", exchange="IST", tz=IST, fetched=None,
           session_end=None, last="2026-11-20", last_price=None):
    idx = pd.bdate_range("2025-01-01", last, tz=tz)
    px = price * (1 + 0.01 * np.sin(np.arange(len(idx)) / 5))
    px[-1] = price if last_price is None else last_price
    meta = {"currency": currency, "exchangeName": exchange, "instrumentType": "EQUITY",
            "exchangeTimezoneName": tz}
    if session_end:
        meta["session_end"] = session_end
    when = pd.Timestamp(fetched).to_pydatetime() if fetched else FetchResult.now()
    return FetchResult(standardize(pd.DataFrame({"close": px, "adj_close": px}, index=idx)),
                       "yahoo", "sahte", symbol, when, meta=meta)


def write_legacy(folder, res, stem):
    """2026-11-22 öncesi sürümün yazdığı dosya düzeni."""
    res.data.to_parquet(folder / f"{stem}.parquet")
    (folder / f"{stem}.json").write_text(json.dumps({
        "provider": res.provider, "provider_label": res.provider_label, "symbol": res.symbol,
        "fetched_at": res.fetched_at.isoformat(), "meta": res.meta, "notes": res.notes}), encoding="utf-8")


def asset(symbol):
    return Asset(symbol, symbol, "Hisse", "-", "-", "bilinmiyor")


# ----------------------------------------------------------------- 1) önbellek kimliği
COLLIDING = [("SAP.DE", "SAP"), ("ABCD.IS", "ABCD"), ("FROTO.IS", "FROTO"), ("BRK.A", "BRK.B"),
             ("GC=F", "GC_F"), ("^GSPC", "_GSPC"), ("abcd", "ABCD")]


@pytest.mark.parametrize("a,b", COLLIDING + [(b, a) for a, b in COLLIDING])
def test_similar_symbols_never_share_cache(a, b):
    save_cache(result(a, 200.0))
    assert load_cache("yahoo", b) is None
    save_cache(result(b, 999.0))
    for sym, px in ((a, 200.0), (b, 999.0)):
        got = load_cache("yahoo", sym)
        assert got is not None and got.symbol == sym and got.data["close"].iloc[-1] == px


def test_every_catalog_symbol_gets_its_own_files(cache):
    symbols = [a.symbol for a in get_catalog() if a.provider == "yahoo"]
    small = result("X", last="2025-01-10")
    for s in symbols:
        small.symbol = s
        save_cache(small)
    assert len(list(cache.glob("*.parquet"))) == len(symbols)
    assert [load_cache("yahoo", s).symbol for s in symbols] == symbols


@pytest.mark.parametrize("symbol,stem", [
    ("FROTO.IS", "yahoo__FROTO"), ("SAP.DE", "yahoo__SAP"), ("AAPL", "yahoo__AAPL"),
    ("GC=F", "yahoo__GC_F"), ("USDTRY=X", "yahoo__USDTRY_X")])
def test_existing_cache_is_still_readable_and_never_overwritten(cache, symbol, stem):
    write_legacy(cache, result(symbol, 70.2), stem)
    before = {p.name: p.read_bytes() for p in cache.iterdir()}
    assert load_cache("yahoo", symbol).data["close"].iloc[-1] == 70.2
    save_cache(result(symbol, 71.0))
    assert load_cache("yahoo", symbol).data["close"].iloc[-1] == 71.0
    assert {name: (cache / name).read_bytes() for name in before} == before


def test_legacy_file_of_another_symbol_is_not_used(cache):
    write_legacy(cache, result("SAP.DE", 200.0, "EUR"), "yahoo__SAP")
    assert load_cache("yahoo", "SAP") is None
    assert DataService().has_cache(asset("SAP")) is False


@pytest.mark.parametrize("order", [["SAP.DE", "SAP"], ["SAP", "SAP.DE"],
                                   ["ABCD.IS", "ABCD"], ["ABCD", "ABCD.IS"]])
def test_panel_shows_price_of_selected_symbol(monkeypatch, order):
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    prices = {"SAP": (999.0, "USD"), "SAP.DE": (200.0, "EUR"),
              "ABCD": (77.0, "USD"), "ABCD.IS": (11.0, "TRY")}
    monkeypatch.setattr(yahoo.YahooProvider, "fetch", lambda self, s: result(s, *prices[s]))
    monkeypatch.setattr(yahoo.YahooProvider, "search", lambda self, q, limit=10: [])
    for symbol in order:
        st.cache_resource.clear()
        at = AppTest.from_file(APP, default_timeout=120)
        at.run()
        search(at, symbol.split(".")[0])
        at.button(key=f"pick_{symbol}").click().run()
        assert not at.exception
        assert field(at, "last-price") == f"{prices[symbol][0]:.2f}".replace(".", ",")
        assert field(at, "currency") == prices[symbol][1]


# ----------------------------------------------------------------- 2) tamamlanmamış son gün
@pytest.mark.parametrize("fetched,end,expected_last", [
    ("2026-11-20 12:00+03:00", IST_END, "2026-11-19"),   # gün içi
    ("2026-11-20 18:05+03:00", IST_END, "2026-11-19"),   # kapanış seansı sürüyor
    ("2026-11-20 18:29+03:00", IST_END, "2026-11-19"),   # gecikmeli veri payı
    ("2026-11-20 18:30+03:00", IST_END, "2026-11-20"),   # kesinleşti
    ("2026-11-21 10:00+03:00", IST_END, "2026-11-20"),   # ertesi gün çekildi
    ("2026-11-20 20:00+03:00", None, "2026-11-19"),      # seans bilgisi yok, aynı gün: temkinli
    ("2026-11-21 10:00+03:00", None, "2026-11-20"),      # eski önbellek düzeni
])
def test_completeness_is_decided_at_fetch_time(fetched, end, expected_last):
    from finans_paneli.cleaning import clean_fetched

    df, _ = clean_fetched(result("FROTO.IS", fetched=fetched, session_end=end))
    assert f"{df.index[-1]:%Y-%m-%d}" == expected_last


def test_session_ending_near_midnight_keeps_its_margin():
    from finans_paneli.cleaning import clean_fetched

    end = "2026-11-20T23:59:00+00:00"
    early = result("USDTRY=X", tz=LON, fetched="2026-11-21 00:10+00:00", session_end=end)
    late = result("USDTRY=X", tz=LON, fetched="2026-11-21 00:30+00:00", session_end=end)
    assert f"{clean_fetched(early)[0].index[-1]:%Y-%m-%d}" == "2026-11-19"
    assert f"{clean_fetched(late)[0].index[-1]:%Y-%m-%d}" == "2026-11-20"


def test_panel_does_not_turn_cached_partial_bar_into_a_close(monkeypatch):
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    save_cache(result("FROTO.IS", 70.0, fetched="2026-11-20 12:00+03:00", session_end=IST_END,
                      last_price=55.55))

    def offline(self, symbol):
        raise PriceNetworkError("ağ yok")

    monkeypatch.setattr(yahoo.YahooProvider, "fetch", offline)
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    search(at, "froto")
    assert not at.exception
    assert field(at, "last-date") == "19.11.2026"
    assert field(at, "last-price") not in (None, "55,55")


@pytest.mark.parametrize("gold_at,fx_at,expected_last", [
    ("2026-11-20 12:00-05:00", "2026-11-21 10:00+00:00", "2026-11-19"),   # altın kısmi
    ("2026-11-21 10:00-05:00", "2026-11-20 12:00+00:00", "2026-11-19"),   # kur kısmi
    ("2026-11-20 18:00-05:00", "2026-11-21 10:00+00:00", "2026-11-20"),   # ikisi tam
])
def test_derived_gold_uses_only_completed_component_bars(gold_at, fx_at, expected_last):
    from finans_paneli.cleaning import clean_fetched

    gold = result("GC=F", 3500.0, "USD", "CMX", NY, gold_at, "2026-11-20T17:00:00-05:00")
    fx = result("USDTRY=X", 50.0, "TRY", "CCY", LON, fx_at, "2026-11-20T23:59:00+00:00")
    df, _ = clean_fetched(gram_gold(gold, fx))
    assert f"{df.index[-1]:%Y-%m-%d}" == expected_last


@pytest.mark.parametrize("fetched_ago,end_ago,stale", [
    (120, 60, True),     # çekildikten sonra seans kapandı: yeni kapanış var
    (120, -60, False),   # seans hâlâ sürüyor
    (120, 10, False),    # kapandı ama fiyat henüz kesinleşmedi
    (120, 180, False),   # kesin kapanıştan sonra çekilmiş
])
def test_cache_becomes_stale_once_a_newer_close_exists(fetched_ago, end_ago, stale):
    now = FetchResult.now()
    save_cache(result("FROTO.IS", fetched=now - timedelta(minutes=fetched_ago),
                      session_end=(now - timedelta(minutes=end_ago)).isoformat()))
    assert DataService().fetch(asset("FROTO.IS"), cache_only=True).is_stale is stale
