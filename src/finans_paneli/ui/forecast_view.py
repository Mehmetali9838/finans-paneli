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
from .. import genc_pay as gp
from .. import probabilistic as pr
from ..cleaning import PRICE_ADJUSTED
from . import components as ui
from . import explain as ex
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


@lru_cache(maxsize=1)
def young_validation() -> dict | None:
    """genc-pay-v1'in en son kilitli doğrulama raporu."""
    files = sorted((Path(__file__).resolve().parents[3] / "reports").glob(f"dogrulama_{gp.AD}__*.json"))
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else None


def forecast(v, fc: pr.Forecast | None, error: str = "", kind: str = "v1", aci_info=None) -> None:
    st.subheader("Tahmin")
    from .views import quality_badge
    quality_badge(v)
    if fc is None:
        st.warning(f"Tahmin üretilmedi: {error}")
        return
    if kind == "genc":
        young_forecast(v, fc, error)
        return
    h, d = fc.horizon, v.decimals
    if aci_info is not None:
        ui.explainers([("Bu payın isabetine göre ayarlandı", ex.aci(aci_info, v.asset.name))])
    _fan(v, fc)

    where = scope(v.asset.symbol, h, v.quality.price_basis, v.full["price"], v.res.is_demo)
    ui.facts([("Son gözlem", fmt.day(fc.last_date)),
              ("Son fiyat", f"{fmt.num(fc.last_price, d)} {v.currency}"),
              ("Oynaklık", f"Uzun dönemin {fmt.num(fc.state)} katı", ex.state(fc.state)),
              ("Veri durumu", v.data_state[0], ex.data_state(v.data_state[0])),
              ("Doğrulama", where.label, ex.validation_status(where.label, where.detail)),
              ("Üretim zamanı", fmt.stamp(fc.generated_at))]
             + ([("Kalibrasyon ayarı", f"×{fmt.num(aci_info.scale, 2)} (aci-v1)", ex.aci(aci_info, v.asset.name))]
                if aci_info is not None else []))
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


def _fan(v, fc: pr.Forecast) -> None:
    h, d, cur, p, r = fc.horizon, v.decimals, v.currency, fc.prices(), (np.exp(fc.returns()) - 1) * 100
    name = v.asset.name
    lo, hi = pr.BANDS[90]
    ui.lesson("Bu bölüm ne anlatıyor?",
              f"Önümüzdeki {h} işlem gününde fiyatın hangi aralıkta kalabileceğini olasılıklarıyla gösterir. "
              "Yön tahmini yapmaz: “yükselir” ya da “düşer” demez, ne kadar oynayabileceğini söyler.",
              f"{name} bugün {fmt.num(fc.last_price, d)} {cur}. {h} gün sonra %90 olasılıkla "
              f"{fmt.num(p[lo], d)}–{fmt.num(p[hi], d)} {cur}: 10 benzer durumun yaklaşık 9'unda fiyat bu "
              "aralıkta kalır.", icon="◔")
    ui.headline(f"{h} işlem günü sonra %90 olasılık aralığı", f"{fmt.num(p[lo], d)} – {fmt.num(p[hi], d)}",
                cur, ex.interval(name, fc, d, cur))
    ui.scenarios([
        ("Kötü senaryo · %5", f"{fmt.num(p[lo], d)} {cur}", f"{fmt.pct(r[lo], 1, True)} · 20 durumdan 1'inde daha aşağı",
         ex.scenario("down", name, fc, d, cur), "down"),
        ("Orta değer", f"{fmt.num(p[pr.MEDIAN], d)} {cur}", f"{fmt.pct(r[pr.MEDIAN], 1, True)} · yön tahmini değildir",
         ex.scenario("mid", name, fc, d, cur), "mid"),
        ("İyi senaryo · %95", f"{fmt.num(p[hi], d)} {cur}", f"{fmt.pct(r[hi], 1, True)} · 20 durumdan 1'inde daha yukarı",
         ex.scenario("up", name, fc, d, cur), "up"),
    ])
    chart, ranges = st.columns([3, 2], gap="medium")
    with chart, st.container(key="reveal_fan"):
        st.plotly_chart(charts.fan_chart(v.full["price"], fc, d), width="stretch", theme=None,
                        config=charts.CONFIG, key="fan")
    with ranges:
        plain = {50: "2 durumdan 1'inde", 80: "5 durumdan 4'ünde", 90: "10 durumdan 9'unda"}
        rows = [[f"%{level}", f"{fmt.num(p[a], d)} – {fmt.num(p[b], d)}",
                 f"{fmt.pct(r[a], 1, True)} / {fmt.pct(r[b], 1, True)}", plain[level]]
                for level, (a, b) in pr.BANDS.items()]
        rows.append(["Orta değer", fmt.num(p[pr.MEDIAN], d), fmt.pct(r[pr.MEDIAN], 1, True), "yarı yarıya"])
        ui.table(["Olasılık", f"Fiyat ({cur})", "Getiri", "Ne demek"], rows)
        ui.note("Grafikte koyu bant %50, açılan bantlar %80 ve %90 aralıktır; kesikli çizgi orta değerdir. "
                "Orta değer bir yön tahmini değildir: yön öngörüsünde beceri bulunamadı.")


