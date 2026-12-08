# Graph Report - veri analizi  (2026-12-08)

## Corpus Check
- 84 files · ~85,653 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 1061 nodes · 3054 edges · 50 communities (39 shown, 11 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 249 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `379ae189`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- Asset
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
- errors.py
- crosscheck.py
- data.py
- DataService
- pytest
- charts.py
- app.py
- grade
- pandas
- test_search_and_fetch.py
- numpy
- PriceNetworkError
- test_crosscheck.py
- pytest
- analysis.py
- search_service.py
- test_adjusted_integrity.py
- confirm_forecast.py
- YahooProvider
- data.py
- test_forecast_scope.py
- test_risk.py
- test_report_safety.py
- rolling_tda_features
- numpy
- DataProvider
- clean_fetched
- test_audit.py
- clean_prices
- classify_moves
- train_rows
- fake_yahoo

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

## Communities (50 total, 11 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.11
Nodes (24): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+16 more)

### Community 1 - "Asset"
Cohesion: 0.05
Nodes (39): 2026-11-21 — "froto" arama hatası düzeltmesi, Asset, bare_symbol(), direct_symbol_candidates(), _fuzzy(), looks_like_symbol(), Match, normalize() (+31 more)

### Community 2 - "evaluation.py"
Cohesion: 0.17
Nodes (12): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, _blocks(), EvaluationResult, InsufficientDataError, _jsonable(), _metrics(), result_record(), walk_forward() (+4 more)

### Community 3 - "pathlib"
Cohesion: 0.33
Nodes (3): main(), step(), rss()

### Community 4 - "test_regressions.py"
Cohesion: 0.08
Nodes (32): load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_portfolio_tab_fetches_only_on_button(), test_search_timeout_with_partial_local_matches_shows_candidates_not_error(), test_tda_and_model_only_on_buttons_and_not_repeated(), test_every_table_cell_has_a_label_for_narrow_screens() (+24 more)

### Community 5 - "data.py"
Cohesion: 0.17
Nodes (10): DataValidationError, EmptyDataError, http_get(), IsYatirimProvider, _num(), rows(), stock_params(), to_standard() (+2 more)

### Community 6 - "views.py"
Cohesion: 0.07
Nodes (56): describe_age(), brand(), bullets(), _cell(), demo_banner(), esc(), facts(), finding() (+48 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.06
Nodes (32): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1, Yeniden üretim ve güncelleme (+24 more)

### Community 8 - "journal.py"
Cohesion: 0.06
Nodes (33): _append(), binom_two_sided(), _canon(), entry_id(), journal_dir(), live_reason(), make_entry(), pit() (+25 more)

### Community 9 - "cleaning.py"
Cohesion: 0.19
Nodes (4): _final_at(), is_incomplete_last_bar(), _utc(), _daily_close()

### Community 10 - "json"
Cohesion: 0.12
Nodes (23): CatalogError, CatalogInfo, check_against_meta(), _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc() (+15 more)

### Community 14 - "errors.py"
Cohesion: 0.14
Nodes (8): check_prices(), check_search(), main(), fingerprint(), main(), md_table(), write_new(), AssetNotFoundError

### Community 15 - "crosscheck.py"
Cohesion: 0.12
Nodes (14): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+6 more)

### Community 16 - "data.py"
Cohesion: 0.19
Nodes (8): FetchResult, standardize(), DemoProvider, DerivedProvider, gram_gold(), fake_fetch(), result(), script()

### Community 17 - "DataService"
Cohesion: 0.15
Nodes (8): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, load_series(), main(), new_close_available(), DataService, CooldownActiveError, FinansError, test_failed_fetch_not_repeated_within_ttl()

### Community 18 - "pytest"
Cohesion: 0.25
Nodes (10): frame(), test_calm_and_turbulent_markets_get_different_widths(), test_coverage_is_calibrated_on_iid_returns(), test_displayed_forecast_is_the_backtested_method(), test_future_changes_never_move_past_forecasts(), test_missing_ohlc_falls_back_to_returns(), test_open_stamped_series_ignores_later_intraday_range(), test_quantiles_are_ordered_and_prices_follow_returns() (+2 more)

### Community 19 - "charts.py"
Cohesion: 0.16
Nodes (20): acf_chart(), backtest_chart(), band_history(), _blue(), contribution_chart(), correlation_heatmap(), cumulative_error_chart(), drawdown_chart() (+12 more)

### Community 20 - "app.py"
Cohesion: 0.10
Nodes (19): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_cross(), get_forecast(), get_portfolio(), get_risk() (+11 more)

### Community 23 - "pandas"
Cohesion: 0.08
Nodes (35): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+27 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.13
Nodes (22): RateLimitedError, SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakePriceProvider, FakeSearch, _frame() (+14 more)

