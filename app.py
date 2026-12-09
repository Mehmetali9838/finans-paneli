"""Finansal Veri Analizi ve Tahmin Paneli — Streamlit arayüzü.

Çalıştırma:  uv run streamlit run app.py
Gerçek ağ kontrolü: uv run python scripts/check_network.py

Akış: (1) Ara → (2) gerekiyorsa seç → (3) fiyat verisi (seçimde bir kez; "Yenile"/"Tekrar dene" ile
yeniden) → (4) TDA hesapla → (5) Modelleri değerlendir. Streamlit'in her yeniden çalışmasında ağ
isteği veya ağır hesap TEKRARLANMAZ.

Düzen kuralları (tests/test_layout.py denetler): kenar çubuğu yok, st.dataframe yok, kaydırıcı yok,
emoji yok, grafiklerde sürükleme/yakınlaştırma yok. Görünümler finans_paneli/ui altındadır.

Üst çubuktaki ayarların tamamı her çalıştırmada, herhangi bir st.stop/st.rerun'dan ÖNCE çizilir;
aksi halde Streamlit çizilmeyen bileşenlerin değerini siler.
"""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from finans_paneli import analysis
from finans_paneli import probabilistic
from finans_paneli.catalog import SOURCE_USER, Asset
from finans_paneli.catalog_store import load_catalog, with_verification
from finans_paneli.cleaning import (PRICE_ADJUSTED, PRICE_RAW, clean_fetched, new_close_available,
                                    slice_dates)
from finans_paneli.data import DataService, describe_age, is_bist_share
from finans_paneli.errors import FinansError
from finans_paneli.evaluation import EvalConfig, InsufficientDataError, walk_forward
from finans_paneli.features import base_features
from finans_paneli.models import ML_KINDS
from finans_paneli.search_service import (ONLINE_COOLDOWN, ONLINE_NOT_REQUESTED, ONLINE_RATE_LIMITED,
                                          ONLINE_SKIPPED_EXACT, ONLINE_UNAVAILABLE, SymbolSearchService)
from finans_paneli.tda import MAX_WINDOW, PROFILES, TDAParams, rolling_tda_features
from finans_paneli.ui import components as ui
from finans_paneli import aci_uygula, oynaklik_uygula, crosscheck, genc_pay, journal, kisa_gecmis, portfolio, risk
from finans_paneli.ui import fmt, forecast_view, glossary, portfolio_view, risk_view, views

st.set_page_config(page_title="Finans Paneli", layout="wide", initial_sidebar_state="collapsed")
ui.inject_css()

ss = st.session_state
STD = json.loads((Path(__file__).parent / "config" / "degerlendirme_standart.json").read_text(encoding="utf-8"))
DEMO_ASSET = Asset("DEMO", "Sentetik örnek seri", "DEMO", "—", "—", "—", provider="demo",
                   calendar="Sentetik hafta içi takvim", source="Demo modu")
HOME_SYMBOLS = ("XU100.IS", "FROTO.IS", "THYAO.IS", "GARAN.IS", "AAPL", "USDTRY=X", "GC=F", "GRAM_ALTIN")


# ----------------------------------------------------------------- servisler (süreç başına bir kez)
@st.cache_resource
def get_service() -> DataService:
    return DataService()


@st.cache_resource
def get_cache_reader() -> DataService:
    """Açılış listesi için ayrı örnek: yalnızca önbellek okur, ağ isteği yapmaz."""
    return DataService()


@st.cache_resource
def get_search() -> SymbolSearchService:
    return SymbolSearchService(get_service().yahoo)


@st.cache_data(show_spinner=False, max_entries=4, ttl=3600)
def cached_tda(returns: pd.Series, window: int, delay: int, dim: int, max_windows: int) -> pd.DataFrame:
    return rolling_tda_features(returns, TDAParams(window, delay, dim), max_windows=max_windows)


def bounded_put(store: str, key, value, maxn: int) -> None:
    d = ss.setdefault(store, {})
    d.pop(key, None)
    d[key] = value
    while len(d) > maxn:
        d.pop(next(iter(d)))


def rss_mb() -> float | None:
    try:
        import psutil

        return psutil.Process(os.getpid()).memory_info().rss / 2**20
    except Exception:
        return None


# ----------------------------------------------------------------- eylemler
def do_fetch(asset: Asset, *, refresh=False, force=False, cache_only=False) -> None:
    """Fiyat verisini BİR kez çeker ve oturuma yazar (yeniden çalıştırmalarda tekrarlanmaz)."""
    ss.pop("fetch_error", None)
    try:
        with st.spinner(f"{asset.symbol} fiyat verisi alınıyor"):
            res = get_service().fetch(asset, refresh=refresh, force=force, cache_only=cache_only)
        verified, issues = with_verification(asset, res.meta, res.fetched_at.isoformat())
        ss.fetch = {"key": (asset.provider, asset.symbol), "res": res, "issues": issues}
        ss.asset = verified
    except FinansError as err:
        ss.pop("fetch", None)
        ss.fetch_error = {"key": (asset.provider, asset.symbol), "err": err}


