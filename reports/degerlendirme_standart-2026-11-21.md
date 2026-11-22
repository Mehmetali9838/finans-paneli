# Sabit değerlendirme: standart-2026-11-21

Sabit değerlendirme düzeni (2026-11-21). Kör bir ön kayıt DEĞİLDİR: düzen yazılmadan önce FROTO.IS ve THYAO.IS için örtüşen test dönemlerinin sonuçları görülmüştü; bu varlıklarda test dönemi bağımsız sayılamaz. XU100.IS, AAPL, USDTRY=X ve GC=F için düzenden önce model sonucu üretilmemişti; onların test dönemleri de bu düzenin ilk raporuyla görülmüş oldu. Düzen, yazıldıktan sonra test dönemi sonuçlarına bakılarak DEĞİŞTİRİLMEZ. Değişiklik gerekirse yeni bir ad/sürümle ayrı dosya oluşturulur ve eski sonuçlar korunur.

Üretim: 2026-11-21 14:55 TSİ. Hedef: h gözlem ileri log getiri. Ölçüler test döneminde, tüm modeller için ORTAK tarihlerde. MAE yüzde puan (log getiri ×100).

| Varlık | h | Test n | Test aralığı | MAE Referans: rastgele yürüyüş | MAE Klasik: AR(p) | MAE ML (TDA'sız) | MAE ML (TDA'lı) | Yön Referans: rastgele yürüyüş | Yön Klasik: AR(p) | Yön ML (TDA'sız) | Yön ML (TDA'lı) | Hep-yukarı (%) | ŷ>0 Klasik: AR(p) | ŷ>0 ML (TDA'sız) | ŷ>0 ML (TDA'lı) | ΔMAE (TDA'sız−TDA'lı) | DM_HLN | DM p (yaklaşık) | Son gözlem |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FROTO.IS | 1 | 500 | 2024-11-22 → 2026-11-19 | 1.571 | 1.589 | 1.595 | 1.596 | — | 46.2 | 46.2 | 46.2 | 46.2 | 100.0 | 100.0 | 100.0 | -0.0009 | -2.41 | 0.016 | 2026-11-20 |
| FROTO.IS | 5 | 498 | 2024-11-20 → 2026-11-13 | 3.747 | 3.891 | 3.924 | 3.927 | — | 44.6 | 44.6 | 44.6 | 44.6 | 100.0 | 100.0 | 100.0 | -0.0031 | -1.91 | 0.056 | 2026-11-20 |
| FROTO.IS | 20 | 490 | 2024-11-11 → 2026-10-22 | 7.29 | 8.461 | 8.618 | 8.653 | — | 37.8 | 37.8 | 37.8 | 37.8 | 100.0 | 100.0 | 100.0 | -0.0341 | -1.04 | 0.299 | 2026-11-20 |
| XU100.IS | 1 | 500 | 2024-11-20 → 2026-11-19 | 1.13 | 1.131 | 1.132 | 1.132 | — | 51.6 | 51.2 | 51.2 | 51.4 | 94.6 | 99.8 | 99.8 | -0.0006 | 0.22 | 0.823 | 2026-11-20 |
| XU100.IS | 5 | 498 | 2024-11-18 → 2026-11-13 | 2.883 | 2.865 | 2.883 | 2.871 | — | 53.1 | 53.9 | 54.1 | 53.9 | 98.8 | 100.0 | 99.8 | 0.0124 | 1.92 | 0.055 | 2026-11-20 |
| XU100.IS | 20 | 490 | 2024-11-07 → 2026-10-22 | 5.595 | 5.627 | 5.737 | 5.679 | — | 57.6 | 57.6 | 57.6 | 57.6 | 100.0 | 100.0 | 100.0 | 0.0585 | 2.46 | 0.014 | 2026-11-20 |
| AAPL | 1 | 500 | 2024-11-21 → 2026-11-19 | 1.218 | 1.219 | 1.216 | 1.216 | — | 49.6 | 53.2 | 53.2 | 53.2 | 86.8 | 98.8 | 98.8 | 0.0005 | 0.64 | 0.525 | 2026-11-20 |
| AAPL | 5 | 498 | 2024-11-19 → 2026-11-13 | 3.139 | 3.098 | 3.106 | 3.105 | — | 56.6 | 56.6 | 56.6 | 56.4 | 99.8 | 99.4 | 99.8 | 0.0007 | 0.09 | 0.93 | 2026-11-20 |
| AAPL | 20 | 490 | 2024-11-08 → 2026-10-23 | 5.98 | 5.629 | 5.659 | 5.61 | — | 63.7 | 63.7 | 63.7 | 63.7 | 100.0 | 100.0 | 100.0 | 0.0489 | 0.09 | 0.931 | 2026-11-20 |
| USDTRY=X | 1 | 500 | 2024-12-13 → 2026-11-19 | 0.109 | 0.11 | 0.112 | 0.11 | — | 76.8 | 77.2 | 77.2 | 77.2 | 99.6 | 100.0 | 100.0 | 0.0021 | -0.76 | 0.45 | 2026-11-20 |
| USDTRY=X | 5 | 498 | 2024-12-11 → 2026-11-13 | 0.378 | 0.238 | 0.242 | 0.259 | — | 95.2 | 95.2 | 95.2 | 95.2 | 100.0 | 100.0 | 100.0 | -0.0164 | -2.25 | 0.025 | 2026-11-20 |
| USDTRY=X | 20 | 490 | 2024-12-02 → 2026-10-23 | 1.474 | 0.747 | 0.889 | 0.945 | — | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | -0.056 | -1.77 | 0.078 | 2026-11-20 |
| GC=F | 1 | 500 | 2024-11-25 → 2026-11-19 | 1.129 | 1.129 | 1.129 | 1.129 | — | 53.8 | 54.8 | 54.8 | 54.8 | 96.2 | 94.0 | 95.2 | -0.0005 | -1.17 | 0.243 | 2026-11-20 |
| GC=F | 5 | 498 | 2024-11-21 → 2026-11-13 | 2.609 | 2.583 | 2.579 | 2.582 | — | 58.2 | 58.0 | 58.2 | 58.2 | 100.0 | 93.4 | 93.2 | -0.0033 | -1.81 | 0.07 | 2026-11-20 |
| GC=F | 20 | 490 | 2024-11-12 → 2026-10-23 | 5.207 | 5.1 | 5.12 | 5.131 | — | 60.0 | 60.2 | 60.0 | 60.0 | 100.0 | 99.0 | 100.0 | -0.0117 | -0.48 | 0.635 | 2026-11-20 |

## DM testi varsayımları
- Karşılaştırılan ML modelleri İÇ İÇEDİR (TDA'lı model TDA'sızın tüm özelliklerini içerir) ve pencere genişleyendir; bu durumda DM istatistiğinin standart (normal/t) dağılımı teorik olarak garanti değildir (Clark–McCracken). p-değeri yaklaşık bir göstergedir, kesin kanıt değildir.
- h>1'de ileri hedefler örtüşür; hatalar bağımlıdır. Newey–West (Bartlett, h−1 gecikme) varyansı ve Harvey–Leybourne–Newbold küçük örnek düzeltmesi uygulanır; yine de seri korelasyonun h−1'den uzun sürmesi veya oynaklık rejim değişimleri p-değerini etkileyebilir.
- Anlamlı fark bulunmaması modellerin EŞDEĞER olduğunu göstermez; yalnızca bu test döneminde farkın gürültüden ayırt edilemediğini gösterir.