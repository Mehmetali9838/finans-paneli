"""Sembol arama servisi — fiyat indirmeden AYRI.

Akış:
1. Yerel çözümleme (``catalog.resolve``) her zaman ve ağsız çalışır.
2. Tek ve kesin yerel eşleşme varsa çevrim içi arama YAPILMAZ (kullanıcı bekletilmez);
   kullanıcı isterse ``force_online=True`` ile ayrıca yapılabilir.
3. Çevrim içi arama sonuçları önbelleklenir (başarı: 1 saat; hata: kısa süre / 429'da soğuma).
   Hata süresi dolmadan aynı sorgu sağlayıcıya tekrar gönderilmez.

Durumlar birbirinden ayrılır: "erişilemiyor" (ağ), "istek sınırı" (429), "sonuç yok"
(servis çalıştı, eşleşme yok). Ağ hatası "varlık yok" anlamına GELMEZ.
"""

from __future__ import annotations

import time
from collections import OrderedDict
from dataclasses import dataclass, field

from .catalog import KIND_ONLINE, Asset, Match, Resolution, normalize, resolve
from .errors import FinansError, RateLimitedError

ONLINE_NOT_REQUESTED = "istenmedi"
ONLINE_SKIPPED_EXACT = "atlandı (kesin yerel eşleşme)"
ONLINE_OK = "tamam"
ONLINE_EMPTY = "sonuç yok"
ONLINE_UNAVAILABLE = "erişilemiyor"
ONLINE_RATE_LIMITED = "istek sınırı (429)"
ONLINE_COOLDOWN = "bekleme süresinde"

SUCCESS_TTL_S = 3600.0
FAILURE_TTL_S = 60.0
MAX_ENTRIES = 128


@dataclass
class SearchResponse:
    query: str
    local: Resolution
    online_status: str = ONLINE_NOT_REQUESTED
    online: list[Match] = field(default_factory=list)
    error: FinansError | None = None
    retry_in_s: float | None = None

    @property
    def candidates(self) -> list[Match]:
        """Seçilebilir adaylar: yerel (kesin/kısmi) + çevrim içi + doğrudan sembol.
        Yaklaşık öneriler ayrı tutulur ve kullanıcı onayı ister."""
        seen, out = set(), []
        for m in [*self.local.matches, *self.online, *self.local.direct]:
            if m.asset.symbol.upper() not in seen:
                seen.add(m.asset.symbol.upper())
                out.append(m)
        return out

    @property
    def auto_selected(self) -> Asset | None:
        return self.local.auto_selectable

    @property
    def has_real_matches(self) -> bool:
        return bool(self.local.matches or self.online)

    @property
    def not_found(self) -> bool:
        """Yalnızca servis çalıştıysa ve hiçbir yerde eşleşme yoksa 'bulunamadı' denir."""
        return not self.has_real_matches and self.online_status in (ONLINE_EMPTY,)


class _TTLCache:
    def __init__(self, max_entries: int = MAX_ENTRIES, clock=time.monotonic):
        self.data: OrderedDict = OrderedDict()
        self.max_entries = max_entries
        self.clock = clock

    def get(self, key):
        rec = self.data.get(key)
        if rec is None:
            return None
        t0, ttl, value = rec
        if self.clock() - t0 > ttl:
            self.data.pop(key, None)
            return None
        self.data.move_to_end(key)
        return value, ttl - (self.clock() - t0)

    def put(self, key, value, ttl: float):
        self.data[key] = (self.clock(), ttl, value)
        self.data.move_to_end(key)
        while len(self.data) > self.max_entries:
            self.data.popitem(last=False)


class SymbolSearchService:
    def __init__(self, provider, catalog=None, clock=time.monotonic,
                 success_ttl: float = SUCCESS_TTL_S, failure_ttl: float = FAILURE_TTL_S):
        self.provider = provider
        self.catalog = catalog
        self.cache = _TTLCache(clock=clock)
        self.success_ttl = success_ttl
        self.failure_ttl = failure_ttl
        self.provider_calls = 0

    def search(self, query: str, online: bool = True, force_online: bool = False,
               retry: bool = False) -> SearchResponse:
        local = resolve(query, self.catalog)
        resp = SearchResponse(query=query, local=local)
        q = normalize(query)
        if not online or len(q) < 2:
            return resp
        if local.auto_selectable is not None and not force_online:
            resp.online_status = ONLINE_SKIPPED_EXACT
            return resp

        cached = None if retry else self.cache.get(q)
        if cached is not None:
            (status, matches, err), remaining = cached
            resp.online_status, resp.online, resp.error = status, list(matches), err
            if err is not None:
                resp.online_status = ONLINE_COOLDOWN if status != ONLINE_RATE_LIMITED else status
                resp.retry_in_s = remaining
            return self._dedupe(resp)

        try:
            self.provider_calls += 1
            assets = self.provider.search(query)
        except RateLimitedError as err:
            self.cache.put(q, (ONLINE_RATE_LIMITED, [], err), max(self.failure_ttl, err.retry_after or 0))
            resp.online_status, resp.error = ONLINE_RATE_LIMITED, err
            return resp
        except FinansError as err:
            self.cache.put(q, (ONLINE_UNAVAILABLE, [], err), self.failure_ttl)
            resp.online_status, resp.error = ONLINE_UNAVAILABLE, err
            return resp
        except Exception as err:  # beklenmeyen istemci hatası da "erişilemiyor" sayılır
            wrapped = FinansError(f"{type(err).__name__}: {err}",
                                  user_message="Çevrim içi arama beklenmeyen bir hatayla sonuçlandı.")
            self.cache.put(q, (ONLINE_UNAVAILABLE, [], wrapped), self.failure_ttl)
            resp.online_status, resp.error = ONLINE_UNAVAILABLE, wrapped
            return resp
        matches = [Match(a, KIND_ONLINE, 80) for a in assets]
        status = ONLINE_OK if matches else ONLINE_EMPTY
        self.cache.put(q, (status, matches, None), self.success_ttl)
        resp.online_status, resp.online = status, matches
        return self._dedupe(resp)

    @staticmethod
    def _dedupe(resp: SearchResponse) -> SearchResponse:
        local_syms = {m.asset.symbol.upper() for m in resp.local.matches}
        resp.online = [m for m in resp.online if m.asset.symbol.upper() not in local_syms]
        if resp.online and resp.online_status == ONLINE_EMPTY:
            resp.online_status = ONLINE_OK
        return resp
