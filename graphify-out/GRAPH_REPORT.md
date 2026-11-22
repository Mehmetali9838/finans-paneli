# Graph Report - veri analizi  (2026-11-22)

## Corpus Check
- 67 files · ~67,806 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 764 nodes · 2198 edges · 35 communities (25 shown, 10 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 217 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `61e1ea4b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- search_service.py
- catalog.py
- evaluation.py
- analysis.py
- test_regressions.py
- yahoo.py
- views.py
- Finansal Veri Analizi ve Tahmin Paneli
- probabilistic.py
- test_search_and_fetch.py
- catalog_store.py
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- test_forecast_scope.py
- pytest
- data.py
- DataService
- pandas
- charts.py
- app.py
- rolling_tda_features
- numpy
- test_real_data.py
- test_audit.py
- search_local
- resolve
- train_rows
- Asset
- SearchResponse
- Resolution
- fake_yahoo
- FakePriceProvider

## God Nodes (most connected - your core abstractions)
1. `Asset` - 43 edges
2. `DataService` - 38 edges
3. `FetchResult` - 37 edges
4. `FinansError` - 33 edges
5. `resolve()` - 26 edges
6. `rolling_tda_features()` - 24 edges
7. `main()` - 19 edges
8. `clean_fetched()` - 19 edges
9. `classic_forecast()` - 19 edges
10. `clean_prices()` - 18 edges

## Surprising Connections (you probably didn't know these)
- `Arayüz kuralları` --references--> `table()`  [INFERRED]
  README.md → src/finans_paneli/ui/components.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `is_incomplete_last_bar()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `clean_fetched()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `clean_prices()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `_cache_files()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/data.py

## Import Cycles
- None detected.

## Communities (35 total, 10 thin omitted)

### Community 1 - "catalog.py"
Cohesion: 0.22
Nodes (9): bare_symbol(), direct_symbol_candidates(), _fuzzy(), looks_like_symbol(), Match, normalize(), _score(), test_normalize_turkish_characters() (+1 more)

### Community 2 - "evaluation.py"
Cohesion: 0.15
Nodes (10): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, 2026-11-22 — Arayüz yeniden tasarımı, Graphify kullanım kaydı, _blocks(), EvalConfig, _metrics(), walk_forward(), _walk_forward() (+2 more)

### Community 3 - "analysis.py"
Cohesion: 0.18
Nodes (8): autocorrelation(), horizon_calendar(), log_returns(), moving_averages(), periods_per_year(), rolling_volatility(), stationarity_tests(), summary_stats()

### Community 4 - "test_regressions.py"
Cohesion: 0.06
Nodes (38): cache_dir(), _cache_files(), _legacy_cache_files(), load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_search_timeout_with_partial_local_matches_shows_candidates_not_error() (+30 more)

### Community 5 - "yahoo.py"
Cohesion: 0.10
Nodes (11): DataValidationError, PriceNetworkError, call_with_deadline(), _chain_text(), classify(), _configure(), _country(), validate_price_frame() (+3 more)

### Community 6 - "views.py"
Cohesion: 0.08
Nodes (45): describe_age(), EvaluationResult, result_record(), brand(), bullets(), _cell(), demo_banner(), esc() (+37 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.06
Nodes (29): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1, Yeniden üretim ve güncelleme (+21 more)

### Community 8 - "probabilistic.py"
Cohesion: 0.16
Nodes (15): backtest(), Backtest, climatology(), coefficients(), forecast(), Forecast, forward(), hexp_variance() (+7 more)

### Community 9 - "test_search_and_fetch.py"
Cohesion: 0.16
Nodes (19): RateLimitedError, SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakeSearch, _frame(), _provider_with() (+11 more)

### Community 10 - "catalog_store.py"
Cohesion: 0.06
Nodes (42): check_prices(), check_search(), main(), block_bootstrap(), evaluate(), fetch(), git(), group_of() (+34 more)

### Community 14 - "test_forecast_scope.py"
Cohesion: 0.09
Nodes (16): main(), step(), rss(), InsufficientDataError, prices(), test_demo_is_never_called_validated(), test_missing_report_is_never_called_validated(), test_scope_labels() (+8 more)

### Community 15 - "pytest"
Cohesion: 0.21
Nodes (11): frame(), test_calm_and_turbulent_markets_get_different_widths(), test_coverage_is_calibrated_on_iid_returns(), test_displayed_forecast_is_the_backtested_method(), test_future_changes_never_move_past_forecasts(), test_missing_ohlc_falls_back_to_returns(), test_open_stamped_series_ignores_later_intraday_range(), test_quantiles_are_ordered_and_prices_follow_returns() (+3 more)

### Community 16 - "data.py"
Cohesion: 0.15
Nodes (7): FetchResult, standardize(), DemoProvider, _daily_close(), DerivedProvider, gram_gold(), fake_fetch()

### Community 17 - "DataService"
Cohesion: 0.14
Nodes (9): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, new_close_available(), DataService, AssetNotFoundError, CooldownActiveError, EmptyDataError, FinansError, test_failed_fetch_not_repeated_within_ttl() (+1 more)

### Community 18 - "pandas"
Cohesion: 0.06
Nodes (36): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+28 more)

### Community 19 - "charts.py"
Cohesion: 0.22
Nodes (13): acf_chart(), backtest_chart(), band_history(), _blue(), cumulative_error_chart(), fan_chart(), forecast_ranges(), histogram() (+5 more)

### Community 20 - "app.py"
Cohesion: 0.14
Nodes (14): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_forecast(), get_search(), get_service(), get_tda() (+6 more)

### Community 21 - "rolling_tda_features"
Cohesion: 0.19
Nodes (10): base_features(), build_dataset(), forward_log_return(), rolling_tda_features(), TDAParams, _price(), test_features_do_not_change_when_future_changes(), test_forward_target_alignment() (+2 more)

### Community 22 - "numpy"
Cohesion: 0.28
Nodes (11): _jsonable(), diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_noisy_circle_has_one_dominant_loop() (+3 more)

### Community 23 - "test_real_data.py"
Cohesion: 0.20
Nodes (4): service(), test_gram_gold_derived(), test_online_search(), test_real_series()

### Community 24 - "test_audit.py"
Cohesion: 0.17
Nodes (11): diebold_mariano(), pair(), _price(), _run(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts(), test_dm_detects_clearly_better_model_and_reports_details(), test_dm_equal_models_not_significant_on_average() (+3 more)

### Community 25 - "search_local"
Cohesion: 0.26
Nodes (8): 2026-11-21 — "froto" arama hatası düzeltmesi, search_assets(), search_local(), test_exact_symbol_and_suffixless_symbol(), test_gold_is_ambiguous_and_types_are_distinct(), test_name_and_alias_match_with_turkish_input(), test_online_failure_does_not_break_local_search(), test_unknown_returns_empty_and_short_query_ignored()

### Community 28 - "resolve"
Cohesion: 0.35
Nodes (9): resolve(), test_ambiguous_inputs_require_user_choice(), test_backward_compatible_search_local(), test_direct_symbol_does_not_blindly_append_is(), test_exact_froto_is_auto_selectable(), test_froto_variants_resolve_to_same_bist_asset(), test_misspelling_gives_suggestion_but_never_auto_selects(), test_same_symbol_on_different_exchanges_listed_with_exchange() (+1 more)

### Community 29 - "train_rows"
Cohesion: 0.25
Nodes (5): plan_origins(), train_rows(), test_final_forecast_uses_only_known_targets_and_records_everything(), test_plan_origins_holdout_separated_and_purged(), test_training_targets_known_at_origin()

### Community 30 - "Asset"
Cohesion: 0.29
Nodes (4): Asset, SearchOutcome, test_online_results_are_labelled_and_deduplicated(), fake_online()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 224 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `Resolution`, `catalog.py`, `search_service.py`, `test_regressions.py`, `yahoo.py`, `views.py`, `Finansal Veri Analizi ve Tahmin Paneli`, `test_search_and_fetch.py`, `catalog_store.py`, `test_forecast_scope.py`, `data.py`, `DataService`, `app.py`, `test_real_data.py`, `search_local`, `resolve`, `SearchResponse`?**
  _High betweenness centrality (0.090) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `select_asset()`) actually correct?**
  _`Asset` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_regressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06201923076923077 - nodes in this community are weakly interconnected._
- **Why does `DataProvider` connect `Finansal Veri Analizi ve Tahmin Paneli` to `data.py`, `Asset`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Are the 27 inferred relationships involving `DataService` (e.g. with `get_cache_reader()` and `get_service()`) actually correct?**
  _`DataService` has 27 INFERRED edges - model-reasoned connections that need verification._
- **Should `yahoo.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10483870967741936 - nodes in this community are weakly interconnected._