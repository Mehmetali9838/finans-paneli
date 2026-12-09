"""aci-v1'in panelde uygulanması (kilitli ``aci.py``'yi değiştirmeden).

Kapsam (protokol ``kabulde_panel``): yalnız kilitli doğrulamada kabul edilen ufuklar ve Borsa İstanbul payları.
Ölçek c yalnız hedef ufuk için hesaplanır ve yelpazenin tüm adımlarına aynı oranda uygulanır (ara adımlar
görseldir; doğrulanan sayı hedef ufkun aralığıdır).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from . import aci
from . import probabilistic as pr

MODEL_PATH = Path(__file__).parent / "model_data" / "aci_v1.json"
SINCE = pd.Timestamp("2023-01-01")


@lru_cache(maxsize=1)
def model() -> dict:
    return json.loads(MODEL_PATH.read_text(encoding="utf-8")) if MODEL_PATH.exists() else {"kabul": {}}


def applies(h: int, is_bist_share: bool) -> bool:
    return is_bist_share and bool(model()["kabul"].get(str(h)))


@dataclass
class AciInfo:
    horizon: int
    scale: float                  # c: v1 aralığının çarpanı (1 = değişiklik yok)
    cover_v1: float | None        # bu varlıkta 2023 sonrası %90 kapsam, v1
    cover_aci: float | None       # aynı dönem, uyarlanmış
    n: int
    misses_recent: int | None     # son 100 bilinen tahminde %90 aralığın dışında kalan (v1)


def apply(df: pd.DataFrame, fc: pr.Forecast) -> tuple[pr.Forecast, AciInfo]:
    h = fc.horizon
    f = pr.prepare(df)
    q, qa, c = aci.history(f, h)
    y = pr.forward(f, h)
    lo, hi = pr.BANDS[90]
    ok = (y.notna() & q.notna().all(axis=1)).to_numpy()
    since = ok & np.asarray(f.index >= SINCE)
    yy = y.to_numpy()

    def cover(qq: pd.DataFrame, m: np.ndarray) -> float | None:
        if m.sum() < 60:
            return None
        a, b = qq.to_numpy()[m, lo], qq.to_numpy()[m, hi]
        return float(np.mean((yy[m] >= a) & (yy[m] <= b)) * 100)

    last = np.flatnonzero(ok)[-100:]
    miss = (int(np.sum((yy[last] < q.to_numpy()[last, lo]) | (yy[last] > q.to_numpy()[last, hi])))
            if len(last) == 100 else None)
    scale = float(c.iloc[-1])
    new = replace(fc, quantiles=aci.adjust(fc.quantiles, np.full(len(fc.quantiles), scale)))
    return new, AciInfo(horizon=h, scale=scale, cover_v1=cover(q, since), cover_aci=cover(qa, since),
                        n=int(since.sum()), misses_recent=miss)
