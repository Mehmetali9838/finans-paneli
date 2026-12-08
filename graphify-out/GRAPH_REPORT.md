# Graph Report - veri analizi  (2026-12-08)

## Corpus Check
- 76 files · ~77,572 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 923 nodes · 2625 edges · 45 communities (33 shown, 12 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 225 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d69c826f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- search_local
- evaluation.py
- rolling_tda_features
- test_regressions.py
- yahoo.py
- views.py
- Finansal Veri Analizi ve Tahmin Paneli
- probabilistic.py
- cleaning.py
- json
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- confirm_forecast.py
- crosscheck.py
- data.py
- DataService
- pytest
- charts.py
- app.py
- audit.py
- develop_forecast.py
- test_search_and_fetch.py
- numpy
- test_audit.py
- clean_prices
- pandas
- analysis.py
- search_service.py
- test_adjusted_integrity.py
- horizon_calendar
- YahooProvider
- to_local_dates
- search_service.py
- catalog.py
- resolve
- test_real_data.py
- test_forecast_scope.py
- Asset
- Resolution
- QualityReport

## God Nodes (most connected - your core abstractions)
1. `Asset` - 43 edges
2. `DataService` - 38 edges
3. `FetchResult` - 37 edges
4. `FinansError` - 33 edges
5. `resolve()` - 26 edges
6. `clean_prices()` - 26 edges
7. `rolling_tda_features()` - 24 edges
8. `main()` - 19 edges
9. `clean_fetched()` - 19 edges
10. `note()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `Arayüz kuralları` --references--> `table()`  [INFERRED]
  README.md → src/finans_paneli/ui/components.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `new_close_available()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `is_incomplete_last_bar()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `clean_fetched()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `clean_prices()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py

## Import Cycles
- None detected.

## Communities (45 total, 12 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.11
Nodes (24): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+16 more)

### Community 1 - "search_local"
Cohesion: 0.23
Nodes (9): 2026-11-21 — "froto" arama hatası düzeltmesi, search_assets(), search_local(), test_exact_symbol_and_suffixless_symbol(), test_gold_is_ambiguous_and_types_are_distinct(), test_name_and_alias_match_with_turkish_input(), test_normalize_turkish_characters(), test_online_failure_does_not_break_local_search() (+1 more)

### Community 2 - "evaluation.py"
Cohesion: 0.13
Nodes (14): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, _blocks(), EvalConfig, EvaluationResult, _jsonable(), _metrics(), plan_origins(), result_record() (+6 more)

### Community 3 - "rolling_tda_features"
Cohesion: 0.14
Nodes (15): 2026-11-22 — Arayüz yeniden tasarımı, 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, Graphify kullanım kaydı, base_features(), build_dataset(), forward_log_return(), rolling_tda_features(), TDAParams (+7 more)

### Community 4 - "test_regressions.py"
Cohesion: 0.05
Nodes (41): clean_fetched(), cache_dir(), _cache_files(), _legacy_cache_files(), load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once() (+33 more)

### Community 5 - "yahoo.py"
Cohesion: 0.18
Nodes (7): AssetNotFoundError, DataValidationError, EmptyDataError, _chain_text(), classify(), validate_price_frame(), test_corrupt_data_rejected()

### Community 6 - "views.py"
Cohesion: 0.08
Nodes (51): run_models(), describe_age(), brand(), bullets(), _cell(), demo_banner(), esc(), facts() (+43 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.06
Nodes (31): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1, Yeniden üretim ve güncelleme (+23 more)

### Community 8 - "probabilistic.py"
Cohesion: 0.15
Nodes (16): backtest(), Backtest, climatology(), coefficients(), forecast(), Forecast, forward(), hexp_variance() (+8 more)

### Community 9 - "cleaning.py"
Cohesion: 0.26
Nodes (5): _final_at(), is_incomplete_last_bar(), new_close_available(), _utc(), test_incomplete_last_bar_rule()

### Community 10 - "json"
Cohesion: 0.12
Nodes (23): CatalogError, CatalogInfo, check_against_meta(), _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc() (+15 more)

### Community 14 - "confirm_forecast.py"
Cohesion: 0.06
Nodes (27): check_prices(), check_search(), main(), block_bootstrap(), evaluate(), fetch(), git(), group_of() (+19 more)

### Community 15 - "crosscheck.py"
Cohesion: 0.14
Nodes (14): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+6 more)

### Community 16 - "data.py"
Cohesion: 0.11
Nodes (9): FetchResult, standardize(), DemoProvider, _daily_close(), DerivedProvider, gram_gold(), fake_yahoo(), fake_fetch() (+1 more)

### Community 17 - "DataService"
Cohesion: 0.21
Nodes (3): DataService, CooldownActiveError, FinansError

### Community 18 - "pytest"
Cohesion: 0.06
Nodes (26): _no_second_source_network(), test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk() (+18 more)

### Community 19 - "charts.py"
Cohesion: 0.18
Nodes (17): acf_chart(), backtest_chart(), band_history(), _blue(), cumulative_error_chart(), drawdown_chart(), fan_chart(), forecast_ranges() (+9 more)

### Community 20 - "app.py"
Cohesion: 0.12
Nodes (15): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_cross(), get_forecast(), get_risk(), get_search() (+7 more)

### Community 21 - "audit.py"
Cohesion: 0.11
Nodes (11): AuditReport, _calendar(), calendar_check(), calendar_code(), classify_moves(), fix_ohlc(), grade(), robust_sigma() (+3 more)

### Community 23 - "develop_forecast.py"
Cohesion: 0.15
Nodes (13): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+5 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.12
Nodes (26): PriceNetworkError, RateLimitedError, SearchUnavailableError, SymbolSearchService, fake_search(), cache_tmp(), Clock, FakePriceProvider (+18 more)

### Community 25 - "numpy"
Cohesion: 0.31
Nodes (10): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_noisy_circle_has_one_dominant_loop(), test_sine_embedding_is_a_loop() (+2 more)

### Community 28 - "test_audit.py"
Cohesion: 0.15
Nodes (12): diebold_mariano(), pair(), _price(), _run(), test_clean_prices_drops_and_reports_incomplete_bar(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts(), test_dm_detects_clearly_better_model_and_reports_details() (+4 more)

### Community 29 - "clean_prices"
Cohesion: 0.23
Nodes (8): adjusted_history_start(), clean_prices(), no_trade_days(), slice_dates(), _raw(), test_duplicates_missing_and_gaps_reported_not_filled(), test_price_basis_switch(), test_timezone_converted_to_exchange_local_date()

### Community 30 - "pandas"
Cohesion: 0.41
Nodes (9): _frame(), test_bayat_fiyat_dizisi(), test_bist_takvimi_tatil_yer_tutucusu_ve_eksik_gun(), test_bolunme_ve_limit_siniflari(), test_geri_donen_sicrama_cikarilir_gercek_cokus_korunur(), test_ohlc_tutarsiz_alanlar_cikar_kapanis_kalir(), test_olcek_kirilmasi_oncesi_kesilir(), test_temizleme_hattinda_not_ve_rapor() (+1 more)

### Community 31 - "analysis.py"
Cohesion: 0.29
Nodes (6): autocorrelation(), log_returns(), moving_averages(), rolling_volatility(), stationarity_tests(), summary_stats()

### Community 33 - "test_adjusted_integrity.py"
Cohesion: 0.43
Nodes (4): frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports()

### Community 35 - "YahooProvider"
Cohesion: 0.19
Nodes (4): call_with_deadline(), _configure(), _country(), YahooProvider

### Community 38 - "catalog.py"
Cohesion: 0.26
Nodes (8): bare_symbol(), direct_symbol_candidates(), _fuzzy(), get_catalog(), __getattr__(), looks_like_symbol(), normalize(), _score()

### Community 39 - "resolve"
Cohesion: 0.32
Nodes (10): resolve(), test_ambiguous_inputs_require_user_choice(), test_backward_compatible_search_local(), test_direct_symbol_does_not_blindly_append_is(), test_exact_froto_is_auto_selectable(), test_froto_variants_resolve_to_same_bist_asset(), test_misspelling_gives_suggestion_but_never_auto_selects(), test_same_symbol_on_different_exchanges_listed_with_exchange() (+2 more)

### Community 40 - "test_real_data.py"
Cohesion: 0.20
Nodes (4): service(), test_gram_gold_derived(), test_online_search(), test_real_series()

### Community 41 - "test_forecast_scope.py"
Cohesion: 0.31
Nodes (6): prices(), test_demo_is_never_called_validated(), test_missing_report_is_never_called_validated(), test_scope_labels(), test_unadjusted_corporate_action_is_never_called_validated(), test_validated_model_has_not_changed_since_the_lock()

### Community 42 - "Asset"
Cohesion: 0.29
Nodes (4): Asset, SearchOutcome, test_online_results_are_labelled_and_deduplicated(), fake_online()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 278 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `search_local`, `YahooProvider`, `test_regressions.py`, `yahoo.py`, `catalog.py`, `resolve`, `test_real_data.py`, `Finansal Veri Analizi ve Tahmin Paneli`, `json`, `Resolution`, `search_service.py`, `views.py`, `confirm_forecast.py`, `data.py`, `DataService`, `app.py`, `test_search_and_fetch.py`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `select_asset()`) actually correct?**
  _`Asset` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11201079622132254 - nodes in this community are weakly interconnected._
- **Why does `table()` connect `views.py` to `Finansal Veri Analizi ve Tahmin Paneli`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Are the 27 inferred relationships involving `DataService` (e.g. with `get_cache_reader()` and `get_service()`) actually correct?**
  _`DataService` has 27 INFERRED edges - model-reasoned connections that need verification._
- **Should `evaluation.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12903225806451613 - nodes in this community are weakly interconnected._