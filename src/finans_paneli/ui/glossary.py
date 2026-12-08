"""Terimler sözlüğü: finans ve istatistik bilmeyen biri için kısa, günlük dille açıklamalar.

Her terim: (ne demek, panelde nasıl okunur). Örnekler bilerek yuvarlak sayılarla verilir.
"""

from __future__ import annotations

import streamlit as st

from . import components as ui

TERMS: dict[str, dict[str, tuple[str, str]]] = {
    "Temel kavramlar": {
        "Getiri": (
            "Fiyatın bir günden ötekine yüzde kaç değiştiği. 100 TL'lik hisse 102 TL olduysa getiri %2'dir.",
            "Panel çoğu hesapta “log getiri” kullanır; küçük değişimlerde normal yüzdeyle neredeyse aynıdır."),
        "Oynaklık (volatilite)": (
            "Fiyatın ne kadar sert inip çıktığının ölçüsü. Yön söylemez, yalnızca hareketin büyüklüğünü söyler.",
            "Yıllık %20 oynaklık kabaca “tipik bir yılda fiyat ±%20 civarında dalgalanır” demektir. "
            "Yüksek oynaklık = daha belirsiz, daha riskli dönem."),
        "Yıllıklaştırma": (
            "Günlük bir ölçüyü yıllık ölçeğe çevirmek; oynaklık için günlük değer √(yıldaki işlem günü) ile çarpılır.",
            "Farklı varlıkları ve dönemleri aynı ölçekte karşılaştırmayı sağlar."),
        "Düşüş (drawdown)": (
            "Fiyatın o güne kadar gördüğü en yüksek seviyeden ne kadar aşağıda olduğu.",
            "−%30, “zirvede alan biri şu an %30 zararda” demektir. 0, fiyatın zirvede olduğunu gösterir."),
    },
    "Risk ölçüleri": {
        "VaR (Riske Maruz Değer)": (
            "“Kötü bir günde en az ne kadar kaybedebilirim?” sorusunun cevabı. %1 VaR = −%3 ise: 100 günün "
            "yaklaşık 1'inde kayıp %3'ü aşar.",
            "En kötü durumu söylemez; yalnızca “nadir kötü gün” eşiğini verir. Eşik aşıldığında kaybın ne kadar "
            "büyük olacağını ES söyler."),
        "ES (Beklenen Açık)": (
            "VaR eşiğinin aşıldığı o kötü günlerde ortalama kaybın ne kadar olduğu.",
            "Her zaman VaR'dan büyüktür. Kuyruk riskini, yani “işler gerçekten kötü gidince ne olur”u ölçer."),
        "GARCH": (
            "Oynaklığın “kümelenme” davranışını modelleyen yöntem: sert günleri genelde sert günler izler, "
            "sakin günleri sakin günler.",
            "Panelde kullanılan türü (GJR) ayrıca düşüşlerin oynaklığı yükselişlerden daha çok artırdığını hesaba katar."),
        "Yarılanma süresi": (
            "Bugünkü bir oynaklık şokunun etkisinin yarıya inmesi için geçen gün sayısı.",
            "Uzun süre, sert bir günün etkisinin haftalarca sürdüğü anlamına gelir."),
        "HAR modeli": (
            "Gelecek oynaklığı son 1 hafta, 1 ay ve 3 ayın oynaklığının ağırlıklı ortalamasıyla tahmin eden "
            "basit model.",
            "Basit olmasına rağmen oynaklık tahmininde çok güçlüdür; bu projede derin öğrenme modellerini de geçti."),
    },
    "Modelin güvenilirliği": {
        "Geriye dönük test": (
            "Modeli geçmişte, o günün yalnızca o güne kadarki bilgisiyle çalıştırıp sonuçlarını gerçekte olanla "
            "karşılaştırmak.",
            "“Geçmişte işe yarar mıydı?” sorusunun dürüst cevabıdır; geleceği garanti etmez."),
        "Aşım": (
            "Gerçekleşen kaybın VaR eşiğinden büyük olduğu gün.",
            "%1 VaR için 750 günde yaklaşık 7–8 aşım beklenir. Çok fazlası riskin hafife alındığını, çok azı "
            "abartıldığını gösterir."),
        "Kupiec testi": (
            "Aşım sayısının beklenenle uyumlu olup olmadığını sınayan test.",
            "p-değeri 0,05'ten küçükse aşım sayısı beklenenden anlamlı derecede farklıdır: model başarısız sayılır."),
        "Christoffersen testi": (
            "Aşım sayısına ek olarak aşımların art arda kümelenip kümelenmediğine bakan test.",
            "Kümelenme, modelin kriz başında geç tepki verdiği anlamına gelir. p < 0,05: model başarısız."),
        "p-değeri": (
            "Gözlenen sonucun yalnızca şansla ortaya çıkma olasılığının ölçüsü.",
            "Küçük p (genelde < 0,05) “bu sonuç tesadüf olmayabilir” demektir. Büyük p bir şeyi kanıtlamaz, "
            "yalnızca fark gösterilemedi demektir."),
        "Örneklem dışı": (
            "Modelin kurulurken görmediği verideki performansı.",
            "Gerçek kullanıma en yakın ölçüdür; modelin kendi verisindeki başarısı her zaman olduğundan iyi görünür."),
    },
    "Portföy": {
        "Korelasyon": (
            "İki varlığın aynı günlerde aynı yöne gidip gitmediğinin ölçüsü; −1 ile +1 arasında. +1 hep birlikte, "
            "0 ilişkisiz, −1 hep ters yönde.",
            "Düşük ya da negatif korelasyonlu varlıklar birbirinin kötü günlerini yumuşatır. Örneğin TL bazında altın, "
            "BIST'in kötü günlerinde çoğu zaman ters yönde hareket eder."),
        "Stres günü korelasyonu": (
            "Yalnız piyasanın en kötü günlerinde hesaplanan korelasyon.",
            "Normal günlere göre yükseliyorsa çeşitlendirme tam ihtiyaç duyulan anda zayıflıyor demektir."),
        "Risk katkısı (risk payı)": (
            "Portföyün toplam oynaklığının ne kadarının hangi varlıktan geldiği; payların toplamı %100.",
            "Ağırlığı %40 olan bir hissenin risk payı %56 ise portföyün riski o hisseye ağırlığından fazla bağlıdır."),
        "Çeşitlendirme oranı": (
            "Varlıkların tek tek ağırlıklı oynaklığının, portföyün oynaklığına oranı.",
            "1 hiç çeşitlendirme olmadığını gösterir (her şey birlikte hareket ediyor). 1,3: varlıklar birbirini "
            "dengelediği için portföy, parçalarının ortalamasından yaklaşık %23 daha az oynak (1 − 1/1,3)."),
        "Yeniden dengeleme": (
            "Ağırlıkları hedefte tutmak için yükselen varlıktan satıp düşenden almak.",
            "Paneldeki portföy hesapları ağırlıkların her gün sabit tutulduğunu varsayar; işlem maliyeti yoktur."),
    },
    "Rejim ve tahmin": {
        "Rejim (Markov modeli)": (
            "Piyasanın gizli “durumları” olduğu varsayımı: sakin dönem ve gergin dönem. Model, getirilere bakarak "
            "her gün hangi durumda olunduğunun olasılığını hesaplar.",
            "“Gergin rejim olasılığı %80” = son günlerin hareketleri yüksek oynaklık döneminin tipik davranışına "
            "benziyor. Gelecekteki düşüşün tahmini değildir."),
        "Kalma olasılığı": (
            "Bugün bir rejimdeyken yarın da aynı rejimde kalma olasılığı.",
            "0,98 gibi yüksek değer, rejimlerin uzun sürdüğünü gösterir; ortalama süre ≈ 1 / (1 − olasılık) gün."),
        "Tahmin aralığı": (
            "Tek bir sayı yerine “büyük olasılıkla bu aralıkta” denen bölge. %80 aralık, 10 durumdan yaklaşık "
            "8'inde gerçekleşen değeri içerir.",
            "Aralığın genişliği belirsizliğin büyüklüğünü gösterir."),
        "TDA (topolojik veri analizi)": (
            "Fiyat hareketlerinin oluşturduğu şekli (kümeler, döngüler) ölçen matematiksel yöntem.",
            "Bu panelde ve bağlı araştırmada test edildi; tahmine tutarlı bir katkısı gösterilemedi."),
    },
}


