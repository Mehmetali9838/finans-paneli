"""ⓘ açıklamaları: her ölçü için tanım, O ANKİ varlığın sayılarıyla örnek ve dikkat edilecek nokta.

Metinler günlük dille yazılır; örnekler ekranda görünen sayıların aynısını kullanır ki okuyan "bu sayı benim
için ne demek" sorusunun cevabını doğrudan görsün. Hepsi ``components.info_html`` ile HTML-escape edilir.
"""

from __future__ import annotations

import numpy as np

from .. import probabilistic as pr
from . import fmt
from .components import info_html


def _price(x: float, d: int, cur: str) -> str:
    return f"{fmt.num(x, d)} {cur}"


# ----------------------------------------------------------------- tahmin
def interval(name: str, fc: pr.Forecast, d: int, cur: str, level: int = 90) -> str:
    a, b = pr.BANDS[level]
    p = fc.prices()
    out = 100 - level
    return info_html(
        f"%{level} olasılık aralığı",
        f"{fc.horizon} işlem günü sonra fiyatın %{level} olasılıkla içinde kalacağı aralık. Model fiyatın "
        "nereye gideceğini değil, ne kadar oynayabileceğini ölçer.",
        f"{name} bugün {_price(fc.last_price, d, cur)}. {fc.horizon} gün sonra fiyat %{level} olasılıkla "
        f"{fmt.num(p[a], d)} ile {fmt.num(p[b], d)} {cur} arasında. 100 benzer durumdan yaklaşık {level} "
        f"tanesinde fiyat bu aralıkta kalır, {out} tanesinde dışına çıkar (yarısı altına, yarısı üstüne).",
        "Aralığın dışına çıkıldığında ne kadar çıkılacağını söylemez. Geçmiş davranışa dayanır; ani haber, "
        "karar ya da kriz aralığı bozabilir.")


def scenario(kind: str, name: str, fc: pr.Forecast, d: int, cur: str) -> str:
    p, r = fc.prices(), (np.exp(fc.returns()) - 1) * 100
    if kind == "down":
        i = pr.BANDS[90][0]
        return info_html(
            "Kötü senaryo (%5 alt sınır)",
            "Olasılıkların en alttaki %5'lik dilimi: fiyatın bunun altına inme olasılığı yaklaşık %5'tir.",
            f"{name} için {fc.horizon} gün sonra {_price(p[i], d, cur)} ({fmt.pct(r[i], 1, True)}). 20 benzer "
            "durumun yaklaşık 1'inde fiyat bunun da altında kapanır.",
            "En kötü durum değildir; kriz günlerinde kayıp bu eşiği aşabilir. Risk sekmesindeki ES, eşik "
            "aşıldığında ortalama kaybı gösterir.")
    if kind == "up":
        i = pr.BANDS[90][1]
        return info_html(
            "İyi senaryo (%95 üst sınır)",
            "Olasılıkların en üstteki %5'lik dilimi: fiyatın bunun üstüne çıkma olasılığı yaklaşık %5'tir.",
            f"{name} için {fc.horizon} gün sonra {_price(p[i], d, cur)} ({fmt.pct(r[i], 1, True)}). 20 benzer "
            "durumun yaklaşık 1'inde fiyat bunun da üstünde kapanır.",
            "Hedef fiyat değildir; yalnızca olası hareketin üst ucudur.")
    i = pr.MEDIAN
    return info_html(
        "Orta değer (medyan)",
        "Olasılıkların tam ortası: fiyatın bunun üstünde ya da altında kapanma olasılığı yarı yarıyadır.",
        f"{name} için {_price(p[i], d, cur)} ({fmt.pct(r[i], 1, True)}). Bugünkü fiyata çok yakın olması "
        "normaldir: kısa vadede yön neredeyse yazı-turadır.",
        "Yön tahmini değildir. Geçmiş testte orta değerin hatası “fiyat değişmez” varsayımıyla aynı çıktı.")


def state(x: float) -> str:
    if not np.isfinite(x):
        return ""
    diff = (x - 1) * 100
    mood = ("normalden sakin, bu yüzden aralık normalden dar" if diff < -5 else
            "normalden çalkantılı, bu yüzden aralık normalden geniş" if diff > 5 else "normal düzeyde")
    return info_html(
        "Oynaklık durumu",
        "Son günlerdeki fiyat dalgalanmasının bu varlığın uzun dönem ortalamasına oranı. 1 = olağan; 1'den "
        "büyük = olağandan sert hareketler.",
        f"Şu an {fmt.num(x)} katı: piyasa {mood} ({fmt.pct(abs(diff), 0)} "
        f"{'daha az' if diff < 0 else 'daha çok'} dalgalanıyor).",
        "Oynaklık kümelenir: sert günleri genelde sert günler izler. Bu yüzden aralık her gün yeniden hesaplanır.")


