"""Portföy sekmesi: çoklu varlık karşılaştırma, korelasyon, portföy riski ve risk katkısı."""

from __future__ import annotations

import numpy as np
import streamlit as st

from .. import charts
from .. import portfolio as pf
from . import components as ui
from . import fmt

POSITION = 100_000
PORT = "__portfoy__"
PORT_COLOR = "#f4f4f4"            # portföy çizgisi: kategorik yuvalardan ayrı, nötr açık ton


def _plot(fig, key: str) -> None:
    with st.container(key=f"reveal_{key}"):
        _plot_raw(fig, key)


def _plot_raw(fig, key: str) -> None:
    st.plotly_chart(fig, width="stretch", theme=None, config=charts.CONFIG, key=key)


def stable_colors(symbols: list[str]) -> dict[str, str]:
    """Renk varlığı izler, sırasını değil: bir varlık çıkarılınca diğerlerinin rengi değişmez."""
    slots = st.session_state.setdefault("pf_slots", {})
    for s in list(slots):
        if s not in symbols:
            slots.pop(s)
    for s in symbols:
        if s not in slots:
            used = set(slots.values())
            slots[s] = next(i for i in range(len(charts.SLOTS8)) if i not in used)
    return {s: charts.SLOTS8[slots[s]] for s in symbols}


def inputs(options: dict[str, str], default: list[str]) -> dict | None:
    """Seçim. Hesaplama yalnız düğmeyle yapılır (varlıklar indirilebilir); son hesaplanan istek döner.
    Ekrandaki seçim son hesaplanandan farklıysa bu söylenir."""
    # Sekme tembel çizildiği için durum ui.kept/ui.keep ile korunur (başka sekmeye geçince kaybolmaz)
    ui.lesson("Bu sekme ne anlatıyor?",
              "Birden çok varlığı birlikte tuttuğunuzda getirinin, riskin ve kötü gün kaybının nasıl değiştiğini "
              "gösterir. Varlıkları ve ağırlıkları seçip düğmeye basın.",
              "%50 altın + %50 BIST 100: iki varlık aynı gün nadiren sert düştüğü için portföyün oynaklığı "
              "ikisinin ortalamasından düşük çıkar. Aradaki fark çeşitlendirme kazancıdır.", icon="◫")
    chosen = st.multiselect("Varlıklar (2–8)", list(options), format_func=options.get, max_selections=pf.MAX_ASSETS,
                            key="pf_assets",
                            **ui.kept("pf_assets", lambda x: all(s in options for s in x), default=default))
    c1, c2 = st.columns(2)
    base = c1.radio("Temel para birimi", pf.BASES, horizontal=True, key="pf_base",
                    format_func=lambda b: {"TRY": "TL", "USD": "USD"}[b], **ui.kept("pf_base", index=0))
    period = c2.selectbox("Karşılaştırma dönemi", list(pf.PERIODS), key="pf_period",
                          **ui.kept("pf_period", lambda x: x in pf.PERIODS, index=1))
    for k in ("pf_assets", "pf_base", "pf_period"):
        ui.keep(k)
    weights = {}
    if chosen:
        st.caption("Ağırlıklar (%): toplamı 100 olmak zorunda değil, oranlanır")
        cols = st.columns(4)
        for i, s in enumerate(chosen):
            weights[s] = cols[i % 4].number_input(options[s].split(" (")[0], min_value=0.0, max_value=100.0,
                                                  step=5.0, key=f"pf_w_{s}",
                                                  **ui.kept(f"pf_w_{s}", value=round(100 / len(chosen), 1)))
            ui.keep(f"pf_w_{s}")
    current = {"symbols": chosen, "base": base, "period": period, "weights": weights}
    if st.button("Karşılaştır ve portföy riskini hesapla", type="primary", key="pf_go"):
        if len(chosen) < 2:
            st.warning("En az iki varlık seçin.")
            return None
        st.session_state["pf_request"] = current
    req = st.session_state.get("pf_request")
    if req is not None and req != current:
        ui.note("Seçim son hesaplamadan farklı; aşağıdaki sonuçlar önceki seçime ait. Güncellemek için düğmeye basın.")
    return req


