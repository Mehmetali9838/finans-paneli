"""Panel aşamalarında süreç belleğini (RSS) ölçer. Ağ istemez: önce gerçek veri önbellekte olmalı
(ör. scripts/check_network.py çalıştırıldıktan sonra).

    uv run python scripts/measure_memory.py [SEMBOL]

Not: AppTest paneli aynı süreçte çalıştırır; ölçüm gerçek sunucu sürecine yakın ama aynısı değildir.
"""

from __future__ import annotations

import gc
import sys
import time
import tracemalloc
from pathlib import Path

import psutil

APP = str(Path(__file__).resolve().parents[1] / "app.py")
P = psutil.Process()


def rss() -> float:
    gc.collect()
    return P.memory_info().rss / 2**20


def main(symbol: str = "froto") -> None:
    rows = [("python başlangıç", rss(), 0.0)]
    from streamlit.testing.v1 import AppTest

    rows.append(("streamlit içe aktarıldı", rss(), 0.0))
    at = AppTest.from_file(APP, default_timeout=900)

    def step(label, fn):
        t = time.monotonic()
        fn()
        assert not at.exception, at.exception
        rows.append((label, rss(), time.monotonic() - t))

    step("panel açılışı (seçim yok)", at.run)

    def search():
        at.text_input[0].set_value(symbol)
        next(b for b in at.button if b.label == "Ara").click().run()
    step(f"arama + veri ({symbol}, önbellek)", search)
    step("TDA hesapla (hafif profil)",
         lambda: next(b for b in at.button if "TDA hesapla" in b.label).click().run())
    step("model değerlendirme",
         lambda: next(b for b in at.button if "Modelleri değerlendir" in b.label).click().run())
    step("sıradan yeniden çalıştırma", at.run)
    for k, v, t in rows:
        print(f"{k:42s} {v:8.1f} MB   {t:6.1f} sn")
    mi = P.memory_info()
    peak = getattr(mi, "peak_wset", None)
    if peak:
        print(f"{'tepe (peak working set)':42s} {peak / 2**20:8.1f} MB")

    # TDA'nın kendi bellek tepe değeri (Python ayırmaları), profil başına
    import numpy as np
    from finans_paneli.catalog import resolve
    from finans_paneli.data import DataService
    from finans_paneli.cleaning import clean_fetched
    from finans_paneli.tda import PROFILES, TDAParams, rolling_tda_features

    a = resolve(symbol).auto_selectable
    res = DataService().fetch(a, cache_only=True)
    df, _ = clean_fetched(res)
    r = np.log(df["price"]).diff()
    for name, prof in PROFILES.items():
        tracemalloc.start()
        t = time.monotonic()
        rolling_tda_features(r, TDAParams(40, 1, 3), max_windows=prof["max_windows"])
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(f"TDA {name:9s} ({prof['max_windows']} pencere): tepe {peak_b / 2**20:5.1f} MB, "
              f"{time.monotonic() - t:4.1f} sn")


if __name__ == "__main__":
    main(*(sys.argv[1:2]))
