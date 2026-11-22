"""Doğrudan girilen sembolün doğrulama durumu."""

import pytest

from finans_paneli.catalog import SOURCE_ONLINE, SOURCE_USER, Asset, resolve
from finans_paneli.catalog_store import with_verification

US = {"currency": "USD", "exchangeName": "NYQ", "fullExchangeName": "NYSE", "instrumentType": "EQUITY",
      "longName": "ABCD Corp"}


def candidate(symbol, query="ABCD"):
    return next(m.asset for m in resolve(query).direct if m.asset.symbol == symbol)


def test_direct_symbol_becomes_verified_after_provider_confirms():
    asset, issues = with_verification(candidate("ABCD"), US, "2026-11-22T10:00:00+00:00")
    assert issues == [] and asset.verified and asset.source == SOURCE_USER
    assert asset.verified_at.startswith("2026-11-22")
    assert "doğrulanmamış" not in " ".join([asset.name, asset.exchange, asset.country, asset.verification_text])
    assert asset.name == "ABCD Corp" and asset.instrument_type == "Hisse" and asset.exchange == "NYSE"


def test_mismatching_exchange_stays_unverified():
    asset, issues = with_verification(candidate("ABCD.IS"), US)
    assert issues and not asset.verified and "doğrulanmamış" in asset.verification_text


@pytest.mark.parametrize("missing", ["currency", "exchangeName", "instrumentType"])
def test_incomplete_provider_answer_does_not_verify(missing):
    asset, _ = with_verification(candidate("ABCD"), {k: v for k, v in US.items() if k != missing})
    assert not asset.verified and "doğrulanmamış" in asset.verification_text


def test_online_result_is_verified_by_price_metadata():
    found = Asset("ABCD", "ABCD", "Hisse", "NYQ", "ABD", "bilinmiyor", provider_exchange="NYQ",
                  source=SOURCE_ONLINE)
    asset, _ = with_verification(found, US)
    assert asset.verified and asset.currency == "USD" and asset.source == SOURCE_ONLINE