### Community 25 - "numpy"
Cohesion: 0.26
Nodes (10): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_noisy_circle_has_one_dominant_loop(), test_sine_embedding_is_a_loop() (+2 more)

### Community 28 - "PriceNetworkError"
Cohesion: 0.10
Nodes (17): PriceNetworkError, _isolated_journal(), _no_second_source_network(), offline(), _rows(), _series(), test_bedelsiz_ve_temettu_cikarimi_yuvarlama_gurultusu_olay_degil(), test_birincil_is_yatirim_yedek_yahoo() (+9 more)

### Community 29 - "test_crosscheck.py"
Cohesion: 0.19
Nodes (7): test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk()

### Community 30 - "pytest"
Cohesion: 0.31
Nodes (9): _prices(), test_hizalama_yalniz_ortak_gunler(), test_kur_cevrimi(), test_portfoy_degeri_gunluk_yeniden_dengeleme(), test_risk_katkisi_ozdeslikleri(), test_stres_gunlerinde_korelasyon_yukselir(), test_tam_korelasyonda_cesitlendirme_yok(), test_ucdan_uca_analiz() (+1 more)

### Community 31 - "analysis.py"
Cohesion: 0.27
Nodes (6): autocorrelation(), log_returns(), moving_averages(), rolling_volatility(), stationarity_tests(), summary_stats()

### Community 33 - "test_adjusted_integrity.py"
Cohesion: 0.43
Nodes (4): frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports()

### Community 34 - "confirm_forecast.py"
Cohesion: 0.19
Nodes (11): block_bootstrap(), evaluate(), fetch(), git(), group_of(), locked_commit(), main(), score() (+3 more)

### Community 35 - "YahooProvider"
Cohesion: 0.12
Nodes (6): call_with_deadline(), _chain_text(), classify(), _configure(), _country(), YahooProvider

### Community 36 - "data.py"
Cohesion: 0.33
Nodes (3): cache_dir(), _cache_files(), _legacy_cache_files()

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
Cohesion: 0.14
Nodes (14): 2026-11-22 — Arayüz yeniden tasarımı, Graphify kullanım kaydı, EvalConfig, base_features(), build_dataset(), forward_log_return(), rolling_tda_features(), TDAParams (+6 more)

### Community 41 - "numpy"
Cohesion: 0.35
Nodes (9): _entry(), _forecast(), test_ayni_tahmin_bir_kez_yazilir_ve_zincir_sagdir(), test_canli_kosullari(), test_gercek_seride_referans(), test_pit_ve_kapsam(), test_puanlama_vade_ve_bekleyen(), test_sembol_puanlama_ve_ozet() (+1 more)

### Community 44 - "clean_fetched"
Cohesion: 0.27
Nodes (4): clean_fetched(), QualityReport, test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

### Community 45 - "test_audit.py"
Cohesion: 0.13
Nodes (13): diebold_mariano(), pair(), _price(), _run(), test_clean_prices_drops_and_reports_incomplete_bar(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts(), test_dm_detects_clearly_better_model_and_reports_details() (+5 more)

### Community 46 - "clean_prices"
Cohesion: 0.16
Nodes (9): adjusted_history_start(), clean_prices(), no_trade_days(), slice_dates(), to_local_dates(), _raw(), test_duplicates_missing_and_gaps_reported_not_filled(), test_price_basis_switch() (+1 more)

### Community 47 - "classify_moves"
Cohesion: 0.13
Nodes (9): _calendar(), calendar_check(), calendar_code(), classify_moves(), fix_ohlc(), robust_sigma(), _runs(), scale_break_start() (+1 more)

### Community 49 - "train_rows"
Cohesion: 0.33
Nodes (4): plan_origins(), train_rows(), test_final_forecast_uses_only_known_targets_and_records_everything(), test_plan_origins_holdout_separated_and_purged()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 322 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `search_service.py`, `confirm_forecast.py`, `YahooProvider`, `data.py`, `test_regressions.py`, `views.py`, `cleaning.py`, `json`, `DataProvider`, `data.py`, `DataService`, `app.py`, `test_search_and_fetch.py`, `PriceNetworkError`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `get_portfolio()`) actually correct?**
  _`Asset` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.112375533428165 - nodes in this community are weakly interconnected._
- **Why does `FetchResult` connect `data.py` to `YahooProvider`, `test_regressions.py`, `data.py`, `data.py`, `views.py`, `cleaning.py`, `DataProvider`, `clean_fetched`, `DataService`, `fake_yahoo`, `test_search_and_fetch.py`, `PriceNetworkError`?**
  _High betweenness centrality (0.045) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `DataService` (e.g. with `get_cache_reader()` and `get_service()`) actually correct?**
  _`DataService` has 30 INFERRED edges - model-reasoned connections that need verification._
- **Should `Asset` be split into smaller, more focused modules?**
  _Cohesion score 0.05109218807848945 - nodes in this community are weakly interconnected._