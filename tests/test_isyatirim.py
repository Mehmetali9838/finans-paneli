"""İş Yatırım birincil kaynağı: sermaye işlemi çıkarımı ve Yahoo'ya geri dönüş."""

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from finans_paneli.catalog import ENDEKS, HISSE, Asset
from finans_paneli.cleaning import clean_fetched
from finans_paneli.data import DataService, is_bist_share
from finans_paneli.errors import PriceNetworkError
from finans_paneli.providers import isyatirim as isy
from finans_paneli.providers.base import FetchResult, standardize


def _rows(raw, adj, start="2024-01-02"):
    idx = pd.bdate_range(start, periods=len(raw))
    return [{"HGDG_TARIH": d.strftime("%d-%m-%Y"), "HG_KAPANIS": round(r, 2), "HGDG_KAPANIS": round(a, 4),
             "HG_MIN": round(r * 0.99, 2), "HG_MAX": round(r * 1.01, 2), "HGDG_HACIM": 1e6}
            for d, r, a in zip(idx, raw, adj)]


def _series(n=120, seed=0):
    raw = 50 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, 0.01, n)))
    return np.round(raw, 2)


def test_bedelsiz_ve_temettu_cikarimi_yuvarlama_gurultusu_olay_degil():
    raw = _series()
    raw[60:] /= 2.0                       # 60. gün %100 bedelsiz: ham fiyat yarıya iner
    raw = np.round(raw, 2)
    adj = raw.astype(float).copy()
    adj[:60] /= 2.0                       # düzeltilmiş seri: öncesi 2'ye bölünür
    adj[:90] *= 1 - 1.0 / raw[89]         # 90. gün 1 TL temettü: öncesi (1 − D/kapanış_{t−1}) ile çarpılır
    df = isy.to_standard(isy.rows(json.dumps({"value": _rows(raw, adj)}).encode()))
    sp, dv = df["splits"], df["dividends"]
    assert list(np.flatnonzero(sp.to_numpy())) == [60] and sp.iloc[60] == pytest.approx(2.0, rel=1e-3)
    assert list(np.flatnonzero(dv.to_numpy())) == [90] and dv.iloc[90] == pytest.approx(1.0, abs=0.01)
    # kapanış yalnız bölünmeye göre düzeltilir: bedelsiz günü sıçrama yok, temettü günü düşüş kalır
    c = df["close"].to_numpy()
    assert abs(np.log(c[60] / c[59])) < 0.05 and c[0] == pytest.approx(raw[0] / 2, rel=1e-6)
    assert np.isnan(df["open"]).all() and (df["adj_close"] <= df["close"] * 1.0001).all()


def test_bos_ve_bozuk_yanit():
    with pytest.raises(isy.EmptyDataError):
        isy.rows(b'{"value": []}')
    with pytest.raises(isy.DataValidationError):
        isy.rows(b"<html>")


def test_bist_pay_ayrimi():
    pay = Asset("THYAO.IS", "THY", HISSE, "BIST", "TR", "TRY")
    assert is_bist_share(pay)
    assert not is_bist_share(Asset("XU100.IS", "BIST 100", ENDEKS, "BIST", "TR", "TRY"))
    assert not is_bist_share(Asset("AAPL", "Apple", HISSE, "NASDAQ", "US", "USD"))


def _yahoo_result(symbol):
    idx = pd.bdate_range("2024-01-02", periods=300, tz="Europe/Istanbul")
    p = 100 * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.01, len(idx))))
    df = pd.DataFrame({"open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "adj_close": p,
                       "volume": 1e6, "dividends": 0.0, "splits": 0.0}, index=idx)
    return FetchResult(standardize(df), "yahoo", "Yahoo Finance", symbol, datetime.now(timezone.utc),
                       meta={"currency": "TRY", "instrumentType": "EQUITY", "exchangeName": "IST",
                             "exchangeTimezoneName": "Europe/Istanbul"})


def test_birincil_is_yatirim_yedek_yahoo(tmp_path, monkeypatch):
    monkeypatch.setenv("FINANS_CACHE_DIR", str(tmp_path))
    raw = _series(300, 2)
    body = json.dumps({"value": _rows(raw, raw)}).encode()
    monkeypatch.setattr(isy, "http_get", lambda url, params: body)
    svc = DataService()
    monkeypatch.setattr(svc.yahoo, "fetch", _yahoo_result)
    pay = Asset("THYAO.IS", "THY", HISSE, "BIST", "TR", "TRY")
    res = svc.fetch(pay)
    assert res.provider == "isyatirim" and res.secondary is not None and res.secondary.provider == "yahoo"
    assert res.meta["currency"] == "TRY" and res.meta["primary_source"] == "isyatirim"
    df, q = clean_fetched(res)
    assert len(df) == 300 and df["price"].iloc[-1] == pytest.approx(raw[-1])

    # İş Yatırım çökerse (önbellek de yoksa) Yahoo, açık bir notla
    monkeypatch.setenv("FINANS_CACHE_DIR", str(tmp_path / "bos"))

    def down(url, params):
        raise PriceNetworkError("yok")

    monkeypatch.setattr(isy, "http_get", down)
    svc2 = DataService()
    monkeypatch.setattr(svc2.yahoo, "fetch", _yahoo_result)
    res2 = svc2.fetch(pay)
    assert res2.provider == "yahoo" and any("İş Yatırım verisi alınamadı" in n for n in res2.notes)

    # Yahoo çökerse İş Yatırım tek başına, sabit BIST meta verisiyle
    monkeypatch.setenv("FINANS_CACHE_DIR", str(tmp_path / "bos2"))
    monkeypatch.setattr(isy, "http_get", lambda url, params: body)
    svc3 = DataService()

    def ydown(symbol):
        raise PriceNetworkError("yok")

    monkeypatch.setattr(svc3.yahoo, "fetch", ydown)
    res3 = svc3.fetch(pay)
    assert res3.provider == "isyatirim" and res3.secondary is None and res3.meta["exchangeName"] == "IST"


@pytest.mark.network
def test_gercek_thyao_is_yatirim():
    res = isy.IsYatirimProvider().fetch("THYAO.IS")
    df, q = clean_fetched(res)
    assert len(df) > 6000 and df.index[0].year == 2000
    assert not any(a["sinif"].startswith("Ölçek") for a in q.audit.anomalies)     # 2005 kırılması yok
