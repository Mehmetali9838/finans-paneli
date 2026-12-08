# Graph Report - veri analizi  (2026-12-08)

## Corpus Check
- 81 files · ~82,286 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 1012 nodes · 2893 edges · 53 communities (41 shown, 12 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 245 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `25610d63`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- search_local
- evaluation.py
- pathlib
- test_regressions.py
- data.py
- views.py
- Finansal Veri Analizi ve Tahmin Paneli
- journal.py
- cleaning.py
- json
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- evaluate_assets.py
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
- PriceNetworkError
- test_crosscheck.py
- pandas
- analysis.py
- search_service.py
- test_adjusted_integrity.py
- confirm_forecast.py
- YahooProvider
- to_local_dates
- SearchResponse
- catalog.py
- resolve
- rolling_tda_features
- numpy
- Asset
- _no_second_source_network
- test_no_trade_days.py
- test_audit.py
- clean_prices
- classify_moves
- with_verification
- train_rows
- Resolution
- fake_yahoo
- QualityReport

## God Nodes (most connected - your core abstractions)
1. `Asset` - 46 edges
2. `DataService` - 42 edges
3. `FetchResult` - 42 edges
4. `FinansError` - 36 edges
5. `resolve()` - 27 edges
6. `clean_prices()` - 26 edges
7. `rolling_tda_features()` - 24 edges
8. `clean_fetched()` - 23 edges
9. `PriceNetworkError` - 23 edges
10. `standardize()` - 20 edges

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

## Communities (53 total, 12 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.11
Nodes (24): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+16 more)

### Community 1 - "search_local"
Cohesion: 0.13
Nodes (14): 2026-11-21 — "froto" arama hatası düzeltmesi, search_assets(), search_local(), test_exact_symbol_and_suffixless_symbol(), test_gold_is_ambiguous_and_types_are_distinct(), test_name_and_alias_match_with_turkish_input(), test_normalize_turkish_characters(), test_online_failure_does_not_break_local_search() (+6 more)

### Community 2 - "evaluation.py"
Cohesion: 0.12
Nodes (13): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, 2026-11-22 — Arayüz yeniden tasarımı, Graphify kullanım kaydı, _blocks(), EvalConfig, InsufficientDataError, _jsonable(), _metrics() (+5 more)

### Community 3 - "pathlib"
Cohesion: 0.17
Nodes (6): main(), step(), rss(), run(), test_existing_report_is_never_overwritten(), test_partial_run_is_labelled_and_data_is_fingerprinted()

### Community 4 - "test_regressions.py"
Cohesion: 0.06
Nodes (40): clean_fetched(), cache_dir(), _cache_files(), _legacy_cache_files(), load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once() (+32 more)

### Community 5 - "data.py"
Cohesion: 0.10
Nodes (15): check_prices(), check_search(), main(), main(), AssetNotFoundError, DataValidationError, EmptyDataError, http_get() (+7 more)

### Community 6 - "views.py"
Cohesion: 0.08
Nodes (54): run_models(), describe_age(), EvaluationResult, result_record(), brand(), bullets(), _cell(), demo_banner() (+46 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.06
Nodes (31): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1, Yeniden üretim ve güncelleme (+23 more)

### Community 8 - "journal.py"
Cohesion: 0.06
Nodes (33): _append(), binom_two_sided(), _canon(), entry_id(), journal_dir(), live_reason(), make_entry(), pit() (+25 more)

### Community 9 - "cleaning.py"
Cohesion: 0.29
Nodes (4): _final_at(), is_incomplete_last_bar(), _utc(), test_incomplete_last_bar_rule()

### Community 10 - "json"
Cohesion: 0.21
Nodes (15): CatalogError, CatalogInfo, _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc(), save_catalog() (+7 more)

### Community 14 - "evaluate_assets.py"
Cohesion: 0.25
Nodes (5): fingerprint(), load_series(), main(), md_table(), write_new()

### Community 15 - "crosscheck.py"
Cohesion: 0.12
Nodes (14): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+6 more)