def select_asset(asset: Asset) -> None:
    ss.asset = asset
    ss.show_results = False
    st.query_params["varlik"] = asset.symbol      # sayfa yer imine eklenebilir / bağlantıyla paylaşılabilir
    ss.pop("fetch", None)
    do_fetch(asset)


# ----------------------------------------------------------------- üst çubuk
today = date.today()
model_std = STD["model"]

with st.container(key="topbar"):
    c_brand, c_search, c_horizon, c_tutor, c_settings = st.columns([1.35, 3.9, 1.9, 1.15, 1.15],
                                                                   vertical_alignment="center")
    with c_brand:
        ui.brand()
    with c_search:
        with st.form("search", border=False):
            f_text, f_button = st.columns([4, 1.2], vertical_alignment="center")
            query = f_text.text_input("Varlık adı veya sembol", value=ss.get("last_query", ""),
                                      placeholder="Hisse, endeks, döviz veya altın ara",
                                      label_visibility="collapsed", key="query")
            submitted = f_button.form_submit_button("Ara", type="primary", width="stretch")
    with c_horizon:
        horizon = st.selectbox("Tahmin ufku", STD["ufuklar"], index=1, key="horizon", required=True,
                               format_func=lambda h: f"Ufuk: {h} işlem günü", label_visibility="collapsed")
    with c_tutor:
        st.toggle("Öğretici mod", value=True, key="tutor",
                  help="Açıkken her bölümün başında ne anlattığı ve bir örnek gösterilir.")
    with c_settings, st.popover("Ayarlar", width="stretch"):
        s_data, s_tda, s_model = st.columns(3, gap="medium")
        with s_data:
            st.markdown("**Veri**")
            start = st.date_input("Başlangıç", value=pd.Timestamp(STD["baslangic"]).date(), max_value=today,
                                  min_value=date(1970, 1, 1), format="DD.MM.YYYY", key="start")
            end = st.date_input("Bitiş", value=today, max_value=today, min_value=date(1970, 1, 1),
                                format="DD.MM.YYYY", key="end")
            bases = [PRICE_ADJUSTED, PRICE_RAW]
            basis = st.selectbox("Fiyat türü", bases, index=bases.index(STD["fiyat_turu"]), key="basis",
                                 format_func=lambda b: "Düzeltilmiş" if b == PRICE_ADJUSTED else "Ham kapanış")
            online = st.toggle("Çevrim içi arama", value=True, key="online",
                               help="Yerelde kesin eşleşme yoksa Yahoo'da arar; en fazla 8 sn bekler.")
            demo_mode = st.toggle("DEMO modu (sentetik veri)", value=False, key="demo",
                                  help="Yalnızca arayüzü denemek için. Gerçek piyasa verisi değildir.")
        with s_tda:
            st.markdown("**TDA**")
            profile = st.selectbox("Hesap profili", list(PROFILES), key="profile",
                                   index=list(PROFILES).index(STD["tda"]["profil"]),
                                   format_func=lambda k: PROFILES[k]["label"].replace(" (varsayılan)", ""))
            windows = list(range(20, min(120, MAX_WINDOW) + 1, 5))
            tda_window = st.selectbox("Pencere (gözlem)", windows, key="window",
                                      index=windows.index(STD["tda"]["window"]))
            tda_delay = st.selectbox("Gecikme τ", list(range(1, 6)), key="delay",
                                     index=STD["tda"]["delay"] - 1)
            tda_dim = st.selectbox("Gömme boyutu d", list(range(2, 7)), key="dim",
                                   index=STD["tda"]["dim"] - 2)
        with s_model:
            st.markdown("**Model**")
            ml_kind = st.selectbox("Yöntem", list(ML_KINDS), key="ml_kind", format_func=ML_KINDS.get,
                                   index=list(ML_KINDS).index(model_std["ml_kind"]))
            trains = list(range(150, 751, 50))
            min_train = st.selectbox("En az eğitim satırı", trains, key="min_train",
                                     index=trains.index(model_std["min_train"]))
            refits = list(range(5, 61, 5))
            refit_every = st.selectbox("Yeniden eğitim aralığı", refits, key="refit",
                                       index=refits.index(model_std["refit_every"]))
            shares = [0.15, 0.20, 0.25, 0.30, 0.35, 0.40]
            holdout = st.selectbox("Test payı", shares, key="holdout",
                                   index=shares.index(model_std["holdout_frac"]),
                                   format_func=lambda x: fmt.pct(x * 100, 0))
        deviations = [name for name, value, standard in [
            ("başlangıç", str(start), STD["baslangic"]), ("fiyat türü", basis, STD["fiyat_turu"]),
            ("TDA profili", profile, STD["tda"]["profil"]), ("pencere", tda_window, STD["tda"]["window"]),
            ("gecikme", tda_delay, STD["tda"]["delay"]), ("boyut", tda_dim, STD["tda"]["dim"]),
            ("yöntem", ml_kind, model_std["ml_kind"]), ("en az eğitim", min_train, model_std["min_train"]),
            ("yeniden eğitim", refit_every, model_std["refit_every"]),
            ("test payı", holdout, model_std["holdout_frac"])] if value != standard]
        memory = rss_mb()
        ui.note((f"Standart düzenden farklı: {', '.join(deviations)}." if deviations
                 else "Standart değerlendirme düzeni kullanılıyor.")
                + (f" Süreç belleği: {memory:.0f} MB." if memory else ""))

