"""GERÇEK ağ erişim kontrolü (testlerden ayrı). Sıralı ve aralıklı istek yapar.

Kullanım:
    uv run python scripts/check_network.py                 # fiyat + arama kontrolü
    uv run python scripts/check_network.py --verify-catalog # ayrıca katalog doğrulaması (yavaş)

Her varlık için önbellek ATLANARAK canlı çekim denenir. Canlı çekim başarısız olup önbellekten
veri gösterilirse bu "BAŞARISIZ (önbellek gösterildi)" olarak raporlanır — başarılı sayılmaz.
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime

from finans_paneli.catalog import resolve
from finans_paneli.cleaning import clean_fetched
from finans_paneli.data import DataService
from finans_paneli.errors import FinansError, RateLimitedError

CHECKS = [
    ("FROTO.IS", "BIST hissesi"),
    ("GARAN.IS", "BIST hissesi"),
    ("XU100.IS", "BIST 100 endeksi"),
    ("AAPL", "ABD hissesi"),
    ("USDTRY=X", "Döviz çifti"),
    ("GC=F", "Altın — vadeli işlem (COMEX, spot değil)"),
]


def check_prices(ds: DataService, pause: float) -> list[dict]:
    rows = []
    for sym, label in CHECKS:
        asset = next(m.asset for m in resolve(sym).matches if m.asset.symbol == sym)
        t0 = time.monotonic()
        row = {"sembol": sym, "tür": label}
        try:
            res = ds.fetch(asset, force=True)
            df, rep = clean_fetched(res)
            live = not res.from_cache
            row.update({
                "sonuç": "BAŞARILI (canlı)" if live else f"BAŞARISIZ (önbellek gösterildi: {res.refresh_error})",
                "kaynak": res.provider_label, "gözlem": rep.rows_clean,
                "son gözlem": f"{df.index[-1]:%Y-%m-%d}",
                "para birimi": res.meta.get("currency"), "borsa": res.meta.get("exchangeName"),
                "tür (sağlayıcı)": res.meta.get("instrumentType")})
        except FinansError as err:
            row.update({"sonuç": f"BAŞARISIZ: {type(err).__name__} — {err.user_message}",
                        "ayrıntı": err.detail[:200]})
        row["süre (sn)"] = round(time.monotonic() - t0, 1)
        rows.append(row)
        print(row, flush=True)
        time.sleep(pause)
    return rows


def check_search(ds: DataService) -> dict:
    t0 = time.monotonic()
    try:
        found = ds.online_search("froto")
        out = {"sorgu": "froto", "sonuç": f"BAŞARILI: {[a.symbol for a in found][:5]}"}
    except FinansError as err:
        out = {"sorgu": "froto", "sonuç": f"BAŞARISIZ: {type(err).__name__} — {err.user_message}",
               "ayrıntı": err.detail[:200]}
    out["süre (sn)"] = round(time.monotonic() - t0, 1)
    print(out, flush=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pause", type=float, default=2.0)
    ap.add_argument("--verify-catalog", action="store_true")
    args = ap.parse_args()
    print(f"Başlangıç: {datetime.now():%Y-%m-%d %H:%M:%S}")
    ds = DataService()
    rows = check_prices(ds, args.pause)
    check_search(ds)
    ok = sum(r["sonuç"].startswith("BAŞARILI") for r in rows)
    print(f"\nÖZET: {ok}/{len(rows)} fiyat kontrolü canlı olarak başarılı.")
    if args.verify_catalog:
        from finans_paneli.catalog_store import save_catalog, verify_catalog

        doc, report = verify_catalog(ds.yahoo.fetch_metadata, pause=args.pause,
                                     stop_on=(RateLimitedError,))
        print({k: len(v) for k, v in report.items()})
        if report["doğrulandı"]:
            path = save_catalog(doc)
            print(f"Katalog kaydedildi: {path}")
        else:
            print("Hiç kayıt doğrulanamadı; katalog değiştirilmedi (son başarılı sürüm kullanılmaya devam eder).")
    return 0 if ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
