import pytest

from finans_paneli.catalog import (KIND_DIRECT, KIND_FUZZY, SOURCE_USER, normalize, resolve,
                                   search_local)


@pytest.mark.parametrize("q", ["froto", "FROTO", "FROTO.IS", "  froto.is ", "Ford Otosan",
                               "ford otosan", "FORD OTOSAN", "Ford Otomotiv Sanayi", "otosan"])
def test_froto_variants_resolve_to_same_bist_asset(q):
    r = resolve(q)
    assert r.matches[0].asset.symbol == "FROTO.IS"
    a = r.matches[0].asset
    assert a.exchange == "Borsa İstanbul" and a.currency == "TRY" and a.instrument_type == "Hisse"


@pytest.mark.parametrize("q", ["froto", "FROTO", "FROTO.IS", "Ford Otosan"])
def test_exact_froto_is_auto_selectable(q):
    assert resolve(q).auto_selectable.symbol == "FROTO.IS"


def test_turkish_characters_and_case():
    assert resolve("İŞ BANKASI").auto_selectable.symbol == "ISCTR.IS"
    assert resolve("ereğli").auto_selectable.symbol == "EREGL.IS"
    assert normalize("  Türk  HAVA ") == "turk hava"


@pytest.mark.parametrize("q", ["zzzq", "QWERTY", "NOTREAL.IS", "bilinmeyen şirket adı"])
def test_unknown_symbol_is_never_mapped_to_existing_asset(q):
    r = resolve(q)
    assert r.matches == [] and r.auto_selectable is None
    catalog_syms = {m.asset.symbol for m in resolve("a").matches} | {"FROTO.IS", "THYAO.IS"}
    for m in r.direct:
        assert m.asset.source == SOURCE_USER and m.kind == KIND_DIRECT
        assert m.asset.currency == "bilinmiyor"           # bilinmeyen alan uydurulmaz
        assert m.asset.symbol not in catalog_syms
        assert "doğrulanmamış" in m.asset.verification_text


def test_direct_symbol_does_not_blindly_append_is():
    r = resolve("XYZ.L")
    assert [m.asset.symbol for m in r.direct] == ["XYZ.L"]      # son ekli girdiye .IS eklenmez
    r2 = resolve("ABCD")
    syms = [m.asset.symbol for m in r2.direct]
    assert syms == ["ABCD.IS", "ABCD"]                          # .IS ayrı aday ve önce gelir (BIST payı)
    assert "eksiz" in r2.direct[1].asset.name                   # eksiz aday ne olduğunu söyler
    assert r2.auto_selectable is None                           # kullanıcı seçmeli


@pytest.mark.parametrize("q,expected", [("sap", {"SAP", "SAP.DE"}),
                                        ("ford", {"F", "FROTO.IS"}),
                                        ("altın", {"GC=F", "GLD", "GRAM_ALTIN"})])
def test_ambiguous_inputs_require_user_choice(q, expected):
    r = resolve(q)
    assert r.auto_selectable is None and r.needs_choice
    assert expected <= {m.asset.symbol for m in r.matches}


def test_same_symbol_on_different_exchanges_listed_with_exchange():
    r = resolve("sap")
    ex = {m.asset.symbol: m.asset.exchange for m in r.matches}
    assert ex["SAP"] != ex["SAP.DE"]


def test_misspelling_gives_suggestion_but_never_auto_selects():
    r = resolve("frotto")
    assert r.auto_selectable is None
    assert r.matches == []                                         # aday listesine girmez
    assert [m.asset.symbol for m in r.suggestions] == ["FROTO.IS"]
    assert all(m.kind == KIND_FUZZY for m in r.suggestions)


def test_backward_compatible_search_local():
    assert search_local("froto")[0].symbol == "FROTO.IS"
    assert search_local("a") == []