max_windows = PROFILES[profile]["max_windows"]
tda_params = TDAParams(tda_window, tda_delay, tda_dim)
tda_error = None
try:
    tda_params.validate()
except ValueError as exc:
    tda_error = str(exc)
    st.error(tda_error)

if submitted and not demo_mode:
    if query.strip():
        ss.last_query = query
        with st.spinner("Aranıyor"):
            ss.search_resp = get_search().search(query, online=online)
        auto = ss.search_resp.auto_selected
        ss.show_results = auto is None
        if auto is not None and (ss.get("asset") is None or ss.asset.symbol != auto.symbol):
            select_asset(auto)
    else:
        st.info("Bir varlık adı veya sembol yazın.")


# ----------------------------------------------------------------- arama sonuçları
def search_panel() -> None:
    resp = ss.search_resp
    status = resp.online_status
    current = ss.get("asset")
    title, close = st.columns([6, 1.2], vertical_alignment="bottom")
    with title:
        st.subheader("Arama sonuçları")
    if current is not None and close.button("Kapat", key="close_results", width="stretch"):
        ss.show_results = False
        st.rerun()

    if status in (ONLINE_UNAVAILABLE, ONLINE_COOLDOWN, ONLINE_RATE_LIMITED):
        msg = "Çevrim içi arama şu an kullanılamıyor" + (" (istek sınırı)" if status == ONLINE_RATE_LIMITED else "")
        if resp.retry_in_s:
            msg += f"; {resp.retry_in_s:.0f} sn boyunca otomatik tekrarlanmayacak"
        if resp.has_real_matches:
            st.info(msg + ". Yerel katalog sonuçları gösteriliyor.")
        else:
            st.warning(msg + ". Yerel katalogda da eşleşme yok; önerileri veya doğrudan sembolü kullanın.")
    elif resp.not_found:
        st.error("Eşleşme bulunamadı (yerel katalog ve Yahoo araması).")
    elif not resp.has_real_matches and status == ONLINE_NOT_REQUESTED:
        st.warning("Yerel katalogda eşleşme yok. Ayarlardan çevrim içi aramayı açın veya sembolü doğrudan seçin.")

    with st.container(key="candidates"):
        groups = [("pick", resp.candidates), ("suggest", resp.local.suggestions)]
        for prefix, matches in groups:
            if prefix == "suggest" and matches:
                ui.note("Bunu mu demek istediniz?")
            for m in matches:
                # Bu oturumda doğrulanan varlık listede de doğrulanmış görünür
                a = current if current is not None and current.symbol == m.asset.symbol else m.asset
                info, action = st.columns([6, 1.2], vertical_alignment="center")
                with info:
                    parts = [a.symbol, a.exchange, a.country, a.currency, a.instrument_type, m.kind,
                             a.source, fmt.localize_dates(a.verification_text)]
                    ui.row(a.name, " · ".join(parts))
                if action.button("Seç", key=f"{prefix}_{a.symbol}", width="stretch"):
                    select_asset(a)
                    st.rerun()

    if status in (ONLINE_UNAVAILABLE, ONLINE_COOLDOWN, ONLINE_RATE_LIMITED):
        if st.button("Aramayı tekrar dene", key="retry_search"):
            ss.search_resp = get_search().search(resp.query, online=True, force_online=True, retry=True)
            st.rerun()
        if resp.error is not None:
            ui.technical(resp.error.detail or str(resp.error), "Teknik ayrıntı (arama)")
    elif status == ONLINE_SKIPPED_EXACT:
        if st.button("Yahoo'da da ara", key="force_online"):
            ss.search_resp = get_search().search(resp.query, online=True, force_online=True)
            st.rerun()


