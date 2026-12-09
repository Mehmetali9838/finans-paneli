# Tahmin yöntemi: olasılıksal v1

## Ne öngörüyor, ne öngörmüyor

* **Öngörür:** 1, 5 ve 20 işlem günü sonrası getirinin dağılımını (%50, %80, %90 aralık).
* **Öngörmez:** yön ve nokta fiyat. Orta değerin hatası “fiyat değişmez” varsayımının %100,0 / %100,1 / %100,5'i (1/5/20 gün).

## Algoritma

Üç bileşenin 19 kantili eşit ağırlıkla ortalanır (`src/finans_paneli/probabilistic.py`):

1. **E:** EWMA(0,94) oynaklık + son 1250 gözlemin ölçeklenmiş h adımlı artıkları.
2. **R:** HExp oynaklık (r² ve gün içi aralık; 1/5/25/125 gün; uzun dönem etrafında merkezli; negatif olmayan ortak katsayılar) + aynı artık yöntemi.
3. **C:** son 1250 gözlemin koşulsuz dağılımı.

Katsayılar 10 varlığın 31.12.2022'ye kadarki verisiyle öğrenildi ve donduruldu.

## Geliştirme (yalnızca 2012–2022, 10 varlık)

Koşulsuz dağılıma göre pinball kazancı (%):

| Aday | 1 gün | 5 gün | 20 gün |
|---|---|---|---|
| EWMA | +1,07 | +0,36 | −1,01 |
| 20 günlük oynaklık | +0,70 | −0,13 | −1,83 |
| HExp | +1,02 | +0,83 | +0,33 |
| HExp + gün içi aralık | +1,31 | +0,95 | +0,25 |
| … + negatif getiri | +1,34 | +0,94 | +0,20 |
| … + TDA | +1,12 | +0,86 | +0,32 |
| varyans karışımı | +1,34 | +0,80 | −0,16 |
| **Seçilen: eşit ağırlıklı kantil ortalaması (E+R+C)** | **+1,31** | **+1,03** | **+0,42** |
| Çevrim içi uyarlama (ACI, γ=0,005), o ufkun ölçek modeliyle | +0,78 | +0,07 | −3,85 |

Yön olasılığının tarihsel sıklığa göre Brier becerisi %0,01 / 0,03 / 0,06 çıktı; gösterilmiyor.

## Doğrulama

Kilit: `0d814e6`. Protokol: `config/protokol_olasiliksal_v1.json`. 90 varlık, 2023-01 → 2026-11, ufuk başına yaklaşık 85 bin tahmin. Fiyat geçmişleri kilitten sonra çekildi.

| Ufuk | Sabit referansa göre kazanç (%98,3 GA) | Önceki yönteme göre (%98,3 GA) | İyileşen | Sonuç |
|---|---|---|---|---|
| 1 | %1,15 (+0,80 … +1,62) | %1,11 (+0,75 … +1,62) | 90/90 | doğrulandı |
| 5 | %0,92 (+0,49 … +1,46) | %0,72 (+0,16 … +1,36) | 85/90 | doğrulandı |
| 20 | %0,87 (+0,02 … +1,73) | %0,02 (−1,37 … +1,58) | 66/90 | sınırda |

| Ufuk | %90 aralık, çalkantılı dönem: yeni | önceki | sakin dönem: yeni | önceki | genel: yeni | önceki |
|---|---|---|---|---|---|---|
| 1 | %88,1 | %80,5 | %92,3 | %95,7 | %90,7 | %90,0 |
| 5 | %90,3 | %81,9 | %91,5 | %94,7 | %91,2 | %90,0 |
| 20 | %91,1 | %82,3 | %91,7 | %94,8 | %91,4 | %90,1 |

Dışlananlar (protokol kuralı): `CCOLA.IS` (veri kalitesi: 2024-08-01 -2.38); `HEKTS.IS` (veri kalitesi: 2024-09-09 -1.05); `KONTR.IS` (veri kalitesi: 2025-12-01 -0.66); `KOZAA.IS` (veri alınamadı: Bu varlık için önbellekte kayıtlı veri yok.); `KOZAL.IS` (veri alınamadı: Bu varlık için önbellekte kayıtlı veri yok.).

Duyarlılık (veri hatalı seriler dahil): h=1: %1,02 (alt sınır +0,61); h=5: %0,78 (alt sınır +0,31); h=20: %0,66 (alt sınır −0,18).

## Dürüst sınırlar

