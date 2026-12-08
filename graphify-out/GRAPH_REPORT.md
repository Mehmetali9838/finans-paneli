# Graph Report - veri analizi  (2026-12-09)

## Corpus Check
- 93 files · ~93,052 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 1153 nodes · 3315 edges · 54 communities (40 shown, 14 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 256 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `98aa0446`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- catalog.py
- test_regressions.py
- json
- test_regressions.py
- FetchResult
- views.py
- Finansal Veri Analizi ve Tahmin Paneli
- probabilistic.py
- load_cache
- json
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- cleaning.py
- crosscheck.py
- fake_yahoo
- DataService
- finans_paneli/genc_pay.py
- charts.py
- app.py
- EmptyDataError
- test_real_data.py
- pandas
- test_search_and_fetch.py
- Forecast
- confirm_forecast.py
- data.py
- test_crosscheck.py
- pytest
- live_reason
- _TTLCache
- clean_prices
- YahooProvider
- journal.py
- Asset
- no_trade_days
- test_adjusted_integrity.py
- numpy
- offline
- search_local
- test_forecast_scope.py
- test_no_trade_days.py
- main
- to_local_dates
- audit.py
- grade
- QualityReport
- resolve
- with_verification
- SearchResponse

## God Nodes (most connected - your core abstractions)
1. `Asset` - 48 edges
2. `FetchResult` - 44 edges
3. `DataService` - 42 edges
4. `FinansError` - 39 edges
5. `resolve()` - 27 edges
6. `clean_prices()` - 26 edges
7. `clean_fetched()` - 25 edges
8. `note()` - 25 edges
9. `rolling_tda_features()` - 24 edges
10. `num()` - 24 edges

## Surprising Connections (you probably didn't know these)
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `is_incomplete_last_bar()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `clean_fetched()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `clean_prices()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `_cache_files()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/data.py
- `Klasör yapısı` --references--> `DataProvider`  [INFERRED]
  README.md → src/finans_paneli/providers/base.py

## Import Cycles
- None detected.

## Communities (54 total, 14 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.12
Nodes (23): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+15 more)

### Community 1 - "catalog.py"
Cohesion: 0.16
Nodes (11): bare_symbol(), direct_symbol_candidates(), _fuzzy(), get_catalog(), __getattr__(), looks_like_symbol(), Match, normalize() (+3 more)

### Community 2 - "test_regressions.py"
Cohesion: 0.16
Nodes (18): clean_fetched(), save_cache(), test_gercek_thyao_is_yatirim(), asset(), cache(), result(), test_cache_becomes_stale_once_a_newer_close_exists(), test_completeness_is_decided_at_fetch_time() (+10 more)

### Community 3 - "json"
Cohesion: 0.19
Nodes (12): block_bootstrap(), dogrula(), dondur(), envanter(), evren(), git(), indir(), load_all() (+4 more)

### Community 4 - "test_regressions.py"
Cohesion: 0.11
Nodes (19): test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_link_opens_asset_and_tab(), test_portfolio_tab_fetches_only_on_button(), test_search_timeout_with_partial_local_matches_shows_candidates_not_error(), test_tda_and_model_only_on_buttons_and_not_repeated(), test_every_table_cell_has_a_label_for_narrow_screens(), test_external_names_are_html_escaped() (+11 more)

### Community 5 - "FetchResult"
Cohesion: 0.12
Nodes (11): FetchResult, standardize(), DemoProvider, _daily_close(), DerivedProvider, gram_gold(), fake_fetch(), test_young_bist_share_uses_short_history_model_only_on_accepted_horizon() (+3 more)