# ----------------------------------------------------------------- açılış
def home() -> None:
    by_symbol = {a.symbol: a for a in catalog.assets}
    ui.hero('Piyasayı <span>olasılıklarla</span> okuyun',
            "Bu panel fiyatın nereye gideceğini söylemez; ne kadar oynayabileceğini, kötü bir günde ne "
            "kaybedebileceğinizi ve bunların geçmişte ne kadar tuttuğunu ölçer. Her sayının yanındaki ⓘ "
            "işaretine tıklayınca ne demek olduğunu örnekle görürsünüz.")
    ui.cards([
        ("◔", "Olası fiyat aralığı",
         "Önümüzdeki 1, 5 veya 20 işlem gününde fiyatın hangi aralıkta kalabileceği, olasılıklarıyla.",
         "100 TL'lik bir hisse için: 5 gün sonra **%90 olasılıkla 93–108 TL**. Yani 10 benzer durumun "
         "yaklaşık 9'unda fiyat bu aralıkta kalır."),
        ("▼", "Risk",
         "Kötü bir günde ne kadar kaybedilebileceği (VaR, ES), oynaklığın bugün ne kadar yüksek olduğu.",
         "%1 VaR **−%4** ise: 100 işlem gününün yaklaşık 1'inde günlük kayıp %4'ü aşar."),
        ("⧉", "Portföy",
         "Birden çok varlığı birlikte tutunca riskin nasıl değiştiği ve riskin kimden geldiği.",
         "Altın ile BIST birlikte tutulunca ikisi aynı gün nadiren sert düştüğü için **toplam risk azalır**."),
        ("◇", "Dürüst doğrulama",
         "Her model, sonuçlar görülmeden kilitlendi ve hiç görmediği verilerle sınandı.",
         "THYAO'da %90'lık aralık 2023'ten beri **978 tahminin %93'ünde** tuttu."),
    ])
    ui.section("Piyasalar", "Yerel önbellekteki son kapanışlar ve son 3 ayın gidişi (canlı fiyat değildir). "
               "İncelemek için karta tıklayın; başka bir varlık için üstteki arama kutusunu kullanın.")
    with st.container(key="markets"):
        cols = st.columns(4, gap="small")
        for i, symbol in enumerate(HOME_SYMBOLS):
            a = by_symbol.get(symbol)
            if a is None:
                continue
            try:
                closes = clean_fetched(get_cache_reader().fetch(a, cache_only=True), basis)[0]["price"]
                last = float(closes.iloc[-1])
                change = (last / float(closes.iloc[-2]) - 1) * 100
                shown = fmt.num(last, fmt.price_decimals(last, a.instrument_type))
                unit, when, spark = a.currency, fmt.day(closes.index[-1]), closes.iloc[-63:].to_numpy()
            except (FinansError, IndexError):
                shown, unit, change, when, spark = fmt.DASH, "", None, "Henüz veri alınmadı", []
            with cols[i % 4], st.container(key=f"mcard_{i}"):
                ui.market_card(i, a.name, a.symbol, a.instrument_type, shown, unit, change, when, spark)
                if st.button(f"{a.name} incele", key=f"open_{symbol}", type="tertiary"):
                    select_asset(a)
                    st.rerun()
    ui.section("Nasıl kullanılır", "Üç adımda:")
    ui.cards([
        ("", "Varlığı seçin", "Bir karta tıklayın ya da üstteki kutuya hisse, endeks, döviz veya altın yazın.",
         "“THYAO”, “altın” ya da “dolar” yazmanız yeterli."),
        ("", "Sekmeleri gezin", "Tahmin, Risk, Portföy, Fiyat… Her sekme tek bir soruyu cevaplar ve en üstte "
         "bu sorunun ne olduğunu yazar.", "Risk sekmesi: “Kötü bir günde ne kaybedebilirim?”"),
        ("", "ⓘ işaretine tıklayın", "Her ölçünün yanında tanım, o anki varlığın sayılarıyla bir örnek ve dikkat "
         "edilecek nokta açılır. Öğretici modu üst çubuktan kapatabilirsiniz.", "VaR ⓘ → “Bu hissede 100 günün "
         "1'inde kayıp %3,8'i aşar.”"),
    ], steps=True)
    ui.note(f"{catalog.membership_note} Panel yatırım tavsiyesi değildir.")


catalog = load_catalog()
for message in catalog.warnings:
    st.warning(message)

if demo_mode:
    ui.demo_banner()
    asset = DEMO_ASSET
    if "demo_fetch" not in ss:   # oturumda sabit: çekilme zamanı sonuç anahtarının parçasıdır
        ss.demo_fetch = get_service().fetch(DEMO_ASSET)
    res = ss.demo_fetch
    issues: list[str] = []
else:
    # Bağlantıyla açılış: ?varlik=THYAO.IS (yalnız katalogdaki semboller; açık sekme &tabs=Risk ile)
    wanted = st.query_params.get("varlik")
    if wanted and ss.get("asset") is None and ss.get("search_resp") is None:
        linked = next((a for a in catalog.assets if a.symbol == wanted), None)
        if linked is not None:
            select_asset(linked)
        else:
            del st.query_params["varlik"]
    asset = ss.get("asset")
    results_open = ss.get("search_resp") is not None and ss.get("show_results", False)
    if results_open:
        search_panel()
    if asset is None:
        if not results_open:
            home()
        st.stop()

    key = (asset.provider, asset.symbol)
    fetched, failed = ss.get("fetch"), ss.get("fetch_error")
    if fetched is None or fetched["key"] != key:
        st.subheader(f"{asset.name} ({asset.symbol})")
        if failed is not None and failed["key"] == key:
            err = failed["err"]
            st.error(f"{asset.symbol}: {err.user_message}")
            b1, b2, b3 = st.columns(3)
            if b1.button("Tekrar dene", type="primary", width="stretch", key="retry_fetch"):
                do_fetch(asset, force=True)
                st.rerun()
            if get_service().has_cache(asset) and b2.button("Önbellekteki veriyi kullan", width="stretch",
                                                           key="use_cache"):
                do_fetch(asset, cache_only=True)
                st.rerun()
            if b3.button("Başka varlık seç", width="stretch", key="change_after_error"):
                for k in ("asset", "fetch", "fetch_error"):
                    ss.pop(k, None)
                ss.show_results = ss.get("search_resp") is not None
                st.rerun()
            if asset.source == SOURCE_USER:
                ui.note("Bu sembol doğrulanmamıştı; hatalı olabilir. Başka bir adayı deneyin.")
            ui.note("Gerçek veri alınamadığı için analiz yapılmıyor; sentetik veriye geçilmedi.")
            ui.technical(err.detail)
        elif st.button("Fiyat verisini getir", type="primary", key="fetch_now"):
            do_fetch(asset)
            st.rerun()
        st.stop()
    res, issues = fetched["res"], fetched["issues"]

