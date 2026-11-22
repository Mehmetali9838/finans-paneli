import json

import pytest

from finans_paneli.catalog import Asset
from finans_paneli.catalog_store import (SEED_PATH, CatalogError, check_against_meta, load_catalog,
                                         parse_catalog, read_doc, save_catalog)


@pytest.fixture
def cat_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("FINANS_CATALOG_DIR", str(tmp_path))
    return tmp_path


def test_seed_catalog_has_source_version_and_no_membership_claim(cat_dir):
    info = load_catalog()
    assert info.origin == "proje içi tohum katalog"
    assert info.version and info.updated_at and info.source
    assert "TEMSİL ETMEZ" in info.membership_note
    syms = {a.symbol for a in info.assets}
    assert {"FROTO.IS", "THYAO.IS", "XU100.IS", "AAPL", "USDTRY=X", "GC=F"} <= syms
    assert sum(a.symbol.endswith(".IS") for a in info.assets) >= 60


def test_save_keeps_backup_and_corrupt_file_falls_back(cat_dir):
    doc = read_doc(SEED_PATH)
    doc["catalog_version"] = "test-1"
    save_catalog(doc)
    doc["catalog_version"] = "test-2"
    save_catalog(doc)
    assert load_catalog().version == "test-2"
    assert (cat_dir / "local_catalog.json.bak").exists()
    (cat_dir / "local_catalog.json").write_text("{bozuk", encoding="utf-8")
    info = load_catalog()
    assert info.version == "test-1" and info.origin == "önceki başarılı yerel sürüm"
    assert info.warnings


def test_invalid_catalog_is_refused_and_previous_kept(cat_dir):
    doc = read_doc(SEED_PATH)
    save_catalog(doc)
    bad = json.loads(json.dumps(doc))
    bad["assets"].append(dict(bad["assets"][0]))  # yinelenen sembol
    with pytest.raises(CatalogError):
        save_catalog(bad)
    assert load_catalog().version == doc["catalog_version"]
    with pytest.raises(CatalogError):
        parse_catalog({"assets": []})


def test_meta_mismatch_detected():
    a = Asset("FROTO.IS", "Ford Otosan", "Hisse", "Borsa İstanbul", "Türkiye", "TRY",
              provider_exchange="IST")
    assert check_against_meta(a, {"currency": "TRY", "exchangeName": "IST", "instrumentType": "EQUITY"}) == []
    issues = check_against_meta(a, {"currency": "USD", "exchangeName": "NMS", "instrumentType": "ETF"})
    assert len(issues) == 3


def test_change_is_detected_even_if_timestamp_does_not_move(cat_dir):
    import os

    doc = read_doc(SEED_PATH)
    doc["catalog_version"] = "surum-a"
    path = save_catalog(doc)
    before = path.stat()
    assert load_catalog().version == "surum-a"
    path.write_text(path.read_text(encoding="utf-8").replace("surum-a", "surum-b"), encoding="utf-8")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))  # aynı saat dilimine düşen yazım
    assert load_catalog().version == "surum-b"