def young_forecast(v, fc: pr.Forecast, why: str) -> None:
    """Kısa geçmişli BIST payı: genc-pay-v1 (yalnız kilitli doğrulamada kabul edilen ufuklarda çağrılır)."""
    st.info("Bu pay yeni: olasılıksal v1 için geçmiş yetmiyor, bu yüzden kısa geçmiş modeli kullanılıyor. "
            "Aralığın genişliği payın kendi son haftalarındaki oynaklıktan, şekli başka yeni payların ilk iki "
            "yılındaki hatalarından gelir.")
    _fan(v, fc)
    d, h = v.decimals, fc.horizon
    ui.facts([("Son gözlem", fmt.day(fc.last_date)),
              ("Son fiyat", f"{fmt.num(fc.last_price, d)} {v.currency}"),
              ("Oynaklık (yıllık)", fmt.pct(fc.annual_vol * 100, 1), ex.annual_vol(fc.annual_vol, v.asset.name)),
              ("Gözlem", fmt.num(len(v.full), 0)),
              ("Doğrulama", "Kısa geçmiş modeli: doğrulandı"),
              ("Üretim zamanı", fmt.stamp(fc.generated_at))])
    ui.note(why)
    ui.note(f"Model: {gp.AD}. Hedef: ln(P(t+{h}) / P(t)), {v.basis_text}. Kaynak: {v.res.provider_label}, "
            f"çekilme {fmt.stamp(v.res.fetched_at)} TSİ. Panel al/sat önerisi üretmez.")


