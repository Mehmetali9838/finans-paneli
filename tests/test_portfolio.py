"""Portföy: kur çevrimi, hizalama, risk katkısı özdeşlikleri, stres korelasyonu, uçtan uca analiz."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli import portfolio as pf


def _prices(n=900, seed=0, rho=0.5, vols=(0.01, 0.02, 0.015)):
    rng = np.random.default_rng(seed)
    k = len(vols)
    corr = np.full((k, k), rho) + np.eye(k) * (1 - rho)
    z = rng.multivariate_normal(np.zeros(k), corr, n) * np.array(vols)
    idx = pd.bdate_range("2021-01-01", periods=n)
    return pd.DataFrame(100 * np.exp(np.cumsum(z, axis=0)), index=idx, columns=[f"A{i}" for i in range(k)])


def test_kur_cevrimi():
    idx = pd.bdate_range("2024-01-01", periods=5)
    usd = pd.Series([10.0, 11, 12, 13, 14], index=idx)
    fx = pd.Series([30.0, 30, 31, 31, 32], index=idx).drop(idx[2])        # bir gün kur yok
    tl = pf.to_base(usd, "USD", "TRY", fx)
    assert list(tl.index) == list(idx.drop(idx[2])) and tl.iloc[0] == 300.0
    assert pf.to_base(tl, "TRY", "USD", fx).iloc[-1] == pytest.approx(14.0)
    assert pf.to_base(usd, "USD", "USD", None) is usd
    with pytest.raises(pf.PortfolioError):
        pf.to_base(usd, "EUR", "TRY", fx)


def test_hizalama_yalniz_ortak_gunler():
    P = _prices()
    a, b = P["A0"], P["A1"].drop(P.index[100:110])                        # B'de 10 gün tatil
    df = pf.align({"a": a, "b": b})
    assert len(df) == len(P) - 10 and not df.isna().any().any()
    with pytest.raises(pf.PortfolioError):
        pf.align({"a": a.iloc[:100], "b": b.iloc[:100]})


def test_risk_katkisi_ozdeslikleri():
    P = _prices()
    w = pf.normalize_weights({"A0": 2, "A1": 1, "A2": 1})
    c = pf.contributions(P, w, 252)
    t = c.table
    assert t["agirlik"].sum() == pytest.approx(100)
    assert t["katki"].sum() == pytest.approx(c.sigma_p)                   # Euler: Σ wᵢ·MCᵢ = σ_p
    assert t["risk_payi"].sum() == pytest.approx(100)
    assert c.diversification > 1                                         # korelasyon < 1
    # tek varlık: risk payı %100, DR = 1
    one = pf.contributions(P, pf.normalize_weights({"A0": 1, "A1": 0, "A2": 0}), 252)
    assert one.table.loc["A0", "risk_payi"] == pytest.approx(100) and one.diversification == pytest.approx(1)


def test_tam_korelasyonda_cesitlendirme_yok():
    P = _prices(rho=0.9999)
    c = pf.contributions(P, pf.normalize_weights({"A0": 1, "A1": 1, "A2": 1}), 252)
    assert c.diversification == pytest.approx(1, abs=1e-3)


def test_portfoy_degeri_gunluk_yeniden_dengeleme():
    P = _prices(n=300)
    w = pf.normalize_weights({"A0": 1, "A1": 1, "A2": 0})
    v = pf.portfolio_value(P, w)
    R = P.pct_change().dropna()
    assert v.iloc[0] == 100 and v.iloc[1] == pytest.approx(100 * (1 + 0.5 * R.iloc[0, 0] + 0.5 * R.iloc[0, 1]))
    with pytest.raises(pf.PortfolioError):
        pf.normalize_weights({"A0": 0, "A1": 0})


def test_stres_gunlerinde_korelasyon_yukselir():
    rng = np.random.default_rng(3)
    n = 2000
    common = rng.normal(0, 0.01, n)
    crisis = rng.random(n) < 0.1
    z = np.column_stack([rng.normal(0, 0.01, n) + np.where(crisis, 3 * common, 0) for _ in range(3)])
    P = pd.DataFrame(100 * np.exp(np.cumsum(z, axis=0)), index=pd.bdate_range("2015-01-01", periods=n))
    recent, normal, stress, n_stress = pf.correlations(P, window=n)
    off = lambda C: C.to_numpy()[~np.eye(3, dtype=bool)].mean()          # noqa: E731
    assert n_stress == pytest.approx(0.1 * (n - 1), abs=2) and off(stress) > off(normal) + 0.15


def test_ucdan_uca_analiz():
    P = _prices(n=1600)
    idx = P.index
    usdtry = pd.Series(np.linspace(20, 40, len(idx)), index=idx)
    prices = {"A0": P["A0"], "A1": P["A1"] / usdtry, "A2": P["A2"]}      # A1 dolar cinsinden
    cur = {"A0": "TRY", "A1": "USD", "A2": "EUR"}                        # A2 desteklenmiyor
    r = pf.analyze(prices, cur, {"A0": "Bir", "A1": "İki", "A2": "Üç"}, "TRY", usdtry,
                   {"A0": 60, "A1": 40, "A2": 0}, "3 yıl")
    assert list(r.P.columns) == ["A0", "A1"] and any("Üç" in s for s in r.skipped)
    assert r.P["A1"].iloc[-1] == pytest.approx(P["A1"].iloc[-1])          # TL'ye geri çevrildi
    assert "__portfoy__" in r.table.index and r.rebased.iloc[0].eq(100).all()
    assert r.weights.sum() == pytest.approx(1) and r.risk is not None and r.risk_error == ""