### Community 16 - "data.py"
Cohesion: 0.14
Nodes (7): FetchResult, standardize(), DemoProvider, _daily_close(), DerivedProvider, gram_gold(), fake_fetch()

### Community 17 - "DataService"
Cohesion: 0.17
Nodes (6): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, new_close_available(), DataService, CooldownActiveError, FinansError, test_failed_fetch_not_repeated_within_ttl()

### Community 18 - "pytest"
Cohesion: 0.20
Nodes (12): frame(), test_calm_and_turbulent_markets_get_different_widths(), test_coverage_is_calibrated_on_iid_returns(), test_displayed_forecast_is_the_backtested_method(), test_future_changes_never_move_past_forecasts(), test_missing_ohlc_falls_back_to_returns(), test_open_stamped_series_ignores_later_intraday_range(), test_quantiles_are_ordered_and_prices_follow_returns() (+4 more)

### Community 19 - "charts.py"
Cohesion: 0.18
Nodes (17): acf_chart(), backtest_chart(), band_history(), _blue(), cumulative_error_chart(), drawdown_chart(), fan_chart(), forecast_ranges() (+9 more)

### Community 20 - "app.py"
Cohesion: 0.11
Nodes (16): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_cross(), get_forecast(), get_risk(), get_search() (+8 more)

### Community 21 - "audit.py"
Cohesion: 0.18
Nodes (6): AuditReport, _calendar(), calendar_check(), calendar_code(), fix_ohlc(), grade()

### Community 23 - "develop_forecast.py"
Cohesion: 0.16
Nodes (13): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+5 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.13
Nodes (22): RateLimitedError, SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakePriceProvider, FakeSearch, _frame() (+14 more)

### Community 25 - "numpy"
Cohesion: 0.26
Nodes (10): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_noisy_circle_has_one_dominant_loop(), test_sine_embedding_is_a_loop() (+2 more)

### Community 28 - "PriceNetworkError"
Cohesion: 0.20
Nodes (11): is_bist_share(), PriceNetworkError, _rows(), _series(), test_bedelsiz_ve_temettu_cikarimi_yuvarlama_gurultusu_olay_degil(), test_birincil_is_yatirim_yedek_yahoo(), down(), ydown() (+3 more)

### Community 29 - "test_crosscheck.py"
Cohesion: 0.19
Nodes (7): test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk()

### Community 30 - "pandas"
Cohesion: 0.36
Nodes (10): _frame(), test_bayat_fiyat_dizisi(), test_bist_takvimi_tatil_yer_tutucusu_ve_eksik_gun(), test_bolunme_ve_limit_siniflari(), test_geri_donen_sicrama_cikarilir_gercek_cokus_korunur(), test_ohlc_tutarsiz_alanlar_cikar_kapanis_kalir(), test_olcek_kirilmasi_oncesi_kesilir(), test_temizleme_hattinda_not_ve_rapor() (+2 more)

### Community 31 - "analysis.py"
Cohesion: 0.18
Nodes (8): autocorrelation(), horizon_calendar(), log_returns(), moving_averages(), periods_per_year(), rolling_volatility(), stationarity_tests(), summary_stats()

### Community 33 - "test_adjusted_integrity.py"
Cohesion: 0.43
Nodes (4): frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports()

### Community 34 - "confirm_forecast.py"
Cohesion: 0.12
Nodes (17): block_bootstrap(), evaluate(), fetch(), git(), group_of(), locked_commit(), main(), score() (+9 more)

### Community 35 - "YahooProvider"
Cohesion: 0.10
Nodes (7): call_with_deadline(), _chain_text(), classify(), _configure(), _country(), YahooProvider, test_online_search()

### Community 38 - "catalog.py"
Cohesion: 0.27
Nodes (7): bare_symbol(), direct_symbol_candidates(), _fuzzy(), looks_like_symbol(), Match, normalize(), _score()

