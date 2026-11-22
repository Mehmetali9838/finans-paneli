"""Bozuk düzeltilmiş kapanış geçmişi tespit edilir, açıkça uyarılır, modele girmez."""

import numpy as np
import pandas as pd
import pytest

from finans_paneli.cleaning import PRICE_ADJUSTED, PRICE_RAW, clean_prices
from finans_paneli.providers.base import standardize

CUT = 100


def frame(kind=None, n=300):
    idx = pd.bdate_range("2004-01-01", periods=n)
    close = 1.0 + 0.05 * np.sin(np.arange(n) / 9)
    adj, div = close * 0.5, np.zeros(n)
    if kind == "negative":
        adj[:CUT] = -3393.0
    elif kind == "above_close":
        adj[:CUT] = close[:CUT] * 7e7
    elif kind == "dividend":
        div[CUT] = 18756.0  # eski TL: fiyat ≈1, temettü 18.756
        adj[:CUT] = close[:CUT] * 1e-4
    return standardize(pd.DataFrame({"close": close, "adj_close": adj, "dividends": div}, index=idx))


@pytest.mark.parametrize("kind", ["negative", "above_close", "dividend"])
def test_corrupt_history_is_excluded_and_reported(kind):
    raw = frame(kind)
    df, rep = clean_prices(raw, basis=PRICE_ADJUSTED, check_last_bar=False)
    assert df.index[0] == raw.index[CUT] and rep.adjusted_invalid_rows == CUT
    assert rep.adjusted_valid_from == raw.index[CUT]
    assert "adj_close" in rep.adjustment_warning()
    assert np.abs(np.log(df["price"]).diff().dropna()).max() < 0.1


def test_raw_basis_keeps_history_but_still_reports():
    df, rep = clean_prices(frame("negative"), basis=PRICE_RAW, check_last_bar=False)
    assert len(df) == 300 and rep.adjusted_invalid_rows == CUT


def test_healthy_adjustment_is_not_flagged():
    df, rep = clean_prices(frame(), check_last_bar=False)
    assert len(df) == 300 and rep.adjusted_invalid_rows == 0 and rep.adjustment_warning() == ""