def results(r: pf.Result) -> None:
    from .glossary import render_terms
    from . import explain as ex
    with st.expander("Bu sekmedeki terimler ne demek? (kısa açıklama)"):
        render_terms("Portföy")
    syms = [c for c in r.P.columns]
    colors = {**stable_colors(syms), PORT: PORT_COLOR}
    cur = "TL" if r.base == "TRY" else "USD"
    for msg in r.skipped:
        ui.note(f"Dışarıda kaldı: {msg}")

    # ------------------------------------------------------------- karşılaştırma
    st.subheader("Karşılaştırma")
    t = r.table
    best = t.drop(index=PORT)["getiri"].idxmax()
    ui.finding(f"{r.period} içinde ({fmt.day(r.rebased.index[0])} – {fmt.day(r.rebased.index[-1])}, {cur} bazında) "
               f"en yüksek yıllık getiri {r.names[best]}: {fmt.pct(t.loc[best, 'getiri'], 1, signed=True)}. "
               f"Seçilen ağırlıklarla portföy: {fmt.pct(t.loc[PORT, 'getiri'], 1, signed=True)} yıllık, "
               f"oynaklık {fmt.pct(t.loc[PORT, 'oynaklik'], 1)}.")
    _plot(charts.performance_chart(r.rebased, r.names, colors), "pf_perf")
    ui.note(f"Her seri dönem başında 100'e eşitlendi; {cur} cinsinden. Açık renkli çizgi portföy (günlük yeniden "
            "dengelenen sabit ağırlıklar).")
    order = syms + [PORT]
    ui.table(["Varlık", "Yıllık getiri", "Yıllık oynaklık", "Getiri / oynaklık", "En büyük düşüş", "En kötü gün"],
             [[r.names[s], fmt.pct(t.loc[s, "getiri"], 1, signed=True), fmt.pct(t.loc[s, "oynaklik"], 1),
               fmt.num(t.loc[s, "oran"], 2), fmt.pct(t.loc[s, "dusus"], 1, signed=True),
               f"{fmt.pct(t.loc[s, 'en_kotu'], 1, signed=True)} ({fmt.day(t.loc[s, 'en_kotu_gun'])})"]
              for s in order], caption=f"Yalnız tüm varlıkların işlem gördüğü {len(r.rebased)} gün")

    # ------------------------------------------------------------- korelasyon
    st.subheader("Birlikte mi hareket ediyorlar?")
    ui.explainers([("Korelasyon", ex.correlation())])
    off = lambda C: C.where(~np.eye(len(C), dtype=bool)).stack()          # noqa: E731
    calm, tense, recent = off(r.corr_normal).mean(), off(r.corr_stress).mean(), off(r.corr_recent).mean()
    since = fmt.day(r.P.index[0])
    ui.finding(f"{since} sonrasında varlıklar arası ortalama korelasyon normal günlerde {fmt.num(calm, 2)}, sepetin "
               f"en kötü %10'luk günlerinde {fmt.num(tense, 2)}. "
               + ("Kötü günlerde varlıklar daha çok birlikte düşüyor: çeşitlendirme tam ihtiyaç duyulduğunda zayıflıyor. "
                  if tense > calm + 0.05 else "Kötü günlerde korelasyon belirgin biçimde artmıyor. ")
               + f"Son bir yılın ortalaması {fmt.num(recent, 2)}.")
    c1, c2 = st.columns(2)
    with c1:
        st.caption(f"Normal günler (stres dışı, {since} sonrası)")
        _plot(charts.correlation_heatmap(r.corr_normal, r.names), "pf_corr_normal")
    with c2:
        st.caption(f"Stres günleri ({r.n_stress} gün)")
        _plot(charts.correlation_heatmap(r.corr_stress, r.names), "pf_corr_stress")
    ui.note("+1: hep birlikte hareket (kırmızı), 0: ilişkisiz (gri), −1: ters yönde (mavi). Günlük log getiri. "
            "Stres günü: eşit ağırlıklı sepetin en kötü %10'luk günleri. Uç günlerde oynaklık yüksek olduğundan "
            "korelasyon kısmen mekanik olarak da artar; bulgu yaklaşık okunmalı.")

    # ------------------------------------------------------------- risk katkısı
    st.subheader("Risk nereden geliyor?")
    ui.explainers([("Risk payı", ex.risk_share()), ("Çeşitlendirme oranı", ex.diversification(r.contrib.diversification))])
    ct = r.contrib.table
    top = ct["risk_payi"].idxmax()
    ui.finding(f"En büyük risk kaynağı {r.names[top]}: ağırlığı {fmt.pct(ct.loc[top, 'agirlik'], 0)}, riskteki payı "
               f"{fmt.pct(ct.loc[top, 'risk_payi'], 0)}. Portföyün yıllık oynaklığı {fmt.pct(r.contrib.sigma_p, 1)}; "
               f"varlıkların ağırlıklı ortalama oynaklığı bunun {fmt.num(r.contrib.diversification, 2)} katı. "
               "Aradaki fark çeşitlendirme kazancıdır.")
    _plot(charts.contribution_chart(ct, r.names), "pf_contrib")
    ui.table(["Varlık", "Ağırlık", "Yıllık oynaklık", "Marjinal katkı", "Risk katkısı", "Risk payı"],
             [[r.names[s], fmt.pct(ct.loc[s, "agirlik"], 1), fmt.pct(ct.loc[s, "oynaklik"], 1),
               fmt.pct(ct.loc[s, "marjinal"], 1), fmt.pct(ct.loc[s, "katki"], 2), fmt.pct(ct.loc[s, "risk_payi"], 1)]
              for s in ct.index],
             caption=f"Son {_cov_days(r)} ortak gün ({fmt.day(r.contrib.window_start)} – {fmt.day(r.contrib.window_end)})")
    ui.note("Risk payı = ağırlık × marjinal katkı / portföy oynaklığı; toplamı %100. Marjinal katkı: o varlığa küçük "
            "bir ağırlık eklemenin portföy oynaklığını ne kadar artırdığı. Çeşitlendirme oranı "
            f"{fmt.num(r.contrib.diversification, 2)} (1 = hiç çeşitlendirme yok).")

    # ------------------------------------------------------------- portföy riski
    st.subheader("Portföy kötü bir günde ne kadar kaybedebilir?")
    rep = r.risk
    if rep is None:
        ui.note(f"Portföy için risk modeli kurulamadı: {r.risk_error}")
        return
    v1, e1 = (np.exp(rep.now.var[0.01] / 100) - 1) * 100, (np.exp(rep.now.es[0.01] / 100) - 1) * 100
    ui.finding(f"100 işlem gününün yaklaşık 1'inde portföyün günlük kaybı {fmt.pct(abs(v1), 2)} eşiğini aşabilir; "
               f"aştığı günlerde ortalama kayıp {fmt.pct(abs(e1), 2)}. {fmt.num(POSITION, 0)} {cur} için eşik "
               f"{fmt.num(abs(v1) / 100 * POSITION, 0)} {cur}, ortalama kayıp {fmt.num(abs(e1) / 100 * POSITION, 0)} {cur}.")
    facts = [("Beklenen oynaklık (20 gün, yıllık)", fmt.pct(rep.vol.annual, 1)),
             ("Uzun dönem oynaklık", fmt.pct(rep.vol.long_run_annual, 1)),
             ("Şimdiki düşüş", fmt.pct(rep.dd.current, 1, signed=True)),
             ("En büyük düşüş", f"{fmt.pct(rep.dd.worst, 1, signed=True)} ({fmt.day(rep.dd.worst_date)})")]
    if rep.backtest is not None:
        for x in rep.backtest.rows:
            ok = x["kupiec_p"] >= 0.05 and x["cc_p"] >= 0.05
            facts.append((f"%{x['alpha'] * 100:g} VaR geriye dönük test",
                          f"{'geçti' if ok else 'geçemedi'}: {x['hits']} aşım, beklenen {fmt.num(x['expected'], 1)}"))
    ui.facts(facts)
    st.caption(f"Portföyün zirveden düşüşü: tüm ortak geçmiş ({fmt.day(rep.dd.series.index[0])} sonrası). "
               "Risk modelleri de bu geçmişle kurulur; yukarıdaki karşılaştırma yalnız seçilen dönemi kapsar.")
    _plot(charts.drawdown_chart(rep.dd.series), "pf_drawdown")
    ui.note("Risk sekmesindeki modeller portföy değer serisine uygulanır (HAR oynaklık, GJR-GARCH + filtrelenmiş "
            "tarihsel simülasyon VaR/ES, son ~3 yılda geriye dönük test). Ağırlıklar her gün sabit tutulur; "
            "işlem maliyeti ve vergi yoktur. Yatırım tavsiyesi değildir; en iyi ağırlık önerilmez.")


def _cov_days(r: pf.Result) -> int:
    return int(((r.P.index >= r.contrib.window_start) & (r.P.index <= r.contrib.window_end)).sum())
