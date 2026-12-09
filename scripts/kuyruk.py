"""kuyruk-gbm-v1: 5 günde %10'dan fazla düşüş olasılığı; eğitim (2021-11'e kadar) ve doğrulama (2023-2026).

    uv run python scripts/kuyruk.py dogrula

config/protokol_kuyruk_gbm_v1.json'u AYNEN uygular; kilitli dosyalar commit'lenmemişse çalışmaz.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import oynaklik as base  # noqa: E402  (veri yükleme, evren, bootstrap; FINANS_CACHE_DIR'i de ayarlar)

from finans_paneli import kuyruk as ky  # noqa: E402
from finans_paneli import probabilistic as pr  # noqa: E402

PROTOCOL = ROOT / "config" / "protokol_kuyruk_gbm_v1.json"
LOCKED = ["config/protokol_kuyruk_gbm_v1.json", "config/genc_pay_evren.json", "scripts/kuyruk.py",
          "scripts/oynaklik.py", "src/finans_paneli/kuyruk.py", "src/finans_paneli/oynaklik_gbm.py",
          "src/finans_paneli/probabilistic.py", "src/finans_paneli/cleaning.py"]
MODEL_DIR = ROOT / "src" / "finans_paneli" / "model_data"


def locked_commit() -> str:
    base.git("ls-files", "--error-unmatch", *LOCKED)
    if base.git("status", "--porcelain", "--", *LOCKED):
        raise SystemExit("Kilitli dosyalar commit'lenmemiş; doğrulama çalıştırılmadı.")
    return base.git("log", "-1", "--format=%H %cI", "--", *LOCKED)


def reliability(p: np.ndarray, e: np.ndarray, bins=(0, .01, .02, .05, .1, .2, 1.0)) -> list[dict]:
    out = []
    for a, b in zip(bins[:-1], bins[1:]):
        m = (p >= a) & (p < b)
        if m.any():
            out.append({"aralik": f"{a:g}-{b:g}", "n": int(m.sum()), "ort_olasilik": float(p[m].mean() * 100),
                        "gerceklesen": float(e[m].mean() * 100)})
    return out


def dogrula() -> None:
    from sklearn.ensemble import HistGradientBoostingClassifier
    import joblib

    p = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    commit = locked_commit()
    market = base.load_market()
    seen = base.seen_by_v1()
    e = p["egitim"]
    fit_end, c_end = pd.Timestamp(e["model_koken_bitis"]), pd.Timestamp(e["kalibrasyon_koken_bitis"])
    t0, t1 = pd.Timestamp(p["puanlama"]["baslangic"]), pd.Timestamp(p["puanlama"]["bitis"])
    train, cal, test = [], [], []
    syms = base.codes()
    print(f"kilit {commit[:7]}; evren {len(syms)}", flush=True)
    for i, s in enumerate(syms, 1):
        df = base.load(s)
        if df is None or len(df) < 600:
            continue
        idx = df.index
        pos = np.arange(len(df))
        tr_rows = pos[idx <= c_end][::e["seyreltme"]]
        te_rows = pos[(idx >= t0) & (idx <= t1)] if s not in seen else np.array([], int)
        f = ky.frame(df, market, np.concatenate([tr_rows, te_rows]))
        clim = f["e"].rolling(pr.WINDOW, min_periods=pr.MIN_RESIDUALS).mean().shift(ky.H)
        f["p_iklim"] = clim
        part = f.iloc[tr_rows]
        part = part[part["e"].notna() & part["p_fhs"].notna()]
        train.append(part[part.index <= fit_end])
        cal.append(part[part.index > fit_end])
        if len(te_rows):
            r = np.log(df["price"]).diff()
            jump = bool((r[idx >= pd.Timestamp("2018-01-01")].abs() > 0.5).any())
            te = f.iloc[te_rows]
            test.append(te[te["e"].notna() & te["p_fhs"].notna() & te["p_iklim"].notna()].assign(pay=s, sicrama=jump))
        if i % 100 == 0:
            print(f"  {i}/{len(syms)}", flush=True)

    T, C, X = pd.concat(train), pd.concat(cal), pd.concat(test)
    print(f"eğitim {len(T)} (olay %{T['e'].mean() * 100:.2f}), kalibrasyon {len(C)}, sınama {len(X)}", flush=True)
    clf = HistGradientBoostingClassifier(**ky.PARAMS).fit(T[ky.FEATURES], T["e"].astype(int))
    X["p_gbm"] = clf.predict_proba(X[ky.FEATURES])[:, 1]
    C_p = clf.predict_proba(C[ky.FEATURES])[:, 1]

    n_pay = X.groupby("pay").size()
    X = X[X["pay"].isin(n_pay[n_pay >= p["dislama"]["en_az_tahmin"]].index)]
    for m in ("gbm", "fhs", "iklim"):
        X[f"B_{m}"] = ky.brier(X[f"p_{m}"], X["e"])
        X[f"LL_{m}"] = -(X["e"] * np.log(np.clip(X[f"p_{m}"], 1e-4, 1)) +
                         (1 - X["e"]) * np.log(np.clip(1 - X[f"p_{m}"], 1e-4, 1)))
    main = X[~X["sicrama"]]

    def mats(col: str) -> np.ndarray:
        return main.pivot_table(index=main.index, columns="pay", values=col, aggfunc="sum").fillna(0).to_numpy()

    cfg = p["cikarim"]
    res = {"pay": int(main["pay"].nunique()), "tahmin": len(main), "olay_orani": float(main["e"].mean() * 100),
           "egitim_satiri": len(T), "egitim_olay_orani": float(T["e"].mean() * 100),
           "kalibrasyon_donemi": {"ort_olasilik": float(C_p.mean() * 100), "gerceklesen": float(C["e"].mean() * 100)}}
    Bg = mats("B_gbm")
    for name, col in (("H1_vs_fhs", "B_fhs"), ("H2_vs_iklim", "B_iklim")):
        pt, lo, hi = base.block_ci(Bg, mats(col), cfg)
        res[name] = {"nokta": pt, "alt": lo, "ust": hi}
    res["fhs_vs_iklim"] = float((1 - main["B_fhs"].sum() / main["B_iklim"].sum()) * 100)
    res["log_kayip"] = {m: float(main[f"LL_{m}"].mean()) for m in ("gbm", "fhs", "iklim")}
    res["ort_olasilik_bolu_oran"] = {m: float(main[f"p_{m}"].mean() / main["e"].mean()) for m in ("gbm", "fhs", "iklim")}
    res["guvenilirlik"] = {m: reliability(main[f"p_{m}"].to_numpy(), main["e"].to_numpy()) for m in ("gbm", "fhs")}
    yr = main.index.year
    res["yillara_gore_vs_fhs"] = {str(y): float((1 - main.loc[yr == y, "B_gbm"].sum()
                                                  / main.loc[yr == y, "B_fhs"].sum()) * 100) for y in sorted(set(yr))}
    res["sicrama_dahil_vs_fhs"] = float((1 - X["B_gbm"].sum() / X["B_fhs"].sum()) * 100)
    k = p["kabul"]
    kosul = {"H1": res["H1_vs_fhs"]["alt"] > 0,
             "kalibrasyon": k["ort_olasilik_bolu_oran"][0] <= res["ort_olasilik_bolu_oran"]["gbm"]
             <= k["ort_olasilik_bolu_oran"][1]}
    res["kosullar"], res["kabul"] = kosul, all(kosul.values())

    stamp = pd.Timestamp.now().strftime("%Y%m%d-%H%M%S")
    out = {"ad": ky.AD, "kilit_commit": commit.split()[0], "uretim": pd.Timestamp.now().isoformat(timespec="seconds"),
           "olay": "5 işlem gününde ln(P_t+5/P_t) < ln(0,90)", "sonuc": res}
    rep = ROOT / "reports" / f"dogrulama_{ky.AD}__{stamp}.json"
    rep.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    joblib.dump(clf, MODEL_DIR / "kuyruk_gbm_v1.joblib", compress=3)
    (MODEL_DIR / "kuyruk_gbm_v1.json").write_text(json.dumps(
        {"ad": ky.AD, "kilit_commit": out["kilit_commit"], "rapor": rep.name, "kabul": res["kabul"],
         "girdiler": ky.FEATURES}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k2: res[k2] for k2 in ("pay", "tahmin", "olay_orani", "H1_vs_fhs", "H2_vs_iklim", "fhs_vs_iklim",
                                             "ort_olasilik_bolu_oran", "kosullar", "kabul")}, ensure_ascii=False, indent=1))
    print(f"yazıldı: {rep.name}")


if __name__ == "__main__":
    if sys.argv[1:] != ["dogrula"]:
        raise SystemExit(__doc__)
    dogrula()
