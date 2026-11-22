import numpy as np
import pytest

from finans_paneli.tda import TDAParams, diagram_features, persistence_diagrams, takens_embedding


def _lifetimes(d):
    d = d[np.isfinite(d[:, 1])]
    return np.sort(d[:, 1] - d[:, 0])[::-1]


def test_noisy_circle_has_one_dominant_loop():
    rng = np.random.default_rng(0)
    th = rng.uniform(0, 2 * np.pi, 120)
    cloud = np.c_[np.cos(th), np.sin(th)] + rng.normal(0, 0.03, (120, 2))
    dgms = persistence_diagrams(cloud)
    l1 = _lifetimes(dgms[1])
    assert l1[0] > 1.0                       # yarıçap 1 çember: uzun ömürlü döngü
    assert l1[0] > 5 * (l1[1] if len(l1) > 1 else 0)
    f = diagram_features(dgms)
    assert f["h0_sonsuz"] == 1 and f["h1_sonsuz"] == 0


def test_two_clusters_give_one_long_finite_h0_bar_and_no_loop():
    rng = np.random.default_rng(1)
    cloud = np.r_[rng.normal(0, 0.05, (40, 2)), rng.normal(0, 0.05, (40, 2)) + [5, 0]]
    dgms = persistence_diagrams(cloud)
    l0 = _lifetimes(dgms[0])
    assert l0[0] > 4 and l0[1] < 0.5          # iki küme → bir uzun sonlu H0 çubuğu
    assert (np.isinf(dgms[0][:, 1])).sum() == 1
    assert diagram_features(dgms)["h1_maks"] < 0.2


def test_sine_embedding_is_a_loop():
    t = np.linspace(0, 4 * np.pi, 200)
    cloud = takens_embedding(np.sin(t), dim=2, delay=25)
    assert _lifetimes(persistence_diagrams(cloud)[1])[0] > 0.5


def test_takens_embedding_shape_and_values():
    x = np.arange(10.0)
    e = takens_embedding(x, dim=3, delay=2)
    assert e.shape == (6, 3)
    assert e[0].tolist() == [0, 2, 4] and e[-1].tolist() == [5, 7, 9]


@pytest.mark.parametrize("params", [TDAParams(20, 5, 4), TDAParams(10, 1, 3), TDAParams(40, 0, 3),
                                    TDAParams(40, 1, 1), TDAParams(400, 1, 3)])
def test_invalid_parameter_combinations_rejected(params):
    with pytest.raises(ValueError):
        params.validate()
