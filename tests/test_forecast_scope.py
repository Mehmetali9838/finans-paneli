"""Panelin doğrulama iddiaları: kapsam dışı hiçbir tahmin 'doğrulandı' görünmez; kilit bozulmadı."""

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from finans_paneli.cleaning import PRICE_ADJUSTED, PRICE_RAW
from finans_paneli.ui import forecast_view as fv

ROOT = Path(__file__).resolve().parents[1]


def prices(jump=0.0):
    r = np.random.default_rng(0).normal(0, 0.01, 1600)
    r[1500] += jump
    return pd.Series(100 * np.exp(np.cumsum(r)), index=pd.bdate_range("2020-01-01", periods=1600))


@pytest.mark.parametrize("symbol,h,basis,label,warn", [
    ("ASELS.IS", 5, PRICE_ADJUSTED, "Doğrulandı", False),
    ("FROTO.IS", 5, PRICE_ADJUSTED, "Geliştirme varlığı", False),
    ("ASELS.IS", 20, PRICE_ADJUSTED, "Sınırda doğrulandı", True),
    ("ASELS.IS", 5, PRICE_RAW, "Kapsam dışı", True),
    ("GRAM_ALTIN", 5, PRICE_ADJUSTED, "Evren dışı", True),
    ("YOK.IS", 1, PRICE_ADJUSTED, "Evren dışı", True),
])
def test_scope_labels(symbol, h, basis, label, warn):
    s = fv.scope(symbol, h, basis, prices())
    assert (s.label, s.warn) == (label, warn)


def test_unadjusted_corporate_action_is_never_called_validated():
    assert fv.scope("ASELS.IS", 5, PRICE_ADJUSTED, prices(-2.38)).label == "Veri kalitesi sorunlu"


def test_demo_is_never_called_validated():
    assert fv.scope("ASELS.IS", 5, PRICE_ADJUSTED, prices(), demo=True).warn


def test_missing_report_is_never_called_validated(monkeypatch):
    monkeypatch.setattr(fv, "validation", lambda: None)
    assert fv.scope("ASELS.IS", 5, PRICE_ADJUSTED, prices()).label == "Doğrulanmadı"


def test_report_matches_locked_protocol():
    report = fv.validation()
    protocol = json.loads((ROOT / "config/protokol_olasiliksal_v1.json").read_text(encoding="utf-8"))
    assert report["kilit_commit"].startswith("0d814e6") and report["protokol"] == protocol["ad"]
    tested = set(report["ufuklar"]["5"]["varliklar"])
    assert tested <= set(protocol["dogrulama_varliklari"])
    assert not tested & set(fv.pr.coefficients()["varliklar"])


@pytest.mark.parametrize("path", ["src/finans_paneli/probabilistic.py", "config/protokol_olasiliksal_v1.json",
                                  "src/finans_paneli/model_data/olasiliksal_v1.json"])
def test_validated_model_has_not_changed_since_the_lock(path):
    git = subprocess.run(["git", "show", f"0d814e6:{path}"], cwd=ROOT, capture_output=True)
    if git.returncode:
        pytest.skip("git geçmişi yok (arşivden kurulum)")
    digest = lambda b: hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()  # noqa: E731
    assert digest(git.stdout) == digest((ROOT / path).read_bytes())
