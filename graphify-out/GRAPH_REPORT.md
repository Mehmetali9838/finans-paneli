# Graph Report - veri analizi  (2026-12-08)

## Corpus Check
- 84 files · ~86,288 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 1069 nodes · 3073 edges · 59 communities (47 shown, 12 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 251 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b2b0c072`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- catalog.py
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
- time
- crosscheck.py
- data.py
- DataService
- pytest
- charts.py
- app.py
- journal.py
- portfolio.py
- develop_forecast.py
- test_search_and_fetch.py
- numpy
- errors.py
- test_crosscheck.py
- pytest
- analysis.py
- search_service.py
- test_adjusted_integrity.py
- confirm_forecast.py
- YahooProvider
- evaluate_assets.py
- test_forecast_scope.py
- test_risk.py
- test_report_safety.py
- rolling_tda_features
- numpy
- search_local
- clean_fetched
- test_audit.py
- clean_prices
- classify_moves
- pandas
- main
- resolve
- with_verification
- test_real_data.py
- Asset
- SearchResponse
- _no_second_source_network
- Resolution
- Graphify kullanım kaydı

## God Nodes (most connected - your core abstractions)
1. `Asset` - 48 edges
2. `DataService` - 42 edges
3. `FetchResult` - 42 edges
4. `FinansError` - 37 edges
5. `resolve()` - 27 edges
6. `clean_prices()` - 26 edges
7. `clean_fetched()` - 24 edges
8. `rolling_tda_features()` - 24 edges
9. `PriceNetworkError` - 23 edges
10. `note()` - 22 edges

## Surprising Connections (you probably didn't know these)
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `is_incomplete_last_bar()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `clean_fetched()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `clean_prices()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `_cache_files()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/data.py
- `Graphify kullanım kaydı` --references--> `walk_forward()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/evaluation.py

## Import Cycles
- None detected.

## Communities (59 total, 12 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.12
Nodes (24): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+16 more)

### Community 1 - "catalog.py"
Cohesion: 0.21
Nodes (7): bare_symbol(), direct_symbol_candidates(), _fuzzy(), looks_like_symbol(), Match, normalize(), _score()

### Community 2 - "evaluation.py"
Cohesion: 0.17
Nodes (13): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, _blocks(), diebold_mariano(), EvalConfig, EvaluationResult, _metrics(), plan_origins(), train_rows() (+5 more)

### Community 3 - "pathlib"
Cohesion: 0.33
Nodes (3): main(), step(), rss()

### Community 4 - "test_regressions.py"
Cohesion: 0.06
Nodes (42): cache_dir(), _cache_files(), _legacy_cache_files(), load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_link_opens_asset_and_tab() (+34 more)

### Community 5 - "data.py"
Cohesion: 0.10
Nodes (10): DataValidationError, standardize(), _daily_close(), gram_gold(), http_get(), IsYatirimProvider, _num(), rows() (+2 more)

### Community 6 - "views.py"
Cohesion: 0.07
Nodes (59): Arayüz kuralları, Hız ve gezinme, brand(), bullets(), _cell(), demo_banner(), esc(), facts() (+51 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.05
Nodes (33): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1, Yeniden üretim ve güncelleme (+25 more)

### Community 8 - "journal.py"
Cohesion: 0.11
Nodes (20): get_forecast(), make_entry(), pit(), reference(), backtest(), Backtest, climatology(), coefficients() (+12 more)

### Community 9 - "cleaning.py"
Cohesion: 0.19
Nodes (5): _final_at(), is_incomplete_last_bar(), to_local_dates(), _utc(), test_incomplete_last_bar_rule()

### Community 10 - "json"
Cohesion: 0.18
Nodes (17): CatalogError, CatalogInfo, check_against_meta(), _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc() (+9 more)

### Community 14 - "time"
Cohesion: 0.31
Nodes (4): check_prices(), check_search(), main(), main()

### Community 15 - "crosscheck.py"
Cohesion: 0.12
Nodes (14): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+6 more)

### Community 16 - "data.py"
Cohesion: 0.18
Nodes (6): FetchResult, DemoProvider, DerivedProvider, fake_yahoo(), fake_fetch(), fake_search()

### Community 17 - "DataService"
Cohesion: 0.12
Nodes (11): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, load_series(), new_close_available(), DataService, describe_age(), CooldownActiveError, FinansError, FakePriceProvider (+3 more)

