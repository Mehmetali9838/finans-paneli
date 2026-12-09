"""Sekme içerikleri. Sayılar hesap modüllerinden olduğu gibi gelir; burada yalnızca sunulur."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st

from .. import analysis, charts
from ..audit import CLASS_SCALE as SCALE_CLASS
from ..audit import GREEN, RED, YELLOW
from ..catalog import Asset
from ..catalog_store import CatalogInfo
from ..cleaning import PRICE_ADJUSTED, QualityReport
from ..data import describe_age
from ..evaluation import DM_CAVEATS, EvalConfig, EvaluationResult, result_record
from ..models import ML_BASE, ML_KINDS, ML_TDA, NAIVE
from ..providers.base import FetchResult
from ..tda import (MAX_HOMOLOGY_DIM, TDAParams, diagram_features, persistence_diagrams,
                   window_cloud)
from . import components as ui
from . import fmt

PERIODS = {"6 ay": 182, "1 yıl": 365, "3 yıl": 3 * 365, "5 yıl": 5 * 365, "Tümü": None}


@dataclass
class View:
    """Seçili varlık + ayarlar: sekmelerin ihtiyaç duyduğu her şey."""

    asset: Asset
    res: FetchResult
    quality: QualityReport
    df: pd.DataFrame
    price: pd.Series
    returns: pd.Series
    ppy: float
    currency: str
    horizon: int
    tda_params: TDAParams
    profile: str
    max_windows: int
    cfg: EvalConfig
    deviations: list[str]
    obs_age_days: int
    full: pd.DataFrame              # bitiş tarihine kadar TÜM geçmiş (olasılıksal model bunu kullanır)
    day_open: bool                  # sağlayıcının "kapanışı" aslında gün başı fiyatı
    cross: object = None            # crosscheck.CrossCheck | None
    cross_error: str = ""           # ikinci kaynak alınamadıysa nedeni ("" = uygulanmıyor ya da başarılı)

    @property
    def last_obs(self) -> pd.Timestamp:
        return self.price.index[-1]

    @property
    def decimals(self) -> int:
        return fmt.price_decimals(float(self.price.iloc[-1]), self.asset.instrument_type)

    @property
    def basis_text(self) -> str:
        return "düzeltilmiş kapanış" if self.quality.price_basis == PRICE_ADJUSTED else "ham kapanış"

    @property
    def data_state(self) -> tuple[str, bool]:
        if self.res.is_demo:
            return "Sentetik veri", True
        if self.res.is_stale:
            return "Eski veri", True
        if self.res.refresh_error:
            return "Önbellek, yenileme başarısız", True
        if self.obs_age_days > 5:
            return f"Son gözlem {self.obs_age_days} gün önce", True
        return "Güncel", False


def plot(fig, key: str) -> None:
    with st.container(key=f"reveal_{key}"):
        st.plotly_chart(fig, width="stretch", theme=None, config=charts.CONFIG, key=key)


# ---------------------------------------------------------------- Klasik modeller ve TDA karşılaştırması
def classic_forecast(v: View, ev: EvaluationResult) -> None:
    info = ev.info
    h = info["horizon"]
    cal = analysis.horizon_calendar(v.price.index, h).get("medyan")
    cov = ev.coverage.set_index("Model")["Test kapsamı (%)"]
    lo = next(c for c in ev.forecast.columns if c.startswith("Ampirik aralık alt"))
    hi = next(c for c in ev.forecast.columns if c.startswith("Ampirik aralık üst"))
    d = v.decimals

    st.markdown("**Klasik modellerin nokta tahminleri**")
    ui.facts([
        ("Son gözlem", fmt.day(info["last_date"])),
        ("Ufuk", f"{h} işlem günü" + (f" (≈{cal:.0f} takvim)" if cal else "")),
        ("Son fiyat", f"{fmt.num(info['last_price'], d)} {v.currency}"),
        ("Veri durumu", v.data_state[0]),
        ("Üretim zamanı", fmt.stamp(info["generated_at"])),
    ])
    ui.table(
        ["Model", f"Tahmin ({v.currency})", "Getiri", "Hata aralığı, nominal %90", "Testte kapsanan"],
        [[fmt.model(r["Model"]), fmt.num(r["Karşılık gelen fiyat"], d),
          fmt.pct(r["Tahmin basit getiri (%)"], signed=True),
          f"{fmt.num(r[lo], d)} – {fmt.num(r[hi], d)}", fmt.pct(cov[r["Model"]], 1)]
         for _, r in ev.forecast.iterrows()])

    mae = ev.metrics[ev.metrics["Dönem"] == "Test"].set_index("Model")["MAE (%)"]
    best = mae.idxmin()
    if best == NAIVE:
        ui.finding("Bu ufukta hiçbir model, geçmiş testte “fiyat değişmez” referansını geçemedi. "
                   "Tahminleri buna göre okuyun.")
    else:
        ui.finding(f"Geçmiş testte en düşük hata: {fmt.model(best)}, referanstan "
                   f"{fmt.pct((1 - mae[best] / mae[NAIVE]) * 100, 1)} düşük. Bu, gelecekte de daha iyi "
                   "olacağını göstermez.")
    plot(charts.forecast_ranges(ev.forecast, info["last_price"], lo, hi, d), "forecast_ranges")
    ui.note(f"Hedef: ln(P(t+{h}) / P(t)), {v.basis_text}. Kaynak: {v.res.provider_label}, "
            f"çekilme {fmt.stamp(v.res.fetched_at)} TSİ. Panel tek model seçmez ve al/sat önerisi üretmez.")
    with st.expander("Log getiriler ve aralık yöntemi"):
        ui.table(["Model", "Log getiri (%)"],
                 [[fmt.model(r["Model"]), fmt.num(r["Tahmin log getiri (%)"], 3, signed=True)]
                  for _, r in ev.forecast.iterrows()])
        ui.note("Aralık, geliştirme ve test dönemindeki örneklem dışı hataların %5–%95 kantilleridir. "
                "“Testte kapsanan”, aynı yöntemin yalnızca geliştirme hatalarıyla kurulup test döneminde "
                "gerçekleşen kapsamıdır. Bir güven yüzdesi değildir.")


def classic_results(v: View, ev: EvaluationResult) -> None:
    info = ev.info
    m = ev.metrics[ev.metrics["Dönem"] == "Test"].set_index("Model")
    ref = m.loc[NAIVE, "MAE (%)"]

    st.markdown("**Klasik modellerin test ölçüleri**")
    ui.facts([("Test dönemi", f"{fmt.day(info['test_range'][0])} – {fmt.day(info['test_range'][1])}"),
              ("Tahmin sayısı", fmt.num(info["test_n"], 0)),
              ("Dönemde yükseliş oranı", fmt.pct(info["test_up_share"], 1))])
    rows = []
    for name, r in m.iterrows():
        rows.append([fmt.model(name), fmt.num(r["MAE (%)"], 3),
                     fmt.DASH if name == NAIVE else fmt.pct((r["MAE (%)"] / ref - 1) * 100, 1, signed=True),
                     fmt.num(r["RMSE (%)"], 3),
                     "Yön üretmez" if name == NAIVE else
                     (fmt.pct(r["Yön doğruluğu (%)"], 1), f"{int(r['Yön n'])} tahmin"),
                     fmt.pct(r["ŷ>0 oranı (%)"], 1)])
    ui.table(["Model", "Ortalama hata (MAE)", "Referansa göre", "RMSE", "Yön isabeti", "Yükseliş tahmini"], rows)
    if m["Not"].str.startswith("hep pozitif").any():
        ui.finding("Bazı modeller test boyunca hep aynı yönü tahmin etti. Bu modellerin yön isabeti beceri "
                   "değildir; dönemin kendi yükseliş veya düşüş oranıdır.")
    ui.note("Hata birimi log getiri, yüzde puan: düşük olan iyidir. Yön isabetini dönemin yükseliş oranıyla "
            "karşılaştırın. Tüm modeller aynı tarihlerde ölçüldü ve kod bu dönemi model seçiminde kullanmaz.")
    ui.note("Bu dönem tamamen görülmemiş değildir: FROTO ve THYAO test sonuçları standart düzen yazılmadan "
            "önce, XU100, AAPL, USD/TRY ve GC=F sonuçları 21.11.2026 raporuyla görüldü. Bu varlıklarda "
            "test başarısı bağımsız bir doğrulama sayılmamalıdır.")

    with st.expander("Geliştirme dönemi, geçmiş tahminler ve indirme"):
        dev = ev.metrics[ev.metrics["Dönem"] == "Geliştirme"]
        ui.table(["Model", "MAE", "RMSE", "Yön isabeti", "Tahmin sayısı"],
                 [[fmt.model(r["Model"]), fmt.num(r["MAE (%)"], 3), fmt.num(r["RMSE (%)"], 3),
                   fmt.pct(r["Yön doğruluğu (%)"], 1), fmt.num(r["n"], 0)] for _, r in dev.iterrows()],
                 caption=f"Geliştirme dönemi, {fmt.day(info['dev_range'][0])} – {fmt.day(info['dev_range'][1])}")
        test_p = ev.predictions[ev.predictions["segment"] == "Test"]
        ui.note("Test döneminde tahmin edilen ve gerçekleşen log getiri (%)")
        plot(charts.backtest_chart(test_p, [ML_BASE, ML_TDA]), "backtest")
        ui.note("Kümülatif mutlak hata farkı. Artış, TDA'lı model lehinedir.")
        plot(charts.cumulative_error_chart(test_p), "cumulative_error")
        ui.note("Bu grafikler tahmin doğruluğudur; komisyon, alış-satış farkı ve emir zamanlaması içermez, "
                "yatırım getirisi olarak okunamaz.")
        c = info["config"]
        ui.table(["Değerlendirme ayarı", "Değer"], [
            ["Makine öğrenmesi yöntemi", ML_KINDS.get(c["ml_kind"], c["ml_kind"])],
            ["En az eğitim satırı", fmt.num(c["min_train"], 0)],
            ["Yeniden eğitim aralığı", f"{c['refit_every']} gözlem"],
            ["Test payı", fmt.pct(c["holdout_frac"] * 100, 0)],
            ["AR mertebesi (p: seçilme sayısı)",
             ", ".join(f"{p}: {k}" for p, k in sorted(info["ar_orders"].items())) or fmt.DASH],
        ])
        record = result_record(ev, _data_info(v), {
            "window": v.tda_params.window, "delay": v.tda_params.delay, "dim": v.tda_params.dim,
            "profil": v.profile, "max_windows": v.max_windows})
        a, b = st.columns(2)
        a.download_button("Değerlendirme kaydı (JSON)", width="stretch", mime="application/json",
                          data=json.dumps(record, ensure_ascii=False, indent=1, default=str).encode("utf-8"),
                          file_name=f"degerlendirme_{v.res.symbol}_h{info['horizon']}.json")
        b.download_button("Geçmiş tahminler (CSV)", width="stretch", mime="text/csv",
                          data=ev.predictions.to_csv().encode("utf-8"),
                          file_name=f"tahminler_{v.res.symbol}_h{info['horizon']}.csv")


def tda_effect(ev: EvaluationResult) -> None:
    t = ev.tda_comparison["Test"]
    gain = t["MAE farkı (TDA'sız − TDA'lı, puan)"]
    p, stat = t["DM p (yaklaşık)"], t["DM (HLN, >0 TDA lehine)"]

    st.markdown("**Bu varlıkta, aynı ML yöntemiyle**")
    if np.isfinite(p) and p < 0.05 and stat > 0:
        ui.finding("TDA katkısı değerlendirildi: test döneminde TDA'lı modelin kare hatası istatistiksel olarak "
                   "daha düşük görünüyor. İç içe modeller nedeniyle bu kesin kanıt değildir.")
    elif np.isfinite(p) and p < 0.05 and stat < 0:
        ui.finding("TDA katkısı değerlendirildi: test döneminde TDA özellikleri eklenince kare hata arttı. "
                   "İç içe modeller nedeniyle bu kesin kanıt değildir.")
    else:
        ui.finding("TDA katkısı değerlendirildi; mevcut test döneminde anlamlı bir iyileşme gösterilemedi. "
                   "Bu, iki modelin eşdeğer olduğunu kanıtlamaz.")
    ui.facts([("TDA'sız hata", fmt.num(t["MAE TDA'sız (%)"], 4)),
              ("TDA'lı hata", fmt.num(t["MAE TDA'lı (%)"], 4)),
              ("Fark (artı: TDA lehine)", fmt.num(gain, 4, signed=True)),
              ("DM istatistiği", fmt.num(stat, 2, signed=True)),
              ("p-değeri (yaklaşık)", fmt.num(p, 3)),
              ("Örnek sayısı", fmt.num(t["DM n"], 0))])
    ui.note(f"Diebold–Mariano testi: kare hata kaybı, Newey–West {t['DM NW gecikme']} gecikme, HLN küçük "
            "örnek düzeltmesi. İç içe modeller nedeniyle p-değeri yaklaşıktır."
            + (f" {t['DM notu']}." if t["DM notu"] else ""))
    with st.expander("Karşılaştırma ayrıntısı ve test varsayımları"):
        both = ev.tda_comparison
        rows = []
        for k in both["Test"]:
            cells = []
            for period in ("Geliştirme", "Test"):
                x = both[period][k]
                cells.append((x or fmt.DASH) if isinstance(x, str)
                             else fmt.num(x, 0 if isinstance(x, (int, np.integer)) else 4))
            rows.append([k, *cells])
        ui.table(["Ölçü", "Geliştirme", "Test"], rows)
        ui.bullets([*DM_CAVEATS, "Fark mutlak hatayı, DM kare hatayı kullanır; işaretleri farklı olabilir."])


def limitations(v: View, ev: EvaluationResult | None) -> None:
    items = [
        "Model fiyatın yönünü veya seviyesini değil, olası hareketin büyüklüğünü öngörür. Orta değer "
        "“fiyat değişmez” varsayımından daha isabetli değildir.",
        "%90 aralık, 10 durumun yaklaşık 1'inde aşılır. Aşıldığında ne kadar aşılacağını söylemez.",
        f"{v.res.provider_label}: gecikme ve düzeltmeler sağlayıcıya bağlıdır.",
        "Hedef toplam getiri fiyatındandır. Ufuk içinde temettü veya bölünme olursa borsada görülen fiyat "
        "tahminden farklı olur." if v.quality.price_basis == PRICE_ADJUSTED else
        "Ham kapanış kullanıldı: temettü günlerindeki düşüşler getiri olarak görünür.",
        "Yalnızca bu varlığın geçmiş fiyatları kullanılır: bilanço, haber, seçim, faiz kararı ve ani kur "
        "politikası değişiklikleri önceden görülemez.",
        "Geçmiş test başarısı geleceği garanti etmez; rejim değişimleri aralıkları bozabilir.",
        "Olasılıksal model tüm geçmişi kullanır; Ayarlar'daki başlangıç tarihi ve model ayarları yalnızca "
        "klasik model karşılaştırmasını etkiler.",
    ]
    if ev is not None:
        items.append(f"TDA karşılaştırması yalnızca son {fmt.num(v.max_windows, 0)} pencereyle sınırlıdır.")
    if "vadeli" in v.asset.instrument_type.lower() or v.res.meta.get("instrumentType") == "FUTURE":
        items.append("Sürekli ön vade serisidir; vade geçişindeki sıçramalar getiri olarak görünür.")
    if v.asset.provider == "derived":
        items.append("Türetilmiş seridir; iki kaynağın kapanış saatleri farklıdır.")
    if v.deviations:
        items.append(f"Ayarlar standart düzenden farklı ({', '.join(v.deviations)}); standart sonuçlarla "
                     "doğrudan karşılaştırılamaz.")
    items.append("Yatırım tavsiyesi değildir; panel al/sat önerisi üretmez ve emir iletmez.")

    st.subheader("Veri ve model sınırlamaları")
    ui.bullets(items)
    for message in ev.messages if ev is not None else []:
        ui.note(message)


def _data_info(v: View) -> dict:
    return {"sembol": v.asset.symbol, "ad": v.asset.name, "tur": v.asset.instrument_type,
            "kaynak": v.res.provider_label, "cekilme_zamani": v.res.fetched_at.isoformat(),
            "onbellek_durumu": v.res.cache_status, "eski_mi": v.res.is_stale, "para_birimi": v.currency,
            "gozlem": len(v.price), "ilk": f"{v.price.index[0]:%Y-%m-%d}", "son": f"{v.last_obs:%Y-%m-%d}",
            "fiyat_turu": v.quality.price_basis, "demo": v.res.is_demo,
            "tamamlanmamis_son_gun_cikarildi": v.quality.incomplete_last_dropped or None}


# ---------------------------------------------------------------- Fiyat
def price(v: View) -> None:
    from . import explain as ex
    ui.lesson("Bu sekme ne anlatıyor?",
              "Seçilen dönemde fiyatın nasıl gittiğini, hareketli ortalamaları ve varsa işlem hacmini gösterir. "
              "Üstteki düğmelerle dönemi değiştirebilirsiniz.",
              f"“1 yıl” seçiliyken grafik {v.asset.name} fiyatının son 12 ayını, alttaki şerit dönemin en yüksek "
              "ve en düşük kapanışını verir.", icon="↗")
    period = st.segmented_control("Dönem", list(PERIODS), required=True, key="period", label_visibility="collapsed",
                                  **ui.kept("period", lambda x: x in PERIODS, default="1 yıl"))
    ui.keep("period")
    days = PERIODS[period]
    start = v.df.index[0] if days is None else max(v.df.index[0], v.last_obs - pd.Timedelta(days=days))
    shown = v.df.loc[v.df.index >= start]
    mas = analysis.moving_averages(v.price).loc[shown.index].dropna(axis=1, how="all")
    plot(charts.price_chart(shown, mas, v.decimals, v.quality.volume_available), "price")

    p = shown["price"]
    d = v.decimals
    r = (p.iloc[-1] / p.iloc[0] - 1) * 100
    ui.explainers([("Hareketli ortalama", ex.moving_average())])
    ui.facts([("Dönem getirisi", fmt.pct(r, signed=True), ex.period_return(r, p.iloc[0], p.iloc[-1], d, v.currency)),
              ("En yüksek kapanış", fmt.num(p.max(), d)), ("En düşük kapanış", fmt.num(p.min(), d)),
              ("Başlangıç", fmt.day(p.index[0])), ("Gözlem", fmt.num(len(p), 0))])
    ui.note(f"{v.basis_text.capitalize()}, {v.currency}."
            + ("" if v.quality.volume_available else " Sağlayıcı bu enstrüman için hacim vermiyor."))
    patterns(v)


def patterns(v: View) -> None:
    """Grafik formasyonları: tespit ve BIST'te ölçülmüş etki. Tahmin olarak sunulmaz."""
    from .. import formasyon as fm
    from ..data import is_bist_share
    from . import explain as ex
    st.subheader("Grafik formasyonları")
    ui.lesson("Bu bölüm ne anlatıyor?",
              "Omuz-baş-omuz, ikili dip gibi klasik teknik analiz şekillerini fiyat grafiğinde kurallarla bulur ve "
              "bu şekillerin BIST'te geçmişte gerçekten ne yaptığını gösterir. Formasyon bir tahmin değildir.",
              "77 BIST payında 2005–2026 arasında 10 formasyonun 30 testinden yalnız 2'si anlamlı çıktı (ters "
              "omuz-baş-omuz ve üçgen dip, ertesi gün yaklaşık +%0,1); onlarda bile sinyallerin yarısından azı "
              "beklenen yönde gitti.", icon="⌇")
    try:
        found = fm.tara(v.price, son_gun=250)
    except Exception as exc:                                   # tespit hatası sekmeyi durdurmasın
        ui.note(f"Formasyon taraması yapılamadı ({type(exc).__name__}).")
        return
    if not found:
        ui.note("Son bir yılda tamamlanmış formasyon bulunmadı.")
        return
    bist = is_bist_share(v.asset)
    etki = fm.etkiler()["etki"] if bist else {}
    last = found[-1]
    age = int((v.price.index > last.tarih).sum())
    when = "bugün" if age == 0 else f"{age} işlem günü önce"
    ui.explainers([(last.ad, ex.pattern(last.kod, last.ad, etki.get(last.kod)))])
    ui.finding(f"En son formasyon: {last.ad}, {fmt.day(last.tarih)} tarihinde tamamlandı ({when}). Teknik analiz "
               f"ardından {'yükseliş' if fm.YON[last.kod] > 0 else 'düşüş'} bekler; aşağıdaki tablo bunun BIST'te "
               "geçmişte ne kadar tuttuğunu gösterir.")
    lo = v.price.index.get_loc(last.uc_tarihleri[0])
    window = v.price.iloc[max(0, lo - 15): v.price.index.get_loc(last.tarih) + 1 + 10]
    plot(charts.pattern_chart(window, last.uc_tarihleri, last.uc_fiyatlari, last.ad, fm.YON[last.kod] > 0,
                              v.decimals), "pattern")
    rows = []
    for s in reversed(found[-8:]):
        e = etki.get(s.kod, {}).get("1")
        rows.append([fmt.day(s.tarih), s.ad, "yükseliş" if fm.YON[s.kod] > 0 else "düşüş",
                     fmt.pct(e["fazla_bp"] / 100, 2, signed=True) if e else fmt.DASH,
                     fmt.pct(e["isaret_uyumu"] * 100, 0) if e else fmt.DASH,
                     ("anlamlı (küçük)" if e["p_holm"] < 0.05 else "anlamlı değil") if e else "ölçülmedi"])
    ui.table(["Tamamlandığı gün", "Formasyon", "TA'nın beklediği", "BIST'te ertesi gün (piyasaya göre)",
              "Beklenen yönde giden", "Sonuç"], rows,
             caption=f"Son bir yılda {len(found)} formasyon; en yeni 8'i. Ölçüm: 77 BIST payı, 2005–2026, Holm düzeltmesi")
    ui.note("Tespit: Lo, Mamaysky ve Wang (2000) kuralları; 38 günlük pencere, çekirdek düzeltme, formasyon son 3 "
            "günde tamamlanmış olmalı, yalnız o güne kadarki fiyatlar. Ölçüm ve kurallar bağlı araştırmanın kilitli "
            "9. adımından" + ("." if bist else "; ölçüm yalnız BIST paylarına aittir, bu varlık için etki bilinmiyor."))