if start >= end:
    st.error("Başlangıç tarihi bitişten önce olmalı.")
    st.stop()

# ----------------------------------------------------------------- veri hazırlığı
full, quality = clean_fetched(res, basis)
# Oturumda tutulan veri de, çekildikten sonra yeni kapanış oluştuysa eskidir
res.is_stale = res.is_stale or new_close_available(res.meta.get("session_end"), res.fetched_at)


def get_cross() -> tuple[crosscheck.CrossCheck | None, str]:
    """İkinci kaynakla çapraz kontrol (BIST payı/endeksi, Dolar/TL). Diskte 12 saat önbellek;
    oturumda veri değişmedikçe yeniden hesaplanmaz. Başarısızlık analizi durdurmaz."""
    target = crosscheck.plan(res.symbol, res.meta.get("instrumentType"), res.provider)
    if target is None or res.is_demo:
        return None, ""
    store_key = (res.provider, res.symbol, str(res.fetched_at), basis)
    store = ss.setdefault("cross_store", {})
    if store_key not in store:
        try:
            extra = {}
            if res.provider == "isyatirim":                 # birincil İş Yatırım: Yahoo ikinci kaynak
                if res.secondary is None:
                    raise crosscheck.CrossCheckError("Yahoo verisi alınamadı")
                extra = dict(second=clean_fetched(res.secondary, basis)[0]["price"],
                             second_source="Yahoo Finance (yedek kaynak)",
                             second_fetched_at=res.secondary.fetched_at.isoformat())
            value = (crosscheck.check(full["price"], *target, events=full[["dividends", "splits"]], basis=basis,
                                      **extra), "")
        except crosscheck.CrossCheckError as exc:
            value = (None, f"İkinci kaynakla karşılaştırılamadı: {exc}.")
        except Exception as exc:
            value = (None, f"İkinci kaynakla karşılaştırma başarısız: {type(exc).__name__}.")
        bounded_put("cross_store", store_key, value, 6)
    return ss.cross_store[store_key]


with st.spinner("İkinci kaynakla karşılaştırılıyor"):
    cross, cross_error = get_cross()
quality = crosscheck.apply_to_quality(quality, cross)
df = slice_dates(full, start, end)
if quality.adjusted_invalid_rows and (quality.adjusted_valid_from is None
                                      or pd.Timestamp(start) < quality.adjusted_valid_from):
    st.warning(quality.adjustment_warning())
if len(df) < 30:
    st.error(f"Seçilen tarih aralığında yalnızca {len(df)} gözlem var; analiz için yetersiz.")
    st.stop()
price = df["price"]
history = full.loc[full.index <= pd.Timestamp(end)]
view = views.View(
    full=history,
    day_open=bool(history["open"].iloc[-250:].notna().sum() >= 20 and res.meta.get("instrumentType") == "CURRENCY"
                  and probabilistic.open_stamped(history).iloc[-1]),
    asset=asset, res=res, quality=quality, df=df, price=price, returns=analysis.log_returns(price),
    ppy=analysis.periods_per_year(full.index), currency=res.meta.get("currency") or asset.currency,
    horizon=horizon, tda_params=tda_params, profile=profile, max_windows=max_windows,
    cfg=EvalConfig(horizon=horizon, min_train=min_train, refit_every=refit_every, holdout_frac=holdout,
                   ml_kind=ml_kind),
    deviations=deviations, obs_age_days=(pd.Timestamp(today) - price.index[-1]).days,
    cross=cross, cross_error=cross_error)

# ----------------------------------------------------------------- varlık başlığı
h_quote, h_refresh, h_back = st.container(key="quotebar").columns([7.6, 1.2, 1.2], vertical_alignment="center")
with h_quote:
    kind = asset.instrument_type
    if kind == "bilinmiyor":
        kind = f"sağlayıcı: {res.meta.get('instrumentType') or 'bilinmiyor'}"
    details = [asset.exchange if res.meta.get("instrumentType") == "CURRENCY"
               else res.meta.get("fullExchangeName") or asset.exchange,
               "" if asset.country == "—" else asset.country, kind,
               res.provider_label.split(" (")[0]]
    if asset.source == SOURCE_USER:
        details.append(asset.verification_text)
    state, warn = view.data_state
    ui.quote(name=asset.name, symbol=asset.symbol, details=details,
             last=fmt.num(price.iloc[-1], view.decimals), currency=view.currency,
             change=float(price.iloc[-1] / price.iloc[-2] - 1) * 100, date=fmt.day(view.last_obs),
             date_label="Gün başı kuru" if view.day_open else "Son kapanış",
             state=state, warn=warn, note=asset.note.split(". ")[0].rstrip(".") if asset.note else "")
