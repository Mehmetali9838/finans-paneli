"""olasiliksal-v1 katsayılarını yalnızca 2022-12-31'e kadarki geliştirme verisiyle öğrenir.

    uv run python scripts/fit_forecast_model.py

Var olan model dosyasının üzerine yazmaz (dondurulmuş sürüm).
"""

from __future__ import annotations

import hashlib
import json

import pandas as pd
from scipy.optimize import nnls

from develop_forecast import CUTOFF, DEV_ASSETS, load
from finans_paneli.probabilistic import CLIP, FEATURES, MODEL_PATH, forward, prepare


def main() -> None:
    data = load()
    prepared = {s: prepare(df) for s, df in data.items()}
    betas, counts = {}, {}
    for h in range(1, 21):
        parts = []
        for f in prepared.values():
            part = f[FEATURES].clip(upper=CLIP) - 1
            squared = (f["r"] ** 2).rolling(h).sum().shift(-h)      # hedef de kesimden taşamaz
            part["_y"] = (squared / (h * f["uzun"])).clip(upper=CLIP) - 1
            parts.append(part.dropna())
            assert forward(f, h).dropna().index.max() <= CUTOFF
        pool = pd.concat(parts)
        beta, _ = nnls(pool[FEATURES].to_numpy(), pool["_y"].to_numpy())
        if beta.sum() > 0.995:
            beta *= 0.995 / beta.sum()
        betas[str(h)], counts[str(h)] = beta.tolist(), int(len(pool))
    model = {
        "ad": "olasiliksal-v1", "kesim": f"{CUTOFF:%Y-%m-%d}", "varliklar": DEV_ASSETS,
        "ozellikler": FEATURES, "egitim_satiri": counts, "katsayilar": betas,
        "veri_sha256": {s: hashlib.sha256(df["price"].to_numpy().tobytes()).hexdigest() for s, df in data.items()},
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with MODEL_PATH.open("x", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False, indent=1)
    print(f"Yazıldı: {MODEL_PATH}")
    for h in ("1", "5", "20"):
        print(h, [round(b, 3) for b in betas[h]], "toplam", round(sum(betas[h]), 3))


if __name__ == "__main__":
    main()