# ---------------------------------------------------------------- İstatistik
def statistics(v: View) -> None:
    from . import explain as ex
    s = analysis.summary_stats(v.returns, v.ppy)
    ui.lesson("Bu sekme ne anlatıyor?",
              "Günlük getirilerin karakteri: ne kadar oynak, uç günler ne sıklıkta, dünkü hareket bugünü "
              "etkiliyor mu, seri zamanla değişiyor mu.",
              f"{v.asset.name} için en kötü gün {fmt.pct(s['En düşük günlük (%)'], signed=True)}, en iyi gün "
              f"{fmt.pct(s['En yüksek günlük (%)'], signed=True)}. Normal dağılım bu kadar uç günleri neredeyse "
              "hiç beklemezdi.", icon="∑")
    ui.facts([("Yıllık oynaklık", fmt.pct(s["Yıllıklaştırılmış oynaklık (%)"], 1)),
              ("Günlük ortalama", fmt.pct(s["Ortalama günlük log getiri (%)"], 3, signed=True)),
              ("Günlük standart sapma", fmt.pct(s["Günlük std (%)"])),
              ("En düşük gün", fmt.pct(s["En düşük günlük (%)"], signed=True)),
              ("En yüksek gün", fmt.pct(s["En yüksek günlük (%)"], signed=True)),
              ("Çarpıklık", fmt.num(s["Çarpıklık"]), ex.skew(s["Çarpıklık"])),
              ("Fazla basıklık", fmt.num(s["Basıklık (fazla)"]), ex.kurtosis(s["Basıklık (fazla)"])),
              ("Gözlem", fmt.num(s["Gözlem"], 0))])
    a, b = st.columns(2, gap="medium")
    with a:
        st.subheader("Kayan oynaklık (yıllık, %)")
        plot(charts.line_chart({
            "20 gözlem": analysis.rolling_volatility(v.returns, 20, v.ppy) * 100,
            "60 gözlem": analysis.rolling_volatility(v.returns, 60, v.ppy) * 100}), "volatility")
    with b:
        st.subheader("Getiri dağılımı")
        plot(charts.histogram(v.returns), "histogram")
    acf = analysis.autocorrelation(v.returns, 20)
    a, b = st.columns(2, gap="medium")
    with a:
        st.subheader("Getiri otokorelasyonu")
        ui.explainers([("Otokorelasyon", ex.acf())])
        plot(charts.acf_chart(acf, "acf_getiri"), "acf_return")
    with b:
        st.subheader("Oynaklık kümelenmesi")
        plot(charts.acf_chart(acf, "acf_mutlak_getiri", 1), "acf_absolute")

    st.subheader("Durağanlık")
    ui.explainers([("ADF ve KPSS", ex.stationarity())])
    level = analysis.stationarity_tests(np.log(v.price), "log fiyat")
    change = analysis.stationarity_tests(v.returns, "log getiri")
    rows = []
    for key, label, d in (("ADF istatistik", "ADF istatistiği", 3), ("ADF p", "ADF p-değeri", 3),
                          ("KPSS istatistik", "KPSS istatistiği", 3),
                          ("KPSS p (tablo sınırlı)", "KPSS p-değeri (tablo sınırlı)", 3),
                          ("n", "Gözlem", 0)):
        rows.append([label, fmt.num(level.get(key), d), fmt.num(change.get(key), d)])
    key = "Yorum (%5)"
    rows.append(["Yorum (%5 düzeyi)", level.get(key, fmt.DASH), change.get(key, fmt.DASH)])
    for err in ("ADF hata", "KPSS hata"):
        if err in level or err in change:
            rows.append([err, level.get(err, fmt.DASH), change.get(err, fmt.DASH)])
    ui.table(["Test", "Log fiyat", "Log getiri"], rows)
    ui.note(f"ADF sıfır hipotezi birim kök, KPSS sıfır hipotezi durağanlıktır. Yıllıklaştırma bu varlığın "
            f"kendi takviminden: yaklaşık {v.ppy:.0f} gözlem/yıl. Grafiklerdeki kesikli çizgiler %95 banttır.")


