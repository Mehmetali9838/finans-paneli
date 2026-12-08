"""Kısa geçmişli (yeni halka arz) paylar için olasılıksal tahmin: veri, envanter ve doğrulama.

    uv run python scripts/genc_pay.py evren      # İş Yatırım pay listesi → config/genc_pay_evren.json
    uv run python scripts/genc_pay.py indir      # süre bütçeli, kaldığı yerden sürer
    uv run python scripts/genc_pay.py envanter   # yalnız sayılar: ilk işlem tarihi, gözlem, veri sorunu
    uv run python scripts/genc_pay.py dogrula    # KİLİTLİ protokolü uygular (bkz. config/protokol_genc_pay_v1.json)

Envanter getiri, oynaklık ya da tahmin başarısına bakmaz: protokol bunlar görülmeden kilitlenir.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EVREN = ROOT / "config" / "genc_pay_evren.json"
PROTOCOL = ROOT / "config" / "protokol_genc_pay_v1.json"
LIST_URL = "https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/Temel-Degerler-Ve-Oranlar.aspx"
os.environ["FINANS_CACHE_DIR"] = str(ROOT / "data" / "cache" / "genc_pay")

from finans_paneli import genc_pay as gp  # noqa: E402
from finans_paneli import probabilistic as pr  # noqa: E402
from finans_paneli.cleaning import PRICE_ADJUSTED, clean_fetched  # noqa: E402
from finans_paneli.data import load_cache, save_cache  # noqa: E402
from finans_paneli.errors import FinansError  # noqa: E402
from finans_paneli.kisa_gecmis import min_history  # noqa: E402
from finans_paneli.providers import isyatirim  # noqa: E402

LOCKED = ["config/protokol_genc_pay_v1.json", "config/genc_pay_evren.json", "scripts/genc_pay.py",
          "src/finans_paneli/genc_pay.py", "src/finans_paneli/kisa_gecmis.py",
          "src/finans_paneli/probabilistic.py", "src/finans_paneli/cleaning.py"]
YAS_DILIMLERI = [20, 60, 250]
VERI_BAS = pd.Timestamp("2010-01-01")   # havuz 5 yıl geriye bakar, puanlama 2015'te başlar: öncesi gerekmez


def evren() -> None:
    import requests
    r = requests.get(LIST_URL, headers=isyatirim.HEADERS, timeout=60)
    r.raise_for_status()
    codes = sorted(set(re.findall(r"sirket-karti\.aspx\?hisse=([A-Z0-9]{3,6})", r.text)))
    if len(codes) < 300:
        raise SystemExit(f"Liste beklenenden kısa ({len(codes)}); sayfa biçimi değişmiş olabilir.")
    EVREN.write_text(json.dumps({"kaynak": LIST_URL, "cekilme": pd.Timestamp.now(tz="Europe/Istanbul")
                                 .isoformat(timespec="seconds"), "not": "Bugün işlem gören paylar; borsadan "
                                 "çıkmış paylar yok (hayatta kalma yanlılığı).", "kodlar": codes},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(codes)} kod yazıldı: {EVREN}")


def symbols() -> list[str]:
    return [f"{c}.IS" for c in json.loads(EVREN.read_text(encoding="utf-8"))["kodlar"]]


def indir(budget_s: float, pause_s: float, tries: int = 3) -> None:
    """Sıralı ve sabırlı: sunucu yavaşken 90 sn bekler, başarısız isteği artan aralıkla en çok 3 kez dener."""
    isyatirim.TIMEOUT = 90
    isyatirim.START = VERI_BAS              # yanıt süresi aralıkla orantılı (sunucu yavaş)
    prov = isyatirim.IsYatirimProvider()
    todo = [s for s in symbols() if load_cache("isyatirim", s) is None]
    print(f"kalan {len(todo)} / {len(symbols())}", flush=True)
    t0, failed = time.monotonic(), []
    for i, s in enumerate(todo, 1):
        if time.monotonic() - t0 > budget_s:
            print("süre bütçesi doldu; yeniden çalıştırınca sürer", flush=True)
            break
        t1, err = time.monotonic(), None
        for k in range(tries):
            try:
                save_cache(prov.fetch(s))
                err = None
                break
            except FinansError as e:
                err = getattr(e, "user_message", str(e))
                if "boş" in str(e) or "döndürmedi" in str(err):
                    break                              # veri yok: tekrar denemenin anlamı yok
                time.sleep(10 * (k + 1))
        if err:
            failed.append((s, err))
        print(f"  {i}/{len(todo)} {s} {'HATA ' + err if err else 'tamam'} ({time.monotonic() - t1:.0f} sn)",
              flush=True)
        time.sleep(pause_s)
    print(f"bitti: {len(todo) - len(failed)} yeni, {len(failed)} başarısız: {[s for s, _ in failed]}", flush=True)


def envanter() -> None:
    rows = []
    for s in symbols():
        res = load_cache("isyatirim", s)
        if res is None:
            rows.append({"sembol": s, "durum": "yok"})
            continue
        p = res.data["adj_close"].dropna()
        p = p[(p > 0) & (p.index.tz_localize(None) >= VERI_BAS)]
        jumps = int((np.log(p).diff().abs() > 0.5).sum())
        rows.append({"sembol": s, "durum": "var", "ilk": p.index[0].tz_localize(None).normalize(),
                     "son": p.index[-1].tz_localize(None).normalize(), "gozlem": len(p), "buyuk_sicrama": jumps})
    df = pd.DataFrame(rows)
    var = df[df.durum == "var"]
    print(f"Evren {len(df)}, verisi olan {len(var)}, yok {int((df.durum == 'yok').sum())}")
    print(f"İş Yatırım verisinin en erken başlangıcı: {var.ilk.min():%d.%m.%Y}")
    yil = var.ilk.dt.year
    print("İlk işlem yılına göre pay sayısı:")
    print(yil.value_counts().sort_index().to_string())
    print(f"|günlük log getiri| > 0,5 içeren pay: {int((var.buyuk_sicrama > 0).sum())}")
    out = ROOT / "data" / "cache" / "genc_pay" / "envanter.json"
    var.assign(ilk=var.ilk.dt.strftime("%Y-%m-%d"), son=var.son.dt.strftime("%Y-%m-%d")).to_json(
        out, orient="records", force_ascii=False, indent=1)
    print(f"yazıldı: {out}")


# ------------------------------------------------------------------------------- doğrulama (kilitli)
def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def locked_commit() -> str:
    git("ls-files", "--error-unmatch", *LOCKED)
    if git("status", "--porcelain", "--", *LOCKED):
        raise SystemExit("Kilitli dosyalar commit'lenmemiş; doğrulama çalıştırılmadı.")
    return git("log", "-1", "--format=%H %cI", "--", *LOCKED)


def load_all() -> tuple[dict, dict, dict]:
    """sembol → temiz fiyat tablosu; yeni listelenmiş mi; veri hatası (büyük sıçrama) var mı."""
    data = {}
    for s in symbols():
        res = load_cache("isyatirim", s)
        if res is None:
            continue
        try:
            df, _ = clean_fetched(res, PRICE_ADJUSTED)
        except FinansError:
            continue
        idx = df.index.tz_localize(None) if df.index.tz is not None else df.index
        df = df[idx >= VERI_BAS]                # 2010 öncesi indirilmiş seriler de aynı kesimle
        if len(df) > gp.EN_AZ_GOZLEM + 2:
            data[s] = df
    first = {s: df.index[0].tz_localize(None) if df.index.tz is not None else df.index[0] for s, df in data.items()}
    start = min(first.values())
    yeni = {s: first[s] >= start + gp.YENI_LISTE_PAYI for s in data}
    jump = {s: bool((np.log(df["price"]).diff().abs() > 0.5).any()) for s, df in data.items()}
    return data, yeni, jump


def block_bootstrap(total: np.ndarray, count: np.ndarray, cfg: dict) -> tuple[float, float, float]:
    """Tarih bloklu (dairesel) yeniden örnekleme (olasılıksal v1 doğrulamasıyla aynı)."""
    rng = np.random.default_rng(cfg["tohum"])
    n, b = len(total), cfg["blok_gun"]
    starts = rng.integers(0, n, size=(cfg["tekrar"], int(np.ceil(n / b))))
    idx = ((starts[:, :, None] + np.arange(b)) % n).reshape(cfg["tekrar"], -1)[:, :n]
    sims = total[idx].sum(1) / count[idx].sum(1) * 100
    tail = cfg["anlamlilik"] / cfg["hipotez_sayisi"] / 2
    return float(total.sum() / count.sum() * 100), float(np.quantile(sims, tail)), float(np.quantile(sims, 1 - tail))


def score(protocol: dict, data: dict, yeni: dict, h: int) -> dict:
    P = protocol["puanlanan_tahminler"]
    tables = {s: gp.table(df, h, yeni[s]) for s, df in data.items()}
    months = pd.date_range(pd.Timestamp(P["baslangic"]).to_period("M").to_timestamp(), P["bitis"], freq="MS")
    pools = {k: gp.pool_quantiles(list(tables.values()), months, k) for k in ("genc_z", "olgun_z", "genc_y")}
    start, end = pd.Timestamp(P["baslangic"]), pd.Timestamp(P["bitis"])
    rows = []
    for s, t in tables.items():
        if not yeni[s]:
            continue
        ok = ((t["yas"] >= gp.EN_AZ_GOZLEM) & (t["yas"] < min_history(h)) & (t["tarih"] >= start)
              & (t["tarih"] <= end) & t["y"].notna() & t["olcek"].notna() & np.isfinite(t["olcek"]))
        if ok.any():
            rows.append(t[ok].assign(sembol=s))
    r = pd.concat(rows, ignore_index=True)
    m = gp.month_of(r["tarih"])
    Q = {k: v.drop(columns="n").reindex(m).to_numpy(float) for k, v in pools.items()}
    ok = np.all([np.isfinite(q).all(1) for q in Q.values()], axis=0)
    r, Q = r[ok].reset_index(drop=True), {k: q[ok] for k, q in Q.items()}
    y, sc = r["y"].to_numpy(), r["olcek"].to_numpy()[:, None]
    tabs = {"model": sc * Q["genc_z"], "A": sc * Q["olgun_z"], "B": Q["genc_y"]}
    loss = {k: pr.pinball(y, q) for k, q in tabs.items()}
    out = {"tahmin": int(len(r)), "pay": int(r["sembol"].nunique()),
           "tarih": [f"{r.tarih.min():%Y-%m-%d}", f"{r.tarih.max():%Y-%m-%d}"],
           "havuz_n_son_ay": {k: int(v["n"].iloc[-1]) for k, v in pools.items()}}
    days = r["tarih"].to_numpy()
    for name, ref in (("H1_beceri_vs_B", "B"), ("H2_beceri_vs_A", "A")):
        d = pd.Series((loss[ref] - loss["model"]) / loss[ref].mean(), index=days).groupby(level=0)
        out[name] = dict(zip(("nokta", "alt", "ust"),
                             block_bootstrap(d.sum().to_numpy(), d.size().to_numpy(), protocol["cikarim"])))
    for k, q in tabs.items():
        out[f"kapsam_{k}"] = {str(lv): float(np.mean((y >= q[:, a]) & (y <= q[:, b])) * 100)
                              for lv, (a, b) in pr.BANDS.items()}
    a, b = pr.BANDS[90]
    hit = (y >= tabs["model"][:, a]) & (y <= tabs["model"][:, b])
    dil = np.digitize(r["yas"].to_numpy(), YAS_DILIMLERI[1:])
    out["yas_dilimi_kapsam90"] = {lbl: float(hit[dil == i].mean() * 100) if (dil == i).any() else None
                                  for i, lbl in enumerate(["20-59", "60-249", "250+"])}
    out["yas_dilimi_n"] = {lbl: int((dil == i).sum()) for i, lbl in enumerate(["20-59", "60-249", "250+"])}
    out["yil_kapsam90"] = {str(yr): float(hit[r.tarih.dt.year == yr].mean() * 100)
                           for yr in sorted(r.tarih.dt.year.unique())}
    sapma = max(abs(v - 90) for v in out["yas_dilimi_kapsam90"].values() if v is not None)
    k = {"H1_alt_sinir_pozitif": out["H1_beceri_vs_B"]["alt"] > 0,
         "kapsam90_aralikta": 87 <= out["kapsam_model"]["90"] <= 93,
         "yas_dilimi_sapmasi": sapma <= 5}
    out["kontroller"] = {a: bool(v) for a, v in k.items()}
    out["kabul"] = all(k.values())
    return out


def dondur(data: dict, yeni: dict, kabul: dict, commit: str) -> dict:
    """Panel için: her h = 1..20 adımın en güncel genç z havuzu kantilleri."""
    m = pd.DatetimeIndex([pd.Timestamp.now().normalize() + pd.Timedelta(days=1)])
    kant, n = {}, {}
    for h in range(1, 21):
        pool = gp.pool_quantiles([gp.table(df, h, yeni[s]) for s, df in data.items()], m, "genc_z")
        kant[str(h)] = [float(x) for x in pool.drop(columns="n").iloc[0]]
        n[str(h)] = int(pool["n"].iloc[0])
    model = {"ad": gp.AD, "kilit_commit": commit, "uretim": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
             "havuz_tarihi": f"{m[0]:%Y-%m-%d}", "havuz_n": n, "kabul": kabul, "kantiller": kant}
    gp.MODEL_PATH.write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8")
    return model


def dogrula() -> None:
    commit = locked_commit()
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    data, yeni, jump = load_all()
    primary = {s: df for s, df in data.items() if not jump[s]}
    print(f"pay {len(data)}, yeni listelenmiş {sum(yeni.values())}, dışlanan (veri hatası) {sum(jump.values())}",
          flush=True)
    rec = {"protokol": protocol["ad"], "kilit_commit": commit,
           "uretim": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
           "pay": len(data), "yeni_listelenmis": int(sum(yeni.values())),
           "dislanan": sorted(s for s in data if jump[s]), "ufuklar": {}, "duyarlilik_dislanan_dahil": {}}
    for h in protocol["ufuklar"]:
        res = rec["ufuklar"][str(h)] = score(protocol, primary, yeni, h)
        sens = score(protocol, data, yeni, h)
        rec["duyarlilik_dislanan_dahil"][str(h)] = {k: sens[k] for k in ("tahmin", "H1_beceri_vs_B",
                                                                         "H2_beceri_vs_A", "kapsam_model", "kabul")}
        print(f"h={h} " + json.dumps(res, ensure_ascii=False), flush=True)
    kabul = {h: rec["ufuklar"][h]["kabul"] for h in rec["ufuklar"]}
    model = dondur(primary, yeni, kabul, commit)
    rec["panel_modeli"] = {"havuz_tarihi": model["havuz_tarihi"], "havuz_n": model["havuz_n"], "kabul": kabul}
    path = ROOT / "reports" / f"dogrulama_{protocol['ad']}__{pd.Timestamp.now():%Y%m%d-%H%M%S}.json"
    with path.open("x", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    print(f"Yazıldı: {path.name}; panel modeli: {gp.MODEL_PATH.name}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("adim", choices=["evren", "indir", "envanter", "dogrula"])
    ap.add_argument("--butce", type=float, default=3600)
    ap.add_argument("--ara", type=float, default=1.0)
    a = ap.parse_args()
    if a.adim == "evren":
        evren()
    elif a.adim == "indir":
        indir(a.butce, a.ara)
    elif a.adim == "envanter":
        envanter()
    else:
        dogrula()
    return 0


if __name__ == "__main__":
    sys.exit(main())
