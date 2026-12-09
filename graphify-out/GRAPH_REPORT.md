# Graph Report - veri analizi  (2026-12-09)

## Corpus Check
- 116 files · ~104,526 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 1326 nodes · 3858 edges · 73 communities (63 shown, 10 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 263 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `62d91550`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- probabilistic.py
- json
- json
- test_layout.py
- FetchResult
- streamlit
- Finansal Veri Analizi ve Tahmin Paneli
- components.py
- note
- json
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- cleaning.py
- crosscheck.py
- finans_paneli/aci.py
- DataService
- finans_paneli/genc_pay.py
- charts.py
- app.py
- EmptyDataError
- forecast_view.py
- develop_forecast.py
- test_search_and_fetch.py
- explain.py
- analysis.py
- errors.py
- test_crosscheck.py
- finans_paneli/__init__.py
- tda.py
- portfolio.py
- test_audit.py
- scripts/aci.py
- YahooProvider
- journal.py
- Asset
- no_trade_days
- test_adjusted_integrity.py
- evaluation.py
- confirm_forecast.py
- search_local
- pytest
- classify_moves
- test_genc_pay.py
- to_local_dates
- pandas
- audit.py
- fhs_probability
- numpy
- catalog.py
- rolling_tda_features
- topology
- evaluate_assets.py
- test_forecast_scope.py
- results
- test_risk.py
- finans_paneli/__init__.py
- resolve
- test_report_safety.py
- _no_second_source_network
- with_verification
- test_explain.py
- argparse
- Forecast
- main
- clean_fetched
- Resolution
- _TTLCache
- test_kuyruk.py

## God Nodes (most connected - your core abstractions)
1. `Asset` - 48 edges
2. `FetchResult` - 44 edges
3. `num()` - 43 edges
4. `DataService` - 42 edges
5. `FinansError` - 42 edges
6. `info_html()` - 36 edges
7. `clean_fetched()` - 29 edges
8. `risk_tab()` - 29 edges
9. `resolve()` - 27 edges
10. `clean_prices()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `new_close_available()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `is_incomplete_last_bar()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `clean_prices()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `_cache_files()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/data.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `DataService`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/data.py

## Import Cycles
- None detected.

## Communities (73 total, 10 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.08
Nodes (31): features(), market_frame(), _naive(), qlike(), variance(), forecast(), model(), christoffersen() (+23 more)

### Community 1 - "probabilistic.py"
Cohesion: 0.17
Nodes (14): table(), reference(), backtest(), climatology(), coefficients(), forecast(), forward(), hexp_variance() (+6 more)

### Community 2 - "json"
Cohesion: 0.14
Nodes (12): dogrula(), locked_commit(), reliability(), block_ci(), codes(), dogrula(), git(), har_walk() (+4 more)

### Community 3 - "json"
Cohesion: 0.16
Nodes (13): block_bootstrap(), dogrula(), dondur(), envanter(), evren(), git(), indir(), load_all() (+5 more)

### Community 4 - "test_layout.py"
Cohesion: 0.06
Nodes (44): cache_dir(), _cache_files(), _legacy_cache_files(), load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_link_opens_asset_and_tab() (+36 more)

### Community 5 - "FetchResult"
Cohesion: 0.09
Nodes (15): FetchResult, standardize(), DemoProvider, _daily_close(), DerivedProvider, gram_gold(), fake_yahoo(), fake_fetch() (+7 more)

### Community 6 - "streamlit"
Cohesion: 0.17
Nodes (9): describe_age(), model(), price_decimals(), classic_forecast(), _data_info(), plot(), price(), quality_badge() (+1 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.05
Nodes (37): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Kısa geçmişli BIST payları (genc-pay-v1), Ne öngörüyor, ne öngörmüyor, Ortak BIST oynaklık modeli (oynaklik-gbm-v1) (+29 more)

### Community 8 - "components.py"
Cohesion: 0.14
Nodes (19): brand(), cards(), _cell(), demo_banner(), esc(), explainers(), headline(), hero() (+11 more)

### Community 9 - "note"
Cohesion: 0.24
Nodes (20): bullets(), facts(), finding(), note(), table(), day(), localize_dates(), stamp() (+12 more)

### Community 10 - "json"
Cohesion: 0.21
Nodes (15): CatalogError, CatalogInfo, _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc(), save_catalog() (+7 more)

### Community 14 - "cleaning.py"
Cohesion: 0.26
Nodes (5): _final_at(), is_incomplete_last_bar(), new_close_available(), _utc(), test_incomplete_last_bar_rule()

### Community 15 - "crosscheck.py"
Cohesion: 0.12
Nodes (14): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+6 more)

### Community 16 - "finans_paneli/aci.py"
Cohesion: 0.17
Nodes (7): adjust(), current_scale(), gamma(), history(), scales(), AciInfo, apply()

### Community 17 - "DataService"
Cohesion: 0.17
Nodes (7): check_prices(), check_search(), main(), DataService, CooldownActiveError, FinansError, test_failed_fetch_not_repeated_within_ttl()

### Community 18 - "finans_paneli/genc_pay.py"
Cohesion: 0.12
Nodes (7): applies(), forecast(), frozen(), month_of(), pool_quantiles(), message(), min_history()

### Community 19 - "charts.py"
Cohesion: 0.16
Nodes (20): acf_chart(), backtest_chart(), band_history(), _blue(), contribution_chart(), correlation_heatmap(), cumulative_error_chart(), drawdown_chart() (+12 more)

### Community 20 - "app.py"
Cohesion: 0.08
Nodes (24): bounded_put(), cached_tda(), do_fetch(), get_aci(), get_cache_reader(), get_cross(), get_gbm_vol(), get_portfolio() (+16 more)

### Community 21 - "EmptyDataError"
Cohesion: 0.17
Nodes (10): AssetNotFoundError, DataValidationError, EmptyDataError, http_get(), IsYatirimProvider, _num(), rows(), stock_params() (+2 more)

### Community 22 - "forecast_view.py"
Cohesion: 0.23
Nodes (7): get_forecast(), Backtest, recent_jumps(), record(), Scope, scope(), validation()

### Community 23 - "develop_forecast.py"
Cohesion: 0.16
Nodes (13): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+5 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.12
Nodes (23): RateLimitedError, SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakePriceProvider, FakeSearch, _frame() (+15 more)

### Community 25 - "explain.py"
Cohesion: 0.14
Nodes (34): info_html(), acf(), aci(), annual_vol(), correlation(), coverage(), data_state(), diversification() (+26 more)

### Community 27 - "analysis.py"
Cohesion: 0.18
Nodes (8): autocorrelation(), horizon_calendar(), log_returns(), moving_averages(), periods_per_year(), rolling_volatility(), stationarity_tests(), summary_stats()

### Community 28 - "errors.py"
Cohesion: 0.29
Nodes (7): PriceNetworkError, _rows(), _series(), test_bedelsiz_ve_temettu_cikarimi_yuvarlama_gurultusu_olay_degil(), test_birincil_is_yatirim_yedek_yahoo(), down(), ydown()

### Community 29 - "test_crosscheck.py"
Cohesion: 0.19
Nodes (7): test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk()

### Community 30 - "finans_paneli/__init__.py"
Cohesion: 0.15
Nodes (14): test_scale_is_causal(), test_young_flag_and_age(), test_message_explains_start_and_when(), test_threshold_matches_model_exactly(), frame(), test_calm_and_turbulent_markets_get_different_widths(), test_coverage_is_calibrated_on_iid_returns(), test_displayed_forecast_is_the_backtested_method() (+6 more)

### Community 31 - "tda.py"
Cohesion: 0.22
Nodes (11): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_invalid_parameter_combinations_rejected(), test_noisy_circle_has_one_dominant_loop() (+3 more)

### Community 32 - "portfolio.py"
Cohesion: 0.24
Nodes (11): align(), analyze(), compare(), Contribution, contributions(), correlations(), normalize_weights(), portfolio_value() (+3 more)

### Community 33 - "test_audit.py"
Cohesion: 0.12
Nodes (15): diebold_mariano(), plan_origins(), train_rows(), pair(), _price(), _run(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts() (+7 more)

### Community 34 - "scripts/aci.py"
Cohesion: 0.22
Nodes (9): dogrula(), git(), load(), locked_commit(), matrices(), per_asset(), S(), summarize() (+1 more)

### Community 35 - "YahooProvider"
Cohesion: 0.12
Nodes (7): call_with_deadline(), _chain_text(), classify(), _configure(), _country(), validate_price_frame(), YahooProvider

### Community 36 - "journal.py"
Cohesion: 0.11
Nodes (15): _append(), binom_two_sided(), _canon(), entry_id(), journal_dir(), live_reason(), pit(), _read() (+7 more)

### Community 37 - "Asset"
Cohesion: 0.14
Nodes (6): Asset, SearchOutcome, check_against_meta(), SearchResponse, test_meta_mismatch_detected(), fake_online()

### Community 38 - "no_trade_days"
Cohesion: 0.29
Nodes (3): adjusted_history_start(), no_trade_days(), slice_dates()

### Community 39 - "test_adjusted_integrity.py"
Cohesion: 0.43
Nodes (5): clean_prices(), frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports()

### Community 40 - "evaluation.py"
Cohesion: 0.14
Nodes (13): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, 2026-11-22 — Arayüz yeniden tasarımı, Graphify kullanım kaydı, _blocks(), EvalConfig, EvaluationResult, _jsonable(), _metrics() (+5 more)

### Community 41 - "confirm_forecast.py"
Cohesion: 0.21
Nodes (11): block_bootstrap(), evaluate(), fetch(), git(), group_of(), locked_commit(), main(), score() (+3 more)

### Community 42 - "search_local"
Cohesion: 0.12
Nodes (13): 2026-11-21 — "froto" arama hatası düzeltmesi, search_assets(), search_local(), test_exact_symbol_and_suffixless_symbol(), test_gold_is_ambiguous_and_types_are_distinct(), test_name_and_alias_match_with_turkish_input(), test_online_failure_does_not_break_local_search(), test_online_results_are_labelled_and_deduplicated() (+5 more)

### Community 43 - "pytest"
Cohesion: 0.40
Nodes (8): _prices(), test_hizalama_yalniz_ortak_gunler(), test_kur_cevrimi(), test_portfoy_degeri_gunluk_yeniden_dengeleme(), test_risk_katkisi_ozdeslikleri(), test_stres_gunlerinde_korelasyon_yukselir(), test_tam_korelasyonda_cesitlendirme_yok(), test_ucdan_uca_analiz()

### Community 44 - "classify_moves"
Cohesion: 0.20
Nodes (5): classify_moves(), robust_sigma(), _runs(), scale_break_start(), stale_runs()

### Community 45 - "test_genc_pay.py"
Cohesion: 0.27
Nodes (7): test_applies(), test_coverage_on_synthetic_young_stocks(), test_forecast_refuses_unaccepted_horizon(), test_forecast_scales_frozen_quantiles_by_own_volatility(), test_pool_needs_minimum_size(), test_pool_uses_only_outcomes_known_before_month(), _young()

### Community 47 - "pandas"
Cohesion: 0.28
Nodes (11): _frame(), test_bayat_fiyat_dizisi(), test_bist_takvimi_tatil_yer_tutucusu_ve_eksik_gun(), test_bolunme_ve_limit_siniflari(), test_geri_donen_sicrama_cikarilir_gercek_cokus_korunur(), test_ohlc_tutarsiz_alanlar_cikar_kapanis_kalir(), test_olcek_kirilmasi_oncesi_kesilir(), test_temizleme_hattinda_not_ve_rapor() (+3 more)

### Community 48 - "audit.py"
Cohesion: 0.22
Nodes (6): AuditReport, _calendar(), calendar_check(), calendar_code(), fix_ohlc(), grade()

### Community 49 - "fhs_probability"
Cohesion: 0.29
Nodes (3): brier(), fhs_probability(), frame()

### Community 50 - "numpy"
Cohesion: 0.15
Nodes (19): _synthetic(), test_converges_to_target_coverage(), test_no_leak_scale_depends_only_on_known_outcomes(), test_order_preserved_and_bounds(), test_panel_apply_scales_forecast_and_reports_coverage(), test_summary_detects_better_calibration(), _entry(), _forecast() (+11 more)

### Community 51 - "catalog.py"
Cohesion: 0.18
Nodes (9): bare_symbol(), direct_symbol_candidates(), _fuzzy(), looks_like_symbol(), Match, normalize(), _score(), test_normalize_turkish_characters() (+1 more)

### Community 52 - "rolling_tda_features"
Cohesion: 0.17
Nodes (11): base_features(), build_dataset(), forward_log_return(), rolling_tda_features(), TDAParams, _price(), test_features_do_not_change_when_future_changes(), test_forward_target_alignment() (+3 more)

### Community 53 - "topology"
Cohesion: 0.18
Nodes (9): Arayüz kuralları, Hız ve gezinme, keep(), kept(), lesson(), tutor_on(), tda(), inputs() (+1 more)

### Community 54 - "evaluate_assets.py"
Cohesion: 0.24
Nodes (5): fingerprint(), load_series(), main(), md_table(), write_new()

### Community 55 - "test_forecast_scope.py"
Cohesion: 0.31
Nodes (6): prices(), test_demo_is_never_called_validated(), test_missing_report_is_never_called_validated(), test_scope_labels(), test_unadjusted_corporate_action_is_never_called_validated(), test_validated_model_has_not_changed_since_the_lock()

### Community 56 - "results"
Cohesion: 0.16
Nodes (10): _cards(), glossary_tab(), render_terms(), _cov_days(), _plot(), _plot_raw(), results(), stable_colors() (+2 more)

### Community 57 - "test_risk.py"
Cohesion: 0.31
Nodes (7): _price(), test_dusus(), test_har_ornekdisi_ve_aralik(), test_kisa_gecmis_aciklayici_hata(), test_rejim_dogru_yonde(), test_var_backtest_ileriye_bakmaz(), test_var_es_sirasi_ve_kapsama()

### Community 59 - "finans_paneli/__init__.py"
Cohesion: 0.22
Nodes (4): applies(), model(), applies(), meta()

### Community 60 - "resolve"
Cohesion: 0.35
Nodes (9): resolve(), test_ambiguous_inputs_require_user_choice(), test_backward_compatible_search_local(), test_direct_symbol_does_not_blindly_append_is(), test_exact_froto_is_auto_selectable(), test_froto_variants_resolve_to_same_bist_asset(), test_misspelling_gives_suggestion_but_never_auto_selects(), test_same_symbol_on_different_exchanges_listed_with_exchange() (+1 more)

### Community 61 - "test_report_safety.py"
Cohesion: 0.21
Nodes (7): InsufficientDataError, run(), script(), load(), stop(), test_existing_report_is_never_overwritten(), test_partial_run_is_labelled_and_data_is_fingerprinted()

### Community 62 - "_no_second_source_network"
Cohesion: 0.33
Nodes (3): _isolated_journal(), _no_second_source_network(), offline()

### Community 63 - "with_verification"
Cohesion: 0.33
Nodes (6): with_verification(), candidate(), test_direct_symbol_becomes_verified_after_provider_confirms(), test_incomplete_provider_answer_does_not_verify(), test_mismatching_exchange_stays_unverified(), test_online_result_is_verified_by_price_metadata()

### Community 64 - "test_explain.py"
Cohesion: 0.40
Nodes (3): _fc(), test_info_is_escaped_and_state_reads_direction(), test_interval_example_uses_displayed_numbers()

### Community 67 - "Forecast"
Cohesion: 0.36
Nodes (6): make_entry(), Forecast, pinball(), interval(), _price(), scenario()

### Community 68 - "main"
Cohesion: 0.33
Nodes (3): main(), step(), rss()

### Community 69 - "clean_fetched"
Cohesion: 0.19
Nodes (7): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, clean_fetched(), QualityReport, test_gercek_thyao_is_yatirim(), result(), test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

### Community 72 - "test_kuyruk.py"
Cohesion: 0.60
Nodes (3): _df(), test_event_definition(), test_fhs_probability_no_lookahead_and_range()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 405 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Finansal Veri Analizi ve Tahmin Paneli` connect `Finansal Veri Analizi ve Tahmin Paneli` to `topology`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `get_portfolio()`) actually correct?**
  _`Asset` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07617051013277429 - nodes in this community are weakly interconnected._
- **Why does `Asset` connect `Asset` to `YahooProvider`, `test_layout.py`, `FetchResult`, `Resolution`, `Finansal Veri Analizi ve Tahmin Paneli`, `streamlit`, `confirm_forecast.py`, `search_local`, `json`, `errors.py`, `DataService`, `catalog.py`, `app.py`, `test_search_and_fetch.py`, `resolve`, `test_report_safety.py`, `with_verification`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.14333333333333334 - nodes in this community are weakly interconnected._
- **Why does `FetchResult` connect `FetchResult` to `YahooProvider`, `test_layout.py`, `clean_fetched`, `streamlit`, `Finansal Veri Analizi ve Tahmin Paneli`, `cleaning.py`, `DataService`, `EmptyDataError`, `test_search_and_fetch.py`, `test_report_safety.py`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._