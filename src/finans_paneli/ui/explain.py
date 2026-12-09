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


# ----------------------------------------------------------------- risk
def expected_vol(annual: float, long_run: float, daily: float) -> str:
    return info_html(
        "Beklenen oynaklık (20 gün)",
        "Önümüzdeki 20 işlem gününde fiyatın ne kadar dalgalanacağının tahmini, yıllık yüzdeye çevrilmiş. "
        "Yön söylemez; hareketlerin büyüklüğünü söyler.",
        f"Yıllık %{fmt.num(annual, 1)} ≈ tipik bir günde ±%{fmt.num(daily, 2)} hareket. 100.000 TL'lik bir "
        f"pozisyon tipik bir günde ±{fmt.num(daily / 100 * 100_000, 0)} TL oynar. Uzun dönem ortalaması "
        f"%{fmt.num(long_run, 1)}.",
        "Oynaklık yüksekken hem sert düşüş hem sert yükseliş olasılığı artar.")


def var(v1: float, e1: float, cur: str) -> str:
    loss = abs(v1) / 100 * 100_000
    return info_html(
        "VaR (riske maruz değer)",
        "Kötü günler için bir eşik: %1 VaR, 100 işlem gününün yaklaşık 99'unda günlük kaybın aşmayacağı sınırdır.",
        f"%1 VaR = %{fmt.num(abs(v1), 2)}. 100.000 {cur}'lik pozisyonda yarın 100 günden 1'inde "
        f"{fmt.num(loss, 0)} {cur}'den fazla kayıp beklenir; diğer 99 günde kayıp bundan azdır.",
        "VaR eşiği aşınca ne kadar kaybedileceğini söylemez; onu ES gösterir.")


def es(e1: float, cur: str) -> str:
    return info_html(
        "ES (beklenen kayıp)",
        "VaR eşiğinin aşıldığı o nadir kötü günlerde ortalama ne kadar kaybedildiği.",
        f"%1 ES = %{fmt.num(abs(e1), 2)}: 100 günden 1'ine denk gelen o kötü günlerde 100.000 {cur}'lik "
        f"pozisyon ortalama {fmt.num(abs(e1) / 100 * 100_000, 0)} {cur} kaybeder.",
        "Ortalama bir değerdir; tek bir kriz günü bunun da ötesine geçebilir.")


def persistence(x: float, half: float) -> str:
    hl = f"{fmt.num(half, 0)} gün" if np.isfinite(half) else "çok uzun"
    return info_html(
        "Şok kalıcılığı ve yarılanma süresi",
        "Sert bir günden sonra oynaklığın ne kadar yavaş normale döndüğü. 1'e yakın = şoklar uzun sürer.",
        f"Kalıcılık {fmt.num(x, 3)}: büyük bir şokun etkisi yaklaşık {hl} içinde yarıya iner.",
        "Yarılanma süresi uzunsa, kötü bir haberden sonra çalkantı haftalarca sürebilir.")


def var_test() -> str:
    return info_html(
        "VaR geriye dönük testi",
        "Geçmişte her gün o günün verisiyle hesaplanan VaR'ın kaç kez aşıldığı sayılır. %1 VaR'da 1000 günde "
        "yaklaşık 10 aşım beklenir.",
        "750 günde 7–8 aşım beklenirken 7 aşım olduysa model iyi ayarlıdır. 20 aşım olsaydı risk olduğundan "
        "düşük gösteriliyor demekti. Kupiec testi aşım sayısını, Christoffersen testi aşımların art arda "
        "gelip gelmediğini sınar; p ≥ 0,05 ise “geçti”.",
        "Geçmek garanti değildir; testler yalnızca geçmiş döneme dairdir.")


