"""Ortak test ayarları."""

import pytest


@pytest.fixture(autouse=True)
def _isolated_journal(tmp_path_factory, monkeypatch):
    """Canlı tahmin günlüğü testlerde her zaman geçici dizine yazar (gerçek günlüğe asla)."""
    monkeypatch.setenv("FINANS_JOURNAL_DIR", str(tmp_path_factory.mktemp("gunluk")))


@pytest.fixture(autouse=True)
def _no_second_source_network(request, monkeypatch):
    """İş Yatırım (BIST payı birincil kaynağı ve çapraz kontrol) yalnız ``network`` işaretli testlerde
    ağa çıkar; diğer testlerde bağlantı hatası verir, böylece panel Yahoo'ya (test sahtesine) döner."""
    if request.node.get_closest_marker("network"):
        return
    from finans_paneli.errors import PriceNetworkError
    from finans_paneli.providers import isyatirim

    def offline(url, params):
        raise PriceNetworkError("testte ağ kapalı")

    monkeypatch.setattr(isyatirim, "http_get", offline)
