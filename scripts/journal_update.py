"""Canlı tahmin günlüğünü panel açılmadan günceller: izleme listesi için bugünkü tahmini yazar,
vadesi dolanları puanlar ve özet basar.

    uv run python scripts/journal_update.py [--assets XU100.IS THYAO.IS ...] [--horizons 1 5 20]

Her iş günü kapanıştan sonra bir kez çalıştırılması yeterlidir (ör. Windows Görev Zamanlayıcı).
Panelle aynı kuralları uygular (journal.live_reason): eski ya da 4 günden eski veriyle tahmin yazılmaz.
Aynı (sembol, fiyat türü, ufuk, köken günü) ikinci kez yazılmaz.
"""

from __future__ import annotations

import argparse
import sys

import pandas as pd

from finans_paneli import journal as jr
from finans_paneli import probabilistic as pr
from finans_paneli.catalog import resolve
from finans_paneli.cleaning import PRICE_ADJUSTED, clean_fetched
from finans_paneli.data import DataService
from finans_paneli.errors import FinansError

WATCHLIST = ["XU100.IS", "XU030.IS", "THYAO.IS", "GARAN.IS", "FROTO.IS", "USDTRY=X", "GC=F", "AAPL"]
HORIZONS = [1, 5, 20]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--assets", nargs="+", default=WATCHLIST)
    ap.add_argument("--horizons", nargs="+", type=int, default=HORIZONS)
    args = ap.parse_args(argv)
    ds, today, failed = DataService(), pd.Timestamp.now().normalize(), 0
    for symbol in args.assets:
        try:
            asset = next(m.asset for m in resolve(symbol).matches if m.asset.symbol == symbol)
            res = ds.fetch(asset)
            df, q = clean_fetched(res, PRICE_ADJUSTED)
        except (StopIteration, FinansError) as exc:
            print(f"{symbol}: alınamadı ({getattr(exc, 'user_message', type(exc).__name__)})")
            failed += 1
            continue
        scored = jr.score_symbol(symbol, PRICE_ADJUSTED, df["price"])
        notes = []
        for h in args.horizons:
            try:
                fc = pr.forecast(df, h)
            except (pr.NotEnoughHistoryError, ValueError) as exc:
                notes.append(f"h={h}: {exc}")
                continue
            reason = jr.live_reason(res.is_demo, res.is_stale, fc.last_date, df.index[-1], today)
            if reason:
                notes.append(f"h={h}: {reason}")
                continue
            new, _ = jr.record(jr.make_entry(symbol, asset.name, PRICE_ADJUSTED, fc, jr.reference(df, h),
                                             res.provider_label, res.fetched_at.isoformat(), q.grade))
            notes.append(f"h={h}: {'yazıldı' if new else 'zaten kayıtlı'}")
        print(f"{symbol} ({res.provider_label}, son {df.index[-1]:%d.%m.%Y}): {scored} yeni puan; " + "; ".join(notes))
    ok, n, bad = jr.verify()
    s = jr.summarize(jr.table())
    print(f"\nGünlük: {n} kayıt, {s.n_scored} puanlanmış, {s.n_pending} bekliyor; zincir "
          f"{'sağlam' if ok else 'BOZUK: ' + bad}.")
    if s.n_scored:
        for level, (hit, m, p) in s.coverage.items():
            print(f"  %{level} aralık: {hit}/{m} = %{hit / m * 100:.1f} (binom p {p:.3f})")
        if s.skill is not None:
            print(f"  koşulsuz dağılıma göre beceri: %{s.skill:+.1f}")
    return 1 if failed or not ok else 0


if __name__ == "__main__":
    sys.exit(main())
