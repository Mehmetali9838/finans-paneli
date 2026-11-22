"""Yerel katalog deposu: kaynak/sürüm/güncelleme tarihi ile JSON; son başarılı sürüm korunur.

Öncelik sırası:
1. ``data/catalog/local_catalog.json``   — doğrulama betiğiyle güncellenmiş yerel kopya
2. ``data/catalog/local_catalog.json.bak`` — önceki başarılı sürüm (1 bozuksa)
3. paket içi tohum ``catalog_data/local_catalog.json`` (sürüm kontrolünde)

Güncelleme atomiktir: yeni sürüm geçici dosyaya yazılır, ayrıştırılarak doğrulanır, mevcut sürüm
``.bak``'a alınır ve sonra yer değiştirilir. Herhangi bir adım başarısız olursa eski sürüm kalır.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Callable

from .catalog import ALTIN_ETF, ALTIN_VADELI, DOVIZ, ENDEKS, FON, HISSE, SOURCE_USER, Asset

SEED_PATH = Path(__file__).parent / "catalog_data" / "local_catalog.json"
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Katalog türü → Yahoo instrumentType
EXPECTED_INSTRUMENT = {HISSE: {"EQUITY"}, ENDEKS: {"INDEX"}, DOVIZ: {"CURRENCY"},
                       ALTIN_VADELI: {"FUTURE"}, ALTIN_ETF: {"ETF"}}
# Yahoo instrumentType → katalog türü (kullanıcının girdiği semboller için)
INSTRUMENT_LABEL = {"EQUITY": HISSE, "INDEX": ENDEKS, "CURRENCY": DOVIZ, "ETF": "ETF",
                    "FUTURE": "Vadeli işlem", "MUTUALFUND": FON, "CRYPTOCURRENCY": "Kripto"}


class CatalogError(Exception):
    pass


@dataclass(frozen=True)
class CatalogInfo:
    assets: tuple[Asset, ...]
    version: str
    updated_at: str
    source: str
    membership_note: str
    path: str
    origin: str
    n_verified: int
    warnings: tuple[str, ...] = field(default_factory=tuple)


def user_catalog_path() -> Path:
    base = Path(os.environ.get("FINANS_CATALOG_DIR", PROJECT_ROOT / "data" / "catalog"))
    return base / "local_catalog.json"


def parse_catalog(doc: dict) -> tuple[Asset, ...]:
    if not isinstance(doc, dict) or "assets" not in doc or "markets" not in doc:
        raise CatalogError("Katalog biçimi geçersiz (assets/markets yok).")
    markets = doc["markets"]
    out, seen = [], set()
    for i, e in enumerate(doc["assets"]):
        try:
            m = markets.get(e.get("market", ""), {})
            sym = e["symbol"]
            if sym.upper() in seen:
                raise CatalogError(f"Yinelenen sembol: {sym}")
            seen.add(sym.upper())
            out.append(Asset(
                symbol=sym, name=e["name"], instrument_type=e["type"],
                exchange=e.get("exchange", m.get("exchange", "bilinmiyor")),
                country=e.get("country", m.get("country", "bilinmiyor")),
                currency=e.get("currency", m.get("currency", "bilinmiyor")),
                provider=e.get("provider", "yahoo"),
                calendar=e.get("calendar", m.get("calendar", "")),
                unit=e.get("unit", ""), aliases=tuple(e.get("aliases", ())), note=e.get("note", ""),
                market=e.get("market", ""),
                provider_exchange=e.get("provider_exchange", m.get("provider_exchange", "")),
                verified=bool(e.get("verified", False)), verified_at=e.get("verified_at", ""),
                provider_name=e.get("provider_name", "")))
        except KeyError as exc:
            raise CatalogError(f"{i}. kayıtta eksik alan: {exc}") from exc
    if not out:
        raise CatalogError("Katalog boş.")
    return tuple(out)


def _info(doc: dict, path: Path, origin: str, warnings: list[str]) -> CatalogInfo:
    assets = parse_catalog(doc)
    return CatalogInfo(assets=assets, version=doc.get("catalog_version", "?"),
                       updated_at=doc.get("updated_at", "?"), source=doc.get("source", "?"),
                       membership_note=doc.get("membership_note", ""), path=str(path),
                       origin=origin, n_verified=sum(a.verified for a in assets),
                       warnings=tuple(warnings))


def read_doc(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_cached(user_path: str, content_key: str) -> CatalogInfo:
    warnings: list[str] = []
    up = Path(user_path)
    for p, origin in ((up, "yerel güncellenmiş kopya"),
                      (up.with_suffix(".json.bak"), "önceki başarılı yerel sürüm")):
        if p.exists():
            try:
                return _info(read_doc(p), p, origin, warnings)
            except Exception as exc:
                warnings.append(f"{p.name} okunamadı ({exc}); bir önceki sürüme düşüldü.")
    return _info(read_doc(SEED_PATH), SEED_PATH, "proje içi tohum katalog", warnings)


def load_catalog() -> CatalogInfo:
    up = user_catalog_path()
    # Saat damgası yetmez: aynı zaman dilimine düşen yazım fark edilmez
    key = hashlib.sha256(up.read_bytes()).hexdigest() if up.exists() else ""
    return _load_cached(str(up), key)


def save_catalog(doc: dict, path: Path | None = None) -> Path:
    path = path or user_catalog_path()
    parse_catalog(doc)  # yazmadan önce doğrula
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    parse_catalog(read_doc(tmp))
    if path.exists():
        os.replace(path, path.with_suffix(".json.bak"))
    os.replace(tmp, path)
    _load_cached.cache_clear()
    return path


def check_against_meta(asset: Asset, meta: dict) -> list[str]:
    """Katalog kaydı ile sağlayıcı meta verisi arasındaki uyuşmazlıklar (boş liste = uyumlu)."""
    issues = []
    cur = meta.get("currency")
    if asset.currency not in ("", "bilinmiyor") and cur and cur.upper() != asset.currency.upper():
        issues.append(f"para birimi: katalog {asset.currency}, sağlayıcı {cur}")
    exch = meta.get("exchangeName")
    if asset.provider_exchange and exch and exch != asset.provider_exchange:
        issues.append(f"borsa kodu: beklenen {asset.provider_exchange}, sağlayıcı {exch}")
    itype = meta.get("instrumentType")
    exp = EXPECTED_INSTRUMENT.get(asset.instrument_type)
    if exp and itype and itype not in exp:
        issues.append(f"enstrüman türü: katalog {asset.instrument_type}, sağlayıcı {itype}")
    return issues


def verify_catalog(check_meta: Callable[[str], dict], *, pause: float = 1.5,
                   symbols: list[str] | None = None, stop_on: tuple[type, ...] = (),
                   log: Callable[[str], None] = print) -> tuple[dict, dict]:
    """Kayıtları sağlayıcı meta verisiyle doğrular; SIRALI ve aralıklı istek yapar.

    ``stop_on`` içindeki hata türlerinde (ör. 429) durur; o ana kadarki sonuçlar korunur.
    Dönüş: (yeni belge, rapor). Belge ancak ``save_catalog`` ile kaydedilir.
    """
    info = load_catalog()
    doc = copy.deepcopy(read_doc(Path(info.path)))
    report = {"doğrulandı": [], "uyuşmazlık": [], "erişilemedi": [], "atlandı": []}
    by_symbol = {a.symbol: a for a in info.assets}
    for entry in doc["assets"]:
        sym = entry["symbol"]
        asset = by_symbol[sym]
        if asset.provider != "yahoo" or (symbols and sym not in symbols):
            report["atlandı"].append(sym)
            continue
        try:
            meta = check_meta(sym)
        except stop_on as exc:
            report["erişilemedi"].append(f"{sym}: {exc} — durduruldu")
            log(f"DUR {sym}: {exc}")
            break
        except Exception as exc:
            report["erişilemedi"].append(f"{sym}: {type(exc).__name__}: {exc}")
            log(f"HATA {sym}: {exc}")
            time.sleep(pause)
            continue
        issues = check_against_meta(asset, meta)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        entry["provider_name"] = meta.get("longName") or meta.get("shortName") or ""
        entry["provider_meta"] = {k: meta.get(k) for k in ("currency", "exchangeName",
                                                           "instrumentType", "fullExchangeName")}
        if issues:
            entry["verified"] = False
            entry["verify_issues"] = issues
            report["uyuşmazlık"].append(f"{sym}: {'; '.join(issues)}")
            log(f"UYUŞMAZ {sym}: {issues}")
        else:
            entry["verified"] = True
            entry["verified_at"] = now
            entry.pop("verify_issues", None)
            report["doğrulandı"].append(sym)
            log(f"OK {sym}: {entry['provider_name']}")
        time.sleep(pause)
    doc["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    doc["last_verification"] = {k: len(v) for k, v in report.items()}
    return doc, report


def with_verification(asset: Asset, meta: dict, at: str = "") -> tuple[Asset, list[str]]:
    """Fiyat çekildikten sonra varlığı sağlayıcı meta verisiyle zenginleştirir ve doğrular.

    Doğrulama koşulu: sağlayıcı borsa + para birimi + enstrüman türü bildirdi ve beklentiyle çelişmedi.
    ``source`` (sembolün nereden geldiği) değişmez; doğrulama ayrı bir durumdur.
    Bilinmeyen alanlar uydurulmaz; yalnızca sağlayıcının bildirdiği değerler kullanılır.
    """
    issues = check_against_meta(asset, meta)
    upd = {}
    if asset.currency in ("", "bilinmiyor", "veri çekilince belirlenir") and meta.get("currency"):
        upd["currency"] = meta["currency"]
    provider_name = meta.get("longName") or meta.get("shortName") or ""
    if provider_name:
        upd["provider_name"] = provider_name
    complete = all(meta.get(k) for k in ("currency", "exchangeName", "instrumentType"))
    if complete and not issues and not asset.verified:
        upd.update(verified=True, verified_at=at)
        if asset.source == SOURCE_USER:
            upd.update(name=provider_name or asset.symbol,
                       exchange=meta.get("fullExchangeName") or meta["exchangeName"],
                       country=asset.country.replace(" (doğrulanmamış)", ""),
                       instrument_type=INSTRUMENT_LABEL.get(meta["instrumentType"], meta["instrumentType"]))
    return (replace(asset, **upd) if upd else asset), issues