if not demo_mode:
    if h_refresh.button("Yenile", key="refresh", width="stretch",
                        help="Önbelleği atlayıp sağlayıcıdan yeniden çeker."):
        do_fetch(asset, refresh=True)
        st.rerun()
    if h_back.button("Değiştir", key="change", width="stretch", help="Diğer eşleşmeler veya piyasa listesi"):
        resp = ss.get("search_resp")
        if resp is not None and len(resp.candidates) + len(resp.local.suggestions) > 0 and any(
                m.asset.symbol == asset.symbol for m in [*resp.candidates, *resp.local.suggestions]):
            ss.show_results = True
        else:
            for k in ("asset", "fetch", "fetch_error", "search_resp"):
                ss.pop(k, None)
        st.rerun()

if issues:
    st.warning("Sağlayıcı bilgisi katalogla uyuşmuyor: " + "; ".join(issues) + ". Doğru varlığı seçtiğinizden emin olun.")
if res.refresh_error:
    st.warning(f"Yenileme başarısız. {describe_age(res.age_hours).capitalize()} çekilen önbellek verisi gösteriliyor"
               + (" (eski)." if res.is_stale else "."))
    ui.technical(f"{res.refresh_error}\n{res.refresh_error_detail}", "Teknik ayrıntı (yenileme)")
elif res.is_stale:
    st.warning(f"Veri eski ({describe_age(res.age_hours)} çekildi). “Yenile” ile güncelleyin.")
if deviations:
    ui.note(f"Ayarlar standart düzenden farklı: {', '.join(deviations)}. Test sonuçlarına bakarak ayar "
            "değiştirmek test dönemini örneklem içi yapar.")

# ----------------------------------------------------------------- oturumdaki sonuçlar
data_sig = (res.provider, res.symbol, str(res.fetched_at), str(start), str(end), basis)
tda_key = (*data_sig, repr(tda_params), max_windows)
run_key = (*tda_key, repr(view.cfg))


def get_tda(compute: bool) -> pd.DataFrame | None:
    store = ss.setdefault("tda_store", {})
    if tda_key in store:
        return store[tda_key]
    if not compute:
        return None
    feats = cached_tda(view.returns.reindex(price.index), tda_params.window, tda_params.delay,
                       tda_params.dim, max_windows)
    bounded_put("tda_store", tda_key, feats, 2)
    return feats


def get_forecast() -> tuple[probabilistic.Forecast | None, probabilistic.Backtest | None, str, str]:
    """Olasılıksal tahmin hızlıdır (< 1 sn); yine de veri + ufuk değişmedikçe yeniden hesaplanmaz.

    Dördüncü değer modeldir: ``v1`` ya da kısa geçmişli BIST payında ``genc`` (genc-pay-v1)."""
    store_key = (res.provider, res.symbol, str(res.fetched_at), str(end), basis, horizon)
    store = ss.setdefault("forecast_store4", {})
    if store_key not in store:
        kisa = kisa_gecmis.message(history.index, horizon, view.ppy)
        try:
            if kisa and genc_pay.applies(len(history), horizon, is_bist_share(asset) and not res.is_demo):
                try:
                    value = (genc_pay.forecast(history, horizon, view.ppy), None, kisa, "genc")
                except probabilistic.NotEnoughHistoryError as exc:
                    raise probabilistic.NotEnoughHistoryError(f"{kisa} {exc}") from exc
            elif kisa:
                raise probabilistic.NotEnoughHistoryError(kisa)
            else:
                value = (probabilistic.forecast(history, horizon, view.ppy),
                         probabilistic.backtest(history, horizon), "", "v1")
        except probabilistic.NotEnoughHistoryError as exc:
            value = (None, None, str(exc), "v1")
        bounded_put("forecast_store4", store_key, value, 6)
    return ss.forecast_store4[store_key]


def get_aci(fc: probabilistic.Forecast | None, kind: str):
    """Kabul edilen ufukta BIST payında v1 aralığını aci-v1 ölçeğiyle uyarlar. Günlük v1'i kaydeder."""
    if fc is None or kind != "v1" or res.is_demo or not aci_uygula.applies(horizon, is_bist_share(asset)):
        return fc, None
    key = (res.provider, res.symbol, str(res.fetched_at), str(end), basis, horizon)
    store = ss.setdefault("aci_store", {})
    if key not in store:
        try:
            value = aci_uygula.apply(history, fc)
        except Exception:                       # uyarlama başarısızsa v1 aynen gösterilir
            value = (fc, None)
        bounded_put("aci_store", key, value, 6)
    return ss.aci_store[key]


def journal_step(fc: probabilistic.Forecast):
    """Canlı tahmini günlüğe yazar (koşullar sağlanıyorsa) ve vadesi dolanları puanlar. Oturumda aynı
    tahmin ve veri için bir kez çalışır; günlük hatası tahmini durdurmaz."""
    sig = (res.provider, res.symbol, str(res.fetched_at), basis, horizon, str(fc.last_date))
    memo = ss.setdefault("journal_memo", {})
    if sig not in memo:
        try:
            reason = journal.live_reason(res.is_demo, res.is_stale, fc.last_date, full.index[-1],
                                         pd.Timestamp(today))
            if reason:
                status = reason
            else:
                entry = journal.make_entry(res.symbol, asset.name, basis, fc,
                                           journal.reference(history, horizon), res.provider_label,
                                           res.fetched_at.isoformat(), quality.grade)
                new, row = journal.record(entry)
                when = f"{pd.Timestamp(row['kayit_utc']).tz_convert('Europe/Istanbul'):%d.%m.%Y %H:%M} TSİ"
                status = (f"Bu tahmin günlüğe yazıldı ({when}, özet {row['ozet'][:10]}…)." if new else
                          f"Bu tahmin günlükte zaten kayıtlı (ilk kayıt {when}); yeniden yazılmadı.")
            if not res.is_demo:
                journal.score_symbol(res.symbol, basis, full["price"])
        except (OSError, ValueError) as exc:
            status = f"Günlüğe yazılamadı: {type(exc).__name__}: {exc}"
        bounded_put("journal_memo", sig, status, 20)
    return (ss.journal_memo[sig], journal.table(res.symbol, basis), journal.table(), journal.verify())


