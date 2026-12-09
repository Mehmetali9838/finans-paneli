"""Arayüz testleri. DEMO testi SENTETİK veri kullanır; diğerleri sahte sağlayıcıyla ağsız çalışır.
Bunlar gerçek veri erişiminin kanıtı DEĞİLDİR (bkz. scripts/check_network.py, test_real_data.py)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from finans_paneli.errors import SearchUnavailableError
from finans_paneli.providers import yahoo as yh
from finans_paneli.providers.base import FetchResult, standardize
from ui_helpers import field, open_tab, page_html, search

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def fake_yahoo(tmp_path, monkeypatch):
    """Yahoo'yu sayaçlı sahte sürümle değiştirir: arama zaman aşımı, fiyat başarılı."""
    monkeypatch.setenv("FINANS_CACHE_DIR", str(tmp_path))
    calls = {"search": 0, "fetch": 0, "tda": 0}

    def fake_search(self, query, limit=10):
        calls["search"] += 1
        raise SearchUnavailableError("Failed to perform, curl: (28) Connection timed out after 6014 ms")

    def fake_fetch(self, symbol):
        calls["fetch"] += 1
        idx = pd.bdate_range("2019-01-01", "2026-11-20", tz="Europe/Istanbul")
        close = 100 * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.015, len(idx))))
        df = standardize(pd.DataFrame({"close": close, "adj_close": close, "volume": 1e6}, index=idx))
        return FetchResult(data=df, provider="yahoo", provider_label="SAHTE (test)", symbol=symbol,
                           fetched_at=FetchResult.now(),
                           meta={"currency": "TRY", "exchangeName": "IST", "instrumentType": "EQUITY",
                                 "exchangeTimezoneName": "Europe/Istanbul", "longName": "Ford Otosan"})

    import finans_paneli.tda as tda_mod
    real_tda = tda_mod.rolling_tda_features

    def counting_tda(*a, **k):
        calls["tda"] += 1
        return real_tda(*a, **k)

    monkeypatch.setattr(yh.YahooProvider, "search", fake_search)
    monkeypatch.setattr(yh.YahooProvider, "fetch", fake_fetch)
    monkeypatch.setattr(tda_mod, "rolling_tda_features", counting_tda)
    st.cache_resource.clear()
    st.cache_data.clear()
    return calls


def test_froto_with_search_timeout_selects_and_fetches_once(fake_yahoo):
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception
    search(at, "froto")
    assert not at.exception, at.exception
    assert "<b>FROTO.IS</b>" in page_html(at) and field(at, "last-price")
    assert fake_yahoo["search"] == 0          # kesin yerel eşleşme: çevrim içi beklenmedi
    assert fake_yahoo["fetch"] == 1
    assert not any("bulunamadı" in e.value for e in at.error)

    # Ayar değişiklikleri: seçim korunur, yeni istek/analiz başlamaz
    at.selectbox(key="horizon").set_value(20).run()
    at.date_input(key="start").set_value(pd.Timestamp("2020-01-01").date()).run()
    assert at.selectbox(key="horizon").value == 20
    assert "<b>FROTO.IS</b>" in page_html(at)
    assert fake_yahoo["fetch"] == 1 and fake_yahoo["search"] == 0
    assert fake_yahoo["tda"] == 0             # TDA yalnızca düğmeyle


def test_search_timeout_with_partial_local_matches_shows_candidates_not_error(fake_yahoo):
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    search(at, "ford")
    assert not at.exception
    assert fake_yahoo["search"] == 1
    assert not any("bulunamadı" in e.value for e in at.error)
    assert any("kullanılamıyor" in i.value for i in at.info)
    assert {"pick_FROTO.IS", "pick_F"} <= {b.key for b in at.button}
    assert fake_yahoo["fetch"] == 0           # belirsiz: kullanıcı seçmeden veri çekilmez
    # aynı aramayı tekrarlamak sağlayıcıya yeniden gitmez (kısa süreli hata önbelleği)
    search(at, "ford")
    assert fake_yahoo["search"] == 1


def test_tda_and_model_only_on_buttons_and_not_repeated(fake_yahoo):
    at = AppTest.from_file(APP, default_timeout=600)
    at.run()
    search(at, "froto")
    assert fake_yahoo["tda"] == 0              # TDA sekmesi kapalıyken hesaplanmaz
    open_tab(at, "TDA")
    next(b for b in at.button if "TDA hesapla" in b.label).click().run()
    assert not at.exception and fake_yahoo["tda"] == 1
    at.run()                                   # sıradan yeniden çalıştırma
    assert fake_yahoo["tda"] == 1
    open_tab(at, "Tahmin")
    next(b for b in at.button if "Modelleri değerlendir" in b.label).click().run()
    assert not at.exception, at.exception
    assert fake_yahoo["tda"] == 1              # model aynı TDA sonucunu yeniden kullanır
    assert any("Geçmiş test başarısı" in s.value for s in at.subheader)
    assert "TDA katkısı değerlendirildi" in page_html(at)
    at.run()
    assert not any("Modelleri değerlendir" in b.label for b in at.button)  # sonuç saklı, tekrar yok
    assert fake_yahoo["fetch"] == 1