def annual_vol(v: float, name: str) -> str:
    return info_html(
        "Yıllık oynaklık",
        "Fiyatın bir yılda tipik olarak ne kadar dalgalandığı. Yön söylemez, hareketin büyüklüğünü söyler.",
        f"{name} için %{fmt.num(v * 100, 0)}: tipik bir yılda fiyat kabaca ±%{fmt.num(v * 100, 0)} "
        "civarında dalgalanır; haftalık ölçekte bu yaklaşık ±%" + fmt.num(v * 100 / np.sqrt(52), 1) + ".",
        "Yeni halka arzlarda oynaklık genelde yüksektir ve zamanla azalır.")


def validation_status(label: str, detail: str) -> str:
    return info_html(
        "Doğrulama durumu",
        "Bu tahmin yönteminin, sonuçlar görülmeden kilitlenip hiç görmediği verilerle sınanıp sınanmadığı.",
        f"Bu varlık için: “{label}”. {detail}",
        "“Doğrulandı” garanti değildir; geçmişte aralıkların beklenen oranda tuttuğunu gösterir.")


def data_state(label: str) -> str:
    return info_html(
        "Veri durumu",
        "Fiyat verisinin ne kadar güncel olduğu. Eski veriyle üretilen tahmin, bugünü değil verinin son gününü "
        "anlatır.",
        f"Şu an: “{label}”. Güncel değilse üstteki “Yenile” ile yeni kapanış çekilebilir.",
        "Panel canlı fiyat göstermez; günlük kapanışlarla çalışır.")


# ----------------------------------------------------------------- geçmiş test
def coverage(c90: float, n: int, hit: int) -> str:
    return info_html(
        "Tutma oranı (kapsam)",
        "Geçmişte her gün o günün verisiyle verilen %90 aralıkların, gerçekleşen fiyatı ne sıklıkla içine "
        "aldığı. Hedef %90'dır: çok üstü aralığın fazla geniş, çok altı fazla dar olduğunu gösterir.",
        f"Bu varlıkta {fmt.num(n, 0)} tahminden {fmt.num(hit, 0)} tanesinde fiyat aralığın içinde kaldı: "
        f"{fmt.pct(c90, 1)}. " + ("Hedefe yakın: aralıklar iyi ayarlı." if 87 <= c90 <= 93 else
                                   "Hedeften uzak: aralıkları buna göre okuyun."),
        "Ardışık günlerin tahminleri üst üste bindiği için oran, aynı sayıda bağımsız deneme kadar kesin değildir.")


def skill(x: float) -> str:
    return info_html(
        "Dağılım kazancı (beceri)",
        "Modelin aralıklarının, her gün aynı genişlikte aralık veren basit bir yönteme göre ne kadar daha "
        "isabetli olduğu (pinball kaybındaki azalma).",
        f"{fmt.pct(x, 1, True)}: model sabit genişlikli yönteme göre "
        + (f"%{fmt.num(abs(x), 1)} daha isabetli." if x > 0 else f"%{fmt.num(abs(x), 1)} daha isabetsiz."),
        "Küçük görünür ama asıl fark çalkantılı dönemlerdedir: sabit aralıklar riski tam yükseldiği anda "
        "olduğundan düşük gösterir.")


def median_error(model: float, naive: float) -> str:
    return info_html(
        "Orta değer hatası ve “değişim yok” hatası",
        "Orta değer tek bir fiyat tahmini gibi kullanılsaydı ortalama yüzde kaç yanılırdı; karşılaştırma için "
        "“fiyat hiç değişmez” varsayımının hatası.",
        f"Orta değer ortalama %{fmt.num(model, 2)}, “değişim yok” %{fmt.num(naive, 2)} yanıldı: neredeyse "
        "aynı. Yani model yönü bilemez; değeri aralıklardadır.",
        "Bu yüzden panel al/sat önerisi ya da yön oku göstermez.")


def regimes() -> str:
    return info_html(
        "Sakin / normal / çalkantılı piyasa",
        "Günler, o günkü oynaklığın uzun dönem ortalamasına oranına göre üç gruba ayrılır (0,6 ve 1,2 "
        "eşikleriyle). Her grupta %90 aralığın ne sıklıkla tuttuğu ayrı ölçülür.",
        "Sabit genişlikli bir aralık sakin günlerde gereksiz geniş (%95), çalkantılı günlerde ise tehlikeli "
        "biçimde dar (%82) kalır; bu model üç grupta da %90'a yakındır.",
        "Asıl değer, riskin yükseldiği anda aralığın da genişlemesidir.")


# ----------------------------------------------------------------- canlı günlük
def journal() -> str:
    return info_html(
        "Canlı tahmin günlüğü",
        "Panelin verdiği tahminler sonuç belli olmadan, değiştirilemez biçimde kaydedilir ve vadesi dolunca "
        "gerçekleşen fiyatla puanlanır.",
        "Bugün 5 günlük bir tahmin yazılırsa, 5 işlem günü sonra fiyatın %90 aralığa girip girmediği işaretlenir.",
        "Geçmiş test modelin geçmişte nasıl çalışacağını gösterir; günlük ise gerçek zamanlı, en dürüst ölçüdür.")