def portfolio_options() -> tuple[dict[str, str], dict[str, Asset], list[str]]:
    """Seçilebilir varlıklar (TL ya da USD), sembol → varlık ve varsayılan seçim."""
    by_symbol = {a.symbol: a for a in catalog.assets}
    by_symbol.setdefault(asset.symbol, asset)
    opts = {s: f"{a.name} ({s})" for s, a in by_symbol.items() if a.currency in portfolio.BASES}
    default = [s for s in dict.fromkeys([asset.symbol, "XU100.IS", "GC=F", "USDTRY=X"]) if s in opts][:3]
    return opts, by_symbol, default


def get_portfolio(req: dict, by_symbol: dict[str, Asset]) -> tuple[portfolio.Result | None, str]:
    """Portföy hesapları; aynı istek ve gün için oturumda bir kez."""
    key = (tuple(req["symbols"]), req["base"], req["period"], tuple(sorted(req["weights"].items())), basis,
           str(today))
    store = ss.setdefault("pf_store", {})
    if key not in store:
        prices, currencies, names, skipped = {}, {}, {}, []
        for s in req["symbols"]:
            a = by_symbol[s]
            try:
                r = get_service().fetch(a)
                prices[s] = clean_fetched(r, basis)[0]["price"]
                currencies[s], names[s] = r.meta.get("currency") or a.currency, a.name
            except FinansError as exc:
                skipped.append(f"{a.name}: {exc.user_message}")
        usdtry = None
        if any(c != req["base"] for c in currencies.values()) and "USDTRY=X" in by_symbol:
            try:
                usdtry = clean_fetched(get_service().fetch(by_symbol["USDTRY=X"]), basis)[0]["price"]
            except FinansError as exc:
                skipped.append(f"Dolar/TL kuru: {exc.user_message}")
        try:
            value = (portfolio.analyze(prices, currencies, names, req["base"], usdtry, req["weights"],
                                       req["period"], skipped), "")
        except portfolio.PortfolioError as exc:
            value = (None, str(exc) + (" " + " ".join(skipped) if skipped else ""))
        except Exception as exc:
            value = (None, f"Portföy hesapları başarısız: {type(exc).__name__}: {exc}")
        bounded_put("pf_store", key, value, 4)
    return ss.pf_store[key]


def get_risk() -> tuple[risk.RiskReport | None, str]:
    """Risk sekmesi (~1–3 sn): veri değişmedikçe yeniden hesaplanmaz."""
    store_key = (res.provider, res.symbol, str(res.fetched_at), str(end), basis)
    store = ss.setdefault("risk_store", {})
    if store_key not in store:
        try:
            value = (risk.report(history["price"].dropna(), view.ppy), "")
        except risk.NotEnoughHistoryError as exc:
            value = (None, str(exc))
        except Exception as exc:
            value = (None, f"Risk hesapları başarısız: {type(exc).__name__}: {exc}")
        bounded_put("risk_store", store_key, value, 6)
    return ss.risk_store[store_key]


def market_history() -> pd.DataFrame:
    """BIST 100 (ortak modellerin piyasa girdisi): önce önbellek, yoksa sağlayıcı."""
    a = next((x for x in catalog.assets if x.symbol == oynaklik_uygula.MARKET_SYMBOL), None)
    if a is None:
        raise ValueError("BIST 100 katalogda yok.")
    try:
        r = get_cache_reader().fetch(a, cache_only=True)
    except FinansError:
        r = get_service().fetch(a)
    return clean_fetched(r, PRICE_ADJUSTED)[0]


def get_gbm_vol() -> tuple[oynaklik_uygula.GbmVol | None, str]:
    """BIST paylarında ortak oynaklık modeli (kabul edildiyse). Hata olursa Risk sekmesi HAR ile sürer."""
    if res.is_demo or not oynaklik_uygula.applies(is_bist_share(asset)):
        return None, ""
    key = (res.provider, res.symbol, str(res.fetched_at), str(end), basis)
    store = ss.setdefault("gbm_store", {})
    if key not in store:
        try:
            value = (oynaklik_uygula.forecast(history, market_history(), view.ppy), "")
        except Exception as exc:
            value = (None, f"Ortak oynaklık modeli çalışmadı ({type(exc).__name__}); HAR gösteriliyor.")
        bounded_put("gbm_store", key, value, 6)
    return ss.gbm_store[key]


