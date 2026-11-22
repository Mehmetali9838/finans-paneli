"""Hedef hizalama, sızıntı, gelecek-değişmezliği ve eğitim/test ayrımı testleri (sentetik veri)."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli.evaluation import EvalConfig, MODEL_ORDER, plan_origins, train_rows, walk_forward
from finans_paneli.features import base_features, forward_log_return
from finans_paneli.tda import TDAParams, rolling_tda_features


def _price(n=700, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2020-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, n))), index=idx)


@pytest.mark.parametrize("h", [1, 5, 20])
def test_forward_target_alignment(h):
    p = _price(100)
    y = forward_log_return(p, h)
    t = 10
    assert y.index[t] == p.index[t]
    assert np.isclose(y.iloc[t], np.log(p.iloc[t + h] / p.iloc[t]))
    assert y.iloc[-h:].isna().all() and y.iloc[:-h].notna().all()


@pytest.mark.parametrize("h", [1, 5, 20])
def test_training_targets_known_at_origin(h):
    valid = np.arange(30, 600)
    for t in (300, 450, 599):
        rows = train_rows(valid, t, h)
        assert len(rows) > 0
        assert np.all(rows + h <= t)          # hedefin bitişi tahmin anını aşmaz
        assert rows.max() == t - h            # bilinen en son hedef dahil


def test_features_do_not_change_when_future_changes():
    p = _price(400)
    cut = 300
    p2 = p.copy()
    p2.iloc[cut + 1:] *= np.exp(np.random.default_rng(1).normal(0, 0.2, len(p) - cut - 1))
    b1, b2 = base_features(p), base_features(p2)
    pd.testing.assert_frame_equal(b1.iloc[: cut + 1], b2.iloc[: cut + 1])
    params = TDAParams(30, 1, 3)
    r1, r2 = np.log(p).diff(), np.log(p2).diff()
    t1, t2 = rolling_tda_features(r1, params), rolling_tda_features(r2, params)
    pd.testing.assert_frame_equal(t1.iloc[: cut + 1], t2.iloc[: cut + 1])
    assert not t1.iloc[cut + 1:].equals(t2.iloc[cut + 1:])   # gelecek gerçekten değişti


def test_plan_origins_holdout_separated_and_purged():
    valid = np.arange(50, 700)
    h = 5
    dev, test = plan_origins(valid, 700, h, min_train=200, holdout_frac=0.25)
    assert dev and test
    assert max(dev) + h < min(test)             # dev hedefleri test dönemine taşmaz
    assert max(test) + h <= 699                 # test hedefleri gerçekleşmiş
    assert set(dev).isdisjoint(test)
    assert len(train_rows(valid, dev[0], h)) >= 200


def test_walk_forward_common_dates_and_segments():
    p = _price(650, seed=3)
    tda = rolling_tda_features(np.log(p).diff(), TDAParams(30, 1, 3))
    ev = walk_forward(p, base_features(p), tda,
                      EvalConfig(horizon=5, min_train=200, refit_every=25, holdout_frac=0.25))
    P = ev.predictions
    assert P[MODEL_ORDER + ["y"]].notna().all().all()        # tüm modeller aynı tarihlerde
    assert P.index.is_monotonic_increasing
    dev_end = P[P.segment == "Geliştirme"].index.max()
    test_start = P[P.segment == "Test"].index.min()
    assert dev_end < test_start
    m = ev.metrics
    for seg in ("Geliştirme", "Test"):
        assert m[m["Dönem"] == seg]["n"].nunique() == 1           # ortak örnek sayısı
    assert np.isnan(m[m.Model == MODEL_ORDER[0]]["Yön doğruluğu (%)"]).all()  # referans yön üretmez
    assert set(ev.forecast["Model"]) == set(MODEL_ORDER)


def test_insufficient_data_raises_instead_of_forecasting():
    from finans_paneli.evaluation import InsufficientDataError
    p = _price(150)
    tda = rolling_tda_features(np.log(p).diff(), TDAParams(30, 1, 3))
    with pytest.raises(InsufficientDataError):
        walk_forward(p, base_features(p), tda, EvalConfig(horizon=5, min_train=250))