def regime(p: float) -> str:
    return info_html(
        "Gergin dönem olasılığı",
        "Model getirileri iki duruma ayırır: düşük oynaklıklı “sakin” ve yüksek oynaklıklı “gergin”. Bu sayı "
        "son günün gergin durumda olma olasılığıdır.",
        f"Şu an %{fmt.num(p * 100, 0)}: " + ("model piyasayı gergin görüyor; sert hareketler daha olası."
                                             if p >= 0.5 else "model piyasayı sakin görüyor."),
        "Düşüş tahmini değildir. Bağlı araştırmada bu gösterge krizleri önceden haber vermedi.")


def drawdown(cur_dd: float, worst: float) -> str:
    return info_html(
        "Düşüş (zirveden uzaklık)",
        "Fiyatın o güne kadarki en yüksek seviyesinden yüzde kaç aşağıda olduğu.",
        f"Şu an %{fmt.num(abs(cur_dd), 1)} aşağıda. Tarihteki en büyük düşüş %{fmt.num(abs(worst), 1)}: "
        f"zirvede 100.000 TL'lik pozisyon dipte {fmt.num(100_000 * (1 + worst / 100), 0)} TL'ye inmişti.",
        "%50 düşüşten çıkmak için %100 yükseliş gerekir; düşüşler kayıptan daha uzun iz bırakır.")


# ----------------------------------------------------------------- fiyat ve istatistik
def period_return(r: float, p0: float, p1: float, d: int, cur: str) -> str:
    return info_html(
        "Dönem getirisi",
        "Seçilen dönemin ilk kapanışından son kapanışına fiyat değişimi.",
        f"{fmt.num(p0, d)} {cur} → {fmt.num(p1, d)} {cur}: {fmt.pct(r, 1, True)}. Dönem başında 100.000 {cur} "
        f"yatırılsaydı bugün yaklaşık {fmt.num(100_000 * (1 + r / 100), 0)} {cur} olurdu.",
        "Temettü ve bölünmeler “düzeltilmiş kapanış”ta hesaba katılır; vergi ve komisyon katılmaz.")


def moving_average() -> str:
    return info_html(
        "Hareketli ortalama",
        "Son N günün kapanışlarının ortalaması; günlük gürültüyü süzüp eğilimi gösterir.",
        "50 günlük ortalama 300 TL iken fiyat 310 TL ise fiyat son iki buçuk ayın ortalamasının üstündedir.",
        "Geçmişe bakar; tek başına al/sat sinyali değildir.")


def skew(x: float) -> str:
    return info_html(
        "Çarpıklık",
        "Getiri dağılımının simetrik olup olmadığı. Negatif = sert düşüş günleri sert yükseliş günlerinden "
        "daha sık ya da daha büyük.",
        f"Bu varlıkta {fmt.num(x)}: " + ("sol kuyruk (düşüşler) daha uzun." if x < -0.1 else
                                          "sağ kuyruk (yükselişler) daha uzun." if x > 0.1 else
                                          "dağılım kabaca simetrik."),
        "Birkaç uç gün bu sayıyı çok değiştirebilir.")


def kurtosis(x: float) -> str:
    return info_html(
        "Fazla basıklık",
        "Uç günlerin normal dağılıma göre ne kadar sık olduğu. 0 = normal dağılım; büyük değer = “kalın kuyruk”.",
        f"Bu varlıkta {fmt.num(x)}. " + ("Normal dağılım varsayılsaydı %5'lik sert günler gerçekte olduğundan "
                                         "çok daha nadir sanılırdı." if x > 1 else "Uç günler normale yakın sıklıkta."),
        "Bu yüzden panel risk hesaplarında normal dağılım varsaymaz.")


def acf() -> str:
    return info_html(
        "Otokorelasyon",
        "Bugünkü getirinin k gün önceki getiriyle ilişkisi. Kesikli bant içindeki çubuklar anlamlı değildir.",
        "Getirilerde çubuklar bandın içindeyse dünün yükselişi bugünü tahmin etmez. Mutlak getirilerde çubuklar "
        "bandın dışındaysa sert günleri sert günler izliyor demektir (oynaklık kümelenmesi).",
        "Yön öngörülemez ama oynaklık öngörülebilir: panelin aralık tahminleri buna dayanır.")


