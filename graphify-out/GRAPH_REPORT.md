# Graph Report - veri analizi  (2026-11-22)

## Corpus Check
- 51 files · ~45,408 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .toml 1, .bat 1)

## Summary
- 591 nodes · 1693 edges · 18 communities (14 shown, 4 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 199 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- _TTLCache
- Asset
- numpy
- pandas
- test_regressions.py
- FinansError
- views.py
- Finansal Veri Analizi ve Tahmin Paneli
- SearchUnavailableError
- test_search_and_fetch.py
- catalog_store.py
- finans-paneli
- CLAUDE.md
- Sabit değerlendirme: standart-2026-11-21
- check_network.py
- app.py
- data.py
- DataService

## God Nodes (most connected - your core abstractions)
1. `Asset` - 40 edges
2. `DataService` - 35 edges
3. `FetchResult` - 35 edges
4. `FinansError` - 31 edges
5. `resolve()` - 25 edges
6. `rolling_tda_features()` - 23 edges
7. `forecast()` - 19 edges
8. `test_results()` - 18 edges
9. `topology()` - 18 edges
10. `main()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Arayüz kuralları` --references--> `table()`  [INFERRED]
  README.md → src/finans_paneli/ui/components.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `new_close_available()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `is_incomplete_last_bar()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-21 — Tahmin hattı bilimsel/teknik denetimi` --references--> `clean_prices()`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/cleaning.py
- `2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi` --references--> `DataService`  [INFERRED]
  GRAPHIFY_LOG.md → src/finans_paneli/data.py

## Import Cycles
- None detected.

## Communities (18 total, 4 thin omitted)

### Community 1 - "Asset"
Cohesion: 0.05
Nodes (38): 2026-11-21 — "froto" arama hatası düzeltmesi, Asset, bare_symbol(), direct_symbol_candidates(), _fuzzy(), get_catalog(), __getattr__(), looks_like_symbol() (+30 more)

### Community 2 - "numpy"
Cohesion: 0.05
Nodes (54): 2026-11-21 — Tahmin hattı bilimsel/teknik denetimi, 2026-11-22 — Arayüz yeniden tasarımı, Graphify kullanım kaydı, load_series(), main(), md_table(), _blocks(), diebold_mariano() (+46 more)

### Community 3 - "pandas"
Cohesion: 0.07
Nodes (23): autocorrelation(), horizon_calendar(), log_returns(), moving_averages(), periods_per_year(), rolling_volatility(), stationarity_tests(), summary_stats() (+15 more)

### Community 4 - "test_regressions.py"
Cohesion: 0.06
Nodes (38): 2026-11-22 — Önbellek çakışması ve yarım gün düzeltmesi, clean_fetched(), cache_dir(), _cache_files(), _legacy_cache_files(), load_cache(), save_cache(), test_app_runs_full_pipeline_in_demo_mode() (+30 more)

### Community 5 - "FinansError"
Cohesion: 0.10
Nodes (14): AssetNotFoundError, DataValidationError, EmptyDataError, FinansError, PriceNetworkError, RateLimitedError, call_with_deadline(), _chain_text() (+6 more)

### Community 6 - "views.py"
Cohesion: 0.08
Nodes (46): acf_chart(), backtest_chart(), cumulative_error_chart(), forecast_ranges(), histogram(), _layout(), line_chart(), persistence_diagram() (+38 more)

### Community 7 - "Finansal Veri Analizi ve Tahmin Paneli"
Cohesion: 0.09
Nodes (18): Altın: enstrüman türleri ayrı tutulur, Arayüz kuralları, Bellek ve hesap sınırları, Bilinen sınırlamalar / sonraki adımlar, Finansal Veri Analizi ve Tahmin Paneli, Fiyat türü, Graphify kullanımı (kod bilgi grafiği), Hata giderme (+10 more)

### Community 8 - "SearchUnavailableError"
Cohesion: 0.40
Nodes (3): SearchUnavailableError, fake_yahoo(), fake_search()

### Community 9 - "test_search_and_fetch.py"
Cohesion: 0.15
Nodes (16): SymbolSearchService, cache_tmp(), Clock, FakeSearch, _provider_with(), test_corrupt_data_rejected(), test_empty_online_result_is_not_found(), test_failed_search_is_not_repeated_within_ttl_but_retry_works() (+8 more)

### Community 10 - "catalog_store.py"
Cohesion: 0.15
Nodes (17): CatalogError, CatalogInfo, check_against_meta(), _info(), _load_cached(), load_catalog(), parse_catalog(), read_doc() (+9 more)

### Community 14 - "check_network.py"
Cohesion: 0.20
Nodes (6): check_prices(), check_search(), main(), main(), step(), rss()

### Community 15 - "app.py"
Cohesion: 0.15
Nodes (12): bounded_put(), cached_tda(), do_fetch(), get_cache_reader(), get_search(), get_service(), get_tda(), home() (+4 more)

### Community 16 - "data.py"
Cohesion: 0.17
Nodes (6): FetchResult, standardize(), DemoProvider, DerivedProvider, gram_gold(), fake_fetch()

### Community 17 - "DataService"
Cohesion: 0.20
Nodes (8): DataService, CooldownActiveError, FakePriceProvider, _frame(), test_failed_fetch_not_repeated_within_ttl(), test_fresh_cache_avoids_network_and_cache_only_mode(), test_price_service_works_while_search_is_down(), test_stale_cache_is_labelled_when_refresh_fails()

## Knowledge Gaps
- **1 isolated node(s):** `finans-paneli`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 172 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Asset` connect `Asset` to `test_regressions.py`, `FinansError`, `views.py`, `Finansal Veri Analizi ve Tahmin Paneli`, `test_search_and_fetch.py`, `catalog_store.py`, `app.py`, `data.py`, `DataService`?**
  _High betweenness centrality (0.109) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `Asset` (e.g. with `do_fetch()` and `select_asset()`) actually correct?**
  _`Asset` has 15 INFERRED edges - model-reasoned connections that need verification._
- **What connects `finans-paneli` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Asset` be split into smaller, more focused modules?**
  _Cohesion score 0.05228070175438596 - nodes in this community are weakly interconnected._
- **Why does `FetchResult` connect `data.py` to `pandas`, `test_regressions.py`, `FinansError`, `views.py`, `Finansal Veri Analizi ve Tahmin Paneli`, `SearchUnavailableError`, `DataService`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._
- **Are the 24 inferred relationships involving `DataService` (e.g. with `get_cache_reader()` and `get_service()`) actually correct?**
  _`DataService` has 24 INFERRED edges - model-reasoned connections that need verification._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.05235103750237959 - nodes in this community are weakly interconnected._