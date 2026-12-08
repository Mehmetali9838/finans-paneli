# Graph Report - veri analizi  (2026-12-08)

## Corpus Check
- 78 files · ~79,464 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 3, .toml 1, .bat 1)

## Summary
- 958 nodes · 2735 edges · 45 communities (36 shown, 9 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 241 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `16075202`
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
- probabilistic.py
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
- to_standard
- YahooProvider
- to_local_dates
- search_service.py
- catalog.py
- resolve
- test_real_data.py
- test_risk.py
- Asset
- _no_second_source_network
- clean_fetched

## God Nodes (most connected - your core abstractions)
1. `Asset` - 46 edges
2. `FetchResult` - 42 edges
3. `DataService` - 41 edges
4. `FinansError` - 35 edges
5. `resolve()` - 26 edges
6. `clean_prices()` - 26 edges
7. `rolling_tda_features()` - 24 edges
8. `PriceNetworkError` - 23 edges
9. `clean_fetched()` - 22 edges
10. `standardize()` - 20 edges

## Surprising Connections (you probably didn't know these)
- `Arayüz kuralları` --references--> `table()`  [INFERRED]
  README.md → src/finans_paneli/ui/components.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `new_close_available()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `is_incomplete_last_bar()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `clean_fetched()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `clean_prices()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py

## Import Cycles
- None detected.

## Communities (45 total, 9 thin omitted)

### Community 0 - "risk.py"
Cohesion: 0.11
Nodes (24): christoffersen(), Drawdown, drawdown(), fhs_var_es(), garch_fit(), GarchFit, har_forecast(), har_frame() (+16 more)

### Community 1 - "search_local"
Cohesion: 0.26
Nodes (8): 2026-11-21 — "froto" arama hatası düzeltmesi, search_assets(), search_local(), test_exact_symbol_and_suffixless_symbol(), test_gold_is_ambiguous_and_types_are_distinct(), test_name_and_alias_match_with_turkish_input(), test_online_failure_does_not_break_local_search(), test_unknown_returns_empty_and_short_query_ignored()

### Community 2 - "evaluation.py"
Cohesion: 0.05
Nodes (45): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, 2026-11-22 — Arayüz yeniden tasarımı, 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, Graphify kullanım kaydı, _blocks(), diebold_mariano(), EvalConfig, EvaluationResult (+37 more)

### Community 3 - "pathlib"
Cohesion: 0.17
Nodes (6): main(), step(), rss(), run(), test_existing_report_is_never_overwritten(), test_partial_run_is_labelled_and_data_is_fingerprinted()

### Community 4 - "test_regressions.py"
Cohesion: 0.06
Nodes (38): cache_dir(), _cache_files(), _legacy_cache_files(), load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode(), test_froto_with_search_timeout_selects_and_fetches_once(), test_search_timeout_with_partial_local_matches_shows_candidates_not_error() (+30 more)

### Community 5 - "data.py"
Cohesion: 0.13
Nodes (11): fetch(), AssetNotFoundError, CooldownActiveError, DataValidationError, EmptyDataError, FinansError, RateLimitedError, rows() (+3 more)

### Community 6 - "views.py"
Cohesion: 0.08
Nodes (50): describe_age(), brand(), bullets(), _cell(), demo_banner(), esc(), facts(), finding() (+42 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.06
Nodes (30): Algoritma, Doğrulama, Dürüst sınırlar, Geliştirme (yalnızca 2012–2022, 10 varlık), Kaynaklar ve ne kadar okundukları, Ne öngörüyor, ne öngörmüyor, Tahmin yöntemi: olasılıksal v1, Yeniden üretim ve güncelleme (+22 more)

### Community 8 - "probabilistic.py"
Cohesion: 0.15
Nodes (16): backtest(), Backtest, climatology(), coefficients(), forecast(), Forecast, forward(), hexp_variance() (+8 more)

### Community 9 - "cleaning.py"
Cohesion: 0.13
Nodes (9): adjusted_history_start(), _final_at(), is_incomplete_last_bar(), new_close_available(), no_trade_days(), slice_dates(), _utc(), _daily_close() (+1 more)

### Community 10 - "json"
Cohesion: 0.07
Nodes (38): rss_mb(), block_bootstrap(), evaluate(), git(), group_of(), locked_commit(), main(), score() (+30 more)

### Community 14 - "evaluate_assets.py"
Cohesion: 0.19
Nodes (8): check_prices(), check_search(), main(), fingerprint(), load_series(), main(), md_table(), write_new()

### Community 15 - "crosscheck.py"
Cohesion: 0.12
Nodes (14): apply_to_quality(), _cache_path(), check(), compare(), CrossCheck, CrossCheckError, download(), _http_get() (+6 more)

### Community 16 - "data.py"
Cohesion: 0.13
Nodes (8): FetchResult, standardize(), DemoProvider, DerivedProvider, gram_gold(), fake_yahoo(), fake_fetch(), fake_search()

### Community 17 - "DataService"
Cohesion: 0.17
Nodes (7): DataService, IsYatirimProvider, FakePriceProvider, _frame(), test_failed_fetch_not_repeated_within_ttl(), test_fresh_cache_avoids_network_and_cache_only_mode(), test_stale_cache_is_labelled_when_refresh_fails()

### Community 18 - "pytest"
Cohesion: 0.21
Nodes (11): frame(), test_calm_and_turbulent_markets_get_different_widths(), test_coverage_is_calibrated_on_iid_returns(), test_displayed_forecast_is_the_backtested_method(), test_future_changes_never_move_past_forecasts(), test_missing_ohlc_falls_back_to_returns(), test_open_stamped_series_ignores_later_intraday_range(), test_quantiles_are_ordered_and_prices_follow_returns() (+3 more)

### Community 19 - "charts.py"
Cohesion: 0.18
Nodes (17): acf_chart(), backtest_chart(), band_history(), _blue(), cumulative_error_chart(), drawdown_chart(), fan_chart(), forecast_ranges() (+9 more)

### Community 20 - "app.py"
Cohesion: 0.13
Nodes (15): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_cross(), get_forecast(), get_risk(), get_search() (+7 more)

### Community 21 - "audit.py"
Cohesion: 0.11
Nodes (11): AuditReport, _calendar(), calendar_check(), calendar_code(), classify_moves(), fix_ohlc(), grade(), robust_sigma() (+3 more)

### Community 23 - "develop_forecast.py"
Cohesion: 0.16
Nodes (13): aci(), evaluate(), load(), main(), pinball(), pooled_variance(), prepare(), quantiles() (+5 more)

### Community 24 - "test_search_and_fetch.py"
Cohesion: 0.16
Nodes (17): SearchUnavailableError, SymbolSearchService, cache_tmp(), Clock, FakeSearch, _provider_with(), test_classification_of_provider_errors(), test_empty_online_result_is_not_found() (+9 more)

### Community 25 - "numpy"
Cohesion: 0.31
Nodes (10): diagram_features(), _entropy(), persistence_diagrams(), takens_embedding(), window_cloud(), _lifetimes(), test_noisy_circle_has_one_dominant_loop(), test_sine_embedding_is_a_loop() (+2 more)

### Community 28 - "PriceNetworkError"
Cohesion: 0.20
Nodes (11): is_bist_share(), PriceNetworkError, _rows(), _series(), test_bedelsiz_ve_temettu_cikarimi_yuvarlama_gurultusu_olay_degil(), test_birincil_is_yatirim_yedek_yahoo(), down(), ydown() (+3 more)

### Community 29 - "test_crosscheck.py"
Cohesion: 0.19
Nodes (7): test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz(), test_eski_donem_gurultulu_guvenilir_yil_ve_not(), test_gercek_xu100_ikinci_kaynakla_uyumlu(), test_geride_kalan_veri_notu_sariya_ceker(), test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(), test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki(), _walk()

### Community 30 - "pandas"
Cohesion: 0.41
Nodes (9): _frame(), test_bayat_fiyat_dizisi(), test_bist_takvimi_tatil_yer_tutucusu_ve_eksik_gun(), test_bolunme_ve_limit_siniflari(), test_geri_donen_sicrama_cikarilir_gercek_cokus_korunur(), test_ohlc_tutarsiz_alanlar_cikar_kapanis_kalir(), test_olcek_kirilmasi_oncesi_kesilir(), test_temizleme_hattinda_not_ve_rapor() (+1 more)

### Community 31 - "analysis.py"
Cohesion: 0.18
Nodes (8): autocorrelation(), horizon_calendar(), log_returns(), moving_averages(), periods_per_year(), rolling_volatility(), stationarity_tests(), summary_stats()

### Community 33 - "test_adjusted_integrity.py"
Cohesion: 0.27
Nodes (9): clean_prices(), frame(), test_corrupt_history_is_excluded_and_reported(), test_healthy_adjustment_is_not_flagged(), test_raw_basis_keeps_history_but_still_reports(), _raw(), test_duplicates_missing_and_gaps_reported_not_filled(), test_price_basis_switch() (+1 more)

### Community 34 - "to_standard"
Cohesion: 0.22
Nodes (4): http_get(), _num(), stock_params(), to_standard()

### Community 35 - "YahooProvider"
Cohesion: 0.16
Nodes (5): call_with_deadline(), _configure(), _country(), validate_price_frame(), YahooProvider

### Community 37 - "search_service.py"
Cohesion: 0.15
Nodes (3): Match, Resolution, SearchResponse

### Community 38 - "catalog.py"
Cohesion: 0.21
Nodes (10): bare_symbol(), direct_symbol_candidates(), _fuzzy(), get_catalog(), __getattr__(), looks_like_symbol(), normalize(), _score() (+2 more)

### Community 39 - "resolve"
Cohesion: 0.35
Nodes (9): resolve(), test_ambiguous_inputs_require_user_choice(), test_backward_compatible_search_local(), test_direct_symbol_does_not_blindly_append_is(), test_exact_froto_is_auto_selectable(), test_froto_variants_resolve_to_same_bist_asset(), test_misspelling_gives_suggestion_but_never_auto_selects(), test_same_symbol_on_different_exchanges_listed_with_exchange() (+1 more)

### Community 40 - "test_real_data.py"
Cohesion: 0.20
Nodes (4): service(), test_gram_gold_derived(), test_online_search(), test_real_series()

### Community 41 - "test_risk.py"
Cohesion: 0.31
Nodes (7): _price(), test_dusus(), test_har_ornekdisi_ve_aralik(), test_kisa_gecmis_aciklayici_hata(), test_rejim_dogru_yonde(), test_var_backtest_ileriye_bakmaz(), test_var_es_sirasi_ve_kapsama()

### Community 42 - "Asset"
Cohesion: 0.18
Nodes (6): Klasör yapısı, Asset, SearchOutcome, DataProvider, test_online_results_are_labelled_and_deduplicated(), fake_online()

### Community 44 - "clean_fetched"
Cohesion: 0.21
Nodes (6): clean_fetched(), QualityReport, test_gercek_thyao_is_yatirim(), result(), test_holiday_placeholder_is_dropped_and_reported(), test_real_observations_are_kept()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 291 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `search_local`, `evaluation.py`, `YahooProvider`, `test_regressions.py`, `search_service.py`, `catalog.py`, `resolve`, `data.py`, `test_real_data.py`, `json`, `views.py`, `DataService`, `app.py`, `test_search_and_fetch.py`, `PriceNetworkError`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `select_asset()`) actually correct?**
  _`Asset` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `risk.py` be split into smaller, more focused modules?**
  _Cohesion score 0.112375533428165 - nodes in this community are weakly interconnected._
- **Why does `Finansal Veri Analizi ve Tahmin Paneli` connect `Finansal Veri Analizi ve Tahmin Paneli` to `Asset`?**
  _High betweenness centrality (0.061) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `FetchResult` (e.g. with `clean_fetched()` and `DataService`) actually correct?**
  _`FetchResult` has 17 INFERRED edges - model-reasoned connections that need verification._
- **Should `evaluation.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0502497796062298 - nodes in this community are weakly interconnected._