# ---------------------------------------------------------------- TDA
def topology(v: View, get_tda: Callable[[bool], pd.DataFrame | None], error: str | None) -> None:
    from . import explain as ex
    p = v.tda_params
    ui.lesson("Bu sekme ne anlatıyor?",
              "Getirilerin kısa bir penceresini noktalara çevirip bu bulutun şeklini ölçer (kümeler ve döngüler). "
              "Keşif amaçlıdır: araştırmada tahmine katkısı bulunamadı.",
              f"{p.window} günlük pencere {p.dim} boyutlu {p.n_points} noktaya dönüşür; çalkantılı dönemde bulut "
              "dağılır ve kalıcı döngüler belirir.", icon="◎")
    ui.explainers([("TDA", ex.tda())])
    if error:
        st.error(error)
        return
    feats = get_tda(False)
    if feats is None:
        ui.note("Getirilerin kayan pencerelerindeki geometrik yapıyı kalıcı homolojiyle ölçer.")
        if st.button("TDA hesapla", type="primary", key="run_tda"):
            with st.spinner("Kalıcı homoloji hesaplanıyor"):
                feats = get_tda(True)
    ui.facts([("Pencere", f"{p.window} gözlem"), ("Gecikme τ", str(p.delay)), ("Boyut d", str(p.dim)),
              ("Pencere başına nokta", str(p.n_points)), ("En fazla pencere", fmt.num(v.max_windows, 0)),
              ("Homoloji", f"H0 – H{MAX_HOMOLOGY_DIM}")])
    if feats is not None:
        dates = list(feats.dropna().index[::-1])
        if not dates:
            st.warning("Bu aralıkta TDA özelliği hesaplanabilecek pencere yok.")
        else:
            left, right = st.columns([1, 2], vertical_alignment="bottom")
            with left:
                ui.kept("tda_date", lambda x: x in dates)
                end = st.selectbox("Pencerenin bitiş tarihi", dates, format_func=fmt.day, key="tda_date")
                ui.keep("tda_date")
            with right:
                ui.note(f"Hesaplanan pencere: {fmt.num(len(dates), 0)} "
                        f"({fmt.day(dates[-1])} – {fmt.day(dates[0])})")
            pos = v.price.index.get_loc(end)
            window = v.returns.reindex(v.price.index).to_numpy()[pos - p.window + 1: pos + 1]
            cloud = window_cloud(window, p)
            dgms = persistence_diagrams(cloud)
            a, b = st.columns(2, gap="medium")
            with a:
                st.subheader("Nokta bulutu (2B izdüşüm)")
                plot(charts.point_cloud(cloud), "cloud")
            with b:
                st.subheader("Kalıcılık diyagramı")
                ui.explainers([("Diyagram", ex.persistence_diagram())])
                plot(charts.persistence_diagram(dgms), "diagram")
            ui.table(["Topolojik özet", "Değer"],
                     [[fmt.tda(k), fmt.num(x, 0 if k.endswith(("sayi", "sonsuz")) else 4)]
                      for k, x in diagram_features(dgms).items()])
            st.subheader("Zaman içinde")
            picked = st.multiselect("Gösterilecek özellikler", list(feats.columns), format_func=fmt.tda,
                                    default=["tda_h1_toplam", "tda_h1_maks"], max_selections=4,
                                    key="tda_series")
            for i in range(0, len(picked), 2):
                for col, name in zip(st.columns(2, gap="medium"), picked[i:i + 2]):
                    with col:
                        ui.note(fmt.tda(name))
                        plot(charts.line_chart({fmt.tda(name): feats[name].dropna()}, 190, 3), f"series_{name}")
    with st.expander("Yöntem ve sınırlar"):
        ui.bullets([
            "Günlük log getirilerden kayan pencere alınır, pencere kendi içinde z-standartlaştırılır ve "
            f"Takens gömmesi yapılır (τ={p.delay}, d={p.dim}).",
            "Vietoris–Rips kalıcı homolojisi ripser ile hesaplanır. H0 bileşenleri, H1 döngüleri gösterir.",
            "Her tarihteki özellik yalnızca o tarih ve öncesindeki getirileri kullanır.",
            "H0'daki tek sonsuz çubuk ve oluşursa sonsuz H1 çubukları sayısal özetlerden dışlanır; "
            "diyagramda ∞ çizgisinde üçgenle gösterilir.",
            f"Pencere başına mesafe matrisi {p.n_points}×{p.n_points}. Sınır dışındaki erken tarihlerde özellik "
            "hesaplanmaz; değer uydurulmaz.",
            "Nokta bulutu grafiği ilk iki koordinatı gösterir; hesap tüm boyutlarla yapılır.",
        ])


