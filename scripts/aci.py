"""aci-v1 doğrulaması: config/protokol_aci_v1.json'u AYNEN uygular.

    uv run python scripts/aci.py dogrula

Kilitli dosyalar commit'lenmemişse çalışmaz. Sonuç reports/dogrulama_aci-v1__<zaman>.json ve kabul kararı
src/finans_paneli/model_data/aci_v1.json dosyasına yazılır. Parametre ayarı yapılmaz.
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
PROTOCOL = ROOT / "config" / "protokol_aci_v1.json"
os.environ["FINANS_CACHE_DIR"] = str(ROOT / "data" / "cache" / "genc_pay")

from finans_paneli import aci  # noqa: E402
from finans_paneli import probabilistic as pr  # noqa: E402
from finans_paneli.cleaning import PRICE_ADJUSTED, clean_fetched  # noqa: E402
from finans_paneli.data import load_cache  # noqa: E402
from finans_paneli.errors import FinansError  # noqa: E402

LOCKED = ["config/protokol_aci_v1.json", "config/genc_pay_evren.json", "scripts/aci.py",
          "src/finans_paneli/aci.py", "src/finans_paneli/probabilistic.py", "src/finans_paneli/cleaning.py"]
VERI_BAS = pd.Timestamp("2010-01-01")
MODEL_OUT = ROOT / "src" / "finans_paneli" / "model_data" / "aci_v1.json"
DUYARLILIK_GAMMA = (0.02, 0.10)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def locked_commit() -> str:
    git("ls-files", "--error-unmatch", *LOCKED)
    if git("status", "--porcelain", "--", *LOCKED):
        raise SystemExit("Kilitli dosyalar commit'lenmemiş; doğrulama çalıştırılmadı.")
    return git("log", "-1", "--format=%H %cI", "--", *LOCKED)


def universe() -> list[str]:
    sys.path.insert(0, str(ROOT / "scripts"))
    from develop_forecast import DEV_ASSETS  # noqa: PLC0415
    v1 = json.loads((ROOT / "config" / "protokol_olasiliksal_v1.json").read_text(encoding="utf-8"))
    seen = set(DEV_ASSETS) | set(v1["dogrulama_varliklari"])
    codes = json.loads((ROOT / "config" / "genc_pay_evren.json").read_text(encoding="utf-8"))["kodlar"]
    return [f"{c}.IS" for c in codes if f"{c}.IS" not in seen]


def load(s: str) -> pd.DataFrame | None:
    res = load_cache("isyatirim", s)
    if res is None:
        return None
    try:
        df, _ = clean_fetched(res, PRICE_ADJUSTED)
    except FinansError:
        return None
    idx = pd.DatetimeIndex(df.index)
    df = df.set_axis(idx.tz_localize(None) if idx.tz is not None else idx)
    return df[df.index >= VERI_BAS]


def per_asset(df: pd.DataFrame, h: int, p: dict) -> dict | None:
    f = pr.prepare(df)
    y = pr.forward(f, h)
    q, qa, _ = aci.history(f, h)
    alt = {g: aci.adjust(q.to_numpy(), aci.scales(q.to_numpy(), y.to_numpy(), h, g)) for g in DUYARLILIK_GAMMA}
    clim = pr.climatology(f, h)
    state = np.sqrt(f["ewma"] / f["uzun"])
    idx = f.index
    ok = ((idx >= pd.Timestamp(p["puanlama"]["baslangic"])) & (idx <= pd.Timestamp(p["puanlama"]["bitis"]))
          & y.notna().to_numpy() & q.notna().all(axis=1).to_numpy() & clim.notna().all(axis=1).to_numpy())
    if ok.sum() < p["evren"]["en_az_tahmin"]:
        return None
    yy = y.to_numpy()[ok]
    out = {"tarih": idx[ok], "durum": state.to_numpy()[ok]}
    lo, hi = pr.BANDS[90]
    for name, qq in (("v1", q.to_numpy()[ok]), ("aci", qa.to_numpy()[ok]), ("ref", clim.to_numpy()[ok]),
                     *((f"aci_g{g}", a[ok]) for g, a in alt.items())):
        out[f"kayip_{name}"] = pr.pinball(yy, qq)
        for level, (a, b) in pr.BANDS.items():
            out[f"isabet{level}_{name}"] = ((yy >= qq[:, a]) & (yy <= qq[:, b])).astype(float)
    return out


def matrices(rows: dict[str, dict], key: str, dates: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    pos = {d: i for i, d in enumerate(dates)}
    val, cnt = np.zeros((len(dates), len(rows))), np.zeros((len(dates), len(rows)))
    for j, r in enumerate(rows.values()):
        ii = np.fromiter((pos[d] for d in r["tarih"]), int)
        val[ii, j], cnt[ii, j] = r[key], 1.0
    return val, cnt


def S(hit: np.ndarray, cnt: np.ndarray) -> float:
    c = cnt.sum(0)
    cov = hit.sum(0)[c > 0] / c[c > 0] * 100
    return float(np.mean(np.abs(cov - 90)))


def summarize(rows: dict[str, dict], p: dict, boot: bool) -> dict:
    dates = pd.DatetimeIndex(sorted(set().union(*(set(r["tarih"]) for r in rows.values()))))
    H1v, C = matrices(rows, "isabet90_v1", dates)
    H1a, _ = matrices(rows, "isabet90_aci", dates)
    Lv, _ = matrices(rows, "kayip_v1", dates)
    La, _ = matrices(rows, "kayip_aci", dates)
    Lr, _ = matrices(rows, "kayip_ref", dates)
    d_hat = S(H1v, C) - S(H1a, C)
    sk_hat = (1 - La.sum() / Lv.sum()) * 100
    covs = lambda name, lv: float(sum(r[f"isabet{lv}_{name}"].sum() for r in rows.values())  # noqa: E731
                                  / sum(len(r["tarih"]) for r in rows.values()) * 100)

    def outside(H):
        c = C.sum(0)
        cov = H.sum(0)[c > 0] / c[c > 0] * 100
        return float(np.mean((cov < 85) | (cov > 95)) * 100)

    res = {"pay": len(rows), "tahmin": int(C.sum()), "tarih": len(dates),
           "S_v1": S(H1v, C), "S_aci": S(H1a, C), "D": d_hat, "beceri_vs_v1": sk_hat,
           "beceri_vs_ref": {"v1": (1 - Lv.sum() / Lr.sum()) * 100, "aci": (1 - La.sum() / Lr.sum()) * 100},
           "kapsam_havuz": {m: {str(lv): covs(m, lv) for lv in pr.BANDS} for m in ("v1", "aci")},
           "disarida_85_95": {"v1": outside(H1v), "aci": outside(H1a)}}
    if boot:
        cfg = p["cikarim"]
        rng = np.random.default_rng(cfg["tohum"])
        n, b = len(dates), cfg["blok_gun"]
        starts = rng.integers(0, n, size=(cfg["tekrar"], int(np.ceil(n / b))))
        idx = ((starts[:, :, None] + np.arange(b)) % n).reshape(cfg["tekrar"], -1)[:, :n]
        ds, ks = np.empty(cfg["tekrar"]), np.empty(cfg["tekrar"])
        for k, ii in enumerate(idx):
            c = C[ii]
            ds[k] = S(H1v[ii], c) - S(H1a[ii], c)
            ks[k] = (1 - La[ii].sum() / Lv[ii].sum()) * 100
        tail = cfg["anlamlilik"] / cfg["hipotez_sayisi"] / 2
        res["D_aralik"] = [float(np.quantile(ds, tail)), float(np.quantile(ds, 1 - tail))]
        res["beceri_aralik"] = [float(np.quantile(ks, tail)), float(np.quantile(ks, 1 - tail))]
        reg = {}
        cut = p["rejim_esikleri"]
        names = ("sakin", "normal", "calkantili")
        allstate = np.concatenate([r["durum"] for r in rows.values()])
        for m in ("v1", "aci"):
            hits = np.concatenate([r[f"isabet90_{m}"] for r in rows.values()])
            grp = np.digitize(allstate, cut)
            reg[m] = {names[g]: float(hits[grp == g].mean() * 100) if (grp == g).any() else None for g in range(3)}
        res["rejim90"] = reg
    return res


def dogrula() -> None:
    p = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    commit = locked_commit()
    syms = universe()
    print(f"kilit {commit[:7]}; aday pay {len(syms)}", flush=True)
    rows = {h: {} for h in p["ufuklar"]}
    jump = {}
    for i, s in enumerate(syms, 1):
        df = load(s)
        if df is None or len(df) < 600:
            continue
        r = np.log(df["price"]).diff()
        jump[s] = bool((r[df.index >= pd.Timestamp("2018-01-01")].abs() > 0.5).any())
        for h in p["ufuklar"]:
            x = per_asset(df, h, p)
            if x is not None:
                rows[h][s] = x
        if i % 50 == 0:
            print(f"  {i}/{len(syms)}", flush=True)

    out = {"ad": p["ad"], "kilit_commit": commit.split()[0], "uretim": pd.Timestamp.now().isoformat(timespec="seconds"),
           "ufuklar": {}}
    kabul = {}
    for h in p["ufuklar"]:
        main = {s: r for s, r in rows[h].items() if not jump[s]}
        res = summarize(main, p, boot=True)
        res["duyarlilik"] = {"buyuk_hareket_dahil": {k: v for k, v in summarize(rows[h], p, False).items()
                                                     if k in ("pay", "D", "beceri_vs_v1", "S_v1", "S_aci")}}
        for g in DUYARLILIK_GAMMA:
            alt = {s: {**r, "isabet90_aci": r[f"isabet90_aci_g{g}"], "kayip_aci": r[f"kayip_aci_g{g}"],
                       **{f"isabet{lv}_aci": r[f"isabet{lv}_aci_g{g}"] for lv in pr.BANDS}} for s, r in main.items()}
            s2 = summarize(alt, p, False)
            res["duyarlilik"][f"gamma_{g}"] = {k: s2[k] for k in ("D", "beceri_vs_v1", "S_aci")}
        k = p["kabul"]
        c90 = res["kapsam_havuz"]["aci"]["90"]
        rej = [x for x in res["rejim90"]["aci"].values() if x is not None]
        kosul = {"H1": res["D_aralik"][0] > 0, "H2": res["beceri_aralik"][0] > -0.5,
                 "kapsam90": k["kapsam90_havuz"][0] <= c90 <= k["kapsam90_havuz"][1],
                 "rejim": max(abs(x - 90) for x in rej) <= k["rejim_sapma_en_fazla"]}
        res["kosullar"] = kosul
        res["kabul"] = all(kosul.values())
        kabul[str(h)] = res["kabul"]
        out["ufuklar"][str(h)] = res
        print(f"h={h}: pay {res['pay']}, S v1 {res['S_v1']:.2f} → ACI {res['S_aci']:.2f}, D {res['D']:.2f} "
              f"[{res['D_aralik'][0]:.2f}, {res['D_aralik'][1]:.2f}], beceri {res['beceri_vs_v1']:.2f} "
              f"[{res['beceri_aralik'][0]:.2f}, {res['beceri_aralik'][1]:.2f}], kapsam90 {c90:.1f}, "
              f"koşullar {kosul} → {'KABUL' if res['kabul'] else 'RET'}", flush=True)

    stamp = pd.Timestamp.now().strftime("%Y%m%d-%H%M%S")
    rep = ROOT / "reports" / f"dogrulama_{p['ad']}__{stamp}.json"
    rep.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    MODEL_OUT.write_text(json.dumps({"ad": p["ad"], "kilit_commit": out["kilit_commit"], "rapor": rep.name,
                                     "kabul": kabul, "gamma": aci.GAMMA, "alfa": aci.ALPHA},
                                    ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"yazıldı: {rep.name}, {MODEL_OUT.name}")


if __name__ == "__main__":
    if sys.argv[1:] != ["dogrula"]:
        raise SystemExit(__doc__)
    dogrula()
