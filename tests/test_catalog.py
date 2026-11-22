from finans_paneli.catalog import (ALTIN_ETF, ALTIN_TURETILMIS, ALTIN_VADELI, SOURCE_LOCAL,
                                   SOURCE_ONLINE, Asset, normalize, search_assets, search_local)


def test_normalize_turkish_characters():
    assert normalize("  Türk HAVA  Yolları ") == "turk hava yollari"
    assert normalize("İSTANBUL") == "istanbul"
    assert normalize("Ereğli") == "eregli"


def test_exact_symbol_and_suffixless_symbol():
    assert search_local("THYAO.IS")[0].symbol == "THYAO.IS"
    assert search_local("thyao")[0].symbol == "THYAO.IS"
    assert search_local("usdtry")[0].symbol == "USDTRY=X"


def test_name_and_alias_match_with_turkish_input():
    assert search_local("Türk Hava")[0].symbol == "THYAO.IS"
    assert search_local("bist 100")[0].symbol == "XU100.IS"
    assert search_local("ereğli")[0].symbol == "EREGL.IS"


def test_gold_is_ambiguous_and_types_are_distinct():
    res = search_local("altın")
    types = {a.instrument_type for a in res}
    assert {ALTIN_VADELI, ALTIN_ETF, ALTIN_TURETILMIS} <= types
    out = search_assets("altın", online=False)
    assert out.is_ambiguous and out.exact is None


def test_unknown_returns_empty_and_short_query_ignored():
    assert search_local("zzzqqq") == []
    assert search_local("a") == []


def test_online_results_are_labelled_and_deduplicated():
    def fake_online(q):
        return [Asset("THYAO.IS", "dup", "Hisse", "IST", "Türkiye", "TRY"),
                Asset("TKGBY", "Garanti ADR", "Hisse", "OQX", "ABD", "USD")]
    out = search_assets("garanti", online_search=fake_online)
    syms = [a.symbol for a in out.results]
    assert syms.count("THYAO.IS") <= 1
    assert "TKGBY" in syms
    sources = {a.symbol: a.source for a in out.results}
    assert sources["GARAN.IS"] == SOURCE_LOCAL and sources["TKGBY"] == SOURCE_ONLINE


def test_online_failure_does_not_break_local_search():
    def boom(q):
        raise ConnectionError("ağ yok")
    out = search_assets("garanti", online_search=boom)
    assert out.results[0].symbol == "GARAN.IS"
    assert "başarısız" in out.online_error