def test_app_runs_full_pipeline_in_demo_mode():
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception
    at.toggle(key="demo").set_value(True).run()
    assert not at.exception
    assert "DEMO MODU" in page_html(at)
    btn = next(b for b in at.button if "Modelleri değerlendir" in b.label)
    btn.click().run()
    assert not at.exception, at.exception
    assert any("Geçmiş test başarısı" in s.value for s in at.subheader)
    assert "TDA katkısı değerlendirildi" in page_html(at)


def test_portfolio_tab_fetches_only_on_button(fake_yahoo):
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    search(at, "froto")
    assert fake_yahoo["fetch"] == 1
    open_tab(at, "Portföy")
    assert at.multiselect(key="pf_assets").value[0] == "FROTO.IS"
    assert fake_yahoo["fetch"] == 1                       # sekme açılınca başka varlık indirilmez
    at.multiselect(key="pf_assets").set_value(["FROTO.IS", "XU100.IS"]).run()
    at.number_input(key="pf_w_FROTO.IS").set_value(70).run()
    at.button(key="pf_go").click().run()
    assert not at.exception, at.exception
    heads = [s.value for s in at.subheader]
    for h in ("Karşılaştırma", "Birlikte mi hareket ediyorlar?", "Risk nereden geliyor?",
              "Portföy kötü bir günde ne kadar kaybedebilir?"):
        assert h in heads, h
    assert fake_yahoo["fetch"] == 2                       # yalnız yeni varlık (FROTO önbellekte)
    at.number_input(key="pf_w_FROTO.IS").set_value(50).run()
    assert "Seçim son hesaplamadan farklı" in page_html(at)
    open_tab(at, "Fiyat")                                  # başka sekmeye geçip dönünce seçim korunur
    open_tab(at, "Portföy")
    assert at.multiselect(key="pf_assets").value == ["FROTO.IS", "XU100.IS"]
    assert at.number_input(key="pf_w_FROTO.IS").value == 50
    assert not at.exception


def test_link_opens_asset_and_tab(fake_yahoo):
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["varlik"] = "FROTO.IS"
    at.query_params["tabs"] = "Risk"
    at.run()
    assert not at.exception, at.exception
    # 2 istek: varlığın kendisi + BIST 100 (BIST payında ortak oynaklık modelinin piyasa girdisi)
    assert "<b>FROTO.IS</b>" in page_html(at) and fake_yahoo["fetch"] == 2
    assert any("kötü bir günde" in s.value for s in at.subheader)     # Risk sekmesi açık


def test_link_with_unknown_symbol_shows_home(fake_yahoo):
    at = AppTest.from_file(APP, default_timeout=120)
    at.query_params["varlik"] = "YOKBOYLE"
    at.run()
    assert not at.exception and fake_yahoo["fetch"] == 0


def test_young_bist_share_uses_short_history_model_only_on_accepted_horizon(fake_yahoo, monkeypatch):
    """Yeni halka arz: v1 yerine genc-pay-v1 (doğrulanan ufukta); doğrulanmayan ufukta açıklayıcı mesaj."""
    from finans_paneli.providers import isyatirim as iy

    def short_fetch(self, symbol):
        idx = pd.bdate_range("2026-07-01", periods=113, tz="Europe/Istanbul")
        close = 40 * np.exp(np.cumsum(np.random.default_rng(2).normal(0, 0.03, len(idx))))
        df = standardize(pd.DataFrame({"close": close, "adj_close": close, "high": close * 1.01,
                                       "low": close * 0.99, "volume": 1e6}, index=idx))
        return FetchResult(data=df, provider="isyatirim", provider_label="SAHTE İş (test)", symbol=symbol,
                           fetched_at=FetchResult.now(), meta=dict(iy.BIST_META))

    monkeypatch.setattr(iy.IsYatirimProvider, "fetch", short_fetch)
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    search(at, "BETAE")
    keys = [b.key for b in at.button if b.key and b.key.startswith("pick_")]
    assert keys[:2] == ["pick_BETAE.IS", "pick_BETAE"]           # BIST adayı önce
    next(b for b in at.button if b.key == "pick_BETAE.IS").click().run()
    assert not at.exception, at.exception
    at.selectbox(key="horizon").set_value(5).run()
    assert any("Bu pay yeni" in i.value for i in at.info)
    assert not any("Tahmin üretilmedi" in w.value for w in at.warning)
    at.selectbox(key="horizon").set_value(20).run()
    msg = " ".join(w.value for w in at.warning)
    assert "Tahmin üretilmedi" in msg and "1 Temmuz 2026" in msg and "doğrulanmadı" in msg
