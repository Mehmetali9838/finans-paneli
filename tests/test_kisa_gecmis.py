"""Kısa geçmiş: eşik modelin gerçek sınırıyla aynı, mesaj başlangıcı ve olası tarihi söyler."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli import kisa_gecmis
from finans_paneli import probabilistic as pr
from test_probabilistic import frame


@pytest.mark.parametrize("h", [1, 5, 20])
def test_threshold_matches_model_exactly(h):
    n = kisa_gecmis.min_history(h)
    assert kisa_gecmis.message(frame(n).index, h) is None
    assert np.isfinite(pr.forecast(frame(n), h).quantiles).all()
    assert kisa_gecmis.message(frame(n - 1).index, h) is not None
    with pytest.raises(pr.NotEnoughHistoryError):
        pr.forecast(frame(n - 1), h)


def test_message_explains_start_and_when():
    msg = kisa_gecmis.message(pd.bdate_range("2026-07-01", periods=113), 5)
    assert "1 Temmuz 2026" in msg and "113 gözlem" in msg and "505 gözlem" in msg
    assert "2028" in msg and "yaklaşık 2 yıl" in msg
