# Graph Report - veri analizi  (2026-12-09)

## Corpus Check
- 95 files · ~96,051 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 1197 nodes · 3491 edges · 51 communities (43 shown, 8 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 260 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0c8891f4`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- risk.py
- probabilistic.py
- score_entry
- json
- test_layout.py
- FetchResult
- streamlit
- Finansal Veri Analizi ve Tahmin Paneli
- components.py
- Forecast
- json
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- cleaning.py
- crosscheck.py
- numpy
- DataService
- finans_paneli/genc_pay.py
- charts.py
- app.py
- EmptyDataError
- forecast_view.py
- pandas
- test_search_and_fetch.py
- explain.py
- record
- errors.py
- test_crosscheck.py
- pytest
- tda.py
- fmt.py
- test_audit.py
- YahooProvider
- journal.py
- Asset
- no_trade_days
- test_adjusted_integrity.py
- evaluation.py
- catalog.py
- clean_fetched
- to_local_dates
- audit.py
- audit.py
- rolling_tda_features
- search_service.py
- evaluate_assets.py
- fmt.py

## God Nodes (most connected - your core abstractions)
1. `Asset` - 48 edges
2. `FetchResult` - 44 edges
3. `DataService` - 42 edges
4. `num()` - 41 edges
5. `FinansError` - 39 edges
6. `info_html()` - 34 edges
7. `risk_tab()` - 28 edges
8. `resolve()` - 27 edges
9. `clean_prices()` - 26 edges
10. `clean_fetched()` - 25 edges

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

## Communities (51 total, 8 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.12
Nodes (24): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+16 more)

### Community 1 - "probabilistic.py"
Cohesion: 0.20
Nodes (13): backtest(), Backtest, climatology(), coefficients(), forecast(), forward(), hexp_variance(), historical() (+5 more)

### Community 2 - "score_entry"
Cohesion: 0.22
Nodes (4): pit(), score_entry(), score_symbol(), pinball()

### Community 3 - "json"
Cohesion: 0.06
Nodes (33): block_bootstrap(), evaluate(), git(), group_of(), locked_commit(), main(), score(), pooled() (+25 more)

### Community 4 - "test_layout.py"
Cohesion: 0.06
Nodes (41): cache_dir(), _cache_files(), _legacy_cache_files(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_link_opens_asset_and_tab(), test_portfolio_tab_fetches_only_on_button() (+33 more)

### Community 5 - "FetchResult"
Cohesion: 0.12
Nodes (11): describe_age(), FetchResult, standardize(), DemoProvider, _daily_close(), DerivedProvider, gram_gold(), fake_fetch() (+3 more)

### Community 6 - "streamlit"
Cohesion: 0.14
Nodes (16): Arayüz kuralları, Hız ve gezinme, explainers(), facts(), keep(), kept(), model(), classic_forecast() (+8 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.06
Nodes (32): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Kısa geçmişli BIST payları (genc-pay-v1), Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1 (+24 more)

### Community 8 - "components.py"
Cohesion: 0.10
Nodes (22): brand(), cards(), _cell(), demo_banner(), esc(), headline(), hero(), inject_css() (+14 more)

### Community 9 - "Forecast"
Cohesion: 0.50
Nodes (5): make_entry(), Forecast, interval(), _price(), scenario()

### Community 10 - "json"
Cohesion: 0.12
Nodes (23): CatalogError, CatalogInfo, check_against_meta(), _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc() (+15 more)

### Community 14 - "cleaning.py"
Cohesion: 0.26
Nodes (5): _final_at(), is_incomplete_last_bar(), new_close_available(), _utc(), test_incomplete_last_bar_rule()

### Community 15 - "crosscheck.py"
Cohesion: 0.12
Nodes (14): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+6 more)

### Community 16 - "numpy"
Cohesion: 0.22
Nodes (12): train_rows(), base_features(), build_dataset(), forward_log_return(), test_final_forecast_uses_only_known_targets_and_records_everything(), _price(), test_features_do_not_change_when_future_changes(), test_forward_target_alignment() (+4 more)

### Community 17 - "DataService"
Cohesion: 0.13
Nodes (9): check_prices(), check_search(), main(), fetch(), DataService, load_cache(), CooldownActiveError, FinansError (+1 more)

### Community 18 - "finans_paneli/genc_pay.py"
Cohesion: 0.11
Nodes (8): applies(), forecast(), frozen(), month_of(), pool_quantiles(), table(), message(), min_history()

### Community 19 - "charts.py"
Cohesion: 0.16
Nodes (20): acf_chart(), backtest_chart(), band_history(), _blue(), contribution_chart(), correlation_heatmap(), cumulative_error_chart(), drawdown_chart() (+12 more)

### Community 20 - "app.py"
Cohesion: 0.10
Nodes (18): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_cross(), get_forecast(), get_portfolio(), get_risk() (+10 more)

### Community 21 - "EmptyDataError"
Cohesion: 0.17
Nodes (10): AssetNotFoundError, DataValidationError, EmptyDataError, http_get(), IsYatirimProvider, _num(), rows(), stock_params() (+2 more)

### Community 22 - "forecast_view.py"
Cohesion: 0.19
Nodes (21): bullets(), finding(), note(), table(), day(), localize_dates(), pct(), stamp() (+13 more)

### Community 23 - "pandas"
Cohesion: 0.05
Nodes (50): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+42 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.11
Nodes (24): RateLimitedError, SearchUnavailableError, SymbolSearchService, fake_yahoo(), fake_search(), cache_tmp(), Clock, FakePriceProvider (+16 more)

### Community 25 - "explain.py"
Cohesion: 0.13
Nodes (31): info_html(), acf(), annual_vol(), correlation(), coverage(), data_state(), diversification(), drawdown() (+23 more)

### Community 27 - "record"
Cohesion: 0.38
Nodes (4): recent_jumps(), record(), Scope, scope()

### Community 28 - "errors.py"
Cohesion: 0.27
Nodes (9): PriceNetworkError, _rows(), _series(), test_bedelsiz_ve_temettu_cikarimi_yuvarlama_gurultusu_olay_degil(), test_birincil_is_yatirim_yedek_yahoo(), down(), ydown(), _yahoo_result() (+1 more)

### Community 29 - "test_crosscheck.py"
Cohesion: 0.19
Nodes (7): test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk()

### Community 30 - "pytest"
Cohesion: 0.05
Nodes (43): _isolated_journal(), _no_second_source_network(), offline(), _fc(), test_info_is_escaped_and_state_reads_direction(), test_interval_example_uses_displayed_numbers(), test_applies(), test_coverage_on_synthetic_young_stocks() (+35 more)

### Community 31 - "tda.py"
Cohesion: 0.26
Nodes (10): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_noisy_circle_has_one_dominant_loop(), test_sine_embedding_is_a_loop() (+2 more)

### Community 33 - "test_audit.py"
Cohesion: 0.13
Nodes (13): diebold_mariano(), plan_origins(), pair(), _price(), _run(), test_clean_prices_drops_and_reports_incomplete_bar(), test_dev_metrics_and_interval_calibration_independent_of_test_period(), test_dev_targets_end_before_test_starts() (+5 more)

### Community 35 - "YahooProvider"
Cohesion: 0.11
Nodes (7): call_with_deadline(), _chain_text(), classify(), _configure(), _country(), validate_price_frame(), YahooProvider

### Community 36 - "journal.py"
Cohesion: 0.13
Nodes (13): _append(), binom_two_sided(), _canon(), entry_id(), journal_dir(), live_reason(), _read(), record() (+5 more)

### Community 37 - "Asset"
Cohesion: 0.18
Nodes (7): Klasör yapısı, Asset, is_bist_share(), DataProvider, test_bist_pay_ayrimi(), script(), load()

### Community 38 - "no_trade_days"
Cohesion: 0.23
Nodes (8): adjusted_history_start(), clean_prices(), no_trade_days(), slice_dates(), _raw(), test_duplicates_missing_and_gaps_reported_not_filled(), test_price_basis_switch(), test_timezone_converted_to_exchange_local_date()

### Community 39 - "test_adjusted_integrity.py"
Cohesion: 0.43
Nodes (4): frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports()

### Community 40 - "evaluation.py"
Cohesion: 0.14
Nodes (13): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, _blocks(), EvalConfig, EvaluationResult, InsufficientDataError, _jsonable(), _metrics(), result_record() (+5 more)

### Community 42 - "catalog.py"
Cohesion: 0.06
Nodes (35): 2026-11-21 — "froto" arama hatası düzeltmesi, bare_symbol(), direct_symbol_candidates(), _fuzzy(), get_catalog(), __getattr__(), looks_like_symbol(), normalize() (+27 more)

### Community 44 - "clean_fetched"
Cohesion: 0.21
Nodes (5): clean_fetched(), QualityReport, test_gercek_thyao_is_yatirim(), test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

### Community 47 - "audit.py"
Cohesion: 0.20
Nodes (5): classify_moves(), robust_sigma(), _runs(), scale_break_start(), stale_runs()

### Community 48 - "audit.py"
Cohesion: 0.22
Nodes (6): AuditReport, _calendar(), calendar_check(), calendar_code(), fix_ohlc(), grade()

### Community 52 - "rolling_tda_features"
Cohesion: 0.20
Nodes (6): 2026-11-22 — Arayüz yeniden tasarımı, 2026-11-22 — Veri düzeltmeleri ve olasılıksal tahmin, 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, Graphify kullanım kaydı, rolling_tda_features(), TDAParams

### Community 53 - "search_service.py"
Cohesion: 0.13
Nodes (3): Match, SearchResponse, _TTLCache

### Community 54 - "evaluate_assets.py"
Cohesion: 0.25
Nodes (5): fingerprint(), load_series(), main(), md_table(), write_new()

### Community 56 - "fmt.py"
Cohesion: 0.29
Nodes (6): _cov_days(), inputs(), _plot(), _plot_raw(), results(), stable_colors()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 362 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `YahooProvider`, `test_layout.py`, `FetchResult`, `streamlit`, `catalog.py`, `json`, `DataService`, `app.py`, `search_service.py`, `test_search_and_fetch.py`, `errors.py`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `get_portfolio()`) actually correct?**
  _`Asset` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1166429587482219 - nodes in this community are weakly interconnected._
- **Why does `Finansal Veri Analizi ve Tahmin Paneli` connect `Finansal Veri Analizi ve Tahmin Paneli` to `Asset`, `streamlit`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.056051587301587304 - nodes in this community are weakly interconnected._
- **Why does `FinansError` connect `DataService` to `json`, `YahooProvider`, `FetchResult`, `crosscheck.py`, `app.py`, `EmptyDataError`, `evaluate_assets.py`, `search_service.py`, `test_search_and_fetch.py`, `errors.py`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._