# ---------------------------------------------------------------- Veri
def quality_badge(v: View) -> None:
    """Tahmin ve Risk sekmelerinde: not yeşil değilse tek satırlık uyarı."""
    if v.quality.grade != GREEN:
        ui.note(f"Veri kalite notu: {v.quality.grade}. {v.quality.grade_reasons[0]} "
                "Ayrıntı “Veri ve kalite” sekmesinde.")


def audit_section(v: View) -> None:
    q, au_ = v.quality, v.quality.audit
    show = {GREEN: st.success, YELLOW: st.warning, RED: st.error}[q.grade]
    show(f"Veri kalite notu: {q.grade}")
    ui.bullets(q.grade_reasons)
    ui.note("Yeşil: denetimlerde sorun yok. Sarı: düzeltilen ya da dikkat edilmesi gereken noktalar var; analiz "
            "kullanılabilir. Kırmızı: getiri ve risk hesaplarını bozabilecek bir sorun var.")
    if au_.anomalies:
        with st.expander(f"Büyük hareketler ve sınıfları ({len(au_.anomalies)})", expanded=q.grade != GREEN):
            ui.table(["Tarih", "Günlük değişim", "Sınıf"],
                     [[fmt.day(x["tarih"]),
                       (f"×{fmt.num(np.exp(x['getiri']), 0)} (birim değişimi)" if x["getiri"] > 0 else
                        f"÷{fmt.num(np.exp(-x['getiri']), 0)} (birim değişimi)") if x["sinif"] == SCALE_CLASS
                       else fmt.pct((np.exp(x["getiri"]) - 1) * 100, 1, signed=True), x["sinif"]]
                      for x in au_.anomalies], text=True)
            ui.note("Aday: o güne kadarki 60 günün sağlam (MAD) oynaklığının 8 katını ve %10'u aşan hareket. Ertesi "
                    "gün neredeyse tamamen geri dönen sıçrama hatalı fiyat sayılır ve çıkarılır; diğerleri korunur.")
    if au_.calendar and au_.sessions_missing:
        with st.expander(f"Borsa takviminde olup veride olmayan işlem günleri ({len(au_.sessions_missing)})"):
            ui.note(f"Takvim: {au_.calendar} (exchange_calendars), {fmt.day(au_.calendar_from)} sonrası. "
                    "Eksik günler doldurulmaz; ertesi günün getirisi iki günlük olur.")
            ui.bullets([fmt.localize_dates(d) for d in au_.sessions_missing[-30:][::-1]])
    if au_.off_calendar_removed or au_.stale_runs or au_.ohlc_fixed:
        with st.expander("Çıkarılan ve düzeltilen satırlar"):
            rows = []
            if au_.off_calendar_removed:
                rows.append(["Takvim dışı yer tutucu (çıkarıldı)", fmt.num(len(au_.off_calendar_removed), 0),
                             ", ".join(fmt.localize_dates(d) for d in au_.off_calendar_removed[-5:])])
            if au_.stale_runs:
                rows.append(["Bayat fiyat dizisi (ilk gün dışındakiler çıkarıldı)", fmt.num(au_.stale_removed, 0),
                             ", ".join(f"{fmt.localize_dates(s)} – {fmt.localize_dates(e)}" for s, e, _ in au_.stale_runs[-3:])])
            if au_.ohlc_fixed:
                rows.append(["Yüksek/düşük tutarsız (açılış/yüksek/düşük çıkarıldı, kapanış korundu)",
                             fmt.num(len(au_.ohlc_fixed), 0),
                             ", ".join(fmt.localize_dates(d) for d in au_.ohlc_fixed[-5:])])
            ui.table(["İşlem", "Satır", "Son örnekler"], rows, text=True)


