"""İkinci kaynakla çapraz kontrol (crosscheck.py): çözme, karşılaştırma, sınıflar, not, önbellek."""

import json
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from finans_paneli import audit as au
from finans_paneli import crosscheck as cx
from finans_paneli.cleaning import QualityReport


def _walk(n, seed=0, vol=0.012, start="2019-01-01"):
    idx = pd.bdate_range(start, periods=n)
    return pd.Series(100 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, vol, n))), index=idx)


def test_plan():
    assert cx.plan("THYAO.IS", "EQUITY", "yahoo") == (cx.KIND_STOCK, "THYAO")
    assert cx.plan("XU100.IS", "INDEX", "yahoo") == (cx.KIND_INDEX, "XU100")
    assert cx.plan("USDTRY=X", "CURRENCY", "yahoo") == (cx.KIND_FX, "USD")
    assert cx.plan("AAPL", "EQUITY", "yahoo") is None
    assert cx.plan("XU100.IS", "INDEX", "derived") is None


def test_coz_pay_ve_endeks():
    body = {"value": [{"HGDG_TARIH": "02-11-2026", "HGDG_KAPANIS": 261.0, "DD_DEGER": 49.97},
                      {"HGDG_TARIH": "03-11-2026", "HGDG_KAPANIS": 262.5, "DD_DEGER": 49.98}]}
    s = cx.parse_stock(json.dumps(body).encode(), "HGDG_KAPANIS")
    assert list(s.index) == list(pd.to_datetime(["2026-11-02", "2026-11-03"])) and s.iloc[1] == 262.5
    # İstanbul gece yarısı: 2026-11-02 00:00 (+03:00) = 2026-11-01 21:00 UTC
    idx = {"data": [[1793566800000, 10961.67], [1793653200000, 11023.55]]}
    t = cx.parse_index(json.dumps(idx).encode())
    assert list(t.index) == list(pd.to_datetime(["2026-11-02", "2026-11-03"]))
    with pytest.raises(cx.CrossCheckError):
        cx.parse_stock(b'{"value": []}', "HGDG_KAPANIS")


def test_ayni_seri_uyumlu_sabit_oran_farki_onemsiz():
    p = _walk(600)
    r = cx.compare(p, p * 0.97, cx.KIND_STOCK)                 # temettü düzeltmesi gibi sabit kayma
    assert r["common_days"] == 600 and r["disagreements"] == [] and r["median_abs_diff"] < 1e-12
    cc = cx.CrossCheck(cx.KIND_STOCK, "X", "s", "t", True)
    for k, v in r.items():
        setattr(cc, k, v)
    cx.judge(cc)
    assert cc.ok and cc.status == "Uyumlu" and cc.reliable_from == 2019


def test_tek_gunluk_fark_bir_kez_sayilir_kur_icin_saat_farki():
    p = _walk(600, 1)
    s = p.copy()
    s.iloc[500] *= 0.95                                        # ikinci kaynakta o gün farklı kapanış
    r = cx.compare(p, s, cx.KIND_STOCK)
    assert len(r["disagreements"]) == 1 and r["disagreements"][0]["sinif"] == cx.CLASS_ONEDAY
    assert r["disagreements"][0]["tarih"] == p.index[500]
    fx = cx.compare(p, s, cx.KIND_FX)
    assert [x["sinif"] for x in fx["disagreements"]] == [cx.CLASS_TIMING]


def test_eski_donem_gurultulu_guvenilir_yil_ve_not():
    p = _walk(1500, 2, start="2015-01-01")
    noise = np.random.default_rng(3).normal(0, 0.03, len(p))
    noise[p.index.year >= 2018] = 0
    s = p * np.exp(noise)                                      # 2015–2017 gürültülü, sonrası birebir
    cc = cx.CrossCheck(cx.KIND_STOCK, "X", "s", "t", True)
    for k, v in cx.compare(p, s, cx.KIND_STOCK).items():
        setattr(cc, k, v)
    cx.judge(cc)
    assert cc.reliable_from == 2018 and cc.ok                  # eski farklar notu etkilemez
    years = {y: b for y, _, b in cc.by_year}
    assert years[2016] > 20 and years[2019] == 0


def test_geride_kalan_veri_notu_sariya_ceker():
    s = _walk(600, 4)
    p = s.iloc[:-6]                                            # birincil 6 işlem günü geride
    cc = cx.CrossCheck(cx.KIND_STOCK, "X", "s", "t", True)
    for k, v in cx.compare(p, s, cx.KIND_STOCK).items():
        setattr(cc, k, v)
    cx.judge(cc)
    assert len(cc.sessions_ahead) == 6 and not cc.ok and "geride" in cc.reasons[0]
    q = QualityReport(rows_raw=600, rows_clean=594, first_date=p.index[0], last_date=p.index[-1],
                      source_timezone="Europe/Istanbul")
    q.grade, q.grade_reasons = au.GREEN, [au.NO_ISSUE]
    q2 = cx.apply_to_quality(q, cc)
    assert q2.grade == au.YELLOW and q2.grade_reasons == cc.reasons and q.grade == au.GREEN   # kopya


def test_onbellek_taze_ise_aga_cikilmaz_basarisizsa_eskisi(tmp_path, monkeypatch):
    monkeypatch.setenv("FINANS_CACHE_DIR", str(tmp_path))
    calls = []
    body = json.dumps({"data": [[1793566800000 + i * 86400000, 100.0 + i] for i in range(40)]}).encode()

    def fake(url, params):
        calls.append(params)
        return body

    monkeypatch.setattr(cx, "_http_get", fake)
    s, _, cached = cx.load_second(cx.KIND_INDEX, "XU100")
    assert len(s) == 40 and not cached and len(calls) == 1
    s2, _, cached2 = cx.load_second(cx.KIND_INDEX, "XU100")
    assert cached2 and len(calls) == 1 and s2.equals(s)
    path = cx._cache_path(cx.KIND_INDEX, "XU100")              # önbelleği eskit, ağı kapat
    old = json.loads(path.read_text(encoding="utf-8"))
    old["fetched_at"] = (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat()
    path.write_text(json.dumps(old), encoding="utf-8")

    def down(url, params):
        raise cx.CrossCheckError("ağ yok")

    monkeypatch.setattr(cx, "_http_get", down)
    s3, _, cached3 = cx.load_second(cx.KIND_INDEX, "XU100")
    assert cached3 and len(s3) == 40


@pytest.mark.network
def test_gercek_xu100_ikinci_kaynakla_uyumlu():
    s = cx.download(cx.KIND_INDEX, "XU100")
    assert len(s) > 5000 and s.index[-1] > pd.Timestamp.now() - pd.Timedelta(days=10)