def young_history(v) -> None:
    st.subheader("Kısa geçmiş modeli nasıl doğrulandı")
    rep = young_validation()
    res = rep["ufuklar"].get(str(v.horizon)) if rep else None
    if res is None:
        ui.note("Doğrulama kaydı bulunamadı.")
        return
    b = res["H1_beceri_vs_B"]
    ui.finding(f"Kilitli doğrulamada {res['pay']} yeni listelenmiş BIST payının ilk iki yılındaki "
               f"{fmt.num(res['tahmin'], 0)} tahminde %90'lık aralık {fmt.pct(res['kapsam_model']['90'], 1)} "
               f"tuttu (hedef %90).")
    ui.table(["Aralık", "Bu model", "Olgun paylardan ödünç şekil", "Oynaklıksız referans"],
             [[f"%{k}", fmt.pct(res["kapsam_model"][str(k)], 1), fmt.pct(res["kapsam_A"][str(k)], 1),
               fmt.pct(res["kapsam_B"][str(k)], 1)] for k in pr.BANDS])
    ui.table(["Yaş (gözlem)", "%90 aralığın tutma oranı", "Tahmin"],
             [[k, fmt.pct(x, 1) if x is not None else fmt.DASH, fmt.num(res["yas_dilimi_n"][k], 0)]
              for k, x in res["yas_dilimi_kapsam90"].items()])
    ui.note(f"Oynaklıksız referansa göre dağılım kazancı {fmt.pct(b['nokta'], 1, True)} "
            f"({fmt.pct(b['alt'], 1, True)} … {fmt.pct(b['ust'], 1, True)}). Bu payın kendi geçmiş testi "
            "henüz yapılamaz; canlı tahmin günlüğü yalnız olasılıksal v1 tahminlerini kaydeder.")
    with st.expander("Sınırlar"):
        ui.bullets([
            "Doğrulama evreni bugün işlem gören paylardır: halka arzdan sonra kötü gidip borsadan çıkan paylar "
            "yoktur (hayatta kalma yanlılığı).",
            "Başka pazardan geçen ya da uzun işlem yasağından dönen paylar da 'yeni' görünebilir.",
            "Halka arz sonrası tavan serileri gibi yönlü hareketler öngörülmez; model yalnız aralık verir.",
            f"Protokol ve model, sonuçlardan önce commit {rep['kilit_commit'][:7]} ile kilitlendi.",
        ])


