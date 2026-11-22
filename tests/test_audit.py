"""Tahmin hattının bilimsel/teknik denetim testleri (sentetik veri, ağsız)."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli.cleaning import clean_prices, is_incomplete_last_bar
from finans_paneli.evaluation import (MODEL_ORDER, EvalConfig, diebold_mariano, plan_origins,
                                      result_record, train_rows, walk_forward)
from finans_paneli.features import base_features
from finans_paneli.models import make_ml
from finans_paneli.providers.base import standardize
from finans_paneli.tda import TDAParams, rolling_tda_features

N, H = 520, 5
CFG = EvalConfig(horizon=H, min_train=200, refit_every=25, holdout_frac=0.25)
TDA = TDAParams(30, 1, 3)


def _price(seed=0, n=N):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2021-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.012, n))), index=idx)


def _run(price):
    tda = rolling_tda_features(np.log(price).diff(), TDA)
    return walk_forward(price, base_features(price), tda, CFG), tda


@pytest.fixture(scope="module")
def pair():
    a = _price()
    valid_guess = np.arange(60, N)
    _, test = plan_origins(valid_guess, N, H, CFG.min_train, CFG.holdout_frac)
    T = test[0] - 1                       # test döneminden hemen önceki son gün
    b = a.copy()
    b.iloc[T + 1:] = b.iloc[T] * np.exp(np.cumsum(np.random.default_rng(9).normal(0.01, 0.03, N - T - 1)))
    return a, b, T, _run(a)[0], _run(b)[0]


def test_predictions_up_to_T_do_not_depend_on_future_prices(pair):
    """Ölçekleme, iç CV (alfa), AR mertebe seçimi ve TDA dahil: t ≤ T için tahminler AYNI."""
    a, b, T, ea, eb = pair
    cutoff = a.index[T]
    pa = ea.predictions.loc[ea.predictions.index <= cutoff, MODEL_ORDER]
    pb = eb.predictions.loc[eb.predictions.index <= cutoff, MODEL_ORDER]
    assert len(pa) > 100
    pd.testing.assert_frame_equal(pa, pb)
    # gelecek gerçekten farklı → test tahminleri farklı olmalı (testin anlamlı olduğunu gösterir)
    ta = ea.predictions.loc[ea.predictions.index > cutoff, "ML (TDA'lı)"]
    tb = eb.predictions.loc[eb.predictions.index > cutoff, "ML (TDA'lı)"]
    assert not np.allclose(ta.to_numpy(), tb.to_numpy())


def test_dev_metrics_and_interval_calibration_independent_of_test_period(pair):
    _, _, _, ea, eb = pair
    dev_a = ea.metrics[ea.metrics["Dönem"] == "Geliştirme"].reset_index(drop=True)
    dev_b = eb.metrics[eb.metrics["Dönem"] == "Geliştirme"].reset_index(drop=True)
    pd.testing.assert_frame_equal(dev_a, dev_b)
    for m in MODEL_ORDER:
        assert ea.info["interval_quantiles_dev"][m] == pytest.approx(eb.info["interval_quantiles_dev"][m])


def test_dev_targets_end_before_test_starts(pair):
    _, _, _, ea, _ = pair
    P = ea.predictions
    dev_idx = np.where(P["segment"] == "Geliştirme")[0]
    test_start = P.index[P["segment"] == "Test"].min()
    price_index = _price().index
    for t in P.index[dev_idx][-3:]:
        target_end = price_index[price_index.get_loc(t) + H]
        assert target_end < test_start


def test_final_forecast_uses_only_known_targets_and_records_everything(pair):
    a, _, _, ea, _ = pair
    info = ea.info
    valid_n = info["valid_rows"]
    assert info["final_train_rows"] <= valid_n
    # son tahminde eğitime giren son satırın hedefi son gözlemde biliniyor
    tda = rolling_tda_features(np.log(a).diff(), TDA)
    X = np.hstack([base_features(a).to_numpy(), tda.to_numpy()])
    valid = np.where(np.isfinite(X).all(axis=1))[0]
    rows = train_rows(valid, len(a) - 1, H)
    assert rows.max() + H == len(a) - 1 and len(rows) == info["final_train_rows"]
    fc = ea.forecast
    assert "Yön" not in fc.columns                                   # al/sat benzeri etiket yok
    row = fc.iloc[1]
    assert row["Karşılık gelen fiyat"] == pytest.approx(row["Son fiyat"] * np.exp(row["Tahmin log getiri (%)"] / 100))
    rec = result_record(ea, {"kaynak": "sentetik"}, {"window": 30})
    assert rec["yapilandirma"]["horizon"] == H and rec["uretim_zamani_utc"] and rec["son_gozlem"]
    assert rec["dm_varsayim_notlari"]


def test_ridge_scaling_and_alpha_selection_inside_time_ordered_cv():
    m = make_ml("ridge", 7)
    assert m.cv.gap == 7 and type(m.cv).__name__ == "TimeSeriesSplit"
    assert m.estimator.steps[0][0] == "olcek"              # ölçekleyici iç katlarda yeniden uydurulur
    X = np.random.default_rng(0).normal(size=(200, 3))
    y = X @ [1.0, 0.0, -0.5] + np.random.default_rng(1).normal(0, 0.1, 200)
    m.fit(X, y)
    # iç CV katlarında eğitim sonu ile doğrulama başı arasında en az gap kadar satır var
    for tr, va in m.cv.split(X):
        assert va.min() - tr.max() > 7


# ----------------------------------------------------------------- DM testi
def test_dm_detects_clearly_better_model_and_reports_details():
    rng = np.random.default_rng(3)
    e1 = rng.normal(0, 1.0, 400)
    e2 = 0.6 * e1 + rng.normal(0, 0.1, 400)
    out = diebold_mariano(e1, e2, h=5)
    assert out["DM_HLN"] > 0 and out["p"] < 0.01
    assert out["kayıp"].startswith("kare hata") and out["gecikme (NW)"] == 4 and out["n"] == 400
    assert abs(out["DM_HLN"]) < abs(out["DM"])               # HLN düzeltmesi küçültür (h>1)


def test_dm_not_computed_for_small_or_degenerate_samples():
    e = np.random.default_rng(0).normal(size=20)
    assert np.isnan(diebold_mariano(e, e * 0.9, 1)["p"])     # n < 30
    e = np.random.default_rng(0).normal(size=200)
    out = diebold_mariano(e, e, 5)                            # özdeş hatalar
    assert np.isnan(out["p"]) and "varyans" in out["not"]


def test_dm_equal_models_not_significant_on_average():
    rng = np.random.default_rng(5)
    ps = [diebold_mariano(rng.normal(size=300), rng.normal(size=300), 1)["p"] for _ in range(200)]
    assert 0.02 < np.mean(np.array(ps) < 0.05) < 0.10        # boyut ≈ %5


# ----------------------------------------------------------------- tamamlanmamış son gün
NOW_DURING = pd.Timestamp("2026-11-20 12:00", tz="Europe/Istanbul")
NOW_AFTER = pd.Timestamp("2026-11-20 19:00", tz="Europe/Istanbul")
END = "2026-11-20T18:00:00+03:00"


@pytest.mark.parametrize("last,now,end,expected", [
    ("2026-11-20", NOW_DURING, END, True),     # seans sürüyor → kısmi çubuk
    ("2026-11-20", NOW_AFTER, END, False),     # seans bitti → gerçek kapanış
    ("2026-11-19", NOW_DURING, END, False),    # dünkü çubuk tamam
    ("2026-11-20", NOW_AFTER, None, True),     # seans bilgisi yok, bugün → temkinli
])
def test_incomplete_last_bar_rule(last, now, end, expected):
    assert is_incomplete_last_bar(pd.Timestamp(last), "Europe/Istanbul", end, now) is expected


def test_clean_prices_drops_and_reports_incomplete_bar():
    idx = pd.date_range("2026-11-16", "2026-11-20", freq="B", tz="Europe/Istanbul")
    raw = standardize(pd.DataFrame({"close": [1.0, 2, 3, 4, 5], "adj_close": [1.0, 2, 3, 4, 5]}, index=idx))
    df, rep = clean_prices(raw, "Europe/Istanbul", session_end=END, fetched_at=NOW_DURING)
    assert df.index[-1] == pd.Timestamp("2026-11-19") and rep.incomplete_last_dropped == "2026-11-20"
    df2, rep2 = clean_prices(raw, "Europe/Istanbul", session_end=END, fetched_at=NOW_AFTER)
    assert df2.index[-1] == pd.Timestamp("2026-11-20") and rep2.incomplete_last_dropped == ""