def run_models() -> None:
    errors = ss.setdefault("eval_error", {})
    errors.pop(run_key, None)
    progress = st.progress(0.0, text="TDA özellikleri hesaplanıyor")
    try:
        feats = get_tda(True)
        result = walk_forward(
            price, base_features(price), feats, view.cfg,
            progress=lambda f, _: progress.progress(min(f, 1.0), text=f"Geçmiş test: {fmt.pct(min(f, 1.0) * 100, 0)}"))
        bounded_put("eval_results", run_key, result, 3)
    except InsufficientDataError as exc:
        errors[run_key] = str(exc)
    except Exception as exc:
        errors[run_key] = f"Değerlendirme başarısız: {type(exc).__name__}: {exc}"
    progress.empty()


# ----------------------------------------------------------------- ilk ziyaret turu (oturum başına bir kez)
if ui.tutor_on() and not st.session_state.get("tour_done"):
    with st.container(key="tour"):
        ui.tour()
        if st.button("Anladım, turu kapat", key="tour_close", type="secondary"):
            st.session_state["tour_done"] = True
            st.rerun()

# ----------------------------------------------------------------- sekmeler
tab_forecast, tab_risk, tab_pf, tab_price, tab_stats, tab_tda, tab_data, tab_terms = st.tabs(
    ["Tahmin", "Risk", "Portföy", "Fiyat", "İstatistik", "TDA", "Veri ve kalite", "Sözlük"], key="tabs",
    on_change="rerun", bind="query-params")
# Tembel sekmeler: yalnız açık sekmenin içeriği hesaplanır ve çizilir (ör. risk modelleri ~1,5 sn, yalnız
# Risk sekmesi açılınca). Sekme değişimi kısa bir yeniden çalıştırmadır; ağır sonuçlar oturumda saklıdır.

if tab_forecast.open:
    with tab_forecast:
        fc, bt, why, kind = get_forecast()
        if end < today - timedelta(days=5):
            st.info(f"Bitiş tarihi bugünden önce; tahmin {fmt.day(view.last_obs)} itibarıyladır.")
        shown, aci_info = get_aci(fc, kind)
        forecast_view.forecast(view, shown, why, kind, aci_info)
        if fc is not None:
            if kind == "genc":
                forecast_view.young_history(view)       # günlük yalnız doğrulanmış v1 tahminlerini kaydeder
            else:
                forecast_view.history(view, bt, aci_info)
                forecast_view.journal_section(view, fc, *journal_step(fc))
            st.download_button("Tahmin kaydı (JSON)", mime="application/json", key="forecast_record",
                               data=json.dumps(forecast_view.record(view, fc, bt, kind), ensure_ascii=False,
                                               indent=1).encode("utf-8"),
                               file_name=f"tahmin_{res.symbol}_h{horizon}.json")

        st.subheader("TDA'nın ölçülen katkısı")
        ui.finding("TDA bu modele alınmadı: 2012–2022 geliştirme verisinde dağılım tahminine tutarlı katkısı "
                   "görülmedi (1 günde %1,34 → %1,12, 5 günde %0,94 → %0,86, 20 günde %0,20 → %0,32 kazanç).")
        result = ss.get("eval_results", {}).get(run_key)
        if tda_error:
            st.error("TDA ayarları geçersiz; karşılaştırma için önce Ayarlar'dan düzeltin.")
        elif result is None:
            ui.note("Referans, AR(p), makine öğrenmesi ve makine öğrenmesi + TDA modellerini bu varlıkta aynı "
                    "tarihlerde karşılaştırabilirsiniz. Genellikle 30–60 saniye sürer.")
            if st.button("Modelleri değerlendir ve TDA katkısını ölç", key="run_models"):
                run_models()
                st.rerun()
            error = ss.get("eval_error", {}).get(run_key)
            if error:
                st.error(f"Karşılaştırma üretilmedi: {error}")
        else:
            views.tda_effect(result)
            views.classic_forecast(view, result)
            views.classic_results(view, result)
        views.limitations(view, result)
if tab_risk.open:
    with tab_risk:
        with st.spinner("Risk hesaplanıyor"):
            risk_report, risk_error = get_risk()
            gbm_vol, gbm_error = get_gbm_vol() if risk_report is not None else (None, "")
        risk_view.risk_tab(view, risk_report, risk_error, gbm_vol, gbm_error)
if tab_pf.open:
    with tab_pf:
        pf_opts, pf_assets, pf_default = portfolio_options()
        ui.note("Birden çok varlığı aynı para biriminde karşılaştırır ve seçtiğiniz ağırlıklarla portföyün riskini "
                "ölçer. Yalnız TL ve USD cinsinden varlıklar; tüm varlıkların işlem gördüğü günler kullanılır.")
        pf_req = portfolio_view.inputs(pf_opts, pf_default)
        if pf_req:
            with st.spinner("Portföy hesaplanıyor"):
                pf_result, pf_error = get_portfolio(pf_req, pf_assets)
            if pf_result is None:
                st.warning(pf_error)
            else:
                portfolio_view.results(pf_result)
if tab_terms.open:
    with tab_terms:
        glossary.glossary_tab()
if tab_price.open:
    with tab_price:
        views.price(view)
if tab_stats.open:
    with tab_stats:
        views.statistics(view)
if tab_tda.open:
    with tab_tda:
        views.topology(view, get_tda, tda_error)
if tab_data.open:
    with tab_data:
        views.data(view, catalog)
