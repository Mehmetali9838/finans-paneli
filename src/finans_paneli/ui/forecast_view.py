"""Olasılıksal tahminin gösterimi.

Kurallar: önce aralık, sonra orta değer. Yön oku, yükseliş olasılığı ve al/sat işareti yok (yön becerisi
gösterilemedi). Her aralığın yanında geçmişte ne kadar tuttuğu ve hangi kapsamda doğrulandığı yazar.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from .. import charts
from .. import probabilistic as pr
from ..cleaning import PRICE_ADJUSTED
from . import components as ui
from . import fmt

REPORT = (Path(__file__).resolve().parents[3] / "reports"
          / "dogrulama_olasiliksal-v1__20261122-162204.json")
JUMP_LIMIT = 0.5        # protokoldeki veri kalitesi dışlama sınırı (günlük log getiri)
OVER_COVERAGE = 95.0    # %90 aralık bundan çok tuttuysa "fazla geniş"
UNDER_COVERAGE = 85.0   # bundan az tuttuysa "fazla dar"


@lru_cache(maxsize=1)
def validation() -> dict | None:
    try:
        return json.loads(REPORT.read_text(encoding="utf-8"))
    except OSError:
        return None


@dataclass(frozen=True)
class Scope:
    label: str
    detail: str
    warn: bool


def recent_jumps(price: pd.Series, horizon: int) -> pd.Series:
    """Tahmin penceresine giren, protokolün veri hatası saydığı hareketler."""
    r = np.log(price).diff().iloc[-(pr.WINDOW + horizon):]
    return r[r.abs() > JUMP_LIMIT]


def scope(symbol: str, horizon: int, basis: str, price: pd.Series, demo: bool = False) -> Scope:
    """Bu tahmin, doğrulamanın kapsamında mı?"""
    if demo:
        return Scope("Sentetik veri", "DEMO serisinde doğrulama anlamlı değildir.", True)
    report = validation()
    res = report["ufuklar"].get(str(horizon)) if report else None
    if res is None:
        return Scope("Doğrulanmadı", "Doğrulama kaydı bulunamadı.", True)
    jumps = recent_jumps(price, horizon)
    if len(jumps):
        days = ", ".join(fmt.day(d) for d in jumps.index[:3])
        return Scope("Veri kalitesi sorunlu",
                     f"{days} tarihinde %50'yi aşan günlük hareket var (çoğunlukla işlenmemiş bedelsiz veya "
                     "bölünme). Doğrulamada bu tür seriler dışlandı; aralıklar güvenilir değildir.", True)
    if basis != PRICE_ADJUSTED:
        return Scope("Kapsam dışı", "Doğrulama düzeltilmiş kapanışla yapıldı; şu an ham kapanış seçili.", True)
    if not res["dogrulandi"]:
        return Scope("Doğrulanamadı", "Bu ufukta önceden yazılan kabul koşulları sağlanmadı.", True)
    if horizon == 20:
        return Scope("Sınırda doğrulandı",
                     "20 günde kazancın güven aralığı sıfıra çok yakın; bozuk veri nedeniyle dışlanan seriler "
                     "eklenince anlamlılık kayboluyor.", True)
    if symbol in res["varliklar"]:
        return Scope("Doğrulandı", "Bu varlık, model kilitlendikten sonra test edilen 90 varlıktan biri.", False)
    if symbol in pr.coefficients()["varliklar"]:
        return Scope("Geliştirme varlığı",
                     "Model bu varlığın 2022 sonuna kadarki verisiyle geliştirildi; bağımsız doğrulama diğer "
                     "90 varlıkta yapıldı.", False)
    return Scope("Evren dışı", "Yöntem başka 90 varlıkta doğrulandı; bu sembol aralarında değildi.", True)


def forecast(v, fc: pr.Forecast | None, error: str = "") -> None:
    st.subheader("Tahmin")
    from .views import quality_badge
    quality_badge(v)
    if fc is None:
        st.warning(f"Tahmin üretilmedi: {error}")
        return
    h, d, p, r = fc.horizon, v.decimals, fc.prices(), (np.exp(fc.returns()) - 1) * 100
    lo, hi = pr.BANDS[90]
    ui.headline(f"{h} işlem günü sonra %90 olasılık aralığı", f"{fmt.num(p[lo], d)} – {fmt.num(p[hi], d)}",
                v.currency)
    chart, ranges = st.columns([3, 2], gap="medium")
    with chart:
        st.plotly_chart(charts.fan_chart(v.full["price"], fc, d), width="stretch", theme=None,
                        config=charts.CONFIG, key="fan")
    with ranges:
        rows = [[f"%{level}", f"{fmt.num(p[a], d)} – {fmt.num(p[b], d)}",
                 f"{fmt.pct(r[a], 1, True)} / {fmt.pct(r[b], 1, True)}"]
                for level, (a, b) in pr.BANDS.items()]
        rows.append(["Orta değer", fmt.num(p[pr.MEDIAN], d), fmt.pct(r[pr.MEDIAN], 1, True)])
        ui.table(["Olasılık", f"Fiyat ({v.currency})", "Getiri"], rows)
        ui.note("Orta değer bir yön tahmini değildir: yön öngörüsünde beceri bulunamadı.")

    where = scope(v.asset.symbol, h, v.quality.price_basis, v.full["price"], v.res.is_demo)
    ui.facts([("Son gözlem", fmt.day(fc.last_date)),
              ("Son fiyat", f"{fmt.num(fc.last_price, d)} {v.currency}"),
              ("Oynaklık", f"Uzun dönemin {fmt.num(fc.state)} katı"),
              ("Veri durumu", v.data_state[0]),
              ("Doğrulama", where.label),
              ("Üretim zamanı", fmt.stamp(fc.generated_at))])
    if where.warn:
        st.warning(f"{where.label}: {where.detail}")
    else:
        ui.note(where.detail)
    if v.day_open:
        ui.note("Yahoo bu kurda günlük “kapanış” yerine gün başı kurunu veriyor. Başlangıç fiyatı da hedef de "
                "gün başı kurudur; gün içindeki son hareketler tahminde yoktur.")
    ui.note(f"Model: olasılıksal v1 (üç dağılım tahmininin eşit ağırlıklı ortalaması). Hedef: "
            f"ln(P(t+{h}) / P(t)), {v.basis_text}. Kaynak: {v.res.provider_label}, çekilme "
            f"{fmt.stamp(v.res.fetched_at)} TSİ. Panel al/sat önerisi üretmez.")


def history(v, bt: pr.Backtest | None) -> None:
    st.subheader("Geçmiş test başarısı")
    report = validation()
    res = report["ufuklar"].get(str(v.horizon)) if report else None
    if bt is None:
        ui.note("Bu varlıkta 2023 sonrası test için yeterli geçmiş yok; aşağıdaki sayılar yalnızca doğrulama "
                "varlıklarına aittir.")
    else:
        c90 = bt.coverage[90]
        period = f"{fmt.day(bt.start)} – {fmt.day(bt.end)}"
        if c90 > OVER_COVERAGE:
            text = f"Aralıklar bu varlıkta fazla geniş: %90'lık aralık gerçekte {fmt.pct(c90, 1)} tuttu."
        elif c90 < UNDER_COVERAGE:
            text = (f"Aralıklar bu varlıkta fazla dar: %90'lık aralık yalnızca {fmt.pct(c90, 1)} tuttu. "
                    "Riski olduğundan düşük gösterir.")
        else:
            text = f"%90'lık aralık bu varlıkta {fmt.pct(c90, 1)} tuttu ({period}, {bt.n} tahmin)."
        ui.finding(text)

    if res:
        own = (lambda k: fmt.pct(bt.coverage[k], 1) if bt else fmt.DASH)
        ui.table(["Aralık", "Bu varlıkta tuttu", f"{res['varlik']} doğrulama varlığında", "Önceki yöntem"],
                 [[f"%{k}", own(k), fmt.pct(res["kapsam_yeni"][str(k)], 1),
                   fmt.pct(res["kapsam_eski"][str(k)], 1)] for k in pr.BANDS])
        names = ("Sakin piyasa", "Normal piyasa", "Çalkantılı piyasa")
        ui.table(["%90 aralığın tutma oranı", "Bu model", "Önceki yöntem", "Sabit genişlikli referans"],
                 [[n, fmt.pct(a, 1), fmt.pct(b, 1), fmt.pct(c, 1)]
                  for n, a, b, c in zip(names, res["rejim90_yeni"], res["rejim90_eski"], res["rejim90_ref"])])
        ui.note("Hedef %90: yakın olan iyidir. Asıl kazanç çalkantılı dönemde: sabit aralıklar riski tam da "
                "yükseldiği anda olduğundan düşük gösterir.")

    if bt is not None:
        t = bt.table
        ui.note(f"Her gün o günkü veriyle verilen %80 ve %90 aralık ile {bt.horizon} gün sonra gerçekleşen "
                "getiri (%). Turuncu noktalar %90 aralığın dışında kalanlardır.")
        st.plotly_chart(charts.band_history(t), width="stretch", theme=None, config=charts.CONFIG,
                        key="band_history")
        ui.facts([("Test dönemi", f"{fmt.day(bt.start)} – {fmt.day(bt.end)}"),
                  ("Tahmin sayısı", fmt.num(bt.n, 0)),
                  ("Dağılım kazancı", fmt.pct(bt.skill, 1, True)),
                  ("Orta değer hatası", fmt.num(bt.median_mae, 3)),
                  ("Değişim yok hatası", fmt.num(bt.naive_mae, 3))])
        ui.note("Dağılım kazancı: sabit genişlikli referansa göre pinball kaybındaki azalma. Orta değerin "
                "hatası “fiyat değişmez” varsayımıyla pratikte aynıdır: bu model fiyatı değil riski öngörür.")

    with st.expander("Model nasıl çalışıyor ve nasıl doğrulandı"):
        ui.bullets([
            "Üç dağılım tahmininin kantilleri eşit ağırlıkla ortalanır: EWMA oynaklıklı süzülmüş tarihsel "
            "benzetim, HExp oynaklıklı süzülmüş tarihsel benzetim ve son 1250 günün koşulsuz dağılımı.",
            "Katsayılar 10 varlığın 31.12.2022'ye kadarki verisiyle öğrenildi ve donduruldu.",
            "Protokol, model ve kabul koşulları commit 0d814e6 ile kilitlendi; doğrulama varlıklarının fiyat "
            "geçmişi bundan sonra çekildi. Sonuçtan sonra hiçbir parametre değiştirilmedi.",
            "Sınır: varlıklar görülmemişti ancak 2023–2026 dönemi kör değildi. Katalogda yalnızca bugün işlem "
            "gören şirketler olduğundan hayatta kalma yanlılığı vardır.",
            "Bu bir güven yüzdesi değildir: oranlar geçmişte gerçekleşen tutma oranlarıdır, gelecek için "
            "garanti vermez.",
        ])
        if res:
            b, o = res["beceri"], res["beceri_eski"]
            span = lambda x: (f"{fmt.pct(x['nokta'], 2, True)} "  # noqa: E731
                              f"({fmt.pct(x['alt'], 2, True)} … {fmt.pct(x['ust'], 2, True)})")
            ui.table(["Doğrulama ölçüsü", "Sonuç"], [
                ["Sabit referansa göre kazanç (%98,3 aralık)", span(b)],
                ["Önceki yönteme göre kazanç (%98,3 aralık)", span(o)],
                ["Kazanç sağlanan varlık", f"{res['iyilesen_varlik']} / {res['varlik']}"],
                ["Tahmin sayısı", fmt.num(res["tahmin"], 0)],
                ["Orta değer hatası / değişim yok", fmt.pct(res["mae_orani"], 1)],
            ])


def record(v, fc: pr.Forecast, bt: pr.Backtest | None) -> dict:
    """Tahminin tekrar üretilebilir kaydı."""
    where = scope(v.asset.symbol, fc.horizon, v.quality.price_basis, v.full["price"], v.res.is_demo)
    return {"model": pr.coefficients()["ad"], "sembol": v.asset.symbol, "uretim_zamani_utc": fc.generated_at,
            "son_gozlem": f"{fc.last_date:%Y-%m-%d}", "son_fiyat": fc.last_price, "ufuk": fc.horizon,
            "hedef": f"ln(P_(t+{fc.horizon})/P_t), {v.quality.price_basis}", "kantiller": pr.TAUS.tolist(),
            "log_getiri": fc.returns().tolist(), "fiyat": fc.prices().tolist(),
            "kaynak": v.res.provider_label, "cekilme_zamani": v.res.fetched_at.isoformat(),
            "eski_veri": bool(v.res.is_stale), "dogrulama_durumu": where.label,
            "gecmis_kapsam": bt.coverage if bt else None}
