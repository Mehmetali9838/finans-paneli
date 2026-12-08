"""Ortak test ayarları."""

import pytest


@pytest.fixture(autouse=True)
def _no_second_source_network(request, monkeypatch):
    """Çapraz kontrolün ikinci kaynağı (İş Yatırım) yalnız ``network`` işaretli testlerde ağa çıkar."""
    if request.node.get_closest_marker("network"):
        return
    from finans_paneli import crosscheck

    def offline(url, params):
        raise crosscheck.CrossCheckError("testte ağ kapalı")

    monkeypatch.setattr(crosscheck, "_http_get", offline)
