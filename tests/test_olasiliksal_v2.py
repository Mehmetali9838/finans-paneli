"""olasiliksal-v2 adayları: R ve C v1 ile aynı, ölçekler geleceği görmez, GARCH özyinelemesi doğru."""

import numpy as np
import pandas as pd

from finans_paneli import olasiliksal_v2 as v2
from finans_paneli import probabilistic as pr


def _df(n=1800, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2016-01-01", periods=n)
    vol = 0.01 * np.exp(np.cumsum(rng.normal(0, 0.05, n)) * 0.3)
    p = 100 * np.exp(np.cumsum(rng.standard_t(5, n) * vol))
    return pd.DataFrame({"open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "price": p}, index=idx)


def test_v1_components_reproduced():
    f = pr.prepare(_df())
    h = 5
    y = pr.forward(f, h)
    e = v2._fhs(y, np.sqrt(h * f["ewma"]), h)
    r = v2._fhs(y, np.sqrt(pr.hexp_variance(f, h, pr.coefficients()["katsayilar"][str(h)])), h)
    mine = (e + r + pr.climatology(f, h)) / 3
    pd.testing.assert_frame_equal(mine, pr.historical(f, h), check_names=False)


def test_scales_do_not_look_ahead():
    df = _df()
    t = 1300
    df2 = df.copy()
    df2.iloc[t + 1:, :5] *= np.exp(np.random.default_rng(1).normal(0, 0.1, (len(df) - t - 1, 1)))
    f, f2 = pr.prepare(df), pr.prepare(df2)
    a, b = v2.garch_scales(f, (1, 5)), v2.garch_scales(f2, (1, 5))
    for h in (1, 5):
        np.testing.assert_allclose(a[h].iloc[:t + 1], b[h].iloc[:t + 1])
    np.testing.assert_allclose(v2.fast_scale(f, 5).iloc[:t + 1], v2.fast_scale(f2, 5).iloc[:t + 1])
    for aday in ("A", "B", "C"):
        qa = v2.historical(f, 5, aday).iloc[:t + 1]
        qb = v2.historical(f2, 5, aday).iloc[:t + 1]
        pd.testing.assert_frame_equal(qa, qb)


def test_garch_filter_matches_loop(monkeypatch):
    prm = (0.02, 0.05, 0.04, 0.08, 0.88)
    monkeypatch.setattr(v2, "_garch_params", lambda r: prm)
    f = pr.prepare(_df(n=700))
    s = v2.garch_scales(f, (1, 3))
    mu, om, al, ga, be = prm
    r = np.nan_to_num(f["r"].to_numpy() * 100)
    past = f["r"].to_numpy()[:500] * 100
    sig = np.var(past[np.isfinite(past)])
    t = 600
    for i in range(t + 1):                          # σ²_{i+1}
        e = r[i] - mu
        sig = om + be * sig + (al + ga * (e < 0)) * e * e
    phi = al + ga / 2 + be
    v3 = [sig, om + phi * sig, om + phi * (om + phi * sig)]
    assert np.isclose(s[1].iloc[t], np.sqrt(sig) / 100)
    assert np.isclose(s[3].iloc[t], np.sqrt(sum(v3)) / 100)
    # ilk getiri boş: 500. günde 499 geçerli gözlem var, ilk kestirim bir sonraki yenilemede (563)
    assert np.isnan(s[1].iloc[562]) and np.isfinite(s[1].iloc[563])


def test_script_summary_and_live_date_guard(monkeypatch):
    import json
    import sys
    from pathlib import Path
    import pytest
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import olasiliksal_v2 as script
    p = json.loads(script.PROTOCOL.read_text(encoding="utf-8"))
    p["cikarim"]["tekrar"] = 200
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2023-01-02", periods=300)
    rows = {}
    for j in range(5):
        r = {"tarih": dates, "durum": np.r_[np.full(100, 0.5), np.full(100, 1.0), np.full(100, 1.5)]}
        base = {lv: (rng.random(300) < 0.9).astype(float) for lv in pr.BANDS}
        for m, loss, hit in (("v1", 1.0, None), ("A", 0.97, None), ("B", 1.02, None), ("C", 0.97, 0.7)):
            r[f"kayip_{m}"] = np.full(300, loss) + rng.normal(0, 0.01, 300)
            for lv in pr.BANDS:                     # v1, A, B aynı isabetler; C fazla dar
                r[f"isabet{lv}_{m}"] = base[lv] if hit is None else (rng.random(300) < hit).astype(float)
        rows[f"S{j}"] = r
    res = script.summarize(rows, p)
    assert res["adaylar"]["A"]["kabul"] and not res["adaylar"]["B"]["kabul"]
    assert not res["adaylar"]["C"]["kabul"] and res["secilen"] == "A"
    if pd.Timestamp.now() < pd.Timestamp(p["sinamalar"]["canli_bist"]["en_erken_calistirma"]):
        with pytest.raises(SystemExit):
            script.check_date("canli", p)
