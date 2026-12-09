"""olasiliksal-v2 adaylarının sınaması (config/protokol_olasiliksal_v2.json'u AYNEN uygular).

    uv run python scripts/olasiliksal_v2.py indir abd       # Yahoo → data/cache/abd
    uv run python scripts/olasiliksal_v2.py dogrula abd
    uv run python scripts/olasiliksal_v2.py indir canli     # İş Yatırım → data/cache/v2_canli (2027-09-30 sonrası)
    uv run python scripts/olasiliksal_v2.py dogrula canli   # en erken 2027-09-30

Kilitli dosyalar commit'lenmemişse doğrulama çalışmaz.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "config" / "protokol_olasiliksal_v2.json"
DIRS = {"abd": ROOT / "data" / "cache" / "abd", "canli": ROOT / "data" / "cache" / "v2_canli"}
LOCKED = ["config/protokol_olasiliksal_v2.json", "scripts/olasiliksal_v2.py", "src/finans_paneli/olasiliksal_v2.py",
          "src/finans_paneli/probabilistic.py", "src/finans_paneli/cleaning.py", "config/genc_pay_evren.json"]
VERI_BAS = pd.Timestamp("2010-01-01")
NAMES = ("v1", "A", "B", "C")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def locked_commit() -> str:
    git("ls-files", "--error-unmatch", *LOCKED)
    if git("status", "--porcelain", "--", *LOCKED):
        raise SystemExit("Kilitli dosyalar commit'lenmemiş; doğrulama çalıştırılmadı.")
    return git("log", "-1", "--format=%H %cI", "--", *LOCKED)


def setup(which: str):
    os.environ["FINANS_CACHE_DIR"] = str(DIRS[which])
    from finans_paneli import data, probabilistic, olasiliksal_v2, cleaning, errors  # noqa: F401
    return data


def universe(which: str, p: dict) -> list[str]:
    if which == "abd":
        return list(p["sinamalar"]["abd"]["evren"])
    codes = json.loads((ROOT / "config" / "genc_pay_evren.json").read_text(encoding="utf-8"))["kodlar"]
    return [f"{c}.IS" for c in codes]


def check_date(which: str, p: dict) -> None:
    if which == "canli":
        earliest = pd.Timestamp(p["sinamalar"]["canli_bist"]["en_erken_calistirma"])
        if pd.Timestamp.now() < earliest:
            raise SystemExit(f"Canlı BIST sınaması {earliest:%d.%m.%Y} tarihinden önce çalıştırılamaz (protokol).")


def indir(which: str) -> None:
    p = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    check_date(which, p)
    data = setup(which)
    from finans_paneli.errors import FinansError
    if which == "abd":
        from finans_paneli.providers.yahoo import YahooProvider
        prov, name = YahooProvider(), "yahoo"
    else:
        from finans_paneli.providers import isyatirim
        isyatirim.TIMEOUT, isyatirim.START = 90, VERI_BAS
        prov, name = isyatirim.IsYatirimProvider(), "isyatirim"
    todo = [s for s in universe(which, p) if data.load_cache(name, s) is None]
    print(f"kalan {len(todo)}", flush=True)
    for i, s in enumerate(todo, 1):
        for k in range(3):
            try:
                data.save_cache(prov.fetch(s))
                print(f"  {i}/{len(todo)} {s} tamam", flush=True)
                break
            except FinansError as e:
                print(f"  {i}/{len(todo)} {s} hata ({k + 1}): {getattr(e, 'user_message', e)}", flush=True)
                time.sleep(5 * (k + 1))
        time.sleep(1.0)


def per_asset(df: pd.DataFrame, cfg: dict, start: pd.Timestamp, end: pd.Timestamp | None) -> dict:
    from finans_paneli import olasiliksal_v2 as v2
    from finans_paneli import probabilistic as pr
    f = pr.prepare(df)
    garch = v2.garch_scales(f, (1, 5, 20))
    state = np.sqrt(f["ewma"] / f["uzun"]).to_numpy()
    out = {}
    for h in (1, 5, 20):
        y = pr.forward(f, h)
        qs = {"v1": pr.historical(f, h), **{a: v2.historical(f, h, a, garch=garch) for a in v2.ADAYLAR}}
        ok = (f.index >= start) & y.notna().to_numpy()
        if end is not None:
            ok &= f.index <= end
        for q in qs.values():
            ok &= q.notna().all(axis=1).to_numpy()
        if ok.sum() < cfg["en_az_tahmin"]:
            continue
        yy = y.to_numpy()[ok]
        r = {"tarih": f.index[ok], "durum": state[ok]}
        for m, q in qs.items():
            qq = q.to_numpy()[ok]
            r[f"kayip_{m}"] = pr.pinball(yy, qq)
            for lv, (a, b) in pr.BANDS.items():
                r[f"isabet{lv}_{m}"] = ((yy >= qq[:, a]) & (yy <= qq[:, b])).astype(float)
        out[h] = r
    return out


def summarize(rows: dict[str, dict], p: dict) -> dict:
    from finans_paneli import probabilistic as pr
    dates = pd.DatetimeIndex(sorted(set().union(*(set(r["tarih"]) for r in rows.values()))))
    pos = {d: i for i, d in enumerate(dates)}

    def mat(key):
        M = np.zeros((len(dates), len(rows)))
        for j, r in enumerate(rows.values()):
            M[np.fromiter((pos[d] for d in r["tarih"]), int), j] = r[key]
        return M.sum(1)

    cfg = p["cikarim"]
    rng = np.random.default_rng(cfg["tohum"])
    n, b = len(dates), cfg["blok_gun"]
    starts = rng.integers(0, n, size=(cfg["tekrar"], int(np.ceil(n / b))))
    idx = ((starts[:, :, None] + np.arange(b)) % n).reshape(cfg["tekrar"], -1)[:, :n]
    tail = cfg["anlamlilik"] / cfg["hipotez_sayisi"] / 2
    L = {m: mat(f"kayip_{m}") for m in NAMES}
    allstate = np.concatenate([r["durum"] for r in rows.values()])
    grp = np.digitize(allstate, p["rejim_esikleri"])
    names = ("sakin", "normal", "calkantili")
    res = {"pay": len(rows), "tahmin": int(sum(len(r["tarih"]) for r in rows.values())), "adaylar": {}}
    cover, regime = {}, {}
    for m in NAMES:
        cover[m] = {str(lv): float(np.concatenate([r[f"isabet{lv}_{m}"] for r in rows.values()]).mean() * 100)
                    for lv in pr.BANDS}
        hits = np.concatenate([r[f"isabet90_{m}"] for r in rows.values()])
        regime[m] = {names[g]: float(hits[grp == g].mean() * 100) if (grp == g).any() else None for g in range(3)}
    res["v1"] = {"kapsam": cover["v1"], "rejim90": regime["v1"]}
    k = p["kabul"]
    for m in NAMES[1:]:
        sims = (1 - L[m][idx].sum(1) / L["v1"][idx].sum(1)) * 100
        sk = {"nokta": float((1 - L[m].sum() / L["v1"].sum()) * 100), "alt": float(np.quantile(sims, tail)),
              "ust": float(np.quantile(sims, 1 - tail))}
        reg = [x for x in regime[m].values() if x is not None]
        turb, turb1 = regime[m]["calkantili"], regime["v1"]["calkantili"]
        kos = {"beceri": sk["alt"] > 0,
               "kapsam90": k["kapsam90_havuz"][0] <= cover[m]["90"] <= k["kapsam90_havuz"][1],
               "rejim": max(abs(x - 90) for x in reg) <= k["rejim_sapma_en_fazla"],
               "calkantili": turb is None or turb1 is None or abs(turb - 90) <= abs(turb1 - 90)}
        res["adaylar"][m] = {"beceri_vs_v1": sk, "kapsam": cover[m], "rejim90": regime[m], "kosullar": kos,
                             "kabul": all(kos.values())}
    acc = [m for m in NAMES[1:] if res["adaylar"][m]["kabul"]]
    res["secilen"] = max(acc, key=lambda m: res["adaylar"][m]["beceri_vs_v1"]["nokta"]) if acc else None
    return res


def dogrula(which: str) -> None:
    p = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    check_date(which, p)
    commit = locked_commit()
    data = setup(which)
    from finans_paneli.cleaning import PRICE_ADJUSTED, clean_fetched
    from finans_paneli.errors import FinansError
    key = "abd" if which == "abd" else "canli_bist"
    cfg = p["sinamalar"][key]
    start = pd.Timestamp(cfg["puanlama"]["baslangic"])
    end = pd.Timestamp(cfg["puanlama"]["bitis"]) if "bitis" in cfg["puanlama"] else None
    name = "yahoo" if which == "abd" else "isyatirim"
    rows = {1: {}, 5: {}, 20: {}}
    syms = universe(which, p)
    print(f"kilit {commit[:7]}; {which}: {len(syms)} sembol", flush=True)
    for i, s in enumerate(syms, 1):
        res = data.load_cache(name, s)
        if res is None:
            continue
        try:
            df, _ = clean_fetched(res, PRICE_ADJUSTED)
        except FinansError:
            continue
        ix = pd.DatetimeIndex(df.index)
        df = df.set_axis(ix.tz_localize(None) if ix.tz is not None else ix)
        df = df[df.index >= VERI_BAS]
        if len(df) < 1300:
            continue
        for h, r in per_asset(df, cfg, start, end).items():
            rows[h][s] = r
        print(f"  {i}/{len(syms)} {s}", flush=True)
    out = {"ad": p["ad"], "sinama": which, "kilit_commit": commit.split()[0],
           "uretim": pd.Timestamp.now().isoformat(timespec="seconds"), "ufuklar": {}}
    for h in (1, 5, 20):
        r = summarize(rows[h], p)
        out["ufuklar"][str(h)] = r
        print(f"h={h}: pay {r['pay']}, v1 kapsam90 {r['v1']['kapsam']['90']:.1f}, v1 çalkantılı "
              f"{r['v1']['rejim90']['calkantili']}", flush=True)
        for m, x in r["adaylar"].items():
            sk = x["beceri_vs_v1"]
            print(f"   {m}: beceri {sk['nokta']:+.2f} [{sk['alt']:+.2f}, {sk['ust']:+.2f}], kapsam90 "
                  f"{x['kapsam']['90']:.1f}, rejim {({k2: round(v, 1) for k2, v in x['rejim90'].items() if v})}, "
                  f"{x['kosullar']} → {'KABUL' if x['kabul'] else 'ret'}", flush=True)
        print(f"   seçilen: {r['secilen']}", flush=True)
    stamp = pd.Timestamp.now().strftime("%Y%m%d-%H%M%S")
    rep = ROOT / "reports" / f"dogrulama_{p['ad']}_{which}__{stamp}.json"
    rep.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"yazıldı: {rep.name}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) != 2 or args[0] not in ("indir", "dogrula") or args[1] not in DIRS:
        raise SystemExit(__doc__)
    (indir if args[0] == "indir" else dogrula)(args[1])
