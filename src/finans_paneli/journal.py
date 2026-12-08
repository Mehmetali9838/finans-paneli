"""Canlı tahmin günlüğü: sonuç belli olmadan kayıt, vadesinde puanlama.

Geçmiş test (backtest) modelin geçmişte nasıl çalışacağını ölçer. Bu günlük, tahminin ÜRETİLDİĞİ ANDA
kaydını tutar ve vadesi dolunca gerçekleşenle puanlar: gerçek dünyadaki başarının dürüst ölçüsü.

Dosyalar (``FINANS_JOURNAL_DIR``, varsayılan ``<proje>/data/journal``; git dışında):
* ``tahminler.jsonl``: yalnız eklenir. Anahtar (sembol, fiyat türü, ufuk, köken günü); aynı anahtar ikinci
  kez yazılmaz (ilk kayıt geçerlidir). Her satır bir önceki satırın özetini taşır:
  ``ozet_n = SHA256(ozet_{n−1} + satır)``. Geriye dönük her düzeltme zinciri bozar ve ``verify`` bunu bulur.
* ``puanlar.jsonl``: vadesi dolan tahminlerin puanı (kimlik başına bir kez).

Kayıt kuralı (``live_reason``): demo veri, eski (bayat) veri, 4 günden eski son gözlem ya da geçmişe
çekilmiş bitiş tarihiyle üretilen tahmin kaydedilmez: o durumda sonucun bir kısmı zaten gerçekleşmiştir.

Puanlama: köken gününden sonra seride h gözlem oluşunca y = ln(P_{t+h} / P_t). Oran, puanlama anındaki
seriden alınır (temettü düzeltmesi geçmişi sonradan ölçeklese de oran korunur).
* Pinball kaybı L = (1/19) Σ_τ max(τ(y − q_τ), (τ − 1)(y − q_τ)) (CRPS'nin ayrık yaklaşığının yarısı);
  beceri = 1 − ΣL_model / ΣL_koşulsuz.
* Kapsam: 1{q_alt ≤ y ≤ q_üst} (%50, %80, %90); beklenen orana karşı iki yönlü binom testi.
* PIT: u = F̂(y), kantiller arasında doğrusal ara değer; iyi kalibre edilmiş modelde u tekdüzedir.
Uyarı: ardışık günlerin h günlük vadeleri üst üste biner; isabetler bağımsız değildir, binom testi
iyimser kalır.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import probabilistic as pr

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LEDGER, SCORES = "tahminler.jsonl", "puanlar.jsonl"
GENESIS = "0" * 64
MAX_ORIGIN_AGE_DAYS = 4
_lock = threading.Lock()


def journal_dir() -> Path:
    d = Path(os.environ.get("FINANS_JOURNAL_DIR", PROJECT_ROOT / "data" / "journal"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _canon(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _read(name: str) -> list[dict]:
    path = journal_dir() / name
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def _append(name: str, row: dict) -> None:
    with open(journal_dir() / name, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(_canon(row) + "\n")


def entry_id(symbol: str, basis: str, horizon: int, origin: str) -> str:
    return hashlib.sha256(f"{symbol}|{basis}|{horizon}|{origin}".encode()).hexdigest()[:16]


# ------------------------------------------------------------------ kayıt
def live_reason(is_demo: bool, is_stale: bool, origin: pd.Timestamp, latest_in_data: pd.Timestamp,
                today: pd.Timestamp) -> str:
    """Kaydedilmeme nedeni; "" ise tahmin canlıdır ve kaydedilir."""
    if is_demo:
        return "Demo veriyle üretilen tahmin günlüğe yazılmaz."
    if origin < latest_in_data:
        return "Bitiş tarihi geçmişe çekili: bu tahmin canlı değil, günlüğe yazılmadı."
    if is_stale:
        return "Veri eski (yenilenemedi): sonucun bir kısmı gerçekleşmiş olabilir, günlüğe yazılmadı."
    if (today.normalize() - origin.normalize()).days > MAX_ORIGIN_AGE_DAYS:
        return f"Son gözlem {MAX_ORIGIN_AGE_DAYS} günden eski: tahmin canlı sayılmaz, günlüğe yazılmadı."
    return ""


def make_entry(symbol: str, name: str, basis: str, fc: pr.Forecast, ref: np.ndarray | None,
               source: str, fetched_at: str, grade: str) -> dict:
    origin = f"{fc.last_date:%Y-%m-%d}"
    return {"kimlik": entry_id(symbol, basis, fc.horizon, origin), "sembol": symbol, "ad": name,
            "fiyat_turu": basis, "ufuk": int(fc.horizon), "koken": origin, "koken_fiyat": float(fc.last_price),
            "kayit_utc": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
            "model": pr.coefficients()["ad"], "kantiller": [round(float(x), 8) for x in fc.returns()],
            "referans": None if ref is None else [round(float(x), 8) for x in ref],
            "kaynak": source, "cekilme_utc": fetched_at, "kalite": grade}


def reference(df: pd.DataFrame, horizon: int) -> np.ndarray | None:
    """Kayıt anındaki koşulsuz dağılım (beceri için referans)."""
    row = pr.climatology(pr.prepare(df), horizon).iloc[-1].to_numpy(float)
    return row if np.isfinite(row).all() else None


def record(entry: dict) -> tuple[bool, dict]:
    """Ekler (zincir özetiyle). Aynı kimlik varsa yazmaz ve mevcut kaydı döndürür."""
    with _lock:
        rows = _read(LEDGER)
        for r in rows:
            if r["kimlik"] == entry["kimlik"]:
                return False, r
        prev = rows[-1]["ozet"] if rows else GENESIS
        body = {k: v for k, v in entry.items() if k not in ("onceki", "ozet")}
        row = {**body, "onceki": prev}
        row["ozet"] = hashlib.sha256((prev + _canon(body)).encode()).hexdigest()
        _append(LEDGER, row)
        return True, row


def verify() -> tuple[bool, int, str]:
    """(zincir sağlam mı, satır sayısı, ilk bozuk satırın kimliği)."""
    prev = GENESIS
    rows = _read(LEDGER)
    for r in rows:
        body = {k: v for k, v in r.items() if k not in ("onceki", "ozet")}
        if r.get("onceki") != prev or hashlib.sha256((prev + _canon(body)).encode()).hexdigest() != r.get("ozet"):
            return False, len(rows), r.get("kimlik", "?")
        prev = r["ozet"]
    return True, len(rows), ""


# ------------------------------------------------------------------ puanlama
def pit(y: float, q: np.ndarray) -> float:
    """F̂(y): kantiller arasında doğrusal; uçlarda 0,05'in dışına doğrusal uzatma, [0, 1]'e kırpılır."""
    taus = pr.TAUS
    if y <= q[0]:
        slope = (taus[1] - taus[0]) / max(q[1] - q[0], 1e-12)
        return float(max(0.0, taus[0] - (q[0] - y) * slope))
    if y >= q[-1]:
        slope = (taus[-1] - taus[-2]) / max(q[-1] - q[-2], 1e-12)
        return float(min(1.0, taus[-1] + (y - q[-1]) * slope))
    return float(np.interp(y, q, taus))


def score_entry(entry: dict, price: pd.Series) -> dict | None:
    """Vadesi dolduysa puan; dolmadıysa None. Köken günü seride yoksa puanlanamaz olarak işaretlenir."""
    origin, h = pd.Timestamp(entry["koken"]), int(entry["ufuk"])
    p = price.dropna()
    base = {"kimlik": entry["kimlik"], "puan_utc": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds")}
    if origin not in p.index:
        if len(p) and p.index[-1] > origin + pd.Timedelta(days=3 * h + 10):
            return {**base, "durum": "puanlanamaz", "neden": "köken günü seride yok"}
        return None
    k = p.index.get_loc(origin)
    if k + h >= len(p):
        return None
    y = float(np.log(p.iloc[k + h] / p.iloc[k]))
    q = np.asarray(entry["kantiller"], float)
    out = {**base, "durum": "puanlandı", "vade": f"{p.index[k + h]:%Y-%m-%d}", "y": y,
           "vade_fiyat_orani": float(p.iloc[k + h] / p.iloc[k]),
           "kayip": float(pr.pinball(np.array([y]), q[None, :])[0]), "pit": pit(y, q)}
    for level, (a, b) in pr.BANDS.items():
        out[f"icinde{level}"] = bool(q[a] <= y <= q[b])
    if entry.get("referans"):
        out["kayip_ref"] = float(pr.pinball(np.array([y]), np.asarray(entry["referans"], float)[None, :])[0])
    return out


def score_symbol(symbol: str, basis: str, price: pd.Series) -> int:
    """Bu sembol ve fiyat türünün vadesi dolmuş, henüz puanlanmamış kayıtlarını puanlar; eklenen sayı."""
    with _lock:
        done = {s["kimlik"] for s in _read(SCORES)}
        added = 0
        for e in _read(LEDGER):
            if e["sembol"] != symbol or e["fiyat_turu"] != basis or e["kimlik"] in done:
                continue
            s = score_entry(e, price)
            if s is not None:
                _append(SCORES, s)
                added += 1
        return added


# ------------------------------------------------------------------ özet
@dataclass
class Summary:
    n_total: int
    n_scored: int
    n_pending: int
    coverage: dict[int, tuple[int, int, float]]      # düzey → (isabet, n, binom p)
    skill: float | None                              # %; referanslı puanlarda
    mean_loss: float | None
    pit_hist: list[int]                              # 5 eşit dilim


def binom_two_sided(k: int, n: int, p: float) -> float:
    """Kesin iki yönlü binom p değeri (olasılığı gözlenenden büyük olmayan sonuçların toplamı)."""
    from math import comb
    if n == 0:
        return 1.0
    probs = np.array([comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)])
    return float(min(1.0, probs[probs <= probs[k] * (1 + 1e-9)].sum()))


def table(symbol: str | None = None, basis: str | None = None) -> pd.DataFrame:
    """Kayıtlar + puanlar (kimlikle birleşik)."""
    rows = [e for e in _read(LEDGER) if (symbol is None or e["sembol"] == symbol)
            and (basis is None or e["fiyat_turu"] == basis)]
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows).set_index("kimlik")
    scores = pd.DataFrame(_read(SCORES))
    if len(scores):
        df = df.join(scores.drop_duplicates("kimlik").set_index("kimlik"), how="left")
    return df


def summarize(df: pd.DataFrame) -> Summary:
    if df.empty:
        return Summary(0, 0, 0, {}, None, None, [0] * 5)
    sc = df[df.get("durum", pd.Series(index=df.index, dtype=object)) == "puanlandı"] if "durum" in df else df.iloc[:0]
    cov = {}
    for level in pr.BANDS:
        col = f"icinde{level}"
        hits = int(sc[col].astype(bool).sum()) if col in sc else 0
        cov[level] = (hits, len(sc), binom_two_sided(hits, len(sc), level / 100))
    skill = None
    if "kayip_ref" in sc and sc["kayip_ref"].notna().any():
        m = sc["kayip_ref"].notna()
        skill = float((1 - sc.loc[m, "kayip"].sum() / sc.loc[m, "kayip_ref"].sum()) * 100)
    hist = (np.histogram(sc["pit"].astype(float), bins=5, range=(0, 1))[0].tolist() if len(sc) else [0] * 5)
    n_pending = int((~df.index.isin(sc.index)).sum() - (df.get("durum") == "puanlanamaz").sum()
                    if "durum" in df else len(df))
    return Summary(len(df), len(sc), n_pending, cov, skill,
                   float(sc["kayip"].mean()) if len(sc) else None, hist)
