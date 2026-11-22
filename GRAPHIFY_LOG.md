# Graphify kullanım kaydı

Sürüm: graphify 0.9.95 (`C:\Users\mehmet ali\.local\bin\graphify.exe`). Komutlar `graphify --help`
çıktısından doğrulandı. Proje kancaları: `.claude/settings.json` (PreToolUse → `graphify hook-guard`).
Graphify yalnızca **kod yapısı** için kullanıldı; TDA/kalıcı homoloji `ripser` ile hesaplanır.

| Adım | Komut | Sonuç / nasıl kullanıldı |
|---|---|---|
| Ortam kontrolü | `graphify query "test"` | Grafik yoktu ("graph file not found"); klasör boş olduğu için beklenen durum. |
| İlk grafik (çekirdek modüllerden sonra) | `graphify extract . --code-only` | 18 kod dosyası, 168 düğüm, 358 kenar, 12 topluluk. LLM/API anahtarı kullanılmadı. |
| Rapor | `graphify cluster-only . --no-label` | `GRAPH_REPORT.md`, `graph.html` (LLM ile topluluk adlandırma yapılmadı). |
| Yapı sorgusu | `graphify query "walk_forward eğitim satırları train_rows hangi modelleri kullanıyor"` | `walk_forward → train_rows, ARModel, make_ml, plan_origins, diebold_mariano` bağları doğrulandı. Çıktıda referans modelin ayrı `NaiveModel` sınıfının hiçbir yerden kullanılmadığı görüldü → sınıf kaldırıldı (ŷ=0 doğrudan `evaluation.py` içinde). |
| Etki analizi | `graphify affected "build_dataset"` | Çağıran yoktu → arayüzün özellikleri `base_features` + önbellekli `rolling_tda_features` ile ayrı ayrı ürettiği (TDA önbelleği için) tasarım teyit edildi. |
| Arayüz + testlerden sonra güncelleme | `graphify update .` + `graphify cluster-only . --no-label` | 13 topluluk. |
| Merkez düğümler | `graphify god-nodes --top 6` | FetchResult (23), Asset (19), walk_forward (17), rolling_tda_features (17), DataService (14), DataProviderError (13) — veri sözleşmesi değişikliklerinin en geniş etkiyi yaratacağı yerler. |
| Bağımlılık yolu | `graphify path "app.py" "walk_forward()"` | app.py → evaluation.py → walk_forward (2 adım). |
| Sızıntı koruması etkisi | `graphify affected "train_rows()"` | `walk_forward` ve 4 sızıntı testi (`test_leakage.py`) — bu fonksiyon değişirse çalıştırılması gereken testler. |

Kod değiştikçe: `graphify update .` (AST, ücretsiz).

## 2026-11-21 — "froto" arama hatası düzeltmesi

| Adım | Komut | Sonuç / nasıl kullanıldı |
|---|---|---|
| Arama akışını bulma | `graphify query "search_assets online_search YahooProvider.search arama akışı"` | Zincir: `app.cached_search → catalog.search_assets → search_local` + `DataService.online_search → YahooProvider.search`; fiyat yolu ayrı (`cached_fetch → DataService.fetch`). Kök nedenler: FROTO katalogda yok; çevrim içi hata "eşleşme yok" olarak gösteriliyor; hata 1 saat önbellekleniyor. |
| Etki analizi | `graphify affected "search_assets()"`, `graphify affected "DataService"` | Değişiklikten etkilenecek çağıranlar: `app.cached_search`, `app.cached_fetch`, `tests/test_catalog.py` (3 test), `tests/test_real_data.py` (3 test) → geriye uyumlu API korundu (`search_local`, `search_assets`, `DataService.online_search`, `DataProviderError`). |
| Güncelleme | `graphify update .` + `graphify cluster-only . --no-label` | 14 topluluk. |
| Ayrımın doğrulanması | `graphify path "app.py" "YahooProvider"` | app → data.py → YahooProvider (fiyat); arama `search_service` üzerinden ayrı. |
| Yeni çözümleyicinin etkisi | `graphify affected "resolve()"` | `app.py`, `search_service`, 6+ test. |
| Merkez düğümler | `graphify god-nodes --top 6` | Asset (36), FinansError (30), FetchResult (29), DataService (29), resolve() (24), rolling_tda_features (19). |

