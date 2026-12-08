# Graph Report - veri analizi  (2026-12-08)

## Corpus Check
- 71 files · ~71,709 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 833 nodes · 2402 edges · 26 communities (20 shown, 6 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 218 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `efc22d98`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- Asset
- numpy
- test_regressions.py
- test_regressions.py
- test_search_and_fetch.py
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
- data.py
- DataService
- pandas
- charts.py
- app.py
- test_forecast_scope.py
- test_real_data.py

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
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `DataService`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/data.py

## Import Cycles
- None detected.

## Communities (26 total, 6 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.11
Nodes (23): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+15 more)

### Community 1 - "Asset"
Cohesion: 0.05
Nodes (40): 2026-11-21 — "froto" arama hatası düzeltmesi, Asset, bare_symbol(), direct_symbol_candidates(), _fuzzy(), __getattr__(), looks_like_symbol(), Match (+32 more)

### Community 2 - "numpy"
Cohesion: 0.06
Nodes (52): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, 2026-11-22 — Arayüz yeniden tasarımı, Graphify kullanım kaydı, prepare(), main(), md_table(), _blocks(), diebold_mariano() (+44 more)

### Community 3 - "test_regressions.py"
Cohesion: 0.22
Nodes (15): save_cache(), asset(), cache(), result(), test_cache_becomes_stale_once_a_newer_close_exists(), test_completeness_is_decided_at_fetch_time(), test_derived_gold_uses_only_completed_component_bars(), test_every_catalog_symbol_gets_its_own_files() (+7 more)

### Community 4 - "test_regressions.py"
Cohesion: 0.11
Nodes (16): test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_search_timeout_with_partial_local_matches_shows_candidates_not_error(), test_tda_and_model_only_on_buttons_and_not_repeated(), full_page(), test_every_table_cell_has_a_label_for_narrow_screens(), test_external_names_are_html_escaped(), test_forecast_needs_no_button_and_claims_no_direction() (+8 more)

### Community 5 - "test_search_and_fetch.py"
Cohesion: 0.05
Nodes (38): AssetNotFoundError, DataValidationError, EmptyDataError, PriceNetworkError, RateLimitedError, SearchUnavailableError, call_with_deadline(), _chain_text() (+30 more)

### Community 6 - "views.py"
Cohesion: 0.06
Nodes (56): autocorrelation(), horizon_calendar(), log_returns(), moving_averages(), periods_per_year(), rolling_volatility(), stationarity_tests(), summary_stats() (+48 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.06
Nodes (30): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1, Yeniden üretim ve güncelleme (+22 more)

### Community 8 - "probabilistic.py"
Cohesion: 0.14
Nodes (16): backtest(), Backtest, climatology(), coefficients(), forecast(), Forecast, forward(), hexp_variance() (+8 more)

### Community 9 - "data.py"
Cohesion: 0.22
Nodes (6): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, new_close_available(), cache_dir(), _cache_files(), _legacy_cache_files(), load_cache()

### Community 10 - "catalog_store.py"
Cohesion: 0.05
Nodes (44): check_prices(), check_search(), main(), block_bootstrap(), evaluate(), fetch(), git(), group_of() (+36 more)

### Community 14 - "test_report_safety.py"
Cohesion: 0.17
Nodes (6): main(), step(), rss(), run(), test_existing_report_is_never_overwritten(), test_partial_run_is_labelled_and_data_is_fingerprinted()

### Community 15 - "clean_fetched"
Cohesion: 0.25
Nodes (5): clean_fetched(), QualityReport, result(), test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

### Community 16 - "data.py"
Cohesion: 0.11
Nodes (10): FetchResult, standardize(), DemoProvider, _daily_close(), DerivedProvider, gram_gold(), fake_fetch(), script() (+2 more)

### Community 17 - "DataService"
Cohesion: 0.16
Nodes (8): load_series(), DataService, CooldownActiveError, FinansError, FakePriceProvider, test_failed_fetch_not_repeated_within_ttl(), test_fresh_cache_avoids_network_and_cache_only_mode(), test_stale_cache_is_labelled_when_refresh_fails()

### Community 18 - "pandas"
Cohesion: 0.06
Nodes (37): adjusted_history_start(), clean_prices(), _final_at(), is_incomplete_last_bar(), no_trade_days(), slice_dates(), to_local_dates(), _utc() (+29 more)

### Community 19 - "charts.py"
Cohesion: 0.18
Nodes (17): acf_chart(), backtest_chart(), band_history(), _blue(), cumulative_error_chart(), drawdown_chart(), fan_chart(), forecast_ranges() (+9 more)

### Community 20 - "app.py"
Cohesion: 0.13
Nodes (15): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_forecast(), get_risk(), get_search(), get_service() (+7 more)

### Community 21 - "test_forecast_scope.py"
Cohesion: 0.31
Nodes (6): prices(), test_demo_is_never_called_validated(), test_missing_report_is_never_called_validated(), test_scope_labels(), test_unadjusted_corporate_action_is_never_called_validated(), test_validated_model_has_not_changed_since_the_lock()

### Community 23 - "test_real_data.py"
Cohesion: 0.29
Nodes (3): service(), test_gram_gold_derived(), test_real_series()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 246 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `test_regressions.py`, `test_regressions.py`, `test_search_and_fetch.py`, `views.py`, `Finansal Veri Analizi ve Tahmin Paneli`, `data.py`, `catalog_store.py`, `data.py`, `DataService`, `app.py`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `select_asset()`) actually correct?**
  _`Asset` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1106612685560054 - nodes in this community are weakly interconnected._
- **Why does `DataProvider` connect `Finansal Veri Analizi ve Tahmin Paneli` to `data.py`, `Asset`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Are the 27 inferred relationships involving `DataService` (e.g. with `get_cache_reader()` and `get_service()`) actually correct?**
  _`DataService` has 27 INFERRED edges - model-reasoned connections that need verification._
- **Should `Asset` be split into smaller, more focused modules?**
  _Cohesion score 0.052982456140350874 - nodes in this community are weakly interconnected._