"""Risk sekmesi: oynaklık tahmini, VaR/ES, geriye dönük test, rejim göstergesi ve düşüş.

Her bölüm önce sade bir cümleyle ne söylediğini, sonra sayıları verir. Terimler sözlükte açıklanır.
"""

from __future__ import annotations

import numpy as np
import streamlit as st

from .. import charts
from ..risk import ALPHAS, HAR_HORIZON, RiskReport
from . import components as ui
from . import explain as ex
from . import fmt
from .glossary import render_terms

POSITION = 100_000


def _simple(log_pct: float) -> float:
    """Log getiri (%) → basit getiri (%)."""
    return (np.exp(log_pct / 100) - 1) * 100


def _plot(fig, key: str) -> None:
    with st.container(key=f"reveal_{key}"):
        st.plotly_chart(fig, width="stretch", theme=None, config=charts.CONFIG, key=key)


def risk_tab(v, rep: RiskReport | None, error: str, gbm=None, gbm_error: str = "") -> None:
    with st.expander("Bu sekmedeki terimler ne demek? (kısa açıklama)"):
        render_terms("Temel kavramlar")
        render_terms("Risk ölçüleri")
        ui.note("Tüm terimler için “Sözlük” sekmesine bakın.")
    from .views import quality_badge
    quality_badge(v)
    if rep is None:
        st.info(error or "Risk hesapları üretilemedi.")
        return
    cur = v.currency
    name = v.asset.name
    v1_, e1_ = _simple(rep.now.var[0.01]), _simple(rep.now.es[0.01])
    ui.lesson("Bu sekme ne anlatıyor?",
              "Fiyatın nereye gideceğini değil, ne kadar sert oynayabileceğini ve kötü bir günde ne kadar "
              "kaybedilebileceğini ölçer. Dört soru sırayla cevaplanır: ne kadar oynak, kötü gün kaybı, bu "
              "ölçü tuttu mu, piyasa şu an sakin mi.",
              f"{name} için 100.000 {cur}'lik bir pozisyon 100 günden 1'inde günde "
              f"{fmt.num(abs(v1_) / 100 * POSITION, 0)} {cur}'den fazla kaybedebilir.", icon="▼")

    # ----------------------------------------------------------------- oynaklık
    vol = rep.vol
    st.subheader("Önümüzdeki 20 işlem günü ne kadar oynak olabilir?")
    expected = gbm.annual if gbm is not None else vol.annual
    level = ("uzun dönem ortalamasının üstünde" if expected > vol.long_run_annual * 1.15 else
             "uzun dönem ortalamasının altında" if expected < vol.long_run_annual * 0.85 else
             "uzun dönem ortalamasına yakın")
    if gbm is not None:
        ui.explainers([("Ortak oynaklık modeli", ex.gbm_vol(gbm.annual, vol.annual, name))])
    elif gbm_error:
        ui.note(gbm_error)
    ui.finding(f"Beklenen oynaklık yıllık {fmt.pct(expected, 1)}: {level} "
               f"({fmt.pct(vol.long_run_annual, 1)}). Bu bir yön tahmini değildir; yalnızca hareketlerin "
               "büyüklüğü hakkındadır.")
    first = ([("Beklenen (yıllık, ortak model)", fmt.pct(gbm.annual, 1), ex.gbm_vol(gbm.annual, vol.annual, name)),
              ("HAR tahmini (yalnız bu pay)", fmt.pct(vol.annual, 1),
               ex.expected_vol(vol.annual, vol.long_run_annual, vol.daily))]
             if gbm is not None else
             [("Beklenen (yıllık)", fmt.pct(vol.annual, 1), ex.expected_vol(vol.annual, vol.long_run_annual,
                                                                            vol.daily))])
    ui.facts(first + [
              ("HAR %80 aralık" if gbm is not None else "%80 aralık", f"{fmt.pct(vol.low, 1)} – {fmt.pct(vol.high, 1)}"),
              ("Son 20 gün (gerçekleşen)", fmt.pct(vol.current_annual, 1)),
              ("Uzun dönem", fmt.pct(vol.long_run_annual, 1)),
              ("Tipik günlük hareket", "±" + fmt.pct(gbm.daily if gbm is not None else vol.daily, 2))])
    gain = vol.test_gain
    ui.note(f"HAR modeli. Örneklem dışı testte ({vol.test_n} gün), “son 20 günün oynaklığı aynen sürer” "
            f"varsayımına göre hata {'%' + fmt.num(abs(gain), 1)} "
            f"{'daha düşük' if gain > 0 else 'daha yüksek'}.")
    with st.expander("Geçmişte bu tahmin ne kadar tuttu?"):
        _plot(charts.vol_history(vol.history), "risk_vol_history")
        ui.note("Mavi çizgi her gün o gün bilinenle yapılan tahmin, gri çizgi sonraki 20 günde gerçekleşen. "
                "İki çizgi birbirine ne kadar yakınsa tahmin o kadar iyi.")

    # ----------------------------------------------------------------- VaR / ES
    now = rep.now
    st.subheader("Yarın kötü bir günde ne kadar kaybedilebilir?")
    v1, e1 = _simple(now.var[0.01]), _simple(now.es[0.01])
    ui.explainers([("VaR", ex.var(v1, e1, cur)), ("ES", ex.es(e1, cur))])
    ui.finding(f"100 işlem gününün yaklaşık 1'inde günlük kayıp {fmt.pct(abs(v1), 2)} eşiğini aşabilir. "
               f"Aştığı o günlerde ortalama kayıp {fmt.pct(abs(e1), 2)} civarındadır.")
    rows = []
    for a in ALPHAS:
        var, es = _simple(now.var[a]), _simple(now.es[a])
        rows.append([f"%{a * 100:g} (≈ {int(round(1 / a))} günde 1)", fmt.pct(var, 2, signed=True),
                     fmt.pct(es, 2, signed=True),
                     f"{fmt.num(var / 100 * POSITION, 0, signed=True)} / {fmt.num(es / 100 * POSITION, 0, signed=True)}"])
    ui.table(["Ne kadar nadir", "VaR (eşik)", "ES (eşik aşılınca ortalama)",
              f"{fmt.num(POSITION, 0)} {cur} pozisyonda (VaR / ES)"], rows)
    ui.facts([("Yarın beklenen oynaklık", fmt.pct(now.sigma_next, 2) + " (günlük)"),
              ("Şok kalıcılığı", fmt.num(now.persistence, 3), ex.persistence(now.persistence, now.half_life)),
              ("Şokun yarılanma süresi", f"{fmt.num(now.half_life, 0)} gün" if np.isfinite(now.half_life)
               else "sınırsız")])
    ui.note("Yöntem: GJR-GARCH oynaklığı × geçmiş standart hataların dağılımı (filtrelenmiş tarihsel "
            "simülasyon). Bağlı araştırmada (BIST, 2018–2026) bu yöntem dört aday arasında en düşük kaybı verdi.")

    # ----------------------------------------------------------------- geriye dönük test
    bt = rep.backtest
    if bt is not None:
        st.subheader("Bu VaR geçmişte tuttu mu?")
        ui.explainers([("Aşım testi", ex.var_test())])
        ok = [r["kupiec_p"] >= 0.05 and r["cc_p"] >= 0.05 for r in bt.rows]
        ui.finding("Son ~3 yılda her iki seviyede de aşım sayısı beklenenle uyumlu ve aşımlar kümelenmemiş."
                   if all(ok) else
                   "Son ~3 yılda en az bir seviyede model testi geçemedi: VaR bu varlıkta riski "
                   "olduğundan farklı gösteriyor olabilir. Aşağıdaki tabloya bakın.")
        ui.table(["Seviye", "Beklenen aşım", "Gerçekleşen aşım", "Kupiec p", "Christoffersen p", "Sonuç"],
                 [[f"%{r['alpha'] * 100:g}", fmt.num(r["expected"], 1), str(r["hits"]),
                   fmt.num(r["kupiec_p"], 3), fmt.num(r["cc_p"], 3),
                   "Geçti" if (r["kupiec_p"] >= 0.05 and r["cc_p"] >= 0.05) else "Geçemedi"] for r in bt.rows],
                 caption=f"{bt.rows[0]['n']} işlem günü; her gün yalnız önceki veriyle hesaplandı")
        _plot(charts.var_history(bt.table, 0.01), "risk_var_history")
        ui.note("Gri noktalar günlük getiri, mavi çizgi o gün için önceden hesaplanan %1 VaR, turuncu noktalar "
                "eşiğin aşıldığı günler. p < 0,05 olan test modelin bu varlıkta yetersiz olduğunu gösterir.")

    # ----------------------------------------------------------------- rejim
    rg = rep.regime
    if rg is not None:
        st.subheader("Piyasa şu an sakin mi, gergin mi?")
        state = "gergin" if rg.now >= 0.5 else "sakin"
        ui.explainers([("Gergin dönem olasılığı", ex.regime(rg.now))])
        ui.finding(f"Son gün için gergin dönemde olma olasılığı {fmt.pct(rg.now * 100, 0)}: model piyasayı "
                   f"şu an {state} dönemde görüyor. Bu bir düşüş tahmini değildir.")
        ann = np.sqrt(v.ppy)
        ui.facts([("Sakin dönemde tipik oynaklık", fmt.pct(rg.sigma_calm * ann, 1) + " yıllık"),
                  ("Gergin dönemde tipik oynaklık", fmt.pct(rg.sigma_tense * ann, 1) + " yıllık"),
                  ("Sakin dönemin ortalama süresi", f"≈ {fmt.num(1 / max(1 - rg.stay_calm, 1e-6), 0)} gün"),
                  ("Gergin dönemin ortalama süresi", f"≈ {fmt.num(1 / max(1 - rg.stay_tense, 1e-6), 0)} gün")])
        _plot(charts.regime_chart(rg.prob_tense.iloc[-750:], v.full["price"]), "risk_regime")
        ui.note("İki durumlu Markov rejim modeli, son ~10 yılla kuruldu. Olasılık her gün yalnız o güne kadarki "
                "getirilerle güncellenir. Bağlı araştırmada bu gösterge krizleri önceden haber vermedi "
                "(isabet şansla aynı düzeyde); “şu anki durum”un özetidir, öngörü değildir.")

    # ----------------------------------------------------------------- düşüş
    dd = rep.dd
    st.subheader("Zirveden ne kadar uzakta?")
    ui.finding(f"Fiyat şu an en yüksek seviyesinin {fmt.pct(abs(dd.current), 1)} altında."
               if dd.current < -0.05 else "Fiyat şu an zirvesinde.")
    ui.facts([("Şimdiki düşüş", fmt.pct(dd.current, 1, signed=True), ex.drawdown(dd.current, dd.worst)),
              ("Tarihteki en büyük düşüş", fmt.pct(dd.worst, 1, signed=True)),
              ("O düşüşün zirvesi → dibi", f"{fmt.day(dd.peak_date)} → {fmt.day(dd.worst_date)}"),
              ("Zirveye dönüş", fmt.day(dd.recovered) if dd.recovered is not None else "henüz dönmedi")])
    _plot(charts.drawdown_chart(dd.series), "risk_drawdown")
    with st.expander("Tarihteki en kötü 5 gün"):
        ui.table(["Tarih", "Günlük değişim"], [[fmt.day(d), fmt.pct(x, 2, signed=True)] for d, x in rep.worst.items()])

    for m in rep.messages:
        ui.note(m)
    ui.note(f"Hesaplar indirilen tüm geçmişle ({fmt.day(v.full.index[0])} – {fmt.day(v.full.index[-1])}) yapılır; "
            "Ayarlar'daki başlangıç tarihi bu sekmeyi etkilemez. Yatırım tavsiyesi değildir.")