* Ortalama kayıp kazancı küçüktür (yaklaşık %1). Asıl kazanç, aralığın çalkantılı dönemde de tutmasıdır.
* 20 günde önceki yönteme göre kayıp kazancı yoktur; duyarlılık analizinde anlamlılık kaybolur.
* Doğrulama varlıkları görülmemişti, 2023–2026 dönemi ve ortak şokları kör değildi.
* Katalog bugün işlem gören şirketlerden oluşur (hayatta kalma yanlılığı); varlıkların 73'ü BIST'tir.
* USD/TRY gibi yönetilen kurlarda aralık fazla geniştir; ani politika değişikliği öngörülemez.
* Yahoo döviz “kapanışı” gün başı kurudur; gram altın bu nedenle iki farklı saatin çarpımıdır.
* İşlenmemiş bedelsiz/bölünme içeren seride panel “Veri kalitesi sorunlu” yazar.
* %90 aralığın dışındaki kuyruk (ör. %99 risk) modellenmedi ve doğrulanmadı.

## Yeniden üretim ve güncelleme

```powershell
uv run python scripts/develop_forecast.py          # geliştirme (yalnızca 2022 sonuna kadar)
uv run python scripts/confirm_forecast.py fetch   # doğrulama verisi
uv run python scripts/confirm_forecast.py evaluate
```

Model değişirse (v2) bu sonuç geçersizdir: yeni protokol ve görülmemiş veri gerekir. En temiz sınav 22.11.2026'dan sonra oluşacak fiyatlardır. `tests/test_forecast_scope.py` kilitli dosyaların değişmesini engeller.

## Kısa geçmişli BIST payları (genc-pay-v1)

v1, aralığın şeklini payın kendi ~500 günlük geçmiş hatalarından öğrenir; yeni halka arzda bu yoktur.
genc-pay-v1 şekli başka yeni payların ilk iki yılından ödünç alır, düzeyi payın kendisinden:

* σ²_t = EWMA(0,94) r² (v1 ile aynı, en az 20 gözlem); z = ln(P_{t+h}/P_t) / (σ_t √h).
* q_τ = σ_t √h · Q_τ(havuz). Havuz: 2010'dan sonra listelenmiş payların ilk 504 gözlemindeki z'ler, son
  5 yıl; doğrulamada her ay başı yalnız sonucu bilinenlerle güncellendi, panelde son hali dondurulmuştur.
* Kapsam: BIST payı, 21 ≤ gözlem < 2·250 + h. Daha uzun geçmişte v1 devralır.

**Doğrulama** (`config/protokol_genc_pay_v1.json`, kilit `437ea1a`, sonuç `5111bbf`): İş Yatırım'ın bugünkü
629 payı; 434'ü yeni listelenmiş, veri hatalı 8 pay dışlandı. 2015–2026'da 356 payın ilk iki yılındaki
~146 bin tahmin. Referans: aynı genç havuzun ham getiri kantilleri (payın kendi oynaklığı yok).

| Ufuk | Referansa göre beceri (Bonferroni %99,2 aralık) | %90 kapsam | Kabul |
|---|---|---:|---|
| 1 gün | +%2,38 (+1,87 … +3,01) | 89,8 | evet |
| 5 gün | +%1,65 (+1,09 … +2,36) | 89,8 | evet |
| 20 gün | +%0,72 (−0,39 … +1,93) | 89,8 | hayır: panel göstermez |

Yaş dilimlerinde (20–59, 60–249, 250+ gözlem) %90 kapsam 89,4–92,2. Yaşa göre eşleştirme, olgun
paylardan ödünç alınan şekle göre anlamlı katkı vermedi (H2); protokol gereği model değiştirilmedi.
Sınırlar: bugün işlem gören paylar (borsadan çıkanlar yok), başka pazardan geçen pay da "yeni" görünebilir,
tavan serileri gibi yönlü hareketler öngörülmez, ara adımlar (h ≠ 1, 5, 20) ayrı doğrulanmadı.
Yeniden üretim: `uv run python scripts/genc_pay.py evren | indir | envanter | dogrula`.

## Uyarlanır kalibrasyon (aci-v1)

v1 aralıkları havuzda iyi ayarlıdır, ama tek bir payda sapabilir (ör. THYAO'da %90 aralık 2023'ten beri
%93,4 tuttu). aci-v1, Gibbs ve Candès (2021) uyarlanır uyumlu çıkarımının ölçek biçimidir:

    q'_τ = m + c_t (q_τ − m)                    m: v1 medyanı
    log c_{t+1} = log c_t + (0,05/√h) (e_s − 0,10)    e_s: köken s = t−h'nin %90 aralığı dışında kaldı mı