def cross_section(v: View) -> None:
    from .. import crosscheck as cx
    cc = v.cross
    if cc is None:
        if v.cross_error:
            st.subheader("İkinci kaynakla çapraz kontrol")
            ui.note(v.cross_error + " Kalite notu yalnız iç denetimlere dayanıyor.")
        return
    st.subheader("İkinci kaynakla çapraz kontrol")
    (st.success if cc.ok else st.warning)(f"{cc.source}: {cc.status}")
    if cc.reasons:
        ui.bullets(cc.reasons)
    if cc.common_days < 30:
        return
    bp = cc.median_abs_diff * 1e4
    ui.facts([("Ortak gün", fmt.num(cc.common_days, 0) + f" ({fmt.day(cc.first_common)} sonrası)"),
              ("Son gün: bu veri / ikinci kaynak", f"{fmt.day(cc.primary_last)} / {fmt.day(cc.second_last)}"),
              ("Günlük getiri farkı (medyan)", f"{fmt.num(bp, 2)} baz puan"),
              ("Ayrışma eşiği", fmt.pct(cc.tau * 100, 2)),
              ("Uyumlu olduğu dönem", f"{cc.reliable_from} sonrası" if cc.reliable_from else "—")])
    old = cc.reliable_from and cc.first_common is not None and cc.reliable_from > cc.first_common.year
    if old and v.res.provider == "isyatirim":
        ui.finding(f"Yedek kaynak Yahoo, {cc.first_common.year}–{cc.reliable_from - 1} arasında bu seriden sık sık "
                   f"ayrışıyor; {cc.reliable_from} yılından beri uyumlu. Bu farklar Yahoo kaynaklı (ör. THYAO'da 3.1.2005 "
                   "ölçek kırılması, GARAN 2008 ve FROTO 2005'te düzeltilmemiş bedelsiz, günlerce değişmeyen gün içi "
                   "uç fiyatlar). Bu nedenle BIST paylarında ana kaynak İş Yatırım.")
    elif old:
        ui.finding(f"{cc.first_common.year}–{cc.reliable_from - 1} arasında bu seri ikinci kaynaktan sık sık "
                   f"ayrışıyor; {cc.reliable_from} yılından beri uyumlu. Uzun geçmişe dayanan sonuçlarda (oynaklık, en "
                   "kötü günler, en büyük düşüş) eski dönemin verisi daha az güvenilirdir.")
    if cc.by_year:
        with st.expander("Yıllara göre ayrışma"):
            ui.table(["Yıl", "Ortak gün", "Ayrışan gün", "Pay"],
                     [[str(y), fmt.num(n, 0), fmt.num(b, 0), fmt.pct(b / n * 100, 1)] for y, n, b in cc.by_year][::-1],
                     text=True)
    if cc.disagreements:
        shown = cc.disagreements[-40:][::-1]
        with st.expander(f"Ayrışan günler (son {len(shown)} / {len(cc.disagreements)})"):
            ui.table(["Tarih", "Bu veri: değişim / fiyat", "İkinci kaynak: değişim / fiyat", "Sınıf"],
                     [[fmt.day(x["tarih"]),
                       f"{fmt.pct((np.exp(x['birincil']) - 1) * 100, 2, signed=True)} / {fmt.num(x['birincil_fiyat'], v.decimals)}",
                       f"{fmt.pct((np.exp(x['ikinci']) - 1) * 100, 2, signed=True)} / {fmt.num(x['ikinci_fiyat'], v.decimals)}",
                       x["sinif"]] for x in shown], text=True)
    if cc.only_primary or cc.only_second:
        with st.expander("Yalnız bir kaynakta olan günler"):
            ui.table(["Kaynak", "Gün", "Son örnekler"],
                     [["Yalnız bu veride", fmt.num(len(cc.only_primary), 0),
                       ", ".join(fmt.localize_dates(d) for d in cc.only_primary[-6:])],
                      ["Yalnız ikinci kaynakta", fmt.num(len(cc.only_second), 0),
                       ", ".join(fmt.localize_dates(d) for d in cc.only_second[-6:])]], text=True)
    ui.note(f"Yöntem: ortak günlerde günlük log getiriler karşılaştırılır (temettü düzeltmesi seviyeyi kaydırabilir, "
            f"getiriyi kaydırmaz). Fark eşiği aşarsa gün “ayrışan” sayılır; ertesi gün geri birleşiyorsa tek günlük "
            f"fark olarak bir kez sayılır. Son bir yıldaki ayrışma ve verinin geride kalması kalite notunu Sarı yapar. "
            "İkinci kaynak yalnız karşılaştırma içindir; seriye hiçbir değer aktarılmaz. "
            + ("BIST paylarında birincil kaynak İş Yatırım'dır (Yahoo'nun 2012 öncesi pay verisi gürültülü olduğu "
               "için); Yahoo yedek ve karşılaştırma kaynağıdır. " if v.res.provider == "isyatirim" else "")
            + "İş Yatırım uç noktaları resmî bir API değildir.")


