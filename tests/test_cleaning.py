import numpy as np
import pandas as pd

from finans_paneli.cleaning import PRICE_ADJUSTED, PRICE_RAW, clean_prices
from finans_paneli.providers.base import standardize


def _raw():
    idx = pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-03", "2024-01-04",
                            "2024-01-05", "2024-01-15"]).tz_localize("Europe/Istanbul")
    close = [10, 11, 11.5, np.nan, 12, 13]
    return standardize(pd.DataFrame({"close": close, "adj_close": [c * 0.9 for c in close],
                                     "volume": [1, 2, 3, 4, 5, 6]}, index=idx))


def test_duplicates_missing_and_gaps_reported_not_filled():
    df, rep = clean_prices(_raw(), "Europe/Istanbul", PRICE_ADJUSTED)
    assert rep.duplicates_removed == 1
    assert rep.missing_price_removed == 1
    assert len(df) == 4 and df.index.tz is None
    assert df.loc["2024-01-03", "close"] == 11.5          # sonuncusu tutuldu
    assert "2024-01-04" not in df.index.strftime("%Y-%m-%d")  # doldurulmadı
    assert rep.gaps_over_4_days == 1 and rep.largest_gap_days == 10
    assert rep.adj_differs_from_close


def test_price_basis_switch():
    df_a, _ = clean_prices(_raw(), None, PRICE_ADJUSTED)
    df_r, rep = clean_prices(_raw(), None, PRICE_RAW)
    assert np.allclose(df_a["price"], df_r["price"] * 0.9)
    assert rep.price_basis == PRICE_RAW


def test_timezone_converted_to_exchange_local_date():
    idx = pd.DatetimeIndex(["2024-01-02 21:30"]).tz_localize("UTC")  # İstanbul'da 3 Ocak 00:30
    raw = standardize(pd.DataFrame({"close": [5.0], "adj_close": [5.0]}, index=idx))
    df, _ = clean_prices(raw, "Europe/Istanbul")
    assert df.index[0] == pd.Timestamp("2024-01-03")
