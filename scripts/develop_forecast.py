"""Olasılıksal tahmin: GELİŞTİRME deneyi. 2022-12-31'den sonrası hiçbir hesaba girmez.

    uv run python scripts/develop_forecast.py

Veri: önbellekteki 10 geliştirme varlığı. İç değerlendirme 2012–2022, katsayılar her yıl yalnızca o yılın
başında sonucu bilinen hedeflerle yeniden öğrenilir. Adaylar ve seçim kuralı:

* Ölçek: koşulsuz, EWMA(0,94), 20 günlük, HExp (r²), + gün içi aralık, + negatif getiri, + TDA, karışım.
* Merkez: kalıntı dağılımının kendisi, sıfır, büzülmüş eğilim.
* Kalibrasyon: kalıntı penceresi 500/1250/2500, çevrim içi uyarlama (ACI).
* Ölçü: 19 kantilde ortalama pinball kaybı, varlıklar eşit ağırlıklı.
* Aşama 3: tek yapı tüm ufuklarda; eşit ağırlıklı kantil ortalaması, etkin örneklem düzeltmesi ve
  oynaklık rejimine göre koşullu kapsam. Seçim: ufuk ortalaması beceri, en kötü rejim kapsam sapması.
* Kural (aşama 1-2): daha karmaşık aday ancak beceriyi en az 0,5 puan artırırsa seçilir.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls

from finans_paneli.catalog import get_catalog
from finans_paneli.cleaning import clean_fetched
from finans_paneli.data import DataService
from finans_paneli.tda import TDAParams, rolling_tda_features

ROOT = Path(__file__).resolve().parents[1]
CUTOFF = pd.Timestamp("2022-12-31")
SCORE_FROM = pd.Timestamp("2012-01-01")
DEV_ASSETS = ["FROTO.IS", "GARAN.IS", "THYAO.IS", "XU100.IS", "AAPL", "SAP", "SAP.DE", "GC=F", "GLD", "USDTRY=X"]
HORIZONS = [1, 5, 20]
TAUS = np.round(np.arange(0.05, 0.951, 0.05), 2)
COMS = [1, 5, 25, 125]


def load() -> dict[str, pd.DataFrame]:
    service, catalog, out = DataService(), {a.symbol: a for a in get_catalog()}, {}
    for s in DEV_ASSETS:
        df, _ = clean_fetched(service.fetch(catalog[s], cache_only=True))
        out[s] = df.loc[df.index <= CUTOFF].copy()  # sonrası hiç taşınmaz
    return out


def prepare(df: pd.DataFrame, tda: bool = True) -> pd.DataFrame:
    r = np.log(df["price"]).diff()
    r2 = r ** 2
    o, h, lo, c = (df[k].where(df[k] > 0) for k in ("open", "high", "low", "close"))
    gk = 0.5 * np.log(h / lo) ** 2 - (2 * np.log(2) - 1) * np.log(c / o) ** 2
    ranged = gk.clip(lower=0) + np.log(o / c.shift()) ** 2
    # Kapanışı açılışa eşit seride (Yahoo döviz) gün içi aralık kapanıştan SONRAYA aittir: kullanılmaz
    open_stamped = ((c - o).abs() / c).rolling(250, min_periods=20).median() < 5e-4
    usable = np.isfinite(ranged) & (h >= lo) & ~open_stamped & (h > lo)
    ranged = ranged.where(usable, r2)

    f = pd.DataFrame({"r": r, "r2": r2}, index=df.index)
    f["lr"] = r2.expanding(250).mean()
    f["lr_slow"] = r2.ewm(com=500, min_periods=250).mean()
    f["ewma"] = r2.ewm(alpha=0.06, min_periods=20).mean()
    f["roll20"] = r2.rolling(20).mean()
    neg = r2.where(r < 0, 0.0).where(r.notna())
    rng_lr = ranged.expanding(250).mean()
    rng_slow = ranged.ewm(com=500, min_periods=250).mean()
    for k in COMS:
        e = r2.ewm(com=k, min_periods=20).mean()
        g = ranged.ewm(com=k, min_periods=20).mean()
        f[f"x{k}"], f[f"xs{k}"] = e / f["lr"], e / f["lr_slow"]
        f[f"g{k}"], f[f"gs{k}"] = g / rng_lr, g / rng_slow
    f["neg"] = 2 * neg.ewm(com=5, min_periods=20).mean() / f["lr_slow"]
    if tda:
        t = rolling_tda_features(r, TDAParams(40, 1, 3), max_windows=10 ** 6)
        for k in ("tda_h1_toplam", "tda_h0_toplam"):
            f[k] = t[k] / t[k].expanding(250).mean()
    return f


SPECS = {
    "hexp": ("lr", [f"x{k}" for k in COMS]),
    "hexp_slow": ("lr_slow", [f"xs{k}" for k in COMS]),
    "hexp_range": ("lr_slow", [f"xs{k}" for k in COMS] + [f"gs{k}" for k in COMS]),
    "hexp_range_lev": ("lr_slow", [f"xs{k}" for k in COMS] + [f"gs{k}" for k in COMS] + ["neg"]),
    "hexp_range_lev_tda": ("lr_slow", [f"xs{k}" for k in COMS] + [f"gs{k}" for k in COMS]
                           + ["neg", "tda_h1_toplam", "tda_h0_toplam"]),
}


def pooled_variance(F: dict[str, pd.DataFrame], h: int, name: str) -> dict[str, pd.Series]:
    """Merkezlenmiş, varlıklar arası ortak katsayılı varyans modeli; her yıl genişleyen pencereyle."""
    base, cols = SPECS[name]
    parts = []
    for s, f in F.items():
        target = (f["r2"].rolling(h).sum().shift(-h) / (h * f[base])).clip(upper=12.0) - 1
        part = f[cols].clip(upper=12.0) - 1
        part["_y"], part["_s"] = target, s
        part["_end"] = pd.Series(f.index, index=f.index).shift(-h)
        parts.append(part)
    pool = pd.concat(parts)
    out = {s: pd.Series(np.nan, index=f.index) for s, f in F.items()}
    for year in range(2006, CUTOFF.year + 1):
        start, end = pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 31)
        train = pool[(pool["_end"] < start)].dropna(subset=cols + ["_y"])
        if len(train) < 1000:
            continue
        beta, _ = nnls(train[cols].to_numpy(), train["_y"].to_numpy())
        if beta.sum() > 0.995:              # uzun dönem ağırlığı pozitif kalsın → varyans pozitif
            beta *= 0.995 / beta.sum()
        for s, f in F.items():
            m = (f.index >= start) & (f.index <= end)
            ratio = 1 + (f.loc[m, cols].clip(upper=12.0) - 1).to_numpy() @ beta
            out[s].loc[m] = h * f.loc[m, base] * np.maximum(ratio, 0.02)
    return out


def shrunk_drift(r: pd.Series, window: int = 250) -> pd.Series:
    """Pozitif-parça James–Stein: eğilim yalnızca gürültüsünden büyükse korunur."""
    m = r.rolling(window).mean()
    t2 = (m / (r.rolling(window).std() / np.sqrt(window))) ** 2
    return m * (1 - 4 / t2).clip(lower=0)


def aci(e: np.ndarray, h: int, window: int, gamma: float) -> np.ndarray:
    """Kantil başına uyarlanan düzey; geri bildirim h gözlem gecikmeli."""
    out = np.full((len(e), len(TAUS)), np.nan)
    level, prev = TAUS.copy(), {}
    for t in range(len(e)):
        origin = t - h
        if origin in prev and np.isfinite(e[origin]):
            level = np.clip(level + gamma * (TAUS - (e[origin] < prev[origin])), 0.005, 0.995)
        end = t - h + 1
        if end < 250:
            continue
        past = e[max(0, end - window):end]
        past = past[np.isfinite(past)]
        if len(past) >= 250:
            q = np.sort(np.quantile(past, level))
            out[t] = prev[t] = q
    return out


def widen(tau: float, h: int, window: int = 1250) -> float:
    """Örtüşen h adımlı kalıntılarda etkin örneklem ≈ pencere/h: kantil düzeyi dışa açılır."""
    return float(np.clip(0.5 + (tau - 0.5) * (1 + h / window), 0.001, 0.999))


def quantiles(f: pd.DataFrame, h: int, var: pd.Series | None, center: str = "raw",
              window: int | None = 1250, gamma: float = 0.0, correct: bool = False) -> pd.DataFrame:
    y = f["r"].rolling(h).sum().shift(-h)
    scale = np.sqrt(var) if var is not None else pd.Series(1.0, index=f.index)
    mu = h * shrunk_drift(f["r"]) if center.startswith("drift") else pd.Series(0.0, index=f.index)
    e = (y - mu) / scale
    if gamma:
        q = pd.DataFrame(aci(e.to_numpy(), h, window, gamma), index=f.index, columns=TAUS)
    else:
        roll = e.rolling(window, min_periods=250) if window else e.expanding(250)
        q = pd.DataFrame({tau: roll.quantile(widen(tau, h) if correct else tau).shift(h) for tau in TAUS})
    if center in ("zero", "drift0"):
        q = q.sub(q[0.5], axis=0)
    return q.mul(scale, axis=0).add(mu, axis=0)


def pinball(y: np.ndarray, q: np.ndarray) -> np.ndarray:
    d = y[:, None] - q
    return np.maximum(TAUS * d, (TAUS - 1) * d).mean(axis=1)


def evaluate(F: dict[str, pd.DataFrame], h: int, candidates: dict[str, dict[str, pd.DataFrame]]) -> pd.DataFrame:
    rows = {}
    for s, f in F.items():
        y = f["r"].rolling(h).sum().shift(-h)
        ok = np.asarray(f.index >= SCORE_FROM) & y.notna().to_numpy()
        for c in candidates.values():
            ok &= c[s].notna().all(axis=1).to_numpy()
        yy = y.to_numpy()[ok]
        base = pinball(yy, candidates["kosulsuz_1250"][s].to_numpy()[ok]).mean()
        for name, c in candidates.items():
            q = c[s].to_numpy()[ok]
            cov = [np.mean((yy >= q[:, a]) & (yy <= q[:, -1 - a])) * 100 for a in (0, 1, 4)]
            rows.setdefault(name, []).append(
                [(1 - pinball(yy, q).mean() / base) * 100, *cov,
                 np.abs(yy - q[:, len(TAUS) // 2]).mean() / np.abs(yy).mean() * 100])
    table = {}
    for name, values in rows.items():
        a = np.array(values)
        table[name] = {"beceri": a[:, 0].mean(), "en_kotu": a[:, 0].min(), "iyilesen": (a[:, 0] > 0).sum(),
                       "kapsam90": a[:, 1].mean(), "kapsam90_min": a[:, 1].min(), "kapsam90_maks": a[:, 1].max(),
                       "kapsam80": a[:, 2].mean(), "kapsam50": a[:, 3].mean(), "mae_rw_yuzde": a[:, 4].mean()}
    return pd.DataFrame(table).T


def regime_table(F, h, candidates) -> pd.DataFrame:
    """Beceri (iki referansa göre) + sakin / normal / çalkantılı durumda %90 ve %50 kapsamı."""
    acc = {n: {"v1250": [], "vgen": [], "r": [], "w": []} for n in candidates}
    for s, f in F.items():
        y = f["r"].rolling(h).sum().shift(-h)
        state = (f["ewma"] / f["lr_slow"]).to_numpy()
        ok = np.asarray(f.index >= SCORE_FROM) & y.notna().to_numpy() & np.isfinite(state)
        for c in candidates.values():
            ok &= c[s].notna().all(axis=1).to_numpy()
        yy, st = y.to_numpy()[ok], state[ok]
        bins = np.digitize(st, [0.6, 1.2])          # sabit eşikler: sakin / normal / çalkantılı
        loss = {n: pinball(yy, c[s].to_numpy()[ok]).mean() for n, c in candidates.items()}
        for n, c in candidates.items():
            q = c[s].to_numpy()[ok]
            acc[n]["v1250"].append((1 - loss[n] / loss["kosulsuz_1250"]) * 100)
            acc[n]["vgen"].append((1 - loss[n] / loss["kosulsuz_genisleyen"]) * 100)
            acc[n]["r"].append(np.c_[bins, (yy >= q[:, 0]) & (yy <= q[:, -1]), (yy >= q[:, 4]) & (yy <= q[:, -5])])
            acc[n]["w"].append((q[:, -1] - q[:, 0]).mean() / (candidates["kosulsuz_1250"][s].to_numpy()[ok][:, [0, -1]]
                                                              @ [-1, 1]).mean())
    out = {}
    for n, d in acc.items():
        r = np.vstack(d["r"])
        c90 = [r[r[:, 0] == b, 1].mean() * 100 for b in range(3)]
        out[n] = {"beceri": np.mean(d["v1250"]), "en_kotu": np.min(d["v1250"]), "eski_yonteme": np.mean(d["vgen"]),
                  "k90": r[:, 1].mean() * 100, "k50": r[:, 2].mean() * 100, "sakin": c90[0], "normal": c90[1],
                  "calkantili": c90[2], "maks_sapma": max(abs(x - 90) for x in c90), "genislik": np.mean(d["w"])}
    return pd.DataFrame(out).T


def stage3(F) -> dict:
    out = {}
    for h in HORIZONS:
        base = {"kosulsuz_1250": {s: quantiles(f, h, None) for s, f in F.items()},
                "kosulsuz_genisleyen": {s: quantiles(f, h, None, window=None) for s, f in F.items()}}
        pv = {n: pooled_variance(F, h, n) for n in ("hexp", "hexp_range")}
        parts = {}
        for fix, tag in ((False, ""), (True, "+d")):
            parts["E" + tag] = {s: quantiles(f, h, h * f["ewma"], correct=fix) for s, f in F.items()}
            parts["X" + tag] = {s: quantiles(f, h, pv["hexp"][s], correct=fix) for s, f in F.items()}
            parts["R" + tag] = {s: quantiles(f, h, pv["hexp_range"][s], correct=fix) for s, f in F.items()}
            parts["C" + tag] = {s: quantiles(f, h, None, correct=fix) for s, f in F.items()}
            for combo in ("ER", "EX", "RC", "ERC", "EXC"):
                parts[combo + tag] = {s: sum(parts[k + tag][s] for k in combo) / len(combo) for s in F}
        table = regime_table(F, h, {**base, **parts})
        print(f"\n### h={h} AŞAMA 3 tek yapı\n{table.round(2).to_string()}", flush=True)
        out[h] = table.to_dict(orient="index")
    return out


def main() -> None:
    pd.set_option("display.width", 200, "display.max_columns", 20)
    t0 = time.monotonic()
    F = {s: prepare(df) for s, df in load().items()}
    assert all(f.index.max() <= CUTOFF for f in F.values())
    print(f"hazırlık {time.monotonic() - t0:.0f} sn", flush=True)
    record = {"kesim": f"{CUTOFF:%Y-%m-%d}", "puanlama": f"{SCORE_FROM:%Y-%m-%d}", "varliklar": DEV_ASSETS,
              "asama1_olcek": {}, "asama2_merkez_kalibrasyon": {}}
    for h in HORIZONS:
        pv = {name: pooled_variance(F, h, name) for name in SPECS}
        variances = {"ewma": {s: h * f["ewma"] for s, f in F.items()},
                     "roll20": {s: h * f["roll20"] for s, f in F.items()}, **pv,
                     "karisim": {s: 0.5 * h * F[s]["ewma"] + 0.5 * pv["hexp_range_lev"][s] for s in F}}
        cand = {"kosulsuz_1250": {s: quantiles(f, h, None) for s, f in F.items()},
                "kosulsuz_genisleyen": {s: quantiles(f, h, None, window=None) for s, f in F.items()}}
        for name, var in variances.items():
            cand[name] = {s: quantiles(f, h, var[s]) for s, f in F.items()}
        t1 = evaluate(F, h, cand)
        print(f"\n### h={h} AŞAMA 1 ölçek\n{t1.round(2).to_string()}", flush=True)
        record["asama1_olcek"][h] = t1.to_dict(orient="index")

        order = ["ewma", "hexp", "hexp_slow", "hexp_range", "hexp_range_lev", "karisim", "hexp_range_lev_tda"]
        chosen = order[0]
        for name in order[1:]:
            if t1.loc[name, "beceri"] >= t1.loc[chosen, "beceri"] + 0.5:
                chosen = name
        var = variances[chosen]
        options = {"ham": {}, "sifir": {"center": "zero"}, "egilim": {"center": "drift"},
                   "egilim0": {"center": "drift0"}, "pencere500": {"window": 500},
                   "pencere2500": {"window": 2500}, "aci005": {"gamma": 0.005}, "aci02": {"gamma": 0.02}}
        c2 = {"kosulsuz_1250": cand["kosulsuz_1250"]}
        for name, kw in options.items():
            c2[name] = {s: quantiles(f, h, var[s], **kw) for s, f in F.items()}
        t2 = evaluate(F, h, c2)
        print(f"\n### h={h} AŞAMA 2 (ölçek={chosen})\n{t2.round(2).to_string()}", flush=True)
        record["asama2_merkez_kalibrasyon"][h] = {"olcek": chosen, "sonuc": t2.to_dict(orient="index")}
    record["asama3_tek_yapi"] = stage3(F)
    out = ROOT / "reports" / f"gelistirme_olasiliksal__{pd.Timestamp.now():%Y%m%d-%H%M%S}.json"
    with out.open("x", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=1, default=float)
    print(f"\nYazıldı: {out.name} ({time.monotonic() - t0:.0f} sn)")


if __name__ == "__main__":
    main()