def stationarity() -> str:
    return info_html(
        "Durağanlık (ADF ve KPSS)",
        "Serinin ortalaması ve oynaklığı zamanla sabit mi? Fiyatlar genelde durağan değildir, getiriler "
        "genelde durağandır.",
        "ADF p < 0,05 → “birim kök yok”, seri durağan. KPSS p < 0,05 → “durağan değil”. Log fiyatta ADF yüksek, "
        "KPSS düşük; log getiride tersi çıkması beklenen tablodur.",
        "Bu yüzden modeller fiyat yerine getiri üzerinde kurulur.")


# ----------------------------------------------------------------- TDA
def tda() -> str:
    return info_html(
        "Topolojik veri analizi (TDA)",
        "Getirilerin kayan bir penceresini çok boyutlu bir nokta bulutuna çevirip bulutun “şeklini” ölçer: "
        "kaç ayrı küme (H0) ve kaç döngü (H1) var, ne kadar kalıcı.",
        "Sakin dönemde nokta bulutu sıkı bir yumak gibidir; çalkantıda dağılır ve büyük döngüler belirir, "
        "H1 toplamı yükselir.",
        "Bağlı araştırmada TDA özellikleri tahmine anlamlı katkı sağlamadı; bu sekme keşif amaçlıdır.")


def persistence_diagram() -> str:
    return info_html(
        "Kalıcılık diyagramı",
        "Her nokta bir yapı: x doğduğu, y kaybolduğu ölçek. Köşegenden uzak noktalar kalıcı, gerçek yapılardır; "
        "köşegene yakın olanlar gürültüdür.",
        "(0,2; 1,4) noktasındaki bir H1 döngüsü uzun yaşamıştır: pencerede belirgin bir dalgalanma örüntüsü var.",
        "Şekil tek başına yön ya da risk sinyali değildir.")


# ----------------------------------------------------------------- portföy
def correlation() -> str:
    return info_html(
        "Korelasyon",
        "İki varlığın günlük getirilerinin birlikte hareket etme derecesi: +1 hep birlikte, 0 ilişkisiz, −1 ters.",
        "Altın ile BIST arasında korelasyon 0,1 ise biri sert düştüğü gün diğeri çoğunlukla düşmez: birlikte "
        "tutmak toplam riski azaltır.",
        "Krizlerde korelasyonlar genelde artar; çeşitlendirme tam ihtiyaç duyulduğunda zayıflayabilir.")


def risk_share() -> str:
    return info_html(
        "Risk payı",
        "Portföy oynaklığının ne kadarının o varlıktan geldiği. Toplamı %100'dür.",
        "Ağırlığı %30 olan bir hisse riskin %55'ini taşıyabilir: oynak olduğu ve diğerleriyle birlikte hareket "
        "ettiği için.",
        "Ağırlık ile risk payı farklıysa, parayı değil riski nasıl dağıttığınıza bakın.")


def diversification(x: float) -> str:
    return info_html(
        "Çeşitlendirme oranı",
        "Varlıkların ağırlıklı ortalama oynaklığının portföy oynaklığına oranı. 1 = hiç kazanç yok.",
        f"{fmt.num(x, 2)}: portföy, varlıkların tek tek oynaklığının ortalamasından "
        f"%{fmt.num((1 - 1 / x) * 100 if x else 0, 0)} daha az oynak.",
        "Korelasyonlar değiştikçe bu oran da değişir.")


