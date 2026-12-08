"""Canlı tahmin günlüğü: kayıt kuralları, değiştirilemezlik zinciri, puanlama ve özet."""

import json

import numpy as np
import pandas as pd
import pytest

from finans_paneli import journal as jr
from finans_paneli import probabilistic as pr


def _forecast(last_date, h=5, price=100.0, scale=0.03):
    from scipy.stats import norm
    q = np.array([norm.ppf(pr.TAUS) * scale * np.sqrt(k / h) for k in range(1, h + 1)])
    return pr.Forecast(horizon=h, last_date=pd.Timestamp(last_date), last_price=price, quantiles=q,
                       generated_at="2026-01-01T00:00:00+00:00", state=1.0, annual_vol=0.3, open_stamped=False)


def _entry(origin="2026-01-05", h=5, symbol="TEST.IS", ref=True):
    fc = _forecast(origin, h)
    r = np.asarray(fc.returns()) * 1.3 if ref else None
    return jr.make_entry(symbol, "Test", "adj_close", fc, r, "deneme", "2026-01-05T16:00:00+00:00", "Yeşil")


def test_canli_kosullari():
    t = pd.Timestamp("2026-01-06")
    o = pd.Timestamp("2026-01-05")
    assert jr.live_reason(False, False, o, o, t) == ""
    assert "Demo" in jr.live_reason(True, False, o, o, t)
    assert "geçmişe" in jr.live_reason(False, False, o, o + pd.Timedelta(days=1), t)
    assert "eski" in jr.live_reason(False, True, o, o, t)
    assert "4 günden" in jr.live_reason(False, False, o, o, t + pd.Timedelta(days=10))


def test_ayni_tahmin_bir_kez_yazilir_ve_zincir_sagdir():
    new, row = jr.record(_entry())
    again, first = jr.record({**_entry(), "kayit_utc": "2099-01-01T00:00:00+00:00"})
    assert new and not again and first["kayit_utc"] == row["kayit_utc"]
    jr.record(_entry("2026-01-06"))
    assert jr.verify() == (True, 2, "")


def test_sonradan_degistirme_fark_edilir():
    jr.record(_entry("2026-01-05"))
    jr.record(_entry("2026-01-06"))
    path = jr.journal_dir() / jr.LEDGER
    lines = path.read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[0])
    row["kantiller"][9] += 0.01                     # medyanı sonradan "düzelt"
    lines[0] = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok, n, bad = jr.verify()
    assert not ok and bad == row["kimlik"]


def test_pit_ve_kapsam():
    q = np.asarray(_entry()["kantiller"], float)
    assert jr.pit(q[9], q) == pytest.approx(0.5)
    assert jr.pit(-10.0, q) == 0.0 and jr.pit(10.0, q) == 1.0
    assert jr.binom_two_sided(9, 10, 0.9) == pytest.approx(1.0)
    assert jr.binom_two_sided(0, 20, 0.9) < 1e-15


def test_puanlama_vade_ve_bekleyen():
    idx = pd.bdate_range("2026-01-01", periods=12)
    price = pd.Series(100.0 * np.exp(np.linspace(0, 0.02, 12)), index=idx)
    e = _entry("2026-01-05", h=5)
    k = idx.get_loc(pd.Timestamp("2026-01-05"))
    assert jr.score_entry(e, price.iloc[:k + 5]) is None              # vade dolmadı
    s = jr.score_entry(e, price)
    assert s["durum"] == "puanlandı" and s["vade"] == f"{idx[k + 5]:%Y-%m-%d}"
    assert s["y"] == pytest.approx(np.log(price.iloc[k + 5] / price.iloc[k]))
    assert s["icinde90"] and s["kayip"] < s["kayip_ref"] * 2
    # temettü düzeltmesi geçmişi sonradan ölçeklese de oran aynı kalır
    assert jr.score_entry(e, price * 0.9)["y"] == pytest.approx(s["y"])
    # köken günü seride yoksa ve çok zaman geçtiyse puanlanamaz
    gone = price.drop(pd.Timestamp("2026-01-05"))
    late = pd.concat([gone, pd.Series([101.0], index=[pd.Timestamp("2026-03-01")])])
    assert jr.score_entry(e, late)["durum"] == "puanlanamaz"


def test_sembol_puanlama_ve_ozet():
    idx = pd.bdate_range("2026-01-01", periods=40)
    price = pd.Series(100.0 * np.exp(np.random.default_rng(0).normal(0, 0.01, 40).cumsum()), index=idx)
    for d in idx[2:12]:
        jr.record(_entry(f"{d:%Y-%m-%d}"))
    jr.record(_entry(f"{idx[-1]:%Y-%m-%d}"))                         # vadesi gelmemiş
    jr.record(_entry(f"{idx[3]:%Y-%m-%d}", symbol="BASKA.IS"))
    assert jr.score_symbol("TEST.IS", "adj_close", price) == 10
    assert jr.score_symbol("TEST.IS", "adj_close", price) == 0         # ikinci kez puanlanmaz
    s = jr.summarize(jr.table("TEST.IS", "adj_close"))
    assert (s.n_total, s.n_scored, s.n_pending) == (11, 10, 1)
    assert s.coverage[90][1] == 10 and sum(s.pit_hist) == 10 and s.skill is not None
    assert jr.summarize(jr.table()).n_total == 12


def test_gercek_seride_referans():
    idx = pd.bdate_range("2018-01-01", periods=1400)
    p = 100 * np.exp(np.random.default_rng(1).normal(0, 0.01, len(idx)).cumsum())
    df = pd.DataFrame({"open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "price": p}, index=idx)
    ref = jr.reference(df, 5)
    assert ref is not None and len(ref) == 19 and np.all(np.diff(ref) >= 0)
