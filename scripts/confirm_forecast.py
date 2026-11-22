"""olasiliksal-v1 doğrulaması: config/protokol_olasiliksal_v1.json'u aynen uygular.

    uv run python scripts/confirm_forecast.py fetch     # süre bütçeli, kaldığı yerden sürer
    uv run python scripts/confirm_forecast.py evaluate

Protokol, model ve bu betik commit'lenmemişse çalışmayı reddeder; rapora commit kimliği yazılır.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "config" / "protokol_olasiliksal_v1.json"
LOCKED = ["config/protokol_olasiliksal_v1.json", "scripts/confirm_forecast.py",
          "src/finans_paneli/probabilistic.py", "src/finans_paneli/cleaning.py",
          "src/finans_paneli/model_data/olasiliksal_v1.json"]
os.environ["FINANS_CACHE_DIR"] = str(ROOT / "data" / "cache" / "dogrulama")

from finans_paneli import probabilistic as pr  # noqa: E402
from finans_paneli.catalog import get_catalog  # noqa: E402
from finans_paneli.cleaning import clean_fetched  # noqa: E402
from finans_paneli.data import DataService, load_cache  # noqa: E402
from finans_paneli.errors import FinansError, RateLimitedError  # noqa: E402


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def locked_commit() -> str:
    git("ls-files", "--error-unmatch", *LOCKED)
    if git("status", "--porcelain", "--", *LOCKED):
        raise SystemExit("Kilitli dosyalar commit'lenmemiş; doğrulama çalıştırılmadı.")
    return git("log", "-1", "--format=%H %cI", "--", *LOCKED)


def fetch(protocol: dict, budget_s: float) -> None:
    service, catalog = DataService(), {a.symbol: a for a in get_catalog()}
    todo = [s for s in protocol["dogrulama_varliklari"] if load_cache("yahoo", s) is None]
    print(f"kalan {len(todo)} / {len(protocol['dogrulama_varliklari'])}")
    t0, failed = time.monotonic(), []
    for symbol in todo:
        if time.monotonic() - t0 > budget_s:
            break
        try:
            service.fetch(catalog[symbol])
        except RateLimitedError:
            print("429: durduruldu, daha sonra sürdürün")
            break
        except FinansError as err:
            failed.append(f"{symbol}: {type(err).__name__}")
        time.sleep(1.5)
    left = [s for s in protocol["dogrulama_varliklari"] if load_cache("yahoo", s) is None]
    print(f"kalan {len(left)}; bu turda başarısız: {failed}")


def group_of(symbol: str) -> str:
    if symbol.endswith(".IS"):
        return "BIST"
    if symbol.endswith(("=X", "=F")):
        return "Döviz"
    return "Yabancı hisse/endeks"


def block_bootstrap(total: np.ndarray, count: np.ndarray, cfg: dict) -> tuple[float, float, float]:
    """Tarih bloklu (dairesel) yeniden örnekleme: aynı günün varlıkları ve örtüşen hedefler birlikte kalır."""
    rng = np.random.default_rng(cfg["tohum"])
    n, b = len(total), cfg["blok_gun"]
    starts = rng.integers(0, n, size=(cfg["tekrar"], int(np.ceil(n / b))))
    idx = ((starts[:, :, None] + np.arange(b)) % n).reshape(cfg["tekrar"], -1)[:, :n]
    sims = total[idx].sum(1) / count[idx].sum(1) * 100
    tail = cfg["anlamlilik"] / cfg["hipotez_sayisi"] / 2
    return float(total.sum() / count.sum() * 100), float(np.quantile(sims, tail)), float(np.quantile(sims, 1 - tail))


def score(protocol: dict, series: dict, h: int) -> dict:
    start, end = pd.Timestamp(protocol["puanlama"]["baslangic"]), pd.Timestamp(protocol["puanlama"]["bitis"])
    prev_start = pd.Timestamp(protocol["referans_eski"]["koken_baslangici"])
    by_asset, diffs, flags, old_diffs = {}, [], [], []
    for symbol, f in series.items():
        y = pr.forward(f, h)
        q, ref = pr.historical(f, h), pr.climatology(f, h)
        old_y = y.where(f.index >= prev_start).expanding(pr.MIN_RESIDUALS)
        old = pd.DataFrame({t: old_y.quantile(t).shift(h) for t in pr.TAUS})
        ok = np.asarray((f.index >= start) & (f.index <= end)) & y.notna().to_numpy()
        for table in (q, ref, old):
            ok &= table.notna().all(axis=1).to_numpy()
        if ok.sum() < protocol["dislama"]["en_az_tahmin"]:
            continue
        yy, qq, days = y.to_numpy()[ok], q.to_numpy()[ok], f.index[ok]
        loss = pr.pinball(yy, qq)
        loss_ref, loss_old = pr.pinball(yy, ref.to_numpy()[ok]), pr.pinball(yy, old.to_numpy()[ok])
        state = (f["ewma"] / f["uzun"]).to_numpy()[ok]
        row = {"regime": np.digitize(state, protocol["rejim_esikleri"])}
        res = {"grup": group_of(symbol), "n": int(ok.sum()),
               "beceri": float((1 - loss.mean() / loss_ref.mean()) * 100),
               "beceri_eski": float((1 - loss.mean() / loss_old.mean()) * 100),
               "mae_medyan": float(np.abs(yy - qq[:, pr.MEDIAN]).mean() * 100),
               "mae_degisim_yok": float(np.abs(yy).mean() * 100)}
        for name, table in (("yeni", qq), ("ref", ref.to_numpy()[ok]), ("eski", old.to_numpy()[ok])):
            for level, (a, b) in pr.BANDS.items():
                hit = (yy >= table[:, a]) & (yy <= table[:, b])
                row[f"{name}{level}"] = hit
                res[f"kapsam_{name}{level}"] = float(hit.mean() * 100)
        by_asset[symbol] = res
        flags.append(pd.DataFrame(row))
        diffs.append(pd.Series((loss_ref - loss) / loss_ref.mean(), index=days))
        old_diffs.append(pd.Series((loss_old - loss) / loss_old.mean(), index=days))

    def pooled(parts: list[pd.Series]) -> tuple[float, float, float]:
        g = pd.concat(parts).groupby(level=0)
        return block_bootstrap(g.sum().to_numpy(), g.size().to_numpy(), protocol["cikarim"])

    cells = pd.concat(flags, ignore_index=True)
    out = {"varlik": len(by_asset), "tahmin": int(len(cells)),
           "beceri": dict(zip(("nokta", "alt", "ust"), pooled(diffs))),
           "beceri_eski": dict(zip(("nokta", "alt", "ust"), pooled(old_diffs))),
           "iyilesen_varlik": sum(r["beceri"] > 0 for r in by_asset.values())}
    for name in ("yeni", "ref", "eski"):
        out[f"kapsam_{name}"] = {str(k): float(cells[f"{name}{k}"].mean() * 100) for k in pr.BANDS}
        out[f"rejim90_{name}"] = [float(cells.loc[cells["regime"] == b, f"{name}90"].mean() * 100) for b in range(3)]
        out[f"rejim_sapma_{name}"] = max(abs(x - 90) for x in out[f"rejim90_{name}"])
    table = pd.DataFrame(by_asset).T
    out["gruplar"] = {g: {"varlik": int(len(t)), "beceri": float(t["beceri"].mean()),
                          "kapsam90": float(t["kapsam_yeni90"].mean())} for g, t in table.groupby("grup")}
    out["mae_orani"] = float(np.mean([r["mae_medyan"] / r["mae_degisim_yok"] for r in by_asset.values()]) * 100)
    rule = protocol["kabul"]
    checks = {
        "beceri_alt_sinir_pozitif": out["beceri"]["alt"] > 0,
        "kapsam90_aralikta": rule["kapsam90"][0] <= out["kapsam_yeni"]["90"] <= rule["kapsam90"][1],
        "rejim_sapmasi": out["rejim_sapma_yeni"] <= rule["rejim_sapma_en_fazla"],
        "hicbir_grup_kotu_degil": all(g["beceri"] >= rule["grup_beceri_en_az"] for g in out["gruplar"].values()),
    }
    out["kontroller"] = {k: bool(v) for k, v in checks.items()}
    out["dogrulandi"] = all(out["kontroller"].values())
    out["varliklar"] = by_asset
    return out


def evaluate(protocol: dict, commit: str) -> None:
    service, catalog = DataService(), {a.symbol: a for a in get_catalog()}
    kept, excluded, hashes = {}, {}, {}
    limit, since = protocol["dislama"]["gunluk_hareket_siniri"], protocol["dislama"]["hareket_denetimi_baslangici"]
    for symbol in protocol["dogrulama_varliklari"]:
        try:
            res = service.fetch(catalog[symbol], cache_only=True)
        except FinansError as err:
            excluded[symbol] = f"veri alınamadı: {err.user_message}"
            continue
        df, _ = clean_fetched(res)
        hashes[symbol] = {"sha256": hashlib.sha256(df["price"].to_numpy().tobytes()).hexdigest(),
                          "cekilme": res.fetched_at.isoformat(), "son": f"{df.index[-1]:%Y-%m-%d}"}
        r = np.log(df["price"]).diff()
        jumps = r[(r.index >= since) & (r.abs() > limit)]
        if len(jumps):
            excluded[symbol] = "veri kalitesi: " + ", ".join(f"{d:%Y-%m-%d} {v:+.2f}" for d, v in jumps.head(4).items())
            kept[symbol] = (pr.prepare(df), False)
        else:
            kept[symbol] = (pr.prepare(df), True)
    primary = {s: f for s, (f, ok) in kept.items() if ok}
    record = {"protokol": protocol["ad"], "kilit_commit": commit,
              "uretim": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
              "dislanan": excluded, "veri": hashes, "ufuklar": {}, "duyarlilik_dislanan_dahil": {}}
    everyone = {s: f for s, (f, _) in kept.items()}
    for h in protocol["ufuklar"]:
        res = record["ufuklar"][str(h)] = score(protocol, primary, h)
        sens = score(protocol, everyone, h)
        record["duyarlilik_dislanan_dahil"][str(h)] = {k: sens[k] for k in ("varlik", "beceri", "dogrulandi")}
        print(f"h={h} " + json.dumps({k: v for k, v in res.items() if k != "varliklar"}, ensure_ascii=False))
        print(f"  duyarlılık: {record['duyarlilik_dislanan_dahil'][str(h)]}", flush=True)
    path = ROOT / "reports" / f"dogrulama_{protocol['ad']}__{pd.Timestamp.now():%Y%m%d-%H%M%S}.json"
    with path.open("x", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=1)
    print(f"Dışlanan: {excluded}\nYazıldı: {path.name}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["fetch", "evaluate"])
    ap.add_argument("--budget", type=float, default=520.0)
    args = ap.parse_args()
    commit = locked_commit()
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    if args.step == "fetch":
        fetch(protocol, args.budget)
    else:
        evaluate(protocol, commit)


if __name__ == "__main__":
    main()