def _cards(items: list[tuple[str, str, str]]) -> None:
    out = []
    for i, (term, what, how) in enumerate(items):
        out.append(f'<div class="fp-card fp-term fp-anim" style="--i:{min(i, 12)}"><h4>{ui.esc(term)}</h4>'
                   f'<p>{ui.esc(what)}</p><div class="fp-eg"><span class="fp-i-lbl">Panelde nasıl okunur</span>'
                   f'{ui.esc(how)}</div></div>')
    st.html(f'<div class="fp-grid fp-terms">{"".join(out)}</div>')


def render_terms(group: str | None = None) -> None:
    groups = [group] if group else list(TERMS)
    for g in groups:
        if not group:
            st.subheader(g)
        _cards([(t, w, h) for t, (w, h) in TERMS[g].items()])


def glossary_tab() -> None:
    ui.lesson("Bu sekme ne anlatıyor?",
              "Paneldeki terimlerin günlük dille açıklamaları; her kartın altında o ölçünün panelde nasıl "
              "okunacağı örnekle verilir. Sayılar yuvarlak örneklerdir.",
              "“VaR” yazın: kötü gün kaybı eşiği ve ES ile farkı çıkar.", icon="Aa")
    q = st.text_input("Terim ara", key="glossary_q", placeholder="ör. VaR, korelasyon, oynaklık",
                      label_visibility="collapsed").strip().casefold()
    if not q:
        render_terms()
        return
    hits = [(t, w, h) for g in TERMS.values() for t, (w, h) in g.items()
            if q in t.casefold() or q in w.casefold() or q in h.casefold()]
    if hits:
        _cards(hits)
    else:
        ui.note("Bu kelimeyle eşleşen terim yok.")
