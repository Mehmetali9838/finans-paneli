"""Değerlendirme betiği hiçbir mevcut raporun üzerine yazmaz."""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from finans_paneli.catalog import Asset
from finans_paneli.evaluation import InsufficientDataError
from finans_paneli.providers.base import FetchResult, standardize

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "evaluate_assets.py"


@pytest.fixture
def script(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("evaluate_assets_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    idx = pd.bdate_range("2016-01-01", periods=120)
    close = 100 + np.arange(120.0)
    frame = standardize(pd.DataFrame({"close": close, "adj_close": close}, index=idx))
    res = FetchResult(frame, "yahoo", "sahte", "X", FetchResult.now())

    def load(ds, symbol):
        df = frame.assign(price=close)
        report = type("R", (), {"incomplete_last_dropped": "", "price_basis": "adj_close"})()
        return Asset(symbol, symbol, "Hisse", "-", "-", "TRY"), res, df, report

    def stop(*args, **kwargs):
        raise InsufficientDataError("test")

    monkeypatch.setattr(module, "load_series", load)
    monkeypatch.setattr(module, "walk_forward", stop)
    return module


def run(module, monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["evaluate_assets", *args])
    module.main()


def test_existing_report_is_never_overwritten(script, tmp_path, monkeypatch):
    name = json.loads(script.CONFIG.read_text(encoding="utf-8"))["ad"]
    folder = tmp_path / "reports"
    folder.mkdir()
    for ext in ("json", "md"):
        (folder / f"degerlendirme_{name}.{ext}").write_text("ESKI", encoding="utf-8")
    for _ in range(3):  # aynı saniyede art arda
        run(script, monkeypatch, "--assets", "FROTO.IS", "--horizons", "5")
    for ext in ("json", "md"):
        assert (folder / f"degerlendirme_{name}.{ext}").read_text(encoding="utf-8") == "ESKI"
        assert len(list(folder.glob(f"*.{ext}"))) == 4


def test_partial_run_is_labelled_and_data_is_fingerprinted(script, tmp_path, monkeypatch):
    run(script, monkeypatch, "--assets", "FROTO.IS", "--horizons", "5")
    path = next((tmp_path / "reports").glob("*.json"))
    assert "kismi" in path.name
    record = json.loads(path.read_text(encoding="utf-8"))["kayitlar"][0]
    assert len(record["veri"]["veri_sha256"]) == 64