### Community 39 - "resolve"
Cohesion: 0.32
Nodes (10): resolve(), test_ambiguous_inputs_require_user_choice(), test_backward_compatible_search_local(), test_direct_symbol_does_not_blindly_append_is(), test_exact_froto_is_auto_selectable(), test_froto_variants_resolve_to_same_bist_asset(), test_misspelling_gives_suggestion_but_never_auto_selects(), test_same_symbol_on_different_exchanges_listed_with_exchange() (+2 more)

### Community 40 - "rolling_tda_features"
Cohesion: 0.19
Nodes (10): base_features(), build_dataset(), forward_log_return(), rolling_tda_features(), TDAParams, _price(), test_features_do_not_change_when_future_changes(), test_forward_target_alignment() (+2 more)

### Community 41 - "numpy"
Cohesion: 0.18
Nodes (15): test_predictions_up_to_T_do_not_depend_on_future_prices(), _entry(), _forecast(), test_ayni_tahmin_bir_kez_yazilir_ve_zincir_sagdir(), test_gercek_seride_referans(), test_pit_ve_kapsam(), test_puanlama_vade_ve_bekleyen(), test_sembol_puanlama_ve_ozet() (+7 more)

### Community 42 - "Asset"
Cohesion: 0.13
Nodes (8): Klasör yapısı, Asset, SearchOutcome, check_against_meta(), DataProvider, test_meta_mismatch_detected(), script(), load()

### Community 43 - "_no_second_source_network"
Cohesion: 0.33
Nodes (3): _isolated_journal(), _no_second_source_network(), offline()

### Community 44 - "test_no_trade_days.py"
Cohesion: 0.47
Nodes (3): result(), test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

### Community 45 - "test_audit.py"
Cohesion: 0.18
Nodes (11): diebold_mariano(), pair(), _price(), _run(), test_clean_prices_drops_and_reports_incomplete_bar(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts(), test_dm_detects_clearly_better_model_and_reports_details() (+3 more)

### Community 46 - "clean_prices"
Cohesion: 0.23
Nodes (8): adjusted_history_start(), clean_prices(), no_trade_days(), slice_dates(), _raw(), test_duplicates_missing_and_gaps_reported_not_filled(), test_price_basis_switch(), test_timezone_converted_to_exchange_local_date()

### Community 47 - "classify_moves"
Cohesion: 0.20
Nodes (5): classify_moves(), robust_sigma(), _runs(), scale_break_start(), stale_runs()

### Community 48 - "with_verification"
Cohesion: 0.33
Nodes (6): with_verification(), candidate(), test_direct_symbol_becomes_verified_after_provider_confirms(), test_incomplete_provider_answer_does_not_verify(), test_mismatching_exchange_stays_unverified(), test_online_result_is_verified_by_price_metadata()

### Community 49 - "train_rows"
Cohesion: 0.25
Nodes (5): plan_origins(), train_rows(), test_final_forecast_uses_only_known_targets_and_records_everything(), test_plan_origins_holdout_separated_and_purged(), test_training_targets_known_at_origin()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 308 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `search_service.py`, `search_local`, `confirm_forecast.py`, `YahooProvider`, `test_regressions.py`, `data.py`, `catalog.py`, `resolve`, `SearchResponse`, `views.py`, `json`, `with_verification`, `DataService`, `Resolution`, `data.py`, `app.py`, `test_search_and_fetch.py`, `PriceNetworkError`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `select_asset()`) actually correct?**
  _`Asset` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11201079622132254 - nodes in this community are weakly interconnected._
- **Why does `Finansal Veri Analizi ve Tahmin Paneli` connect `Finansal Veri Analizi ve Tahmin Paneli` to `Asset`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `DataService` (e.g. with `get_cache_reader()` and `get_service()`) actually correct?**
  _`DataService` has 30 INFERRED edges - model-reasoned connections that need verification._
- **Should `search_local` be split into smaller, more focused modules?**
  _Cohesion score 0.12554112554112554 - nodes in this community are weakly interconnected._