### Community 18 - "pytest"
Cohesion: 0.25
Nodes (10): frame(), test_calm_and_turbulent_markets_get_different_widths(), test_coverage_is_calibrated_on_iid_returns(), test_displayed_forecast_is_the_backtested_method(), test_future_changes_never_move_past_forecasts(), test_missing_ohlc_falls_back_to_returns(), test_open_stamped_series_ignores_later_intraday_range(), test_quantiles_are_ordered_and_prices_follow_returns() (+2 more)

### Community 19 - "charts.py"
Cohesion: 0.16
Nodes (20): acf_chart(), backtest_chart(), band_history(), _blue(), contribution_chart(), correlation_heatmap(), cumulative_error_chart(), drawdown_chart() (+12 more)

### Community 20 - "app.py"
Cohesion: 0.10
Nodes (18): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_cross(), get_portfolio(), get_risk(), get_search() (+10 more)

### Community 21 - "journal.py"
Cohesion: 0.13
Nodes (13): _append(), binom_two_sided(), _canon(), journal_dir(), live_reason(), _read(), record(), score_entry() (+5 more)

### Community 22 - "portfolio.py"
Cohesion: 0.17
Nodes (13): horizon_calendar(), periods_per_year(), align(), analyze(), compare(), Contribution, contributions(), correlations() (+5 more)

### Community 23 - "develop_forecast.py"
Cohesion: 0.16
Nodes (13): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+5 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.16
Nodes (19): RateLimitedError, SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakeSearch, _frame(), _provider_with() (+11 more)

### Community 25 - "numpy"
Cohesion: 0.26
Nodes (10): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_noisy_circle_has_one_dominant_loop(), test_sine_embedding_is_a_loop() (+2 more)

### Community 28 - "errors.py"
Cohesion: 0.16
Nodes (12): is_bist_share(), AssetNotFoundError, PriceNetworkError, _rows(), _series(), test_bedelsiz_ve_temettu_cikarimi_yuvarlama_gurultusu_olay_degil(), test_birincil_is_yatirim_yedek_yahoo(), down() (+4 more)

### Community 29 - "test_crosscheck.py"
Cohesion: 0.19
Nodes (7): test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk()

### Community 30 - "pytest"
Cohesion: 0.31
Nodes (9): _prices(), test_hizalama_yalniz_ortak_gunler(), test_kur_cevrimi(), test_portfoy_degeri_gunluk_yeniden_dengeleme(), test_risk_katkisi_ozdeslikleri(), test_stres_gunlerinde_korelasyon_yukselir(), test_tam_korelasyonda_cesitlendirme_yok(), test_ucdan_uca_analiz() (+1 more)

### Community 31 - "analysis.py"
Cohesion: 0.29
Nodes (6): autocorrelation(), log_returns(), moving_averages(), rolling_volatility(), stationarity_tests(), summary_stats()

### Community 33 - "test_adjusted_integrity.py"
Cohesion: 0.43
Nodes (4): frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports()

### Community 34 - "confirm_forecast.py"
Cohesion: 0.20
Nodes (11): block_bootstrap(), evaluate(), fetch(), git(), group_of(), locked_commit(), main(), score() (+3 more)

### Community 35 - "YahooProvider"
Cohesion: 0.12
Nodes (9): EmptyDataError, call_with_deadline(), _chain_text(), classify(), _configure(), _country(), validate_price_frame(), YahooProvider (+1 more)

### Community 37 - "test_forecast_scope.py"
Cohesion: 0.31
Nodes (6): prices(), test_demo_is_never_called_validated(), test_missing_report_is_never_called_validated(), test_scope_labels(), test_unadjusted_corporate_action_is_never_called_validated(), test_validated_model_has_not_changed_since_the_lock()

### Community 38 - "test_risk.py"
Cohesion: 0.31
Nodes (7): _price(), test_dusus(), test_har_ornekdisi_ve_aralik(), test_kisa_gecmis_aciklayici_hata(), test_rejim_dogru_yonde(), test_var_backtest_ileriye_bakmaz(), test_var_es_sirasi_ve_kapsama()

### Community 39 - "test_report_safety.py"
Cohesion: 0.47
Nodes (3): run(), test_existing_report_is_never_overwritten(), test_partial_run_is_labelled_and_data_is_fingerprinted()

### Community 40 - "rolling_tda_features"
Cohesion: 0.17
Nodes (11): base_features(), build_dataset(), forward_log_return(), rolling_tda_features(), TDAParams, _price(), test_features_do_not_change_when_future_changes(), test_forward_target_alignment() (+3 more)

### Community 41 - "numpy"
Cohesion: 0.35
Nodes (9): _entry(), _forecast(), test_ayni_tahmin_bir_kez_yazilir_ve_zincir_sagdir(), test_canli_kosullari(), test_gercek_seride_referans(), test_pit_ve_kapsam(), test_puanlama_vade_ve_bekleyen(), test_sembol_puanlama_ve_ozet() (+1 more)

