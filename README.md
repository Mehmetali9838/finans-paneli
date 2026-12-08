# Finansal Veri Analizi ve Tahmin Paneli

Altın, endeksler, hisseler ve dövizler için gerçek (ücretsiz) veri çeken, zaman serisi analizi,
topolojik veri analizi (TDA) ve makine öğrenmesiyle **zaman sırasını koruyarak** değerlendirilen
tahminler üreten Türkçe bir Streamlit paneli.

> Yatırım tavsiyesi değildir. Panel emir iletmez, aracı kuruma bağlanmaz.

## Windows kurulum ve çalıştırma

Gereksinimler: [uv](https://docs.astral.sh/uv/) (Python 3.12'yi kendisi yönetir) ve Git.
Microsoft Store'daki `python` kısayolu **gerekmez**; tüm komutlar `uv run` ile `.venv` içinde çalışır.

**En kolay yol:** proje klasöründeki `Paneli Baslat.bat` dosyasına çift tıklayın. Tarayıcı kendiliğinden
açılır; açılan pencere kapatılınca site de kapanır. Panel zaten açıksa yalnızca sayfayı açar. Masaüstü
için dosyayı taşımayın, kısayolunu oluşturun.

Komutla, PowerShell'de (tarayıcıyı kendiliğinden açmaz; adresi elle açın):

```powershell
cd "C:\Users\mehmet ali\Desktop\veri analizi"
uv sync                              # .venv + bağımlılıklar (uv.lock'tan, Python 3.12)
uv run streamlit run app.py          # panel: http://localhost:8501
```

Testler:

```powershell
uv run pytest                        # çevrim dışı testler (sentetik veri + DEMO arayüz testi)
uv run pytest -m network -v -s       # GERÇEK veri erişim kontrolleri (internet gerekir)
```

VS Code: klasörü açın; yorumlayıcı otomatik olarak `.venv\Scripts\python.exe` seçilir
(`.vscode/settings.json`). Çalıştır ve Hata Ayıkla menüsünde **"Streamlit paneli"** yapılandırması var.

## Klasör yapısı

```
app.py                         Streamlit kabuğu: üst çubuk, arama, varlık başlığı, 5 sekme
scripts/check_network.py       GERÇEK ağ erişim kontrolü (+ isteğe bağlı katalog doğrulama)
scripts/measure_memory.py      Aşama aşama süreç belleği ölçümü
src/finans_paneli/
  catalog.py                   Varlık modeli, kademeli yerel sembol çözümleme (resolve)
  catalog_data/local_catalog.json  Sürümlü tohum katalog (kaynak + güncelleme tarihi)
  catalog_store.py             Katalog yükleme/kaydetme (son başarılı sürüm), sağlayıcıyla doğrulama
  search_service.py            Sembol ARAMA servisi (yerel + çevrim içi, hata/sonuç önbelleği)
  errors.py                    Hata türleri (arama erişilemiyor / bulunamadı / fiyat alınamadı …)
  providers/base.py            DataProvider arayüzü, FetchResult, standart sütunlar
  providers/yahoo.py           Yahoo Finance (yfinance): süre sınırı, hata sınıflandırma, doğrulama
  providers/derived.py         Gram altın (türetilmiş)
  providers/demo.py            DEMO sentetik veri (yalnızca açıkça seçilince)
  data.py                      FİYAT servisi: sağlayıcı kaydı + parquet önbellek + hata hafızası
  cleaning.py                  Saat dilimi, yinelenen/eksik kayıt, boşluk ve kalite raporu
  analysis.py                  Getiri, oynaklık, HO, ACF, ADF/KPSS, ufuk-takvim eşlemesi
  tda.py                       Takens gömme, ripser kalıcı homoloji, H0/H1 özetleri
  features.py                  Geriye dönük özellikler ve ileriye dönük hedef
  models.py                    AR(p), Ridge / HistGradientBoosting
  evaluation.py                İlerleyen pencere, arındırma, test dönemi, ölçüler, aralıklar, DM testi
  charts.py                    Plotly grafikleri (sabit: sürükleme/yakınlaştırma yok)
  ui/style.css                 Tema ve düzen (IBM Carbon Gray 100)
  ui/components.py             Yatay kaymayan tablo, olgu şeridi, varlık başlığı
  ui/fmt.py                    Türkçe sayı, yüzde, tarih biçimi
  ui/views.py                  Sekme içerikleri
tests/                         pytest testleri
graphify-out/                  Graphify bilgi grafiği (graph.json, GRAPH_REPORT.md)
```

Yeni bir piyasa/sağlayıcı eklemek için `DataProvider` arayüzünü (`fetch`, `search`) uygulayın,
`DataService.providers` sözlüğüne kaydedin ve isterseniz `catalog.LOCAL_CATALOG`'a başlangıç
varlıkları ekleyin.

## Veri kaynakları ve kısıtları

| Kaynak | Ne için | Kısıtlar |
|---|---|---|
| **Yahoo Finance** (`yfinance`) | BIST endeks/hisse (`.IS`), ABD/Avrupa hisseleri, `GC=F`, `GLD`, `USDTRY=X` vb.; çevrim içi sembol arama | Ücretsiz, **resmî olmayan** uç nokta; Yahoo kullanım koşullarına tabidir, kişisel/araştırma amaçlıdır. İstek sınırı (HTTP 429) ve zaman aşımları görülür. Gecikme süresi garanti edilmez; panel günlük kapanış kullanır ve sağlayıcı bildirmiyorsa "bildirmiyor" yazar. |
| Türetilmiş gram altın | TRY/gram | Yukarıdaki iki Yahoo serisine bağlıdır (formül aşağıda). |
| DEMO | Arayüzü denemek | **Sentetik**; kırmızı bantla etiketlenir, gerçek veri değildir. |

Kurulum sırasında denenip **kullanılmayan** kaynak: Stooq CSV uç noktası JavaScript tabanlı bot
doğrulaması istediği için (aşılmaya çalışılmadı) devre dışı bırakıldı.

Alternatif sağlayıcı (değerlendirildi, eklenmedi): **TCMB EVDS** resmî ve ücretsizdir ancak API
anahtarı ister ve yalnızca kur/makro seriler sunar; **Stooq** bot doğrulaması istiyor. Farklı
kaynaklar sessizce birleştirilmez; eklenirse kaynak değişimi panelde ayrıca gösterilmelidir.

## Arayüz kuralları

`tests/test_layout.py` denetler:

* Yatay kaydırma yok: `st.dataframe`/`st.table` yerine `ui.table` (metin sarar, 700 pikselin altında
  satırlar etiket/değer olarak alt alta döner). Kenar çubuğu yok; arama, ufuk ve ayarlar üst çubukta.
* Sürükleme yok: kaydırıcı yerine seçim kutusu; grafiklerde yakınlaştırma/kaydırma kapalı, dönem düğmeyle seçilir.
* Emoji, degrade, gölge ve dekoratif kart yok. Sayılar sağa yaslı, `1.234,50` ve `20.11.2026` biçiminde.
* Yazı tipi sistemden gelir (Segoe UI); dış yazı tipi sunucusuna istek gönderilmez.
* Dışarıdan gelen metin HTML içine yalnızca escape edilerek yazılır.
* Dar ekranda (≤640 piksel) üst çubukta arama ve Ara yan yana, ufuk ve Ayarlar yan yana; Yenile ve Değiştir
  yan yana.

### Hız ve gezinme

* **Tembel sekmeler:** yalnız açık sekme hesaplanır ve çizilir (`st.tabs(..., on_change="rerun")`). Risk
  modelleri (~2 sn) yalnız Risk sekmesi açılınca çalışır; sonuçlar oturumda saklanır, sekmeye dönüş ~0,2 sn.
  Sekmede çizilmeyen bileşenin değeri Streamlit tarafından silinir; seçimler (dönem, TDA tarihi, portföy
  seçimi ve ağırlıkları) `ui.kept`/`ui.keep` ile gölge anahtarda korunur.
* **Bağlantı:** adres çubuğu açık varlığı ve sekmeyi taşır, örneğin `?varlik=THYAO.IS&tabs=Risk`. Yer imine
  eklenebilir; yalnız katalogdaki semboller açılır. Sol üstteki "Finans Paneli" ana sayfaya (Piyasalar) döner.
* Ölçüm (XU100, ılık önbellek): varlık açılışı 4,0 → 0,7 sn. Ağır `arch` kütüphanesi yalnız risk hesabında
  yüklenir; çapraz kontroldeki olay taraması tek `searchsorted` geçişine indirildi (sonuçlar aynı).

Tema (`.streamlit/config.toml`) veya `src/` değişince sunucu yeniden başlatılmalıdır; F5 yetmez.

## Sembol arama

Arama **form + "Ara" düğmesiyle** başlar (her tuşta istek yok) ve fiyat indirmeden **ayrı** bir servistir.

1. **Yerel çözümleme** (ağsız, her zaman): büyük/küçük harf, baş/son boşluk ve Türkçe karakterler
   normalleştirilir (`İŞ BANKASI` = `is bankasi`). Kademeler: kesin sembol (`FROTO.IS`) → sağlayıcı
   sembolü son eksiz (`froto`) → tam şirket adı/takma ad (`Ford Otosan`) → ad öneki/parçası.
2. **Tek ve kesin** yerel eşleşme varsa varlık hemen seçilir, çevrim içi arama **beklenmez**.
   Başka güçlü aday da varsa (ör. `ford` → `F` Ford Motor ve `FROTO.IS` Ford Otosan; `sap` → `SAP`
   NYSE ve `SAP.DE` Xetra) kullanıcı seçer — borsa, ülke, para birimi, tür tabloda gösterilir.
3. Kesin yerel eşleşme yoksa (ve kutu işaretliyse) **Yahoo araması** en fazla 8 sn beklenir.
   Başarısız olursa yerel sonuçlar yine kullanılır; kırmızı "eşleşme yok" yalnızca servis çalışıp
   gerçekten sonuç yoksa gösterilir.
4. **Yanlış yazım** (`frotto`) için "Bunu mu demek istediniz?" önerisi çıkar; tıklanmadan geçilmez.
5. **Doğrudan sembol**: katalogda olmayan, sembole benzeyen girdi (`ABCD`, `XYZ.L`) "doğrulanmamış
   sembol" adayı olur. Son eki olmayan 3–6 harfli girdi için ayrıca `ABCD.IS` "Borsa İstanbul adayı"
   önerilir — **körlemesine eklenmez**. Fiyat çekilince sağlayıcının bildirdiği borsa/para birimi/tür
   gösterilir; katalogla uyuşmazlık varsa uyarı çıkar. Bilinmeyen alanlar "bilinmiyor" yazılır.

**Yerel katalog** (`src/finans_paneli/catalog_data/local_catalog.json`): ~106 varlık (≈80 BIST
hissesi/endeksi, ABD/Almanya/İngiltere/Japonya örnekleri, altın, dövizler) — sürüm, güncelleme
tarihi ve kaynak bilgisiyle. **BIST 100 üyeliğini temsil etmez.** Doğrulama:

```powershell
uv run python scripts/check_network.py --verify-catalog
```

Her kayıt sırayla (2 sn aralıkla) sağlayıcı meta verisiyle (borsa kodu, para birimi, enstrüman türü,
ad) karşılaştırılır; 429'da durur. Sonuç `data/catalog/local_catalog.json`'a **atomik** yazılır,
önceki sürüm `.bak` olarak saklanır; dosya bozulursa otomatik olarak son başarılı sürüme, o da
yoksa tohum kataloğa düşülür.

## Önbellek ve tekrar engelleme

| Ne | Nerede | Süre / sınır |
|---|---|---|
| Fiyat verisi | `data/cache/*.parquet` + `.json` (çekilme zamanıyla) | 12 saat "güncel"; süre dolunca veya çekildikten sonra yeni kapanış oluşunca **ESKİ** etiketli |
| Başarısız fiyat isteği | süreç belleği | 60 sn (429'da ≥ 60 sn) tekrar gönderilmez; "Tekrar dene" atlar |
| Çevrim içi arama sonucu | süreç belleği (LRU 128) | başarı 1 saat; hata 60 sn; 429 ≥ 60 sn |
| TDA özellikleri | oturum (son 2) + `st.cache_data` (4 kayıt, 1 saat) | parametre + veri imzasıyla |
| Model sonuçları | oturum (son 3) | parametre + veri imzasıyla |

Dosya adı `sağlayıcı__sembol__özet` biçimindedir (özet: tam sembolün SHA-256'sının ilk 12 karakteri);
`SAP` / `SAP.DE` gibi semboller ayrı dosyalardadır. 2026-11-22 öncesi adlandırılmış dosyalar silinmez:
yalnızca içindeki sembol istenenle birebir aynıysa okunur, üzerlerine yazılmaz.

Yenileme başarısız olup önbellek varsa veri **çekilme zamanı ve "ESKİ" etiketiyle** gösterilir
(fiyat başlığında ve Tahmin sekmesinde). Önbellek yoksa gerçek hata gösterilir; **sentetik veriye
otomatik geçilmez** (DEMO yalnızca açıkça seçilir).

## Hata giderme

| Panelde görülen | Anlamı | Ne yapmalı |
|---|---|---|
| "Çevrim içi arama şu an kullanılamıyor" | Yahoo arama uç noktası süre sınırında yanıt vermedi / 429 | Yerel adayları veya doğrudan sembolü kullanın; "Aramayı tekrar dene" |
| "… için eşleşme bulunamadı" | Arama servisi **çalıştı** ve sonuç yok | Yazımı kontrol edin; önerilere bakın |
| "Fiyat verisi alınamadı: … süre aşıldı" | Ağ/sağlayıcı geçici hatası (en fazla 3 deneme, toplam ≤ 45 sn) | "Tekrar dene" veya "Önbellekteki veriyi kullan" |
| "İstek sınırına ulaşıldı (HTTP 429)" | Sağlayıcı kısıtlaması | En az 60 sn bekleyin |
| "Sağlayıcı bu sembol için fiyat verisi döndürmedi" | Sembol desteklenmiyor/hatalı | Diğer adayları deneyin |
| "Fiyat verisi bozuk veya eksik" | Doğrulama başarısız (tarih dizini yok, kapanışlar eksik/≤0) | Veri kullanılmaz; başka kaynak/sembol |

Teknik ayrıntılar her mesajın altındaki **"Teknik ayrıntı"** bölümündedir.

**2026-11-21 zaman aşımı tanısı** (`froto` araması ≈6 sn'de curl 28): proxy tanımlı değil;
DNS, IPv4 ve IPv6 bağlantısı çalışıyor; aynı arama URL'si sistem `curl`'üyle 0,3 sn'de 200 döndü,
kısa süre sonra sade istemciler **HTTP 429** almaya başladı. yfinance'in tarayıcı-taklitli istemcisi
(curl_cffi) bağlantı/TLS aşamasında **aralıklı** takıldı (IPv4 ve IPv6'da 5 denemenin 2–4'ü).
Ayrıca yfinance crumb adımında kendi ≈30 sn zaman aşımını kullanıyor ve çağıranın `timeout`
değerini dikkate almıyor. Sonuç: yerel ağ sorunu değil, **sağlayıcı tarafı kısıtlama + istemci zaman
aşımı davranışı**. Çözüm: kesin toplam süre sınırı, yalnızca geçici hatalarda sınırlı yeniden
deneme, 429'da soğuma, hata önbelleği — TLS doğrulaması kapatılmadı, kısıtlar aşılmaya çalışılmadı.
Not: `YFRateLimitError` Retry-After başlığını taşımadığı için 429'da sabit 60 sn soğuma uygulanır.

## Bellek ve hesap sınırları

Ölçüm: `scripts/measure_memory.py` (FROTO, veri önbellekten, Streamlit AppTest ile **aynı süreçte**;
gerçek sunucu süreci ayrıca ölçülmedi). Değerler süreç RSS'idir.

**Açılış belleği** (panel ilk açıldığında) ile **tepe bellek** (oturum boyunca en yüksek) ayrı
değerlendirilmelidir:

| | Önce | Sonra | Yorum |
|---|---|---|---|
| Açılış | 230 MB | 130 MB | Azalma, açılışta artık veri yüklenmemesi ve TDA hesaplanmamasından. **Aynı iş yükünün karşılaştırması değildir.** |
| Veri yüklendikten sonra | 238 MB | 218 MB | |
| TDA sonrası | (açılışta otomatik) | 229 MB | |
| Model değerlendirmesi sonrası | 250 MB | 243 MB | |
| **Tepe** (peak working set) | 252 MB | 259 MB | **Pratikte değişmedi** (ölçüm gürültüsü düzeyinde, hafifçe yüksek). |

TDA'nın kendi Python bellek tepesi profilden bağımsız olarak < 1 MB (40 noktalık pencere, 40×40
mesafe matrisi); tracemalloc yalnızca Python ayırmalarını sayar, C uzantılarının tüm belleğini değil.

**Önceki kapanma hakkında:** Claude Code, arka plandaki Streamlit görevini "sistem belleği kritik
düzeyde azaldı" bildirimiyle durdurdu. O an için ne panel sürecinin ne de diğer süreçlerin bellek
kullanımına dair ölçüm veya log kaydı var; bu yüzden kapanmanın nedeni (hangi sürecin belleği
tükettiği) **kesin olarak bilinmiyor**. Ölçülen panel tepe belleği (~260 MB) ölçüm anındaki boş
bellekle (3,4–3,9 GB) karşılaştırıldığında küçüktür; bu, panelin tek neden olmadığını düşündürür ama
kanıtlamaz.

Sınırlar: TDA profilleri Hafif (son 1000 pencere) / Standart (2500, varsayılan düzen) / Kapsamlı
(4000); pencere ≤ 120 (arayüz) / 250 (kod); homoloji ≤ H1; hesap sıralı. BLAS/OpenMP iş parçacıkları
model eğitiminde 2 ile sınırlı; Yahoo istekleri en fazla 2 eşzamanlı. Profil yalnızca hesaplanan
pencere sayısını (en son tarihler) sınırlar — yöntem değişmez; sınır dışı tarihlerde TDA özelliği
NaN kalır ve model karşılaştırması bu ortak tarihlerle yapılır (panelde gösterilir).

### İşlem olmayan günler
Hisse/ETF'de hacmi 0, O=H=L=C ve önceki kapanışın aynısı olan satırlar (Yahoo'nun BIST tatil yer
tutucuları) çıkarılır ve sayılır. 2026-11-22 öncesinde üretilen hisse sonuçları bu satırları işlem
günü sayıyordu.

### Bozuk düzeltilmiş fiyat geçmişi
`adj_close ≤ 0`, `adj_close > close × 1,01` veya `temettü ≥ önceki kapanış` görülürse o tarihten önceki
düzeltilmiş geçmiş güvenilmez sayılır: düzeltilmiş fiyatla analize alınmaz ve panelde uyarılır
(ör. FROTO, 31.08.2004 öncesi: temettü eski TL ile gelmiş).

### Altın: enstrüman türleri ayrı tutulur
* `GC=F` — COMEX altın **vadeli işlem**, sürekli ön vade (spot değildir; vade geçişlerinde sıçrama olabilir), USD/troy ons.
* `GLD` — altın **ETF** pay fiyatı, USD.
* `GRAM_ALTIN` — **türetilmiş**: `gram (TRY) = GC=F kapanış (USD/ons) × USDTRY=X kapanış (TRY/USD) ÷ 31,1034768`.
  Yalnızca iki serinin ortak günleri kullanılır; kapanış saatleri farklıdır (New York / Londra). Kuyumcu veya banka gram fiyatı değildir.

### Fiyat türü
* **Düzeltilmiş** (varsayılan): Yahoo `Adj Close` — bölünme + temettü düzeltmeli.
* **Ham**: Yahoo `Close` — yalnızca bölünme düzeltmeli. Kullanılan tür panelde gösterilir.

BIST paylarında aynı iki tür İş Yatırım verisinden kurulur (aşağıya bakın).

### BIST payları: birincil kaynak İş Yatırım
BIST paylarında (`.IS`, endeks ve fon dışı) fiyat İş Yatırım `HisseTekil` uç noktasından alınır
(`providers/isyatirim.py`). Yahoo yedek ve karşılaştırma kaynağıdır. Gerekçe çapraz kontroldedir:
Yahoo'nun BIST pay verisi 2012 öncesinde İş Yatırım'dan yılda 150–190 gün ayrışıyor. Yahoo'da ayrıca
THYAO'da 3.1.2005 ×982 ölçek kırılması, GARAN 9.6.2008 ve FROTO 27.5.2005'te düzeltilmemiş bedelsiz var.

* Alanlar: ham kapanış/en düşük/en yüksek (`HG_*`), düzeltilmiş kapanış (`HGDG_KAPANIS`) ve TL hacim.
  Açılış fiyatı bu kaynakta yoktur.
* Sermaye işlemleri ayrıca verilmez; düzeltme oranından çıkarılır. ρ_t = düzeltilmiş / ham kapanış, k = ρ_t/ρ_{t−1}.
  Olay sayılması için k, iki günün yuvarlama hatasının 2 katını aşmalı ve kalıcı olmalı (ρ ertesi gün eski düzeyine
  dönmemeli). k ≥ 1,10 bedelsiz/bölünme (oran k), daha küçüğü nakit temettü (kapanış_{t−1}·(1 − 1/k)). THYAO,
  GARAN ve FROTO'da bulunan temettüler Yahoo kayıtlarıyla tarih ve tutar olarak örtüşüyor (ör. THYAO 16.6.2025, 3,442 TL).
* "Ham" fiyat türü Yahoo'daki tanımla aynıdır: yalnız bölünmeye göre düzeltilir.
* İş Yatırım alınamazsa (ağ, biçim değişikliği) seri Yahoo'dan gelir ve bu bir notla belirtilir. Yahoo alınamazsa
  İş Yatırım tek başına sabit BIST meta verisiyle kullanılır. Ölçüm: THYAO'da en büyük düşüş −%63,8 (Yahoo, 2005
  sonrası) yerine −%79,1 (2000 sonrası). GARAN'da Yahoo'nun 25.9.2001 tarihli sahte −%33,7'lik günü kalktı.

### Veri kalitesi kuralları
Zaman damgaları borsanın yerel saat dilimine çevrilip takvim gününe indirgenir. Yinelenen tarihlerde
sonuncu tutulur ve sayılır. Fiyatı eksik/sıfır/negatif satırlar çıkarılır ve sayılır; **eksik günler
doldurulmaz**, 4 günden uzun boşluklar listelenir. |günlük log getiri| > %20 olan günler işaretlenir.

Denetim (`src/finans_paneli/audit.py`, temizleme hattında sırayla). Değer uydurulmaz; hatalı olduğu
gösterilebilen satır ya da alan çıkarılır ve tarihiyle raporlanır:

| Denetim | Kural | İşlem |
|---|---|---|
| OHLC tutarlılığı | yüksek ≥ max(açılış, kapanış), düşük ≤ min(açılış, kapanış) | Bozuk günde açılış/yüksek/düşük NaN, kapanış korunur |
| Ölçek kırılması | Tek günde ×4 ya da ÷4, bölünme kaydı yok (ör. THYAO 3.1.2005, ×982: YTL geçişi) | Kırılma öncesi kullanılmaz |
| Borsa takvimi | `exchange_calendars` (BIST: XIST, ABD: XNYS…) | Takvim dışı yer tutucu (düz çubuk, sıfır hacim ya da değişmeyen fiyat; ör. 8.2.2023 deprem kapanışı) çıkarılır; eksik işlem günleri listelenir |
| Bayat fiyat | ≥ 5 gün aynı fiyat, hacim yok | İlk gün dışındakiler çıkarılır |
| Hatalı fiyat | \|r\| > max(%10, 8·MAD-σ) ve ertesi gün ≥ %70 geri dönüş | O günün fiyatı çıkarılır |
| Düzeltilmemiş bölünme | ±3 gün içinde bölünme kaydı ve fiyat oranı kayda uyuyor | Kırmızı not |
| Fiyat limiti dışı | BIST payında tek günde > %25 (fiyat limiti nedeniyle piyasa hareketi olamaz) | İşaretlenir, sarı not |

Kalite notu: **Yeşil** (sorun yok), **Sarı** (düzeltilen ya da dikkat gereken nokta var), **Kırmızı** (getiri ve
risk hesaplarını bozabilecek sorun). Not ve nedenleri Veri sekmesinin başında; Tahmin ve Risk sekmelerinde
yeşil değilse tek satırlık uyarı. Kayıt bulunmayan büyük hareketler (1987, 2000, 2018 kur krizi gibi) yalnız
listelenir, notu etkilemez.

### İkinci kaynakla çapraz kontrol
BIST payları, BIST endeksleri ve Dolar/TL için Yahoo verisi ikinci bir kaynakla karşılaştırılır
(`src/finans_paneli/crosscheck.py`):

| Varlık | İkinci kaynak |
|---|---|
| BIST payı | İş Yatırım `HisseTekil`, düzeltilmiş kapanış |
| BIST endeksi | İş Yatırım `IndexHistoricalAll` |
| Dolar/TL | TCMB döviz satış kuru (İş Yatırım yanıtındaki `DD_DEGER`; TCMB XML'iyle birebir aynı olduğu denetlendi) |

Ortak günlerde günlük log getiriler karşılaştırılır: d = r_Yahoo − r_ikinci. Seviye yerine getiri kullanılır,
çünkü temettü düzeltmesi seviyeyi sabit oranla kaydırabilir. |d| > max(taban, 6·MAD-σ) olan gün ayrışan
sayılır. Taban pay ve endekste %0,5, kurda %1,5'tir (TCMB kuru 15:30'da belirlenir, Yahoo günün sonunu verir).
Bir gün ayrışıp ertesi gün birleşen çift tek olay sayılır. Kurda bu durum saat farkıdır, hata sayılmaz.
Son bir yıldaki ayrışma ya da verinin ikinci kaynağa göre geride kalması kalite notunu Sarı yapar. Ayrışma
yıllara göre özetlenir; "uyumlu olduğu dönem", her yıl ayrışma payının %2'nin altında kaldığı ilk yıldır.
İkinci kaynak yalnız karşılaştırma içindir; seriye değer aktarılmaz. Disk önbelleği 12 saattir; ağ yoksa
eski önbellek, o da yoksa yalnız bir not gösterilir.

Gerçek veride (Aralık 2026): XU100, 2000'den beri iki tek günlük fark dışında birebir aynı. THYAO, FROTO
ve GARAN 2021'den beri uyumlu. Yahoo'nun 2012 öncesindeki BIST pay verisi ise İş Yatırım'dan yılda
150–190 gün ayrışıyor. Dolar/TL 2009'dan beri uyumlu. THYAO'daki 3.1.2005 ×982 sıçraması İş Yatırım'da
yok; bu da Yahoo hatası olduğunu doğruluyor.

Not: olasılıksal v1'in doğrulaması (commit 0d814e6) bu denetimden önceki temizlemeyle yapıldı. Denetim aynı
seride bazı satırları çıkarabildiği için o raporun sayıları bugünkü temizlemeyle birebir yeniden üretilmeyebilir.

## Tahmin: olasılıksal v1

Panelin ana tahmini fiyat aralığıdır (%50/80/90); düğmesiz ve bir saniyenin altında gelir. Yön tahmini yoktur.
Model kilitlendikten sonra 90 görülmemiş varlıkta doğrulandı: çalkantılı dönemde %90 aralığın tutma oranı (5 gün) %81,9 → %90,3.
Yöntem, kanıt, sınırlar ve kaynaklar: [docs/TAHMIN_YONTEMI.md](docs/TAHMIN_YONTEMI.md).

**Kısa geçmişli BIST payları (genc-pay-v1).** v1 en az 2·250 + h gözlem ister (~2 yıl); yeni halka arzda
panel bunun nedenini ve tahminin en erken ne zaman mümkün olacağını yazar. 21 gözlemden sonra kısa geçmiş
modeli devreye girer: σ payın kendi EWMA'sı, aralığın şekli başka yeni payların ilk 504 gözlemindeki
hatalardan. Sonuçlardan önce kilitlendi (`437ea1a`), 356 yeni payın ~146 bin tahmininde doğrulandı
(`5111bbf`): 1 ve 5 günde kabul (%90 aralık %89,8 tuttu), 20 günde kabul edilmedi ve gösterilmez. Ayrıntı:
[docs/TAHMIN_YONTEMI.md](docs/TAHMIN_YONTEMI.md#kısa-geçmişli-bist-payları-genc-pay-v1).

Referans / AR(p) / ML / ML+TDA karşılaştırması Tahmin sekmesinde ayrı düğmededir. Aşağıdaki "Yöntem" ve
"Sabit değerlendirme sonuçları" bölümleri o karşılaştırmayı anlatır.

## Canlı tahmin günlüğü

Geçmiş test, modelin geçmişte nasıl çalışacağını ölçer. Günlük ise tahmini **üretildiği anda** kaydeder ve
vadesi dolunca gerçekleşenle puanlar (`src/finans_paneli/journal.py`, Tahmin sekmesinin altında).

* **Kayıt:** Tahmin sekmesinde gösterilen her canlı tahmin otomatik yazılır. Anahtar (sembol, fiyat türü,
  ufuk, köken günü); aynı anahtar ikinci kez yazılmaz, ilk kayıt geçerlidir. Satırda kayıt zamanı, köken
  fiyatı, 19 kantil, koşulsuz dağılımın kantilleri (beceri referansı), veri kaynağı ve kalite notu bulunur.
* **Canlı sayılmayan tahmin yazılmaz:** demo veri, eski veri, 4 günden eski son gözlem ya da geçmişe
  çekilmiş bitiş tarihi. Bu durumlarda sonucun bir kısmı zaten gerçekleşmiş olur.
* **Değiştirilemezlik:** `ozet_n = SHA256(ozet_{n−1} + satır)`. Geriye dönük her düzeltme zinciri bozar ve
  panel bunu gösterir.
* **Puanlama:** köken gününden sonra seride h gözlem oluşunca y = ln(P_{t+h}/P_t). Hesaplanan ölçüler:
  pinball kaybı (19 kantil), koşulsuz dağılıma göre beceri, %50/%80/%90 kapsamı (binom testi) ve PIT
  dağılımı. Ardışık günlerin vadeleri üst üste biner; isabetler bağımsız olmadığı için binom p iyimserdir.
* **Dosyalar:** `data/journal/tahminler.jsonl` (yalnız eklenir) ve `puanlar.jsonl`. Dizin git dışındadır;
  `FINANS_JOURNAL_DIR` ile değiştirilebilir.
* **Panel açılmadan güncelleme:** `uv run python scripts/journal_update.py [--assets ...] [--horizons 1 5 20]`.
  İzleme listesi için bugünkü tahmini yazar ve vadesi dolanları puanlar. Her iş günü kapanıştan sonra bir kez
  çalıştırmak yeterlidir. Bu makinede Windows Görev Zamanlayıcı'da "FinansPaneli - Tahmin gunlugu" görevi
  hafta içi 19:00'da `scripts/journal_update.cmd` başlatıcısını çalıştırır (kaçırılırsa bilgisayar açılınca);
  çıktı `data/journal/calisma.log` dosyasına eklenir. Kaldırmak için:
  `Unregister-ScheduledTask -TaskName "FinansPaneli - Tahmin gunlugu"`.

## Portföy sekmesi

2–8 varlığı (TL ya da USD cinsinden) aynı temel para biriminde karşılaştırır ve seçilen ağırlıklarla portföyün
riskini ölçer (`src/finans_paneli/portfolio.py`, `ui/portfolio_view.py`).

* **Veri:** P_temel = P × aynı günün USDTRY kapanışı (ya da bölümü). Yalnız tüm varlıkların gözlemi olan günler
  kullanılır; tatil farkında getiri sonraki ortak güne uzanır, gün doldurulmaz. Dolar varlığı TL'ye
  çevrildiğinde ortak geçmiş USDTRY verisiyle (2005) başlar.
* **Karşılaştırma:** 100'e endekslenmiş performans; yıllık bileşik getiri, yıllık oynaklık, oran, en büyük
  düşüş ve en kötü gün (seçilen dönemde).
* **Korelasyon:** aynı dönemde normal günler ve stres günleri (eşit ağırlıklı sepetin en kötü %10'u). Uç
  günlerde korelasyon kısmen mekanik olarak da artar; bulgu yaklaşık okunur.
* **Portföy:** Σw = 1, açığa satış yok, günlük yeniden dengeleme: r_p = Σ wᵢRᵢ. Değer serisi V = Π(1 + r_p),
  Risk sekmesinin modellerine verilir (HAR, GJR-GARCH + FHS VaR/ES, geriye dönük test, düşüş).
* **Risk katkısı:** son 252 ortak gün; σ_p = √(wᵀΣw), MCᵢ = (Σw)ᵢ/σ_p, CCᵢ = wᵢ·MCᵢ (ΣCCᵢ = σ_p), risk payı
  = CCᵢ/σ_p. Çeşitlendirme oranı DR = Σwᵢσᵢ / σ_p.
* En iyi ağırlık önerilmez; işlem maliyeti ve vergi yoktur.
* Renkler varlığa bağlıdır, sıraya değil: bir varlık çıkarılınca diğerlerinin rengi değişmez. 8 renk yuvası,
  panel yüzeyinde (#161616) renk körlüğü ve kontrast doğrulayıcısından geçti. Korelasyon haritası ıraksak
  ölçekte: mavi (−1), gri (0), kırmızı (+1).

Örnek (Aralık 2026, TL; THYAO 40, XU100 30, altın vadeli 20, AAPL 10): THYAO'nun ağırlığı %40, riskteki payı
%56. Çeşitlendirme oranı 1,33. Stres günlerinde ortalama korelasyon −0,04, normal günlerde 0,07: TL bazında
altın ve dolar varlıkları BIST'in kötü günlerinde ters yönde hareket ediyor.

## Risk sekmesi ve Sözlük

Risk sekmesi (`src/finans_paneli/risk.py`, görünüm `ui/risk_view.py`) seçili varlığın tüm geçmişiyle, ~1–3 sn'de:

| Bölüm | Yöntem | Neden bu yöntem |
|---|---|---|
| 20 günlük oynaklık | HAR (5/20/60 günlük log gerçekleşen oynaklık), %80 aralık | BIST araştırmasında (7. adım, kilitli) LSTM, Transformer ve haber verili modeller HAR'ı geçemedi |
| Yarın için VaR / ES (%1, %5) | GJR-GARCH-t oynaklığı × standart hataların dağılımı (FHS) | 8. adımda dört aday arasında en düşük pinball kaybı |
| Geriye dönük test | Son ~750 gün, her gün yalnız önceki veriyle; Kupiec ve Christoffersen | Modelin bu varlıkta tutup tutmadığını gösterir |
| Rejim | İki durumlu Markov (Hamilton), son ~10 yıl, filtrelenmiş olasılık | Durum özetidir; 8. adımda kriz öngörüsü göstermedi (AUC ≈ 0,51) |
| Düşüş | Zirveden uzaklık, en büyük düşüş, en kötü 5 gün | Tanımlayıcı |

Uyarlanabilir konformal VaR (ACI) araştırmada kapsamayı tutturdu ama aşırı temkinli olduğu için alınmadı.
Araştırma: [bist-tda-erken-uyari](https://github.com/Mehmetali9838/bist-tda-erken-uyari), raporlar 07 ve 08.

"Sözlük" sekmesi (`ui/glossary.py`) paneldeki terimleri (oynaklık, VaR, ES, Kupiec, p-değeri, rejim…) günlük dille
açıklar; Risk sekmesinin başında da kısa bir açıklama bölümü vardır.

## Yöntem

**Hedef:** `y_t = ln(P_{t+h} / P_t)`, h ∈ {1, 5, 20} **gözlem**, yani o varlığın kendi işlem takviminde
h kayıt sonrası. Panel, h'nin geçmişte kaç takvim gününe karşılık geldiğini (medyan/min/%90/maks)
varlık bazında gösterir. Fiyat tahmini `P_t·exp(ŷ)`, yön `sign(ŷ)`.

**Modeller**
* Referans: rastgele yürüyüş (ŷ = 0). Yön üretmez; yön doğruluğu "tanımsız" gösterilir.
* Klasik: günlük log getirilerde AR(p), p ∈ 0…5 eğitim verisinde AIC ile (tüm p adayları aynı örneklemde); h adım özyinelemeli toplam.
* ML: Ridge — `GridSearchCV(Pipeline[StandardScaler, Ridge])`, alfa ∈ 10^[-2…4] (13 değer), iç
  `TimeSeriesSplit(n_splits=4, gap=h)`; ölçekleyici **her iç katta** yalnızca o katın eğitim bölümüne
  uydurulur — veya HistGradientBoosting (sabit parametreler). **Aynı yöntem** TDA özellikleriyle ve
  olmadan, aynı satırlarda eğitilir/test edilir. Özellik seçimi yapılmaz.

**Değerlendirme (sızıntı önlemleri)** — `tests/test_audit.py`, `tests/test_leakage.py` ile doğrulanır
* Rastgele bölme yok; ilerleyen (genişleyen) pencere, her N anda yeniden eğitim.
* Tahmin anı t'de eğitime yalnızca `s + h ≤ t` olan satırlar girer (hedefi t'de bilinenler).
* Son %25 **test dönemi** ayrıdır; geliştirme anları hedefleri test dönemine taşmayacak şekilde
  budanır (`t + h < test başlangıcı`). Aralık kalibrasyonu yalnızca geliştirme artıklarıyla yapılır.
* **Uçtan uca kontrol:** T'den sonraki fiyatlar değiştirildiğinde T'ye kadarki tüm model tahminleri,
  geliştirme ölçüleri ve aralık kantilleri birebir aynı kalır (ölçekleme, iç CV, AR mertebesi, TDA dahil).
* **Tamamlanmamış son gün:** Yahoo işlem saatlerinde o günün kapanmamış çubuğunu döndürür. Karar
  verinin **çekildiği ana** göre verilir (bakıldığı ana göre değil): çekilme, o günün seans sonundan
  (`currentTradingPeriod.regular.end`) + 30 dk'dan önceyse çubuk çıkarılır ve raporlanır. Pay gereklidir:
  BIST'te seans sonu 18:00, son fiyat ≈18:10'dur. Seans bilgisi yoksa çekildiği günün çubuğu çıkarılır.
  Gram altında kural her bileşene birleştirmeden önce uygulanır. Kapanış kesinleşince önbellek eskir.
* **Sabit değerlendirme düzeni** (`config/degerlendirme_standart.json`) kör bir ön kayıt değildir (FROTO ve
  THYAO test sonuçları düzenden önce görülmüştü; bkz. sonuçlar bölümü);
  panel varsayılanları buradan okunur, sapma olursa uyarı gösterilir. Test sonuçlarına bakarak ayar
  değiştirmek test dönemini örneklem içi yapar.
* Tüm modeller ortak tarihlerde karşılaştırılır; n, tarih aralığı, MAE, RMSE, yön doğruluğu, "hep
  yukarı" taban oranı ve her modelin **pozitif tahmin oranı (ŷ>0)** gösterilir. Bir model test boyunca
  hep aynı işaretli tahmin yaptıysa yön doğruluğu gerçek beceri değil "hep yukarı" oranıdır; bu belirtilir.
* **TDA katkısı:** aynı ML yöntemiyle ΔMAE ve **Diebold–Mariano** testi: kayıp = kare hata (log
  getiri), d_t = e²(TDA'sız) − e²(TDA'lı); uzun dönem varyans Newey–West (Bartlett, h−1 gecikme;
  h adımlı örtüşen hedeflerin MA(h−1) bağımlılığı); Harvey–Leybourne–Newbold küçük örnek düzeltmesi;
  p-değeri t(n−1). n < 30'da test yapılmaz, n < 100'de uyarılır. **Varsayım uyarısı:** ML modelleri
  iç içedir (TDA'lı ⊃ TDA'sız) ve pencere genişleyendir; bu durumda DM'nin standart dağılımı garanti
  değildir (Clark–McCracken) — p-değeri yaklaşık bir göstergedir. Anlamlı fark bulunmaması
  "TDA katkısı ölçülmedi" demek değildir: katkı **değerlendirildi**, anlamlı iyileşme
  **gösterilemedi**; bu, modellerin eşdeğer olduğunu kanıtlamaz.
* Tahmin aralığı: ampirik artık kantilleri, nominal %90; test dönemindeki gerçekleşen kapsam ayrıca
  raporlanır. "Güven yüzdesi" ve al/sat etiketi gösterilmez.
* Her tahminle birlikte son gözlem tarihi, üretim zamanı, ufuk/hedef tanımı, son fiyat, tahmin
  getirisi ve karşılık gelen fiyat, model, veri kaynağı ve verinin eski olup olmadığı gösterilir;
  yapılandırma + veri imzası + sonuçlar JSON olarak indirilebilir.

**TDA:** günlük log getirilerde kayan pencere (varsayılan 40), pencere içi z-standartlaştırma,
gecikmeli gömme (τ, d ayarlanabilir), `ripser` ile Vietoris–Rips kalıcı homolojisi (H0, H1).
Özetler: toplam/maksimum kalıcılık, kalıcılık entropisi, H1 çubuk sayısı. **H0'daki tek sonsuz çubuk
tüm özetlerden dışlanır**; H1'de sonsuz çubuk oluşursa o da dışlanır. Diyagramda sonsuz noktalar ayrı
"∞" çizgisinde gösterilir. Geçersiz birleşimler (`pencere − (d−1)τ < 15`) engellenir; pencere ≤ 250,
en fazla 4000 pencere hesaplanır; sonuçlar parametrelerle önbelleklenir.

## Sabit değerlendirme sonuçları (2026-11-21)

> **Bağımsızlık sınırı:** Düzen yazılmadan önce FROTO.IS ve THYAO.IS'in örtüşen test dönemi sonuçları
> görülmüştü; FROTO'nun aşağıdaki test sonuçları bağımsız doğrulama sayılamaz. XU100, AAPL, USD/TRY ve
> GC=F için düzenden önce model sonucu üretilmemişti; bu raporla onların test dönemleri de görülmüş oldu.

Düzen: `config/degerlendirme_standart.json` (parametreleri yazıldıktan sonra değiştirilmedi):
2016-01-01'den itibaren düzeltilmiş kapanış; TDA pencere 40, τ=1, d=3, standart profil (2500
pencere); Ridge; en az 500 eğitim satırı; her 20 anda yeniden eğitim; son %25 test. Tam kayıt:
`reports/degerlendirme_standart-2026-11-21.json`, özet: `.md`. Yeniden üretmek için:
`uv run python scripts/evaluate_assets.py` (zaman damgalı YENİ dosya yazar, bu raporu ezmez). Veri: Yahoo Finance, son gözlem 2026-11-20 (tümü güncel,
tamamlanmamış gün yok). Test n = 490–500 an, yaklaşık 2024-11 → 2026-11; tüm modeller ortak tarihlerde.

Test MAE (log getiri, yüzde puan) — RW: rastgele yürüyüş, AR: AR(p), ML: Ridge, ML+TDA: Ridge + TDA özellikleri:

| Varlık | h | RW | AR | ML | ML+TDA | En düşük | DM (HLN) | p (yaklaşık) |
|---|---|---|---|---|---|---|---|---|
| FROTO.IS | 1 | 1.571 | 1.589 | 1.595 | 1.596 | RW | −2.41 | 0.016 |
| FROTO.IS | 5 | 3.747 | 3.891 | 3.924 | 3.927 | RW | −1.91 | 0.056 |
| FROTO.IS | 20 | 7.290 | 8.461 | 8.618 | 8.653 | RW | −1.04 | 0.299 |
| XU100.IS | 1 | 1.130 | 1.131 | 1.132 | 1.132 | RW | 0.22 | 0.823 |
| XU100.IS | 5 | 2.883 | 2.865 | 2.883 | 2.871 | AR | 1.92 | 0.055 |
| XU100.IS | 20 | 5.595 | 5.627 | 5.737 | 5.679 | RW | 2.46 | 0.014 |
| AAPL | 1 | 1.218 | 1.219 | 1.216 | 1.216 | ML+TDA | 0.64 | 0.525 |
| AAPL | 5 | 3.139 | 3.098 | 3.106 | 3.105 | AR | 0.09 | 0.930 |
| AAPL | 20 | 5.980 | 5.629 | 5.659 | 5.610 | ML+TDA | 0.09 | 0.931 |
| USDTRY=X | 1 | 0.109 | 0.110 | 0.112 | 0.110 | RW | −0.76 | 0.450 |
| USDTRY=X | 5 | 0.378 | 0.238 | 0.242 | 0.259 | AR | −2.25 | 0.025 |
| USDTRY=X | 20 | 1.474 | 0.747 | 0.889 | 0.945 | AR | −1.77 | 0.078 |
| GC=F (vadeli) | 1 | 1.129 | 1.129 | 1.129 | 1.129 | ML | −1.17 | 0.243 |
| GC=F (vadeli) | 5 | 2.609 | 2.583 | 2.579 | 2.582 | ML | −1.81 | 0.070 |
| GC=F (vadeli) | 20 | 5.207 | 5.100 | 5.120 | 5.131 | AR | −0.48 | 0.635 |

DM > 0: TDA'lı Ridge daha düşük kare hata. Yorum:

* **Yön becerisi yok denecek kadar az:** AR ve Ridge modelleri test döneminin %87–100'ünde **pozitif**
  getiri tahmin etti (eğilim/drift). Yön doğrulukları büyük ölçüde "hep yukarı" oranına eşit
  (ör. FROTO h=1: 46,2 = hep-yukarı oranı; USD/TRY h=20: %100 çünkü kur hep yükseldi).
* **Rastgele yürüyüş güçlü:** 15 durumun 6'sında en düşük MAE referans modelde (FROTO h=1/5/20,
  XU100 h=1/20, USD/TRY h=1). En iyi diğer modelin referanstan farkı 4 durumda 0,01 puanın altında,
  6 durumda 0,1 puanın üstünde. USD/TRY'de AR/ML'nin üstünlüğü sürekli değer kaybındaki drift'i yakalamasından.
* **TDA katkısı değerlendirildi, tutarlı iyileşme gösterilemedi.** 15 testin 3'ünde yaklaşık p < 0,05:
  biri TDA lehine (XU100 h=20), ikisi aleyhine (FROTO h=1, USD/TRY h=5). 15 karşılaştırmada %5 düzeyinde
  ~0,75 yanlış pozitif beklenir; Bonferroni (α = 0,05/15 ≈ 0,0033) ile hiçbiri anlamlı değildir. Bu,
  TDA'nın etkisiz olduğunu da kanıtlamaz; iç içe model nedeniyle p-değerleri yaklaşıktır.
* **Aralık kapsamı varlığa göre değişiyor:** FROTO/XU100/AAPL %90–95 (nominale yakın); **USD/TRY %100**
  (aralıklar çok geniş: geliştirme dönemi 2021–2023 yüksek oynaklığı içeriyor); **GC=F %66–77** (çok
  dar: test döneminde oynaklık arttı). Ampirik aralıklar rejim değişiminde kalibre kalmıyor.
* Düzen yazıldıktan sonra bu sonuçlara bakılarak parametre değiştirilmedi (öncesi için yukarıdaki
  bağımsızlık sınırına bakın).

## Testler

| Dosya | Kapsam |
|---|---|
| `test_catalog.py` | Türkçe karakter normalizasyonu, sembol/isim eşleştirme, belirsiz "altın" sonucu, bulunamayan varlık, çevrim içi hata dayanıklılığı |
| `test_symbol_resolution.py` | froto / FROTO / FROTO.IS / Ford Otosan → FROTO.IS; bilinmeyen sembol yanlış varlığa eşlenmez; belirsiz girdiler seçim ister; aynı sembol farklı borsada; yanlış yazımda yalnızca öneri; .IS körlemesine eklenmez |
| `test_search_and_fetch.py` | Arama timeout'unda yerel eşleşme; arama kapalıyken fiyat servisi; ağ hatası / boş sonuç / 429 / bozuk veri ayrımı; yalnız geçici hatada yeniden deneme; toplam süre sınırı; eski önbellek etiketi; başarısız istek tekrarlanmaz |
| `test_audit.py` | Uçtan uca sızıntı (gelecek değişince T'ye kadarki tahminler/dev ölçüleri/aralık kantilleri aynı); dev hedefleri testten önce biter; son tahmin yalnız bilinen hedeflerle; kayıt (yapılandırma/üretim zamanı); Ridge ölçekleme+alfa iç CV'de (gap=h); DM (ayrım gücü, boyut ≈%5, küçük/dejenere örnek, HLN); tamamlanmamış son gün kuralı |
| `test_regressions.py` | Önbellek kimliği (SAP/SAP.DE, ekli/eksiz semboller, büyük/küçük harf; eski dosyalar korunur); yarım günün çekilme anına göre elenmesi; gram altın bileşenleri |
| `test_layout.py` | Arayüz kuralları: kayan tablo/kaydırıcı/kenar çubuğu/emoji yok, grafikler sabit, bilimsel uyarılar korunur, HTML escape, ayar kalıcılığı, Türkçe biçim |
| `test_catalog_store.py` | Katalog kaynağı/sürümü; atomik kayıt + .bak; bozuk dosyada son başarılı sürüm; meta uyuşmazlığı |
| `test_leakage.py` | Hedef hizalaması (h=1/5/20), eğitim hedeflerinin tahmin anını aşmaması, gelecekteki veri değişince geçmiş özelliklerin değişmemesi, dev/test ayrımı ve arındırma, ortak tarihler, yetersiz veride hata |
| `test_tda.py` | Gürültülü çember → tek baskın H1 döngüsü; iki küme → bir uzun H0 çubuğu; sinüs gömmesi döngü; geçersiz parametreler |
| `test_cleaning.py` | Yinelenen/eksik kayıt, boşluk raporu, fiyat türü, saat dilimi |
| `test_app.py` | Arayüz: arama timeout'unda "froto" seçilip bir kez veri çekilir; ayar değişikliği seçimi korur ve yeni istek/TDA başlatmaz; TDA/model yalnızca düğmeyle ve tekrarlanmaz; "eşleşme yok" yanlışlıkla gösterilmez; DEMO duman testi — sahte sağlayıcı/sentetik veri, gerçek veri kanıtı değildir |
| `test_real_data.py` | `-m network`: FROTO, XU100, THYAO, GARAN, AAPL, GC=F, GLD, USDTRY, gram altın, çevrim içi arama — gerçek Yahoo verisi |

Gerçek ağ kontrolü testlerden ayrıca: `uv run python scripts/check_network.py` (FROTO.IS, GARAN.IS,
XU100.IS, AAPL, USDTRY=X, GC=F + "froto" araması; canlı çekim başarısızsa önbellek başarılı sayılmaz).

## Graphify kullanımı (kod bilgi grafiği)

Graphify yalnızca **kod yapısını** anlamak için kullanılır; TDA hesapları ile ilgisi yoktur
(kalıcı homoloji `ripser` ile yapılır).

```powershell
graphify extract . --code-only     # ilk grafik (yerel AST, LLM/API anahtarı gerekmez)
graphify cluster-only . --no-label # GRAPH_REPORT.md + graph.html (LLM ile adlandırma yok)
graphify update .                  # kod değişikliklerinden sonra
graphify query "walk_forward eğitim satırları"   # örnek sorgu
graphify affected "build_dataset"                # etki analizi
```

Geliştirme kaydı: `GRAPHIFY_LOG.md`.

## Bilinen sınırlamalar / sonraki adımlar
* Yerel katalog ≈80 BIST kaydıyla bir seçkidir; BIST'teki tüm şirketleri ve güncel BIST 100
  bileşimini içermez (resmî bileşim listesi otomatik çekilmiyor). Diğer semboller çevrim içi arama
  veya doğrudan sembol girişiyle kullanılabilir.
* Şirket adları elle girildi; `--verify-catalog` doğrulaması sağlayıcının adını da kaydeder.
  2026-11-21 doğrulaması: 102/106 doğrulandı, 0 uyuşmazlık; `XU100.IS` o anda süre sınırına takıldı
  (aynı gün canlı çekim başarılı); **`KOZAA.IS` ve `KOZAL.IS` Yahoo'da HTTP 404** verdi (sembol
  değişmiş/kaldırılmış olabilir) — "doğrulanmadı" olarak kalırlar, seçilirse panel 404 nedenini gösterir.
* Yalnızca günlük sıklık. Gün içi veri ve resmî (ücretli/anahtarlı) sağlayıcılar yok.
* Tatil takvimleri sağlayıcı verisinden çıkarılır; ayrı bir borsa takvimi kütüphanesi kullanılmıyor.
* Strateji/getiri simülasyonu yok (bilerek: komisyon, alış-satış farkı ve gerçekleşme zamanı modellenmeden sunulmamalı).