Yalnız sonucu bilinen kökenler kullanılır; log c ∈ [−1, 1]. Kilitli protokol (`config/protokol_aci_v1.json`,
commit 22d1bec) v1'de hiç kullanılmamış 445 BIST payında, 2023-01 – 2026-11 kökenleriyle sınandı:

| Ufuk | Ortalama \|kapsam − 90\| (v1 → ACI) | Pinball, v1'e göre | Çalkantılı dönemde %90 kapsam | Karar |
|---|---|---|---|---|
| 1 gün | 1,38 → 0,28 puan | +%0,20 (0,07 … 0,34) | %85,6 → %90,4 | kabul |
| 5 gün | 1,93 → 0,93 puan | +%0,09 (−0,11 … 0,40) | %86,9 → %89,5 | kabul |
| 20 gün | 3,12 → 2,20 puan (aralık 0'ı içeriyor) | −%0,36 (−0,56 … −0,18) | %88,4 → %89,6 | ret |

Panel, kabul edilen ufuklarda yalnız Borsa İstanbul paylarında uyarlanmış aralığı gösterir; günlük, kilitli
v1 tahminini kaydetmeye devam eder. Rapor: `reports/dogrulama_aci-v1__20261209-113633.json`.

## Ortak BIST oynaklık modeli (oynaklik-gbm-v1)

Risk sekmesinin "önümüzdeki 20 günün oynaklığı" için, her payı ayrı ayrı modelleyen HAR yerine tüm BIST
paylarından birlikte öğrenen bir gradient boosting (scikit-learn `HistGradientBoostingRegressor`, sabit
hiperparametreler). Girdiler: payın 1–250 günlük oynaklığı, Parkinson gün içi aralığı, 5/20/60 günlük
getiri, hacim oranı, yaş ve BIST 100'ün durumu. Hedef ve ölçü:

    y = log √((1/20) Σ r²_{t+k}),  σ̂² = exp(2ŷ)·κ,  QLIKE = RV/σ̂² − log(RV/σ̂²) − 1

Model 2021-11'e kadarki, κ 2021-12 – 2022-11 kökenleriyle; sınama 2023-01 – 2026-10'da, v1'de görülmemiş
387 payda (kilit 87c8967). Pay başına HAR'a göre QLIKE kazancı **+%4,4 (0,9 … 7,9)**, ortalama RV/σ̂² 0,98:
**kabul**. Havuz HAR'a göre +%3,4 (−0,7 … 7,1); 2023'te −%3,8, çalkantılı dönemlerde +%11,6. Panel BIST
paylarında bu değeri gösterir, HAR karşılaştırma olarak yanında kalır.

## Sert düşüş olasılığı (kuyruk-gbm-v1): kabul edilmedi

"5 günde %10'dan fazla düşüş" olasılığı için sınıflandırıcı, FHS'ye göre Brier'de −%1,1 (−2,9 … 0,3) ve
olasılıkları gerçekleşenin yalnız 0,56'sı kadar verdi: 2021 öncesinin düşük olay sıklığını (%4,1) öğrenmiş,
2023–2026'da olay oranı %7,4'tü. Protokol gereği panel bu sayıyı göstermez.

## Kaynaklar ve ne kadar okundukları

Literatürün tamamı değildir; ana çalışmalar ve karşı kanıtlarıdır. Çoğu tam metin okunmadı:

| Çalışma | Okunan | Bulgu | Modelde karşılığı |
|---|---|---|---|
| [Welch & Goyal (2004/2008)](https://www.nber.org/papers/w10483) | özet | Getiri yordayıcıları örneklem dışında tarihsel ortalamayı geçemiyor | Nokta/yön tahmini iddiası yok |
| [Campbell & Thompson (2005/2008)](https://www.nber.org/papers/w11468) | özet | Karşı kanıt: kısıtlarla küçük kazanç mümkün | Finansal oran verimiz olmadığından uygulanmadı |
| [Christoffersen & Diebold (2006)](https://www.nber.org/papers/w10009) | özet | Yön öngörülebilirliği günlükte zayıf | Geliştirmede ölçüldü, beceri yok, gösterilmiyor |
| [Nagel (2025)](https://www.nber.org/papers/w34104) | özet | Karmaşık getiri modellerinin başarısı büyük ölçüde momentum | Karmaşık model eklenmedi |
| [Buncic (2025)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5239006) | arama özeti | Basit doğrusal modeller doğru kurulunca daha iyi | Karmaşık model eklenmedi |
| [Hazır zaman serisi yapay zekâ modelleri (2026)](https://arxiv.org/abs/2606.27100) | arama özeti | Getiride rastgele yürüyüşe üstünlük küçük ve seyrek | Eklenmedi |
| [Hansen & Lunde (2005)](https://econpapers.repec.org/RePEc:jae:japmet:v:20:y:2005:i:7:p:873-889) | özet | Kurda GARCH(1,1) geçilemiyor, hissede kaldıraç etkisi önemli | Negatif getiri bileşeni denendi, eşiği geçmedi |
| [Bollerslev, Hood, Huss, Pedersen (2018)](https://econpapers.repec.org/RePEc:oup:rfinst:v:31:y:2018:i:7:p:2729-2773.) | kısmen (model bölümü) | HExp: 1/5/25/125 günlük üstel bileşenler, varlıklar arası ortak katsayı | R bileşeni |
| [Patton (2011)](https://econpapers.repec.org/RePEc:eee:econom:v:160:y:2011:i:1:p:246-256) | özet | Gürültülü oynaklık vekili sıralamayı bozabilir | Doğrudan getiri dağılımı puanlandı |
| [Crisóstomo & Couso (2018)](https://arxiv.org/abs/1801.08007) | kısmen (yöntem, sonuç) | Tarihsel yöntemlerde 5 yıllık süzülmüş tarihsel benzetim en tutarlı | 1250 günlük artık penceresi |
| [Gerlach, Naimoli, Storti (2025)](https://arxiv.org/abs/2502.20978) | kısmen | Çok adımlı riskte süzülmüş benzetim ve gün içi aralık işe yarıyor | E ve R bileşenleri |
| [Özdemir (2024), BIST-100](https://dergipark.org.tr/en/pub/gjeb/article/1410003) | özet + yöntem taraması | SV-t en iyi, ancak ölçüt örneklem içi marjinal olabilirlik | Örneklem dışı kanıt sayılmadı |
| [Wang, Hyndman, Li, Kang (2022)](https://arxiv.org/abs/2205.04216) | kısmen | Eşit ağırlıklı birleşimi geçmek zor | Üç bileşenin eşit ağırlığı |
| [Gneiting, Balabdaoui, Raftery (2007)](https://sites.stat.washington.edu/people/raftery/Research/PDF/Gneiting2007jrssb.pdf) | giriş bölümü | Kalibrasyon koşuluyla keskinlik | Pinball + koşullu kapsam kabul ölçütü |
| [Gibbs & Candès (2021)](https://arxiv.org/abs/2106.00170) | büyük bölümü | Uyarlamalı konformal aralık | Denendi, zarar verdi |
| [Gibbs & Candès (2022)](https://arxiv.org/abs/2208.08401) | kısmen | Adım boyu kendini ayarlayan sürüm | Sabit adımlı sürüm zarar verince denenmedi |
| [Angelopoulos, Candès, Tibshirani (2023)](https://arxiv.org/abs/2307.16895) | kısmen | Konformal PID | Denenmedi (aynı gerekçe) |
| [Wang & Hyndman (2024)](https://arxiv.org/abs/2410.13115) | kısmen | Çok adımda geri bildirim h gün gecikir | Denemede gecikme uygulandı |
| [Barber ve ark. (2022)](https://arxiv.org/abs/2202.13415) | kısmen | Değişen dağılımda yakın gözlemler önemli | Kayan pencere |
| [Gidea & Katz (2017)](https://arxiv.org/abs/1703.04385) | kısmen | TDA normları iki çöküşten önce yükseldi; örneklem dışı test yok | TDA denendi, katkı tutarlı değil |
| [McMahon, Naylor, Rholes, Rickards (2026), İngiltere Merkez Bankası](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2026/anchors-aweigh-the-effect-of-communicating-forecast-uncertainty.pdf) | kısmen | Yelpaze grafiği belirsizliği en iyi anlatıyor | Ana gösterim |
| [Kale, Kay, Hullman (2020)](https://arxiv.org/abs/2007.14516) | kısmen | Ortalamayı öne çıkarmak yargıyı saptırabilir | Önce aralık, orta değer en sonda |

Erişilemeyen: Souto, topolojik kuyruk bağımlılığı (ScienceDirect 403); range-HAR karşılaştırması (Springer, giriş duvarı). Bunlara dayanılmadı.
