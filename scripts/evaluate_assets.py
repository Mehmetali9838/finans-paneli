"""Sabit değerlendirme düzenini (config/degerlendirme_standart.json) varlıklarda çalıştırır.

    uv run python scripts/evaluate_assets.py [--assets FROTO.IS ...] [--horizons 5]

Veri önce yerel önbellekten okunur (yoksa sağlayıcıdan çekilir). Sonuçlar
``reports/degerlendirme_<ad>[_kismi]__<zaman>.json`` (tam kayıt) ve ``.md`` (özet) olarak
YENİ dosyalara yazılır; mevcut raporun üzerine asla yazılmaz.
Bu betik test sonuçlarına göre HİÇBİR parametre seçmez.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from finans_paneli.catalog import resolve
from finans_paneli.cleaning import clean_fetched, slice_dates
from finans_paneli.data import DataService
from finans_paneli.errors import FinansError
from finans_paneli.evaluation import (DM_CAVEATS, EvalConfig, InsufficientDataError,
                                      result_record, walk_forward)
from finans_paneli.features import base_features
from finans_paneli.tda import PROFILES, TDAParams, rolling_tda_features

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "degerlendirme_standart.json"


def md_table(df: pd.DataFrame) -> str:
    cells = lambda r: "| " + " | ".join("—" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v) for v in r) + " |"  # noqa: E731
    return "\n".join([cells(df.columns), "|" + "---|" * len(df.columns), *(cells(r) for r in df.itertuples(index=False))])


def load_series(ds: DataService, symbol: str):
    asset = next(m.asset for m in resolve(symbol).matches if m.asset.symbol == symbol)
    try:
        res = ds.fetch(asset, cache_only=True)
    except FinansError:
        res = ds.fetch(asset)
    df, rep = clean_fetched(res)
    return asset, res, df, rep


def fingerprint(price: pd.Series) -> str:
    days = pd.DatetimeIndex(price.index).strftime("%Y-%m-%d")
    return hashlib.sha256(",".join(days).encode() + price.to_numpy(dtype=float).tobytes()).hexdigest()


def write_new(folder: Path, stem: str, json_text: str, md_text: str) -> str:
    """Raporu yeni bir ada yazar (dışlayıcı oluşturma: var olan dosya ezilemez)."""
    base = f"{stem}__{pd.Timestamp.now(tz='Europe/Istanbul'):%Y%m%d-%H%M%S}"
    n = 1
    while True:
        name = base if n == 1 else f"{base}-{n}"
        js, md = folder / f"{name}.json", folder / f"{name}.md"
        n += 1
        if js.exists() or md.exists():
            continue
        with js.open("x", encoding="utf-8") as f:
            f.write(json_text)
        with md.open("x", encoding="utf-8") as f:
            f.write(md_text)
        return name


def main() -> None:
    cfg_all = json.loads(CONFIG.read_text(encoding="utf-8"))
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", nargs="*", default=cfg_all["varliklar"])
    ap.add_argument("--horizons", nargs="*", type=int, default=cfg_all["ufuklar"])
    args = ap.parse_args()

    tcfg = cfg_all["tda"]
    tda_params = TDAParams(tcfg["window"], tcfg["delay"], tcfg["dim"])
    max_windows = PROFILES[tcfg["profil"]]["max_windows"]
    ds = DataService()
    records, rows = [], []
    for sym in args.assets:
        asset, res, full, rep = load_series(ds, sym)
        df = slice_dates(full, cfg_all["baslangic"], full.index[-1])
        price = df["price"]
        data_info = {"sembol": sym, "ad": asset.name, "tur": asset.instrument_type,
                     "kaynak": res.provider_label, "cekilme_zamani": res.fetched_at.isoformat(),
                     "onbellek_durumu": res.cache_status, "eski_mi": res.is_stale,
                     "para_birimi": res.meta.get("currency"), "gozlem": len(price),
                     "ilk": f"{price.index[0]:%Y-%m-%d}", "son": f"{price.index[-1]:%Y-%m-%d}",
                     "tamamlanmamis_son_gun_cikarildi": rep.incomplete_last_dropped or None,
                     "fiyat_turu": rep.price_basis, "veri_sha256": fingerprint(price)}
        t0 = time.monotonic()
        tda = rolling_tda_features(np.log(price).diff(), tda_params, max_windows=max_windows)
        base = base_features(price)
        print(f"{sym}: {len(price)} gözlem, TDA {time.monotonic() - t0:.1f} sn", flush=True)
        for h in args.horizons:
            ecfg = EvalConfig(horizon=h, **cfg_all["model"])
            t1 = time.monotonic()
            try:
                ev = walk_forward(price, base, tda, ecfg)
            except InsufficientDataError as exc:
                print(f"  h={h}: YETERSİZ VERİ — {exc}", flush=True)
                records.append({"veri": data_info, "ufuk": h, "hata": str(exc)})
                continue
            rec = result_record(ev, data_info, {**tcfg, "max_windows": max_windows})
            records.append(rec)
            test = ev.metrics[ev.metrics["Dönem"] == "Test"].set_index("Model")
            tc = ev.tda_comparison["Test"]
            rows.append({
                "Varlık": sym, "h": h, "Test n": int(test["n"].iloc[0]),
                "Test aralığı": f"{test['Başlangıç'].iloc[0]} → {test['Bitiş'].iloc[0]}",
                **{f"MAE {m}": round(float(test.loc[m, 'MAE (%)']), 3) for m in test.index},
                **{f"Yön {m}": (None if np.isnan(test.loc[m, 'Yön doğruluğu (%)'])
                                else round(float(test.loc[m, 'Yön doğruluğu (%)']), 1)) for m in test.index},
                "Hep-yukarı (%)": round(ev.info["test_up_share"], 1),
                **{f"ŷ>0 {m}": round(float(test.loc[m, 'ŷ>0 oranı (%)']), 1) for m in test.index
                   if not np.isnan(test.loc[m, 'ŷ>0 oranı (%)'])},
                "ΔMAE (TDA'sız−TDA'lı)": round(tc["MAE farkı (TDA'sız − TDA'lı, puan)"], 4),
                "DM_HLN": None if np.isnan(tc["DM (HLN, >0 TDA lehine)"]) else round(tc["DM (HLN, >0 TDA lehine)"], 2),
                "DM p (yaklaşık)": None if np.isnan(tc["DM p (yaklaşık)"]) else round(tc["DM p (yaklaşık)"], 3),
                "Son gözlem": data_info["son"]})
            print(f"  h={h}: {time.monotonic() - t1:.0f} sn, ΔMAE={rows[-1]['ΔMAE (TDA\'sız−TDA\'lı)']}, "
                  f"DM p={rows[-1]['DM p (yaklaşık)']}", flush=True)

    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    name = cfg_all["ad"]
    partial = set(args.assets) != set(cfg_all["varliklar"]) or set(args.horizons) != set(cfg_all["ufuklar"])
    json_text = json.dumps({"duzen": cfg_all, "kismi": partial, "varliklar": args.assets, "ufuklar": args.horizons,
                            "kayitlar": records}, ensure_ascii=False, indent=1, default=str)
    table = pd.DataFrame(rows)
    md = [f"# Sabit değerlendirme: {name}", "", cfg_all["aciklama"], "",
          f"Üretim: {pd.Timestamp.now(tz='Europe/Istanbul'):%Y-%m-%d %H:%M} TSİ. Hedef: h gözlem ileri log getiri. "
          "Ölçüler test döneminde, tüm modeller için ORTAK tarihlerde. MAE yüzde puan (log getiri ×100).", "",
          md_table(table) if len(table) else "(sonuç yok)", "",
          "## DM testi varsayımları", *[f"- {c}" for c in DM_CAVEATS]]
    written = write_new(out, f"degerlendirme_{name}" + ("_kismi" if partial else ""), json_text, "\n".join(md))
    print(f"Yazıldı: reports/{written}.json / .md")


if __name__ == "__main__":
    main()