def data(v: View, catalog: CatalogInfo) -> None:
    res, q, a = v.res, v.quality, v.asset
    ui.lesson("Bu sekme ne anlatıyor?",
              "Verinin nereden geldiğini, ne kadar temiz olduğunu ve ikinci bir kaynakla tutup tutmadığını "
              "gösterir. Tahminler ancak verinin kendisi kadar güvenilirdir.",
              "Bir hissede 15 gün fiyat donmuşsa (hacim yok) bu günler işaretlenir; işlem durdurma ya da veri "
              "hatası olabilir.", icon="▣")
    st.subheader("Kalite notu")
    audit_section(v)
    cross_section(v)
    delay = res.meta.get("exchangeDataDelayedBy")
    st.subheader("Kaynak")
    ui.table(["Alan", "Değer"], [
        ["Sağlayıcı", res.provider_label],
        ["Çekilme zamanı (TSİ)", fmt.stamp(res.fetched_at)],
        ["Durum", res.cache_status + (f", {describe_age(res.age_hours)}" if res.refresh_error else "")],
        ["Sıklık", "Günlük"],
        ["Gecikme", f"{delay} dk" if delay is not None else "Sağlayıcı bildirmiyor"],
        ["Saat dilimi", res.meta.get("exchangeTimezoneName") or fmt.DASH],
        ["İşlem takvimi", a.calendar or fmt.DASH],
        ["Sembol doğrulaması", fmt.localize_dates(a.verification_text)],
        ["Sağlayıcıdaki ad", a.provider_name or fmt.DASH],
        ["Birim", a.unit or v.currency],
        ["Seçili aralıkta gözlem", fmt.num(len(v.price), 0)],
    ], text=True)
    if res.notes:
        ui.bullets([fmt.localize_dates(n) for n in res.notes])

    st.subheader("Kalite denetimi")
    ui.table(["Kontrol", "Sonuç"], [[k, fmt.localize_dates(x)] for k, x in q.rows()], text=True)
    ui.note("Tüm indirilen geçmiş üzerindedir. Eksik günler doldurulmaz, yalnızca raporlanır. "
            "Zaman damgaları borsanın yerel takvim gününe çevrilir.")
    if q.largest_gaps:
        with st.expander(f"En uzun boşluklar ({len(q.largest_gaps)})"):
            ui.table(["Önceki gözlem", "Sonraki gözlem", "Gün"],
                     [[fmt.day(x), fmt.day(y), str(n)] for x, y, n in q.largest_gaps])
    if q.extreme_moves:
        with st.expander(f"Günlük %20'yi aşan hareketler ({len(q.extreme_moves)})"):
            ui.note("Veri hatası veya düzeltilmemiş bölünme olabilir.")
            ui.table(["Tarih", "Log getiri (%)"],
                     [[fmt.day(x), fmt.num(y * 100, signed=True)] for x, y in q.extreme_moves])

    st.subheader("Katalog")
    ui.note(f"{len(catalog.assets)} varlık, sürüm {catalog.version}, {catalog.n_verified} doğrulanmış "
            f"({catalog.origin}). {catalog.membership_note}")