## 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi

| Adım | Komut | Sonuç / nasıl kullanıldı |
|---|---|---|
| Akış | `graphify path "clean_prices()" "walk_forward()"`, `graphify query "walk_forward train_rows plan_origins make_ml ARModel diebold_mariano forward_log_return base_features rolling_tda_features"` | veri → `clean_prices` → `base_features` / `rolling_tda_features` / hedef → `_walk_forward` → `plan_origins`, `train_rows`, `ARModel`, `make_ml`, `diebold_mariano` → `EvaluationResult`. Graphify `walk_forward()` için 2 düğüm buldu (sarmalayıcı + `_walk_forward`) → tam düğüm kimliğiyle `graphify explain` kullanıldı. |
| Kritik düğüm | `graphify explain "src_finans_paneli_evaluation_walk_forward_854a7c"` | 16 bağlantı; kodda doğrudan doğrulanan satırlar: L155 `train_rows`, L157 sızıntı `assert`, L168 `make_ml().fit`, L220 DM. |
| Etki | `graphify affected "make_ml()"`, `graphify affected "diebold_mariano()"` | Değişiklik etkisi: `_walk_forward`, `app.py`, `test_leakage.py` → API uyumu korunarak Ridge iç-CV ölçeklemesi ve DM (HLN, t dağılımı, ayrıntılı çıktı) düzeltildi. |
| Güncelleme | `graphify update .` + `graphify cluster-only . --no-label` | Yeni düğümler: `is_incomplete_last_bar`, `result_record`, `DM_CAVEATS`, `scripts/evaluate_assets.py`, `tests/test_audit.py`. |

## 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi

| Adım | Komut | Sonuç / nasıl kullanıldı |
|---|---|---|
| Etki | `graphify affected "load_cache()"`, `"save_cache()"` | Yalnızca `DataService` (fetch, has_cache) → dosya adlandırma `data.py` içinde değiştirildi. |
| Etki | `graphify affected "clean_prices()"`, `"is_incomplete_last_bar()"`, `"gram_gold()"` | 3 betik + `test_real_data.py` → `clean_fetched`'e geçirildi. `app.py` çağrısı grafikte görünmedi (modül düzeyi çağrı); doğrudan taramayla bulundu. |
| Güncelleme | `graphify update .` | `clean_fetched`, `new_close_available`, `_cache_files`, `tests/test_regressions.py` eklendi. |

## 2026-11-22 — Arayüz yeniden tasarımı

| Adım | Komut | Sonuç / nasıl kullanıldı |
|---|---|---|
| Kapsam | `graphify query "app.py arayüz charts sekmeler tablo grafik streamlit sonuç ekranı"` | Sunum katmanı `app.py` + `charts.py` + `test_app.py` ile sınırlı → hesap modülleri değiştirilmeden `ui/` paketi eklendi. |
| Güncelleme | `graphify update .` | `ui/components.py`, `ui/fmt.py`, `ui/views.py`, `tests/test_layout.py` eklendi. |

## 2026-11-22 — Veri düzeltmeleri ve olasılıksal tahmin

| Adım | Komut | Sonuç / nasıl kullanıldı |
|---|---|---|
| Etki | `graphify affected "with_verification()"`, `"result_record()"`, `"clean_prices()"` | Üç düzeltmenin çağıranları (`do_fetch`, rapor betiği, temizlik zinciri) belirlendi; her biri ayrı commit. |
| Güncelleme | `graphify update .` | `probabilistic.py`, `ui/forecast_view.py`, geliştirme/doğrulama betikleri ve testleri eklendi. |