### Community 6 - "views.py"
Cohesion: 0.05
Nodes (74): Arayüz kuralları, Hız ve gezinme, Backtest, RiskReport, brand(), bullets(), cards(), _cell() (+66 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.06
Nodes (32): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Kısa geçmişli BIST payları (genc-pay-v1), Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1 (+24 more)

### Community 8 - "probabilistic.py"
Cohesion: 0.21
Nodes (12): backtest(), climatology(), coefficients(), forecast(), forward(), hexp_variance(), historical(), latest() (+4 more)

### Community 9 - "load_cache"
Cohesion: 0.29
Nodes (4): cache_dir(), _cache_files(), _legacy_cache_files(), load_cache()

### Community 10 - "json"
Cohesion: 0.21
Nodes (15): CatalogError, CatalogInfo, _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc(), save_catalog() (+7 more)

### Community 14 - "cleaning.py"
Cohesion: 0.29
Nodes (4): _final_at(), is_incomplete_last_bar(), _utc(), test_incomplete_last_bar_rule()

### Community 15 - "crosscheck.py"
Cohesion: 0.12
Nodes (14): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+6 more)

### Community 17 - "DataService"
Cohesion: 0.14
Nodes (9): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, load_series(), new_close_available(), DataService, describe_age(), AssetNotFoundError, CooldownActiveError, FinansError (+1 more)

### Community 18 - "finans_paneli/genc_pay.py"
Cohesion: 0.11
Nodes (8): applies(), forecast(), frozen(), month_of(), pool_quantiles(), table(), message(), min_history()

### Community 19 - "charts.py"
Cohesion: 0.16
Nodes (20): acf_chart(), backtest_chart(), band_history(), _blue(), contribution_chart(), correlation_heatmap(), cumulative_error_chart(), drawdown_chart() (+12 more)

### Community 20 - "app.py"
Cohesion: 0.10
Nodes (19): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_cross(), get_forecast(), get_portfolio(), get_risk() (+11 more)

### Community 21 - "EmptyDataError"
Cohesion: 0.18
Nodes (9): DataValidationError, EmptyDataError, IsYatirimProvider, _num(), rows(), stock_params(), to_standard(), validate_price_frame() (+1 more)

### Community 22 - "test_real_data.py"
Cohesion: 0.20
Nodes (4): service(), test_gram_gold_derived(), test_online_search(), test_real_series()

### Community 23 - "pandas"
Cohesion: 0.05
Nodes (50): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+42 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.13
Nodes (22): RateLimitedError, SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakePriceProvider, FakeSearch, _frame() (+14 more)

### Community 25 - "Forecast"
Cohesion: 0.21
Nodes (5): make_entry(), pit(), score_entry(), Forecast, pinball()

### Community 27 - "confirm_forecast.py"
Cohesion: 0.18
Nodes (10): block_bootstrap(), evaluate(), fetch(), git(), group_of(), locked_commit(), main(), score() (+2 more)

### Community 28 - "data.py"
Cohesion: 0.12
Nodes (14): check_prices(), check_search(), main(), is_bist_share(), PriceNetworkError, http_get(), _rows(), _series() (+6 more)

### Community 29 - "test_crosscheck.py"
Cohesion: 0.19
Nodes (7): test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk()