### Community 42 - "search_local"
Cohesion: 0.23
Nodes (9): 2026-11-21 — "froto" arama hatası düzeltmesi, search_assets(), search_local(), test_exact_symbol_and_suffixless_symbol(), test_gold_is_ambiguous_and_types_are_distinct(), test_name_and_alias_match_with_turkish_input(), test_normalize_turkish_characters(), test_online_failure_does_not_break_local_search() (+1 more)

### Community 44 - "clean_fetched"
Cohesion: 0.21
Nodes (6): clean_fetched(), QualityReport, test_gercek_thyao_is_yatirim(), result(), test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

### Community 45 - "test_audit.py"
Cohesion: 0.16
Nodes (11): pair(), _price(), _run(), test_clean_prices_drops_and_reports_incomplete_bar(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts(), test_dm_detects_clearly_better_model_and_reports_details(), test_dm_equal_models_not_significant_on_average() (+3 more)

### Community 46 - "clean_prices"
Cohesion: 0.23
Nodes (8): adjusted_history_start(), clean_prices(), no_trade_days(), slice_dates(), _raw(), test_duplicates_missing_and_gaps_reported_not_filled(), test_price_basis_switch(), test_timezone_converted_to_exchange_local_date()

### Community 47 - "classify_moves"
Cohesion: 0.11
Nodes (11): AuditReport, _calendar(), calendar_check(), calendar_code(), classify_moves(), fix_ohlc(), grade(), robust_sigma() (+3 more)

### Community 48 - "pandas"
Cohesion: 0.41
Nodes (9): _frame(), test_bayat_fiyat_dizisi(), test_bist_takvimi_tatil_yer_tutucusu_ve_eksik_gun(), test_bolunme_ve_limit_siniflari(), test_geri_donen_sicrama_cikarilir_gercek_cokus_korunur(), test_ohlc_tutarsiz_alanlar_cikar_kapanis_kalir(), test_olcek_kirilmasi_oncesi_kesilir(), test_temizleme_hattinda_not_ve_rapor() (+1 more)

### Community 49 - "main"
Cohesion: 0.13
Nodes (10): main(), md_table(), write_new(), InsufficientDataError, _jsonable(), result_record(), test_final_forecast_uses_only_known_targets_and_records_everything(), script() (+2 more)

### Community 50 - "resolve"
Cohesion: 0.32
Nodes (10): resolve(), test_ambiguous_inputs_require_user_choice(), test_backward_compatible_search_local(), test_direct_symbol_does_not_blindly_append_is(), test_exact_froto_is_auto_selectable(), test_froto_variants_resolve_to_same_bist_asset(), test_misspelling_gives_suggestion_but_never_auto_selects(), test_same_symbol_on_different_exchanges_listed_with_exchange() (+2 more)

### Community 51 - "with_verification"
Cohesion: 0.33
Nodes (6): with_verification(), candidate(), test_direct_symbol_becomes_verified_after_provider_confirms(), test_incomplete_provider_answer_does_not_verify(), test_mismatching_exchange_stays_unverified(), test_online_result_is_verified_by_price_metadata()

### Community 52 - "test_real_data.py"
Cohesion: 0.20
Nodes (4): service(), test_gram_gold_derived(), test_online_search(), test_real_series()

### Community 53 - "Asset"
Cohesion: 0.29
Nodes (4): Asset, SearchOutcome, test_online_results_are_labelled_and_deduplicated(), fake_online()

### Community 55 - "_no_second_source_network"
Cohesion: 0.33
Nodes (3): _isolated_journal(), _no_second_source_network(), offline()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 324 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `catalog.py`, `test_regressions.py`, `data.py`, `views.py`, `Finansal Veri Analizi ve Tahmin Paneli`, `json`, `DataService`, `app.py`, `test_search_and_fetch.py`, `errors.py`, `confirm_forecast.py`, `YahooProvider`, `search_local`, `main`, `resolve`, `with_verification`, `test_real_data.py`, `SearchResponse`, `Resolution`?**
  _High betweenness centrality (0.073) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `get_portfolio()`) actually correct?**
  _`Asset` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1166429587482219 - nodes in this community are weakly interconnected._
- **Why does `Finansal Veri Analizi ve Tahmin Paneli` connect `Finansal Veri Analizi ve Tahmin Paneli` to `views.py`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `DataService` (e.g. with `get_cache_reader()` and `get_service()`) actually correct?**
  _`DataService` has 30 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_regressions.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05921325051759834 - nodes in this community are weakly interconnected._