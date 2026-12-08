# Graph Report - veri analizi  (2026-12-08)

## Corpus Check
- 73 files · ~74,720 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 872 nodes · 2515 edges · 37 communities (27 shown, 10 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 219 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c3f3d696`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- Asset
- evaluation.py
- rolling_tda_features
- test_regressions.py
- yahoo.py
- views.py
- Finansal Veri Analizi ve Tahmin Paneli
- probabilistic.py
- data.py
- catalog_store.py
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- test_report_safety.py
- clean_fetched
- FetchResult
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
- fake_yahoo
- to_local_dates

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
10. `risk_tab()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `Arayüz kuralları` --references--> `table()`  [INFERRED]
  README.md → src/finans_paneli/ui/components.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `new_close_available()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `is_incomplete_last_bar()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `clean_prices()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `_cache_files()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/data.py

## Import Cycles
- None detected.

## Communities (37 total, 10 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.11
Nodes (24): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+16 more)

### Community 1 - "Asset"
Cohesion: 0.05
Nodes (40): 2026-11-21 — "froto" arama hatası düzeltmesi, Klasör yapısı, Asset, bare_symbol(), direct_symbol_candidates(), _fuzzy(), looks_like_symbol(), Match (+32 more)

### Community 2 - "evaluation.py"
Cohesion: 0.13
Nodes (13): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, _blocks(), EvalConfig, _jsonable(), _metrics(), plan_origins(), train_rows(), walk_forward() (+5 more)

### Community 3 - "rolling_tda_features"
Cohesion: 0.14
Nodes (14): 2026-11-22 — Arayüz yeniden tasarımı, 2026-11-22 — Veri düzeltmeleri ve olasılıksal tahmin, Graphify kullanım kaydı, base_features(), build_dataset(), forward_log_return(), rolling_tda_features(), TDAParams (+6 more)

### Community 4 - "test_regressions.py"
Cohesion: 0.06
Nodes (38): cache_dir(), _cache_files(), _legacy_cache_files(), load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_search_timeout_with_partial_local_matches_shows_candidates_not_error() (+30 more)

### Community 5 - "yahoo.py"
Cohesion: 0.10
Nodes (15): DataValidationError, EmptyDataError, PriceNetworkError, RateLimitedError, call_with_deadline(), _chain_text(), classify(), _configure() (+7 more)

