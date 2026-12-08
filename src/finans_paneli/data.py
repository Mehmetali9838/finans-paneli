"""Fiyat verisi servisi: sağlayıcı kaydı + yerel disk önbelleği (parquet + json) + hata hafızası.

Arama bu modülde DEĞİLDİR (bkz. ``search_service``); doğrulanmış/çözümlenmiş bir sembolle fiyat
indirme, arama servisi çalışmasa da denenebilir.

* Önbellek: ``<proje>/data/cache`` (``FINANS_CACHE_DIR``). 12 saatten yeni ve çekildikten sonra
  yeni kapanış oluşmamış kayıt "güncel" sayılır.
* Başarısız istek hafızası: aynı (sağlayıcı, sembol) için başarısız istek ``FAILURE_TTL_S`` (429'da
  sağlayıcıya göre soğuma) boyunca TEKRARLANMAZ; "Tekrar dene" (``force=True``) bunu atlar.
* Yenileme başarısızsa ve önbellek varsa: önbellek ``is_stale``/``refresh_error`` ile AÇIKÇA
  etiketlenerek döndürülür. Önbellek yoksa gerçek hata fırlatılır; sentetik veriye geçilmez.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .catalog import ALTIN_ETF, DOVIZ, ENDEKS, FON, Asset
from .cleaning import new_close_available
from .errors import CooldownActiveError, EmptyDataError, FinansError
from .providers.base import FetchResult
from .providers.demo import DemoProvider
from .providers.derived import DerivedProvider
from .providers.isyatirim import BIST_META, IsYatirimProvider
from .providers.yahoo import YahooProvider

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MAX_AGE = timedelta(hours=12)
FAILURE_TTL_S = 60.0


def is_bist_share(asset: Asset) -> bool:
    """Yahoo sembolü .IS ile biten ve endeks/fon olmayan varlık (BIST payı adayı)."""
    return (asset.provider == "yahoo" and asset.symbol.upper().endswith(".IS")
            and asset.instrument_type not in (ENDEKS, FON, DOVIZ, ALTIN_ETF))


def cache_dir() -> Path:
    d = Path(os.environ.get("FINANS_CACHE_DIR", PROJECT_ROOT / "data" / "cache"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _cache_files(provider: str, symbol: str) -> tuple[Path, Path]:
    """Sembole özgü dosya çifti.

    Okunur ad tek başına benzersiz değildir (GC=F / GC_F; Windows'ta abcd / ABCD), bu yüzden tam
    sembolün özeti eklenir. ``with_suffix`` KULLANILMAZ: '.IS', '.DE' gibi sembol eklerini siler.
    """
    readable = re.sub(r"[^A-Za-z0-9._-]", "_", symbol)
    stem = f"{provider}__{readable}__{hashlib.sha256(symbol.encode('utf-8')).hexdigest()[:12]}"
    folder = cache_dir()
    return folder / f"{stem}.parquet", folder / f"{stem}.json"


def _legacy_cache_files(provider: str, symbol: str) -> tuple[Path, Path]:
    """2026-11-22 öncesi (çakışabilen) adlar. Yalnızca OKUNUR; yazılmaz, silinmez."""
    base = cache_dir() / f"{provider}__{re.sub(r'[^A-Za-z0-9._-]', '_', symbol)}"
    return base.with_suffix(".parquet"), base.with_suffix(".json")


def save_cache(res: FetchResult) -> None:
    pq, js = _cache_files(res.provider, res.symbol)
    res.data.to_parquet(pq)
    meta = {"provider": res.provider, "provider_label": res.provider_label, "symbol": res.symbol,
            "fetched_at": res.fetched_at.isoformat(), "meta": res.meta, "notes": res.notes}
    js.write_text(json.dumps(meta, ensure_ascii=False, default=str), encoding="utf-8")


def load_cache(provider: str, symbol: str) -> FetchResult | None:
    """Önce yeni, sonra eski düzen. İçindeki sembol istenenle aynı değilse dosya kullanılmaz."""
    for pq, js in (_cache_files(provider, symbol), _legacy_cache_files(provider, symbol)):
        if not (pq.exists() and js.exists()):
            continue
        try:
            meta = json.loads(js.read_text(encoding="utf-8"))
            if (meta["provider"], meta["symbol"]) != (provider, symbol):
                continue
            return FetchResult(data=pd.read_parquet(pq), provider=provider,
                               provider_label=meta["provider_label"], symbol=symbol,
                               fetched_at=datetime.fromisoformat(meta["fetched_at"]),
                               meta=meta.get("meta", {}), notes=meta.get("notes", []),
                               cache_status="yerel önbellekten", from_cache=True)
        except Exception:
            continue
    return None


def describe_age(hours: float) -> str:
    if hours < 1:
        return f"{hours * 60:.0f} dk önce"
    if hours < 48:
        return f"{hours:.1f} saat önce"
    return f"{hours / 24:.1f} gün önce"


class DataService:
    """Fiyat servisi: sağlayıcılar + önbellek + hata hafızası."""

    def __init__(self, max_age: timedelta = DEFAULT_MAX_AGE, failure_ttl: float = FAILURE_TTL_S,
                 clock=time.monotonic):
        self.max_age = max_age
        self.failure_ttl = failure_ttl
        self.clock = clock
        self.yahoo = YahooProvider()
        self.providers = {
            "yahoo": self.yahoo,
            "isyatirim": IsYatirimProvider(),
            "derived": DerivedProvider(lambda s: self.fetch_symbol("yahoo", s, self._refresh,
                                                                   self._force, self._cache_only)),
            "demo": DemoProvider(),
        }
        self._refresh = False
        self._force = False
        self._cache_only = False
        self._failures: dict[tuple[str, str], tuple[float, float, FinansError]] = {}
        self._lock = threading.Lock()
        self.provider_calls: Counter = Counter()   # gözlem/test için: gerçek sağlayıcı çağrıları

    # ------------------------------------------------------------------ hata hafızası
    def _cooldown(self, key) -> tuple[float, FinansError] | None:
        rec = self._failures.get(key)
        if rec is None:
            return None
        t0, ttl, err = rec
        remaining = ttl - (self.clock() - t0)
        if remaining <= 0:
            self._failures.pop(key, None)
            return None
        return remaining, err

    def _remember_failure(self, key, err: FinansError) -> None:
        ttl = max(self.failure_ttl, err.retry_after or 0)
        self._failures[key] = (self.clock(), ttl, err)

    def last_failure(self, provider: str, symbol: str) -> FinansError | None:
        cd = self._cooldown((provider, symbol))
        return cd[1] if cd else None

    # ------------------------------------------------------------------ önbellek etiketleme
    def _label_cached(self, cached: FetchResult) -> FetchResult:
        cached.from_cache = True
        cached.is_stale = (cached.age_hours > self.max_age.total_seconds() / 3600
                           or new_close_available(cached.meta.get("session_end"), cached.fetched_at))
        cached.cache_status = (f"yerel önbellekten ({describe_age(cached.age_hours)} çekildi"
                               + (", ESKİ" if cached.is_stale else "") + ")")
        return cached

    # ------------------------------------------------------------------ ana giriş
    def fetch_symbol(self, provider: str, symbol: str, refresh: bool = False,
                     force: bool = False, cache_only: bool = False) -> FetchResult:
        if provider == "demo":
            return self.providers["demo"].fetch(symbol)
        cached = load_cache(provider, symbol) if provider != "derived" else None
        if cached is not None:
            self._label_cached(cached)
        if cache_only and provider == "derived":
            return self.providers["derived"].fetch(symbol)   # bileşenler önbellekten
        if cache_only:
            if cached is None:
                raise EmptyDataError(f"{symbol}: yerel önbellekte veri yok",
                                     user_message="Bu varlık için önbellekte kayıtlı veri yok.")
            return cached
        if cached is not None and not cached.is_stale and not refresh and not force:
            return cached

        key = (provider, symbol)
        cd = None if force else self._cooldown(key)
        if cd is not None:
            remaining, err = cd
            if cached is not None:
                cached.refresh_error = (f"{err.user_message} (son deneme başarısız; "
                                        f"{remaining:.0f} sn sonra yeniden denenebilir)")
                cached.refresh_error_detail = err.detail
                return cached
            raise CooldownActiveError(err.detail, user_message=(
                f"{err.user_message} Aynı istek {remaining:.0f} sn boyunca tekrarlanmayacak; "
                "'Tekrar dene' ile hemen deneyebilirsiniz."), retry_after=remaining)

        try:
            with self._lock:
                self.provider_calls[key] += 1
            res = self.providers[provider].fetch(symbol)
        except FinansError as err:
            self._remember_failure(key, err)
            if cached is not None:
                cached.refresh_error = err.user_message
                cached.refresh_error_detail = err.detail
                return cached
            raise
        self._failures.pop(key, None)
        if provider != "derived":
            save_cache(res)
        return res

    def fetch(self, asset: Asset, refresh: bool = False, force: bool = False,
              cache_only: bool = False) -> FetchResult:
        if asset.provider not in self.providers:
            raise FinansError(f"Desteklenmeyen sağlayıcı: {asset.provider}",
                              user_message=f"Desteklenmeyen veri sağlayıcısı: {asset.provider}")
        self._refresh, self._force, self._cache_only = refresh, force, cache_only
        try:
            if is_bist_share(asset):
                return self._fetch_bist_share(asset.symbol, refresh, force, cache_only)
            return self.fetch_symbol(asset.provider, asset.symbol, refresh, force, cache_only)
        finally:
            self._refresh = self._force = self._cache_only = False

    def _fetch_bist_share(self, symbol: str, refresh: bool, force: bool, cache_only: bool) -> FetchResult:
        """BIST payı: birincil İş Yatırım, yedek Yahoo. Yahoo seans/para birimi meta verisini ve
        karşılaştırma serisini verir; Yahoo alınamazsa sabit BIST meta verisiyle devam edilir. İş Yatırım
        alınamazsa Yahoo sonucu açık bir notla döndürülür. İkisi de yoksa Yahoo'nun hatası fırlatılır."""
        y, y_err = None, None
        try:
            y = self.fetch_symbol("yahoo", symbol, refresh, force, cache_only)
        except FinansError as err:
            y_err = err
        if y is not None and y.meta.get("instrumentType") not in (None, "EQUITY"):
            return y                                         # .IS ama pay değil (ör. endeks, fon)
        try:
            i = self.fetch_symbol("isyatirim", symbol, refresh, force, cache_only)
            # Yahoo'nun seans bilgisi yeni kapanış gösteriyorsa önbellekteki İş Yatırım verisi de eskidir
            if (i.from_cache and not cache_only and y is not None
                    and new_close_available(y.meta.get("session_end"), i.fetched_at)):
                i = self.fetch_symbol("isyatirim", symbol, True, force, cache_only)
        except FinansError as err:
            if y is None:
                raise y_err from err
            y.notes = [*y.notes, f"İş Yatırım verisi alınamadı ({err.user_message}); bu seride Yahoo "
                                 "kullanılıyor (2012 öncesi daha gürültülü)."]
            return y
        meta = {**BIST_META, **(y.meta if y is not None else {}), "primary_source": "isyatirim"}
        notes = list(i.notes)
        if y is None:
            notes.append(f"Yahoo alınamadı ({y_err.user_message}); seans bilgisi ve karşılaştırma yok.")
        return FetchResult(data=i.data, provider=i.provider, provider_label=i.provider_label, symbol=symbol,
                           fetched_at=i.fetched_at, meta=meta, notes=notes, cache_status=i.cache_status,
                           from_cache=i.from_cache, is_stale=i.is_stale, refresh_error=i.refresh_error,
                           refresh_error_detail=i.refresh_error_detail, secondary=y)

    def has_cache(self, asset: Asset) -> bool:
        if asset.provider == "derived":
            return all(load_cache("yahoo", s) is not None for s in ("GC=F", "USDTRY=X"))
        return load_cache(asset.provider, asset.symbol) is not None

    def online_search(self, query: str) -> list[Asset]:
        """Geriye uyumluluk (testler): doğrudan sağlayıcı araması; hatalar sınıflandırılmış fırlatılır."""
        return self.yahoo.search(query)
