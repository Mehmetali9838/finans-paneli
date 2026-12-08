# Graph Report - veri analizi  (2026-12-09)

## Corpus Check
- 93 files · ~92,253 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 1139 nodes · 3286 edges · 54 communities (43 shown, 11 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 256 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5111bbf3`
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
- pytest
- json
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- rolling_tda_features
- crosscheck.py
- fake_yahoo
- DataService
- finans_paneli/genc_pay.py
- charts.py
- app.py
- EmptyDataError
- tda.py
- pandas
- test_search_and_fetch.py
- Forecast
- confirm_forecast.py
- errors.py
- test_crosscheck.py
- test_probabilistic.py
- live_reason
- _TTLCache
- test_audit.py
- YahooProvider
- journal.py
- test_report_safety.py
- time
- evaluate_assets.py
- evaluation.py
- numpy
- search_local
- test_forecast_scope.py
- test_no_trade_days.py
- main
- kisa_gecmis.py
- cleaning.py
- classify
- resolve
- with_verification
- Asset
- Resolution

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
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `new_close_available()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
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

## Communities (54 total, 11 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.09
Nodes (30): autocorrelation(), log_returns(), moving_averages(), rolling_volatility(), stationarity_tests(), summary_stats(), christoffersen(), Drawdown (+22 more)

### Community 1 - "catalog.py"
Cohesion: 0.17
Nodes (10): bare_symbol(), direct_symbol_candidates(), _fuzzy(), get_catalog(), __getattr__(), looks_like_symbol(), Match, normalize() (+2 more)

### Community 2 - "test_regressions.py"
Cohesion: 0.20
Nodes (16): clean_fetched(), save_cache(), asset(), cache(), result(), test_cache_becomes_stale_once_a_newer_close_exists(), test_completeness_is_decided_at_fetch_time(), test_derived_gold_uses_only_completed_component_bars() (+8 more)

### Community 3 - "json"
Cohesion: 0.17
Nodes (13): block_bootstrap(), dogrula(), dondur(), envanter(), evren(), git(), indir(), load_all() (+5 more)

### Community 4 - "test_regressions.py"
Cohesion: 0.09
Nodes (22): test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_link_opens_asset_and_tab(), test_portfolio_tab_fetches_only_on_button(), test_search_timeout_with_partial_local_matches_shows_candidates_not_error(), test_tda_and_model_only_on_buttons_and_not_repeated(), full_page(), offline() (+14 more)

### Community 5 - "FetchResult"
Cohesion: 0.11
Nodes (10): describe_age(), FetchResult, standardize(), DemoProvider, _daily_close(), DerivedProvider, gram_gold(), fake_fetch() (+2 more)

### Community 6 - "views.py"
Cohesion: 0.06
Nodes (64): Arayüz kuralları, Hız ve gezinme, brand(), bullets(), _cell(), demo_banner(), esc(), facts() (+56 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.05
Nodes (34): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Kısa geçmişli BIST payları (genc-pay-v1), Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1 (+26 more)

### Community 8 - "probabilistic.py"
Cohesion: 0.16
Nodes (15): reference(), backtest(), Backtest, climatology(), coefficients(), forecast(), forward(), hexp_variance() (+7 more)

### Community 9 - "pytest"
Cohesion: 0.17
Nodes (11): _isolated_journal(), test_message_explains_start_and_when(), test_threshold_matches_model_exactly(), _prices(), test_hizalama_yalniz_ortak_gunler(), test_kur_cevrimi(), test_portfoy_degeri_gunluk_yeniden_dengeleme(), test_risk_katkisi_ozdeslikleri() (+3 more)

### Community 10 - "json"
Cohesion: 0.18
Nodes (17): CatalogError, CatalogInfo, check_against_meta(), _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc() (+9 more)

### Community 14 - "rolling_tda_features"
Cohesion: 0.14
Nodes (14): 2026-11-22 — Arayüz yeniden tasarımı, 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, Graphify kullanım kaydı, base_features(), build_dataset(), forward_log_return(), rolling_tda_features(), TDAParams (+6 more)

### Community 15 - "crosscheck.py"
Cohesion: 0.10
Nodes (17): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+9 more)

### Community 17 - "DataService"
Cohesion: 0.10
Nodes (12): load_series(), DataService, CooldownActiveError, FinansError, service(), test_gram_gold_derived(), test_online_search(), test_real_series() (+4 more)

### Community 18 - "finans_paneli/genc_pay.py"
Cohesion: 0.17
Nodes (5): forecast(), frozen(), month_of(), pool_quantiles(), table()

### Community 19 - "charts.py"
Cohesion: 0.16
Nodes (20): acf_chart(), backtest_chart(), band_history(), _blue(), contribution_chart(), correlation_heatmap(), cumulative_error_chart(), drawdown_chart() (+12 more)

### Community 20 - "app.py"
Cohesion: 0.10
Nodes (19): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_cross(), get_forecast(), get_portfolio(), get_risk() (+11 more)

### Community 21 - "EmptyDataError"
Cohesion: 0.17
Nodes (10): AssetNotFoundError, DataValidationError, EmptyDataError, http_get(), IsYatirimProvider, _num(), rows(), stock_params() (+2 more)

### Community 22 - "tda.py"
Cohesion: 0.22
Nodes (11): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_invalid_parameter_combinations_rejected(), test_noisy_circle_has_one_dominant_loop() (+3 more)

### Community 23 - "pandas"
Cohesion: 0.08
Nodes (35): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+27 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.16
Nodes (19): RateLimitedError, SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakeSearch, _frame(), _provider_with() (+11 more)

### Community 25 - "Forecast"
Cohesion: 0.31
Nodes (4): entry_id(), make_entry(), pit(), Forecast

### Community 27 - "confirm_forecast.py"
Cohesion: 0.23
Nodes (9): block_bootstrap(), evaluate(), fetch(), git(), group_of(), locked_commit(), main(), score() (+1 more)

### Community 28 - "errors.py"
Cohesion: 0.13
Nodes (15): is_bist_share(), PriceNetworkError, _no_second_source_network(), offline(), _rows(), _series(), test_bedelsiz_ve_temettu_cikarimi_yuvarlama_gurultusu_olay_degil(), test_birincil_is_yatirim_yedek_yahoo() (+7 more)

### Community 29 - "test_crosscheck.py"
Cohesion: 0.19
Nodes (7): test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk()

### Community 30 - "test_probabilistic.py"
Cohesion: 0.13
Nodes (19): test_applies(), test_coverage_on_synthetic_young_stocks(), test_forecast_refuses_unaccepted_horizon(), test_forecast_scales_frozen_quantiles_by_own_volatility(), test_pool_needs_minimum_size(), test_pool_uses_only_outcomes_known_before_month(), test_scale_is_causal(), test_young_flag_and_age() (+11 more)

### Community 33 - "test_audit.py"
Cohesion: 0.15
Nodes (12): diebold_mariano(), pair(), _price(), _run(), test_clean_prices_drops_and_reports_incomplete_bar(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts(), test_dm_detects_clearly_better_model_and_reports_details() (+4 more)

### Community 35 - "YahooProvider"
Cohesion: 0.16
Nodes (5): call_with_deadline(), _configure(), _country(), validate_price_frame(), YahooProvider

### Community 36 - "journal.py"
Cohesion: 0.15
Nodes (12): _append(), binom_two_sided(), _canon(), journal_dir(), _read(), record(), score_entry(), score_symbol() (+4 more)

### Community 37 - "test_report_safety.py"
Cohesion: 0.21
Nodes (7): InsufficientDataError, run(), script(), load(), stop(), test_existing_report_is_never_overwritten(), test_partial_run_is_labelled_and_data_is_fingerprinted()

### Community 38 - "time"
Cohesion: 0.31
Nodes (4): check_prices(), check_search(), main(), main()

### Community 39 - "evaluate_assets.py"
Cohesion: 0.25
Nodes (4): fingerprint(), main(), md_table(), write_new()

### Community 40 - "evaluation.py"
Cohesion: 0.12
Nodes (15): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, _blocks(), EvalConfig, EvaluationResult, _jsonable(), _metrics(), plan_origins(), result_record() (+7 more)

### Community 41 - "numpy"
Cohesion: 0.18
Nodes (16): _entry(), _forecast(), test_ayni_tahmin_bir_kez_yazilir_ve_zincir_sagdir(), test_canli_kosullari(), test_gercek_seride_referans(), test_pit_ve_kapsam(), test_puanlama_vade_ve_bekleyen(), test_sembol_puanlama_ve_ozet() (+8 more)

### Community 42 - "search_local"
Cohesion: 0.23
Nodes (9): 2026-11-21 — "froto" arama hatası düzeltmesi, search_assets(), search_local(), test_exact_symbol_and_suffixless_symbol(), test_gold_is_ambiguous_and_types_are_distinct(), test_name_and_alias_match_with_turkish_input(), test_normalize_turkish_characters(), test_online_failure_does_not_break_local_search() (+1 more)

### Community 43 - "test_forecast_scope.py"
Cohesion: 0.31
Nodes (6): prices(), test_demo_is_never_called_validated(), test_missing_report_is_never_called_validated(), test_scope_labels(), test_unadjusted_corporate_action_is_never_called_validated(), test_validated_model_has_not_changed_since_the_lock()

### Community 44 - "test_no_trade_days.py"
Cohesion: 0.47
Nodes (3): result(), test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

### Community 45 - "main"
Cohesion: 0.33
Nodes (3): main(), step(), rss()

### Community 46 - "kisa_gecmis.py"
Cohesion: 0.25
Nodes (3): applies(), message(), min_history()

### Community 47 - "cleaning.py"
Cohesion: 0.05
Nodes (30): AuditReport, _calendar(), calendar_check(), calendar_code(), classify_moves(), fix_ohlc(), grade(), robust_sigma() (+22 more)

### Community 50 - "resolve"
Cohesion: 0.35
Nodes (9): resolve(), test_ambiguous_inputs_require_user_choice(), test_backward_compatible_search_local(), test_direct_symbol_does_not_blindly_append_is(), test_exact_froto_is_auto_selectable(), test_froto_variants_resolve_to_same_bist_asset(), test_misspelling_gives_suggestion_but_never_auto_selects(), test_same_symbol_on_different_exchanges_listed_with_exchange() (+1 more)

### Community 51 - "with_verification"
Cohesion: 0.33
Nodes (6): with_verification(), candidate(), test_direct_symbol_becomes_verified_after_provider_confirms(), test_incomplete_provider_answer_does_not_verify(), test_mismatching_exchange_stays_unverified(), test_online_result_is_verified_by_price_metadata()

### Community 53 - "Asset"
Cohesion: 0.16
Nodes (5): Asset, SearchOutcome, SearchResponse, test_online_results_are_labelled_and_deduplicated(), fake_online()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 350 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `catalog.py`, `test_regressions.py`, `json`, `YahooProvider`, `FetchResult`, `views.py`, `Finansal Veri Analizi ve Tahmin Paneli`, `test_regressions.py`, `test_report_safety.py`, `search_local`, `json`, `DataService`, `resolve`, `with_verification`, `app.py`, `Resolution`, `test_search_and_fetch.py`, `errors.py`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `get_portfolio()`) actually correct?**
  _`Asset` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08503401360544217 - nodes in this community are weakly interconnected._
- **Why does `Finansal Veri Analizi ve Tahmin Paneli` connect `Finansal Veri Analizi ve Tahmin Paneli` to `views.py`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Should `test_regressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09268292682926829 - nodes in this community are weakly interconnected._
- **Why does `FinansError` connect `DataService` to `catalog.py`, `json`, `YahooProvider`, `FetchResult`, `time`, `crosscheck.py`, `classify`, `app.py`, `EmptyDataError`, `Asset`, `test_search_and_fetch.py`, `confirm_forecast.py`, `errors.py`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._