"""oynaklik-gbm-v1: eğitim (2022 sonuna kadar) ve doğrulama (2023-2026, v1'de görülmemiş paylar).

    uv run python scripts/oynaklik.py dogrula

config/protokol_oynaklik_gbm_v1.json'u AYNEN uygular; kilitli dosyalar commit'lenmemişse çalışmaz.
Hiperparametre araması yoktur (oynaklik_gbm.PARAMS önceden sabit).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "config" / "protokol_oynaklik_gbm_v1.json"
GENC = ROOT / "data" / "cache" / "genc_pay"
os.environ["FINANS_CACHE_DIR"] = str(GENC)

from finans_paneli import oynaklik_gbm as og  # noqa: E402
from finans_paneli.cleaning import PRICE_ADJUSTED, clean_fetched  # noqa: E402
from finans_paneli.data import load_cache  # noqa: E402
from finans_paneli.errors import FinansError  # noqa: E402
from finans_paneli.risk import HAR_LAGS, MIN_OBS, har_frame  # noqa: E402

LOCKED = ["config/protokol_oynaklik_gbm_v1.json", "config/genc_pay_evren.json", "scripts/oynaklik.py",
          "src/finans_paneli/oynaklik_gbm.py", "src/finans_paneli/risk.py", "src/finans_paneli/cleaning.py"]
VERI_BAS = pd.Timestamp("2010-01-01")
MODEL_DIR = ROOT / "src" / "finans_paneli" / "model_data"
HAR_COLS = [f"rv{d}" for d in HAR_LAGS]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def locked_commit() -> str:
    git("ls-files", "--error-unmatch", *LOCKED)
    if git("status", "--porcelain", "--", *LOCKED):
        raise SystemExit("Kilitli dosyalar commit'lenmemiş; doğrulama çalıştırılmadı.")
    return git("log", "-1", "--format=%H %cI", "--", *LOCKED)


def codes() -> list[str]:
    return [f"{c}.IS" for c in json.loads((ROOT / "config" / "genc_pay_evren.json").read_text(encoding="utf-8"))["kodlar"]]


def seen_by_v1() -> set[str]:
    sys.path.insert(0, str(ROOT / "scripts"))
    from develop_forecast import DEV_ASSETS  # noqa: PLC0415
    v1 = json.loads((ROOT / "config" / "protokol_olasiliksal_v1.json").read_text(encoding="utf-8"))
    return set(DEV_ASSETS) | set(v1["dogrulama_varliklari"])


def load(s: str) -> pd.DataFrame | None:
    res = load_cache("isyatirim", s)
    if res is None:
        return None
    try:
        df, _ = clean_fetched(res, PRICE_ADJUSTED)
    except FinansError:
        return None
    df = og._naive(df)
    return df[df.index >= VERI_BAS]


def load_market() -> pd.DataFrame:
    os.environ["FINANS_CACHE_DIR"] = str(ROOT / "data" / "cache")
    try:
        res = load_cache("yahoo", "XU100.IS")
    finally:
        os.environ["FINANS_CACHE_DIR"] = str(GENC)
    df, _ = clean_fetched(res, PRICE_ADJUSTED)
    return og.market_frame(df)


def har_walk(df: pd.DataFrame, origins: pd.DatetimeIndex, step: int) -> pd.DataFrame:
    """Paneldeki HAR'ın ilerleyen köken sınaması: genişleyen pencere, ``step`` günde bir yeniden kestirim,
    yalnız hedefi kökenden önce bilinen satırlarla. κ kendi eğitim artıklarından."""
    r = np.log(df["price"]).diff()
    f = har_frame(r).dropna(subset=HAR_COLS)
    known = f.dropna()
    pos = {d: i for i, d in enumerate(f.index)}
    out = pd.DataFrame(index=origins, columns=["har_y", "har_k"], dtype=float)
    last_fit, b, kappa = -10 ** 9, None, np.nan
    for d in origins:
        i = pos.get(d)
        if i is None:
            continue
        if i - last_fit >= step:
            cutoff = f.index[max(i - og.H, 0)]                   # hedefi d'de bilinen satırlar: köken < d−h
            tr = known[known.index < cutoff]
            if len(tr) >= MIN_OBS - og.H:
                A = np.column_stack([np.ones(len(tr)), tr[HAR_COLS].to_numpy()])
                b = np.linalg.lstsq(A, tr["y"].to_numpy(), rcond=None)[0]
                kappa = float(np.mean(np.exp(2 * (tr["y"].to_numpy() - A @ b))))
            else:
                b = None
            last_fit = i
        if b is not None:
            out.loc[d] = [b[0] + f.loc[d, HAR_COLS].to_numpy() @ b[1:], kappa]
    return out


def block_ci(Lm: np.ndarray, Lb: np.ndarray, cfg: dict) -> tuple[float, float, float]:
    """Tarih × pay kayıp matrisleri (eksik = 0, aynı yerlerde) → beceri (%) ve Bonferroni aralığı."""
    rng = np.random.default_rng(cfg["tohum"])
    n, b = Lm.shape[0], cfg["blok_gun"]
    a, c = Lm.sum(1), Lb.sum(1)
    starts = rng.integers(0, n, size=(cfg["tekrar"], int(np.ceil(n / b))))
    idx = ((starts[:, :, None] + np.arange(b)) % n).reshape(cfg["tekrar"], -1)[:, :n]
    sims = (1 - a[idx].sum(1) / c[idx].sum(1)) * 100
    tail = cfg["anlamlilik"] / cfg["hipotez_sayisi"] / 2
    return float((1 - a.sum() / c.sum()) * 100), float(np.quantile(sims, tail)), float(np.quantile(sims, 1 - tail))


def dogrula() -> None:
    from sklearn.ensemble import HistGradientBoostingRegressor
    import joblib

    p = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    commit = locked_commit()
    market = load_market()
    seen = seen_by_v1()
    e = p["egitim"]
    fit_end, k_end = pd.Timestamp(e["model_koken_bitis"]), pd.Timestamp(e["kappa_koken_bitis"])
    t0, t1 = pd.Timestamp(p["puanlama"]["baslangic"]), pd.Timestamp(p["puanlama"]["bitis"])
    train, kap, test = [], [], []
    syms = codes()
    print(f"kilit {commit[:7]}; evren {len(syms)}", flush=True)
    for i, s in enumerate(syms, 1):
        df = load(s)
        if df is None or len(df) < 300:
            continue
        f = og.features(df, market)
        f = f[np.isfinite(f["y"])]
        tr = f[f.index <= fit_end].iloc[::e["seyreltme"]]
        train.append(tr)
        kap.append(f[(f.index > fit_end) & (f.index <= k_end)].iloc[::e["seyreltme"]])
        if s not in seen:
            r = np.log(df["price"]).diff()
            jump = bool((r[df.index >= pd.Timestamp("2018-01-01")].abs() > 0.5).any())
            te = f[(f.index >= t0) & (f.index <= t1)]
            if len(te):
                hw = har_walk(df, te.index, p["har"]["yeniden_kestirim_gun"])
                te = te.join(hw).assign(pay=s, sicrama=jump)
                test.append(te)
        if i % 100 == 0:
            print(f"  {i}/{len(syms)}", flush=True)

    T = pd.concat(train)
    K = pd.concat(kap)
    X = pd.concat(test)
    print(f"eğitim satırı {len(T)}, κ satırı {len(K)}, sınama satırı {len(X)}", flush=True)

    gbm = HistGradientBoostingRegressor(**og.PARAMS).fit(T[og.FEATURES], T["y"])
    kappa_g = float(np.mean(np.exp(2 * (K["y"] - gbm.predict(K[og.FEATURES])))))
    Tl = T.dropna(subset=["lv5", "lv20", "lv60"])
    A = np.column_stack([np.ones(len(Tl)), Tl[["lv5", "lv20", "lv60"]].to_numpy()])
    bp = np.linalg.lstsq(A, Tl["y"].to_numpy(), rcond=None)[0]
    Kl = K.dropna(subset=["lv5", "lv20", "lv60"])
    kappa_p = float(np.mean(np.exp(2 * (Kl["y"] - bp[0] - Kl[["lv5", "lv20", "lv60"]].to_numpy() @ bp[1:]))))

    X["rv"] = np.exp(2 * X["y"])
    X["v_gbm"] = og.variance(gbm, kappa_g, X)
    X["v_har"] = np.exp(2 * X["har_y"]) * X["har_k"]
    X["v_hav"] = np.exp(2 * (bp[0] + X[["lv5", "lv20", "lv60"]].to_numpy() @ bp[1:])) * kappa_p
    ok = (X["rv"] >= p["dislama"]["en_kucuk_rv"]) & X[["v_gbm", "v_har", "v_hav"]].notna().all(axis=1)
    X = X[ok]
    n_pay = X.groupby("pay").size()
    X = X[X["pay"].isin(n_pay[n_pay >= p["dislama"]["en_az_tahmin"]].index)]
    for m in ("gbm", "har", "hav"):
        X[f"L_{m}"] = og.qlike(X["rv"].to_numpy(), X[f"v_{m}"].to_numpy())
        X[f"E_{m}"] = (0.5 * np.log(X[f"v_{m}"]) - X["y"]) ** 2

    def mats(D: pd.DataFrame, col: str) -> np.ndarray:
        return D.pivot_table(index=D.index, columns="pay", values=col, aggfunc="sum").fillna(0).to_numpy()

    main = X[~X["sicrama"]]
    cfg = p["cikarim"]
    res = {"pay": int(main["pay"].nunique()), "tahmin": len(main), "kappa_gbm": kappa_g, "kappa_havuz": kappa_p,
           "egitim_satiri": len(T)}
    Lg = mats(main, "L_gbm")
    for name, col in (("H1_vs_har", "L_har"), ("H2_vs_havuz_har", "L_hav")):
        pt, lo, hi = block_ci(Lg, mats(main, col), cfg)
        res[name] = {"nokta": pt, "alt": lo, "ust": hi}
    res["ort_rv_bolu_var"] = {m: float((main["rv"] / main[f"v_{m}"]).mean()) for m in ("gbm", "har", "hav")}
    res["mse_log"] = {m: float(main[f"E_{m}"].mean()) for m in ("gbm", "har", "hav")}
    yr = main.index.year
    res["yillara_gore_beceri_vs_har"] = {str(y): float((1 - main.loc[yr == y, "L_gbm"].sum()
                                                         / main.loc[yr == y, "L_har"].sum()) * 100)
                                          for y in sorted(set(yr))}
    lvl = main["lv20"] - main["lv250"]
    grp = pd.cut(lvl, [-np.inf, np.log(0.75), np.log(1.33), np.inf], labels=["sakin", "normal", "calkantili"])
    res["duruma_gore_beceri_vs_har"] = {str(g): float((1 - main.loc[grp == g, "L_gbm"].sum()
                                                       / main.loc[grp == g, "L_har"].sum()) * 100)
                                        for g in ("sakin", "normal", "calkantili") if (grp == g).any()}
    res["paylarin_yuzde_kaci_iyilesti"] = float(
        (main.groupby("pay")["L_gbm"].mean() < main.groupby("pay")["L_har"].mean()).mean() * 100)
    res["sicrama_dahil_beceri_vs_har"] = float((1 - X["L_gbm"].sum() / X["L_har"].sum()) * 100)
    k = p["kabul"]
    kosul = {"H1": res["H1_vs_har"]["alt"] > 0,
             "kalibrasyon": k["ort_rv_bolu_var"][0] <= res["ort_rv_bolu_var"]["gbm"] <= k["ort_rv_bolu_var"][1]}
    res["kosullar"], res["kabul"] = kosul, all(kosul.values())

    from sklearn.inspection import permutation_importance
    sub = main.sample(min(20000, len(main)), random_state=1)
    imp = permutation_importance(gbm, sub[og.FEATURES], sub["y"], n_repeats=3, random_state=1)
    res["girdi_onemi"] = dict(sorted(((f, float(v)) for f, v in zip(og.FEATURES, imp.importances_mean)),
                                     key=lambda x: -x[1]))

    stamp = pd.Timestamp.now().strftime("%Y%m%d-%H%M%S")
    out = {"ad": og.AD, "kilit_commit": commit.split()[0], "uretim": pd.Timestamp.now().isoformat(timespec="seconds"),
           "ufuk": og.H, "sonuc": res}
    rep = ROOT / "reports" / f"dogrulama_{og.AD}__{stamp}.json"
    rep.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    joblib.dump(gbm, MODEL_DIR / "oynaklik_gbm_v1.joblib", compress=3)
    (MODEL_DIR / "oynaklik_gbm_v1.json").write_text(json.dumps(
        {"ad": og.AD, "kilit_commit": out["kilit_commit"], "rapor": rep.name, "kabul": res["kabul"],
         "kappa": kappa_g, "girdiler": og.FEATURES}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k2: res[k2] for k2 in ("pay", "tahmin", "H1_vs_har", "H2_vs_havuz_har", "ort_rv_bolu_var",
                                             "mse_log", "kosullar", "kabul")}, ensure_ascii=False, indent=1))
    print(f"yazıldı: {rep.name}")


if __name__ == "__main__":
    if sys.argv[1:] != ["dogrula"]:
        raise SystemExit(__doc__)
    dogrula()
