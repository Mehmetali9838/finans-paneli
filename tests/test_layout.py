"""Düzen kuralları: yatay kayan öğe, kaydırıcı, kenar çubuğu, emoji ve sürüklenen grafik yok."""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from finans_paneli.catalog import Asset
from finans_paneli.errors import PriceNetworkError
from finans_paneli.providers import yahoo
from finans_paneli.providers.base import FetchResult, standardize
from finans_paneli.ui import fmt
from ui_helpers import TABS, open_tab, page_html, search

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿ℹ↻▶️]")


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    monkeypatch.setenv("FINANS_CACHE_DIR", str(tmp_path))

    def fail(self, *args, **kwargs):
        raise PriceNetworkError("ağ kapalı")

    monkeypatch.setattr(yahoo.YahooProvider, "fetch", fail)
    monkeypatch.setattr(yahoo.YahooProvider, "search", lambda self, q, limit=10: [])
    st.cache_resource.clear()


@pytest.fixture
def full_page():
    """Bütün sekmeler dolu: model + TDA hesaplanmış (DEMO, sentetik)."""
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.toggle(key="demo").set_value(True).run()
    at.button(key="run_models").click().run()
    assert not at.exception
    return at


def test_no_horizontally_scrolling_or_dragged_components(full_page):
    at = full_page
    assert len(at.dataframe) == 0                    # tuval tablo yana kayar
    assert len(at.table) == 0
    assert len(at.slider) == 0 and len(at.select_slider) == 0
    assert len(at.sidebar.children) == 0
    plots = []
    for tab in TABS:                                 # tembel sekmeler: her sekme ayrı açılır
        open_tab(at, tab)
        assert not at.exception, tab
        assert len(at.dataframe) == 0 and len(at.table) == 0, tab
        plots += list(at.get("plotly_chart"))
    assert len(plots) >= 10
    for element in plots:
        layout = json.loads(element.proto.spec)["layout"]
        assert layout["dragmode"] is False
        axes = [v for k, v in layout.items() if re.fullmatch(r"[xy]axis\d*", k)]
        assert axes and all(a.get("fixedrange") is True for a in axes)
        assert "scene" not in layout                 # 3B grafik döndürme ister
        config = json.loads(element.proto.config)
        assert config["scrollZoom"] is False and config["displayModeBar"] is False


def test_every_table_cell_has_a_label_for_narrow_screens(full_page):
    cells = []
    for tab in TABS:                                 # tembel sekmeler: tüm sekmelerin tabloları
        cells += re.findall(r"<td[^>]*>", page_html(open_tab(full_page, tab)))
    assert len(cells) > 40 and all('data-label="' in c for c in cells)


def test_result_screen_keeps_sections_in_order(full_page):
    assert [s.value for s in full_page.subheader][:5] == [
        "Tahmin", "Geçmiş test başarısı", "Canlı tahmin günlüğü", "TDA'nın ölçülen katkısı",
        "Veri ve model sınırlamaları"]


def test_scientific_disclosures_survive_redesign(full_page):
    html = page_html(full_page)
    for text in ("tamamen görülmemiş değildir", "güven yüzdesi değildir", "al/sat önerisi üretmez",
                 "İç içe", "Testte kapsanan", "Üretim zamanı", "Veri durumu", "Son gözlem"):
        assert text.lower() in html.lower(), text


def test_interface_has_no_emoji():
    files = [ROOT / "app.py", ROOT / "src/finans_paneli/charts.py",
             *(ROOT / "src/finans_paneli/ui").glob("*")]
    for path in files:
        if path.is_file():
            assert not EMOJI.findall(path.read_text(encoding="utf-8")), path.name


def test_external_names_are_html_escaped(monkeypatch):
    evil = '<img src=x onerror="alert(1)">'
    found = Asset("EVIL", evil, "Hisse", evil, "ABD", "bilinmiyor")
    monkeypatch.setattr(yahoo.YahooProvider, "search", lambda self, q, limit=10: [found])
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    search(at, "bilinmeyen sirket")
    assert not at.exception
    assert "<img" not in page_html(at) and "&lt;img" in page_html(at)


def test_settings_survive_selection_and_failed_fetch():
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    at.selectbox(key="horizon").set_value(20).run()
    at.selectbox(key="window").set_value(60).run()
    search(at, "froto")                              # çekim başarısız → st.stop yolu
    assert at.error
    at.button(key="retry_fetch").click().run()       # st.rerun yolu
    assert at.selectbox(key="horizon").value == 20 and at.selectbox(key="window").value == 60


def test_home_list_reads_cache_without_network(monkeypatch):
    calls = []
    monkeypatch.setattr(yahoo.YahooProvider, "fetch", lambda self, s: calls.append(s))
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    assert not at.exception and calls == []
    assert "Henüz veri alınmadı" in page_html(at)


@pytest.mark.parametrize("value,decimals,signed,expected", [
    (1234.5, 2, False, "1.234,50"), (-0.0031, 4, True, "−0,0031"), (0.00001, 2, True, "0,00"),
    (np.nan, 2, False, "—"), (None, 2, False, "—"), (11131.3, 2, False, "11.131,30")])
def test_turkish_number_format(value, decimals, signed, expected):
    assert fmt.num(value, decimals, signed) == expected


def test_turkish_percent_and_date_format():
    assert fmt.pct(0.69, signed=True) == "+%0,69" and fmt.pct(-1.9) == "−%1,90"
    assert fmt.day(pd.Timestamp("2026-11-20")) == "20.11.2026"


def test_forecast_needs_no_button_and_claims_no_direction():
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    at.toggle(key="demo").set_value(True).run()
    assert not at.exception
    html = page_html(at)
    assert 'data-field="interval90"' in html and any(b.key == "run_models" for b in at.button)
    assert "yön öngörüsünde beceri bulunamadı" in html
    for banned in ("yükseliş olasılığı", "düşüş olasılığı", ">al<", ">sat<", "güçlü al"):
        assert banned not in html.lower()


def test_horizon_changes_the_interval():
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    at.toggle(key="demo").set_value(True).run()
    first = page_html(at).split('data-field="interval90">')[1].split("<")[0]
    at.selectbox(key="horizon").set_value(20).run()
    assert page_html(at).split('data-field="interval90">')[1].split("<")[0] != first