### Community 6 - "views.py"
Cohesion: 0.07
Nodes (52): run_models(), QualityReport, EvaluationResult, result_record(), brand(), bullets(), _cell(), demo_banner() (+44 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.07
Nodes (28): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1, Yeniden üretim ve güncelleme (+20 more)

### Community 8 - "probabilistic.py"
Cohesion: 0.15
Nodes (16): backtest(), Backtest, climatology(), coefficients(), forecast(), Forecast, forward(), hexp_variance() (+8 more)

### Community 9 - "data.py"
Cohesion: 0.13
Nodes (6): _final_at(), is_incomplete_last_bar(), new_close_available(), _utc(), describe_age(), _daily_close()

### Community 10 - "catalog_store.py"
Cohesion: 0.06
Nodes (38): block_bootstrap(), evaluate(), fetch(), git(), group_of(), locked_commit(), main(), score() (+30 more)

### Community 14 - "test_report_safety.py"
Cohesion: 0.12
Nodes (10): main(), step(), rss(), InsufficientDataError, run(), script(), load(), stop() (+2 more)

### Community 15 - "clean_fetched"
Cohesion: 0.32
Nodes (4): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, clean_fetched(), test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

### Community 16 - "FetchResult"
Cohesion: 0.15
Nodes (11): FetchResult, standardize(), DemoProvider, DerivedProvider, gram_gold(), fake_fetch(), result(), FakePriceProvider (+3 more)

### Community 17 - "DataService"
Cohesion: 0.11
Nodes (13): check_prices(), check_search(), main(), load_series(), DataService, AssetNotFoundError, CooldownActiveError, FinansError (+5 more)

### Community 18 - "pytest"
Cohesion: 0.13
Nodes (17): frame(), test_calm_and_turbulent_markets_get_different_widths(), test_coverage_is_calibrated_on_iid_returns(), test_displayed_forecast_is_the_backtested_method(), test_future_changes_never_move_past_forecasts(), test_missing_ohlc_falls_back_to_returns(), test_open_stamped_series_ignores_later_intraday_range(), test_quantiles_are_ordered_and_prices_follow_returns() (+9 more)

### Community 19 - "charts.py"
Cohesion: 0.18
Nodes (17): acf_chart(), backtest_chart(), band_history(), _blue(), cumulative_error_chart(), drawdown_chart(), fan_chart(), forecast_ranges() (+9 more)

### Community 20 - "app.py"
Cohesion: 0.14
Nodes (13): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_forecast(), get_risk(), get_search(), get_service() (+5 more)

### Community 21 - "audit.py"
Cohesion: 0.11
Nodes (11): AuditReport, _calendar(), calendar_check(), calendar_code(), classify_moves(), fix_ohlc(), grade(), robust_sigma() (+3 more)

### Community 23 - "develop_forecast.py"
Cohesion: 0.16
Nodes (13): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+5 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.19
Nodes (15): SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakeSearch, test_empty_online_result_is_not_found(), test_failed_search_is_not_repeated_within_ttl_but_retry_works(), test_network_error_without_local_match_is_not_reported_as_not_found() (+7 more)

### Community 25 - "numpy"
Cohesion: 0.26
Nodes (11): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_invalid_parameter_combinations_rejected(), test_noisy_circle_has_one_dominant_loop() (+3 more)

### Community 28 - "test_audit.py"
Cohesion: 0.14
Nodes (12): diebold_mariano(), pair(), _price(), _run(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts(), test_dm_detects_clearly_better_model_and_reports_details(), test_dm_equal_models_not_significant_on_average() (+4 more)

### Community 29 - "clean_prices"
Cohesion: 0.21
Nodes (9): adjusted_history_start(), clean_prices(), no_trade_days(), slice_dates(), test_clean_prices_drops_and_reports_incomplete_bar(), _raw(), test_duplicates_missing_and_gaps_reported_not_filled(), test_price_basis_switch() (+1 more)

### Community 30 - "pandas"
Cohesion: 0.41
Nodes (9): _frame(), test_bayat_fiyat_dizisi(), test_bist_takvimi_tatil_yer_tutucusu_ve_eksik_gun(), test_bolunme_ve_limit_siniflari(), test_geri_donen_sicrama_cikarilir_gercek_cokus_korunur(), test_ohlc_tutarsiz_alanlar_cikar_kapanis_kalir(), test_olcek_kirilmasi_oncesi_kesilir(), test_temizleme_hattinda_not_ve_rapor() (+1 more)

### Community 31 - "analysis.py"
Cohesion: 0.29
Nodes (6): autocorrelation(), log_returns(), moving_averages(), rolling_volatility(), stationarity_tests(), summary_stats()

### Community 33 - "test_adjusted_integrity.py"
Cohesion: 0.43
Nodes (4): frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 257 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `search_service.py`, `test_regressions.py`, `yahoo.py`, `views.py`, `data.py`, `catalog_store.py`, `test_report_safety.py`, `DataService`, `app.py`, `test_search_and_fetch.py`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `select_asset()`) actually correct?**
  _`Asset` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11201079622132254 - nodes in this community are weakly interconnected._
- **Why does `Finansal Veri Analizi ve Tahmin Paneli` connect `Finansal Veri Analizi ve Tahmin Paneli` to `Asset`?**
  _High betweenness centrality (0.063) - this node is a cross-community bridge._
- **Are the 27 inferred relationships involving `DataService` (e.g. with `get_cache_reader()` and `get_service()`) actually correct?**
  _`DataService` has 27 INFERRED edges - model-reasoned connections that need verification._
- **Should `Asset` be split into smaller, more focused modules?**
  _Cohesion score 0.05189189189189189 - nodes in this community are weakly interconnected._