### Community 30 - "pytest"
Cohesion: 0.06
Nodes (41): _isolated_journal(), _no_second_source_network(), offline(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_applies(), test_coverage_on_synthetic_young_stocks(), test_forecast_refuses_unaccepted_horizon(), test_forecast_scales_frozen_quantiles_by_own_volatility() (+33 more)

### Community 33 - "clean_prices"
Cohesion: 0.48
Nodes (6): clean_prices(), test_clean_prices_drops_and_reports_incomplete_bar(), _raw(), test_duplicates_missing_and_gaps_reported_not_filled(), test_price_basis_switch(), test_timezone_converted_to_exchange_local_date()

### Community 35 - "YahooProvider"
Cohesion: 0.13
Nodes (6): call_with_deadline(), _chain_text(), classify(), _configure(), _country(), YahooProvider

### Community 36 - "journal.py"
Cohesion: 0.15
Nodes (13): _append(), binom_two_sided(), _canon(), entry_id(), journal_dir(), _read(), record(), reference() (+5 more)

### Community 37 - "Asset"
Cohesion: 0.15
Nodes (9): Klasör yapısı, Asset, check_against_meta(), DataProvider, test_meta_mismatch_detected(), fake_online(), script(), load() (+1 more)

### Community 38 - "no_trade_days"
Cohesion: 0.29
Nodes (3): adjusted_history_start(), no_trade_days(), slice_dates()

### Community 39 - "test_adjusted_integrity.py"
Cohesion: 0.43
Nodes (4): frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports()

### Community 40 - "numpy"
Cohesion: 0.05
Nodes (53): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, 2026-11-22 — Arayüz yeniden tasarımı, Graphify kullanım kaydı, fingerprint(), main(), md_table(), write_new(), _blocks() (+45 more)

### Community 41 - "offline"
Cohesion: 0.40
Nodes (3): full_page(), offline(), fail()

### Community 42 - "search_local"
Cohesion: 0.18
Nodes (10): 2026-11-21 — "froto" arama hatası düzeltmesi, search_assets(), search_local(), SearchOutcome, test_exact_symbol_and_suffixless_symbol(), test_gold_is_ambiguous_and_types_are_distinct(), test_name_and_alias_match_with_turkish_input(), test_online_failure_does_not_break_local_search() (+2 more)

### Community 43 - "test_forecast_scope.py"
Cohesion: 0.31
Nodes (6): prices(), test_demo_is_never_called_validated(), test_missing_report_is_never_called_validated(), test_scope_labels(), test_unadjusted_corporate_action_is_never_called_validated(), test_validated_model_has_not_changed_since_the_lock()

### Community 45 - "main"
Cohesion: 0.17
Nodes (6): main(), step(), rss(), run(), test_existing_report_is_never_overwritten(), test_partial_run_is_labelled_and_data_is_fingerprinted()

### Community 47 - "audit.py"
Cohesion: 0.14
Nodes (9): _calendar(), calendar_check(), calendar_code(), classify_moves(), fix_ohlc(), robust_sigma(), _runs(), scale_break_start() (+1 more)

### Community 50 - "resolve"
Cohesion: 0.35
Nodes (9): resolve(), test_ambiguous_inputs_require_user_choice(), test_backward_compatible_search_local(), test_direct_symbol_does_not_blindly_append_is(), test_exact_froto_is_auto_selectable(), test_froto_variants_resolve_to_same_bist_asset(), test_misspelling_gives_suggestion_but_never_auto_selects(), test_same_symbol_on_different_exchanges_listed_with_exchange() (+1 more)

### Community 51 - "with_verification"
Cohesion: 0.33
Nodes (6): with_verification(), candidate(), test_direct_symbol_becomes_verified_after_provider_confirms(), test_incomplete_provider_answer_does_not_verify(), test_mismatching_exchange_stays_unverified(), test_online_result_is_verified_by_price_metadata()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 356 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `catalog.py`, `test_regressions.py`, `YahooProvider`, `test_regressions.py`, `views.py`, `load_cache`, `search_local`, `json`, `DataService`, `resolve`, `with_verification`, `app.py`, `SearchResponse`, `test_real_data.py`, `test_search_and_fetch.py`, `data.py`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `get_portfolio()`) actually correct?**
  _`Asset` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12012012012012012 - nodes in this community are weakly interconnected._
- **Why does `Finansal Veri Analizi ve Tahmin Paneli` connect `Finansal Veri Analizi ve Tahmin Paneli` to `Asset`, `views.py`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Should `test_regressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11260504201680673 - nodes in this community are weakly interconnected._
- **Why does `FinansError` connect `DataService` to `catalog.py`, `json`, `YahooProvider`, `crosscheck.py`, `app.py`, `EmptyDataError`, `SearchResponse`, `test_search_and_fetch.py`, `confirm_forecast.py`, `data.py`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._