# ----------------------------------------------------------------- uyarlanır kalibrasyon (aci-v1)
def aci(info, name: str) -> str:
    c = info.scale
    way = ("genişletildi" if c > 1.005 else "daraltıldı" if c < 0.995 else "olduğu gibi bırakıldı")
    cov = ""
    if info.cover_v1 is not None and info.cover_aci is not None:
        cov = (f" 2023'ten beri bu payda %90 aralık ayarsız {fmt.pct(info.cover_v1, 1)}, ayarlı "
               f"{fmt.pct(info.cover_aci, 1)} tuttu.")
    return info_html(
        "Uyarlanır kalibrasyon (ACI)",
        "Model her gün, bu payda önceki aralıkların ne sıklıkla tuttuğuna bakar. Aralık sık kaçıyorsa "
        "genişletir, gereğinden sık tutuyorsa daraltır. Hedef, 10 durumdan 9'unda tutmasıdır.",
        f"{name} için aralık ×{fmt.num(c, 2)} ile {way}.{cov}",
        "Yalnız kilitli doğrulamada kabul edilen ufuklarda (1 ve 5 gün) ve Borsa İstanbul paylarında "
        "uygulanır; 20 günde kabul edilmedi.")


# ----------------------------------------------------------------- ortak oynaklık modeli (oynaklik-gbm-v1)
def gbm_vol(gbm_annual: float, har_annual: float, name: str) -> str:
    diff = gbm_annual - har_annual
    return info_html(
        "Ortak oynaklık modeli",
        "Yalnız bu payın geçmişine değil, Borsa İstanbul'daki yüzlerce payın 2010–2021 geçmişine bakarak "
        "öğrenilmiş bir makine öğrenmesi modeli (gradient boosting). Payın son 1 gün – 1 yıllık oynaklığı, "
        "son getirileri, hacmi, yaşı ve BIST 100'ün durumu girdi olarak kullanılır.",
        f"{name} için önümüzdeki 20 günün oynaklığı yıllık %{fmt.num(gbm_annual, 1)}; yalnız payın kendi "
        f"geçmişini kullanan HAR %{fmt.num(har_annual, 1)} diyor ({fmt.num(diff, 1, signed=True)} puan fark).",
        "Kilitli sınamada (2023–2026, 387 pay) HAR'dan ortalama %4,4 daha isabetli çıktı, ama 2023'te HAR "
        "daha iyiydi. Yön söylemez; yalnız hareketin büyüklüğünü tahmin eder.")


# ----------------------------------------------------------------- formasyonlar
def pattern(kod: str, ad: str, etki: dict | None) -> str:
    from ..formasyon import YON
    beklenen = "yükseliş" if YON[kod] > 0 else "düşüş"
    if not etki:
        return info_html(ad, f"Teknik analizde ardından {beklenen} beklenen bir grafik şekli.",
                         warn="Etkisi yalnız BIST paylarında ölçüldü; bu varlık için ölçüm yok.")
    e1, e5 = etki["1"], etki["5"]
    anlamli = e1["p_holm"] < 0.05 or e5["p_holm"] < 0.05
    return info_html(
        ad,
        f"Teknik analizde ardından {beklenen} beklenen bir grafik şekli. Panel onu kurallarla (Lo, Mamaysky ve "
        "Wang 2000) son 38 günün düzeltilmiş fiyat eğrisindeki tepe ve diplerden bulur.",
        f"77 BIST payında 2005–2026'da {fmt.num(e1['n'], 0)} kez görüldü. Ertesi gün fiyat, o günkü piyasa "
        f"ortalamasına göre ortalama {fmt.pct(e1['fazla_bp'] / 100, 2, True)} ayrıştı; beklenen yönde "
        f"giden sinyal oranı %{fmt.num(e1['isaret_uyumu'] * 100, 0)}. 5 günde "
        f"{fmt.pct(e5['fazla_bp'] / 100, 2, True)}.",
        ("Çoklu test düzeltmesinden sonra anlamlı, ama etki çok küçük ve sinyallerin yarısından azında yön "
         "tutuyor: işlem kararı için yeterli değil." if anlamli else
         "Çoklu test düzeltmesinden sonra anlamlı değil: bu şekil BIST'te sonraki getiri hakkında bilgi taşımadı."))