def history(v, bt: pr.Backtest | None, aci_info=None) -> None:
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
        hit = int(round(c90 / 100 * bt.n))
        ui.lesson("Bu bölüm ne anlatıyor?",
                  "Model geçmişte, her gün yalnızca o güne kadarki veriyle tahmin verseydi aralıklar ne sıklıkla "
                  "tutardı? Hedef %90'lık aralığın gerçekten 10 durumun 9'unda tutmasıdır.",
                  f"{v.asset.name}: {fmt.day(bt.start)} – {fmt.day(bt.end)} arasındaki {fmt.num(bt.n, 0)} tahminden "
                  f"{fmt.num(hit, 0)} tanesinde fiyat %90 aralığın içinde kaldı ({fmt.pct(c90, 1)}).", icon="↺")
        ui.explainers([("Tutma oranı", ex.coverage(c90, bt.n, hit))])
        ui.finding(text)

    if res:
        own = (lambda k: fmt.pct(bt.coverage[k], 1) if bt else fmt.DASH)
        ui.table(["Aralık", "Bu varlıkta tuttu", f"{res['varlik']} doğrulama varlığında", "Önceki yöntem"],
                 [[f"%{k}", own(k), fmt.pct(res["kapsam_yeni"][str(k)], 1),
                   fmt.pct(res["kapsam_eski"][str(k)], 1)] for k in pr.BANDS])
        names = ("Sakin piyasa", "Normal piyasa", "Çalkantılı piyasa")
        ui.section("Piyasa durumuna göre", "Riskin yükseldiği anda aralık da genişliyor mu?", info=ex.regimes())
        if aci_info is not None and aci_info.cover_aci is not None:
            ui.note(f"Uyarlanır kalibrasyonla (aci-v1) %90 aralık bu payda aynı dönemde "
                    f"{fmt.pct(aci_info.cover_aci, 1)} tuttu (ayarsız {fmt.pct(aci_info.cover_v1, 1)}, "
                    f"{fmt.num(aci_info.n, 0)} tahmin).")
        ui.table(["%90 aralığın tutma oranı", "Bu model", "Önceki yöntem", "Sabit genişlikli referans"],
                 [[n, fmt.pct(a, 1), fmt.pct(b, 1), fmt.pct(c, 1)]
                  for n, a, b, c in zip(names, res["rejim90_yeni"], res["rejim90_eski"], res["rejim90_ref"])])
        ui.note("Hedef %90: yakın olan iyidir. Asıl kazanç çalkantılı dönemde: sabit aralıklar riski tam da "
                "yükseldiği anda olduğundan düşük gösterir.")

    if bt is not None:
        t = bt.table
        ui.note(f"Her gün o günkü veriyle verilen %80 ve %90 aralık ile {bt.horizon} gün sonra gerçekleşen "
                "getiri (%). Turuncu noktalar %90 aralığın dışında kalanlardır.")
        with st.container(key="reveal_bands"):
            st.plotly_chart(charts.band_history(t), width="stretch", theme=None, config=charts.CONFIG,
                            key="band_history")
        err = ex.median_error(bt.median_mae, bt.naive_mae)
        ui.facts([("Test dönemi", f"{fmt.day(bt.start)} – {fmt.day(bt.end)}"),
                  ("Tahmin sayısı", fmt.num(bt.n, 0)),
                  ("Dağılım kazancı", fmt.pct(bt.skill, 1, True), ex.skill(bt.skill)),
                  ("Orta değer hatası", fmt.num(bt.median_mae, 3), err),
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


def record(v, fc: pr.Forecast, bt: pr.Backtest | None, kind: str = "v1") -> dict:
    """Tahminin tekrar üretilebilir kaydı."""
    if kind == "genc":
        where = Scope("Kısa geçmiş modeli: doğrulandı", "", False)
    else:
        where = scope(v.asset.symbol, fc.horizon, v.quality.price_basis, v.full["price"], v.res.is_demo)
    return {"model": gp.AD if kind == "genc" else pr.coefficients()["ad"], "sembol": v.asset.symbol, "uretim_zamani_utc": fc.generated_at,
            "son_gozlem": f"{fc.last_date:%Y-%m-%d}", "son_fiyat": fc.last_price, "ufuk": fc.horizon,
            "hedef": f"ln(P_(t+{fc.horizon})/P_t), {v.quality.price_basis}", "kantiller": pr.TAUS.tolist(),
            "log_getiri": fc.returns().tolist(), "fiyat": fc.prices().tolist(),
            "kaynak": v.res.provider_label, "cekilme_zamani": v.res.fetched_at.isoformat(),
            "eski_veri": bool(v.res.is_stale), "dogrulama_durumu": where.label,
            "gecmis_kapsam": bt.coverage if bt else None}


# ----------------------------------------------------------------- canlı tahmin günlüğü
def journal_section(v, fc: pr.Forecast | None, status: str, df: pd.DataFrame, everything: pd.DataFrame,
                    chain: tuple[bool, int, str]) -> None:
    from .. import journal as jr
    st.subheader("Canlı tahmin günlüğü")
    ui.lesson("Bu bölüm ne anlatıyor?",
              "Geçmiş test, modelin geçmişte nasıl çalışacağını gösterir. Günlük ise tahmini sonuç belli olmadan "
              "kaydeder ve vadesi dolunca gerçekleşenle puanlar. Gerçek başarının dürüst ölçüsü budur.",
              f"Bugün verilen {v.horizon} günlük tahmin kaydedilir; {v.horizon} işlem günü sonra fiyatın %90 "
              "aralığa girip girmediği işaretlenir. Kayıtlar zincirlenir, sonradan değiştirilemez.", icon="≡")
    ui.explainers([("Canlı günlük", ex.journal())])
    if status:
        ui.note(status)
    ok, n_rows, bad = chain
    if not ok:
        st.error(f"Günlük zinciri bozuk: {bad} kimlikli satır ya da öncesi sonradan değiştirilmiş. "
                 "Bu günlüğün sonuçlarına güvenmeyin.")
    s = jr.summarize(df)
    if s.n_total == 0:
        return
    ui.facts([("Bu varlıkta kayıt", fmt.num(s.n_total, 0)), ("Puanlanan", fmt.num(s.n_scored, 0)),
              ("Vadesi bekleyen", fmt.num(s.n_pending, 0)),
              ("Koşulsuz dağılıma göre beceri", fmt.pct(s.skill, 1, signed=True) if s.skill is not None else fmt.DASH)])
    if s.n_scored:
        hit90, n, _ = s.coverage[90]
        ui.finding(f"Günlükte vadesi dolan {n} tahminin {hit90}'inde gerçekleşen değer %90'lık aralığın içinde kaldı "
                   f"({fmt.pct(hit90 / n * 100, 0)}; hedef %90).")
        ui.table(["Aralık", "Beklenen", "Gerçekleşen", "İsabet / tahmin", "Binom p"],
                 [[f"%{lv}", fmt.pct(lv, 0), fmt.pct(h / max(m, 1) * 100, 1), f"{h} / {m}", fmt.num(p, 3)]
                  for lv, (h, m, p) in s.coverage.items()])
        ui.note("p < 0,05: aralıklar bu varlıkta beklenenden belirgin dar ya da geniş. Ardışık günlerin vadeleri üst "
                f"üste bindiği için isabetler bağımsız değildir; p değeri iyimserdir. PIT dağılımı (5 dilim, iyi "
                f"kalibrasyonda eşit): {' · '.join(str(x) for x in s.pit_hist)}.")
    else:
        first = pd.to_datetime(df["koken"]).min() + pd.offsets.BDay(int(df["ufuk"].min()))
        ui.note(f"Henüz vadesi dolan tahmin yok; ilk puan yaklaşık {fmt.day(first)} sonrasında.")
    with st.expander(f"Kayıtlar (son {min(len(df), 30)} / {len(df)})"):
        rows = []
        for _, e in df.sort_values("kayit_utc").iloc[::-1].iloc[:30].iterrows():
            q = np.asarray(e["kantiller"], float)
            lo, hi = pr.BANDS[90]
            band = f"{fmt.num(e['koken_fiyat'] * np.exp(q[lo]), v.decimals)} – {fmt.num(e['koken_fiyat'] * np.exp(q[hi]), v.decimals)}"
            scored = e.get("durum") == "puanlandı"
            rows.append([f"{pd.Timestamp(e['kayit_utc']).tz_convert('Europe/Istanbul'):%d.%m.%Y %H:%M}", fmt.localize_dates(e["koken"]), str(e["ufuk"]),
                         band,
                         fmt.localize_dates(e["vade"]) if scored else ("puanlanamaz" if e.get("durum") == "puanlanamaz"
                                                                      else "bekliyor"),
                         fmt.pct((e["vade_fiyat_orani"] - 1) * 100, 2, signed=True) if scored else fmt.DASH,
                         ("içinde" if e["icinde90"] else "dışında") if scored else fmt.DASH])
        ui.table(["Kayıt (TSİ)", "Köken", "Ufuk", "%90 aralık (fiyat)", "Vade", "Gerçekleşen", "%90 aralık"], rows, text=True)
        ui.note("Aralık köken günü fiyatına göredir. Gerçekleşen değişim puanlama anındaki seriden hesaplanır "
                "(temettü düzeltmesi geçmiş fiyatları sonradan ölçekleyebilir, oranı değiştirmez).")
    if everything is not None and len(everything) and everything["sembol"].nunique() > 1:
        with st.expander("Tüm varlıklar"):
            rows = []
            for sym, g in everything.groupby("sembol"):
                t = jr.summarize(g)
                h90, n90, _ = t.coverage.get(90, (0, 0, 1.0))
                rows.append([sym, fmt.num(t.n_total, 0), fmt.num(t.n_scored, 0),
                             fmt.pct(h90 / n90 * 100, 1) if n90 else fmt.DASH,
                             fmt.pct(t.skill, 1, signed=True) if t.skill is not None else fmt.DASH])
            ui.table(["Sembol", "Kayıt", "Puanlanan", "%90 aralık tuttu", "Beceri"], rows, text=True)
    ui.note(f"Günlük {n_rows} satır; her satır öncekinin özetini taşır (SHA-256 zinciri), sonradan düzeltme "
            "fark edilir. Demo, eski ya da geçmişe çekilmiş veriyle üretilen tahmin yazılmaz. Dosya: data/journal/.")
