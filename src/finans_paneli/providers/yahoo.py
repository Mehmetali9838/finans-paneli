"""Yahoo Finance sağlayıcısı (yfinance üzerinden, ücretsiz, resmî olmayan uç nokta).

Gözlenen kısıtlar (2026-11-21 tanısı, ayrıntı README "Hata giderme"):
* Uç noktalar erişilebilir (DNS/IPv4/IPv6 çalışıyor, proxy yok); sade istemciler HTTP 429 alıyor,
  yfinance'in tarayıcı-taklitli istemcisi ise aralıklı olarak bağlantı/TLS aşamasında takılıyor
  (curl 28) — sağlayıcı tarafı kısıtlama belirtisi. Bu kısıtlar AŞILMAYA ÇALIŞILMAZ.
* yfinance crumb/çerez adımında kendi zaman aşımını (≈30 sn) kullanır; bu yüzden her çağrı
  burada KESİN bir toplam süre sınırıyla (ayrı iş parçacığı + bekleme süresi) sarılır.
* ``YFRateLimitError`` Retry-After başlığını taşımaz; 429'da sabit soğuma süresi uygulanır.
"""

from __future__ import annotations

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

import numpy as np
import pandas as pd

from .. import catalog as cat
from ..catalog import Asset
from ..errors import (DataValidationError, EmptyDataError, FinansError, PriceNetworkError,
                      RateLimitedError, SearchUnavailableError)
from .base import FetchResult, standardize

logging.getLogger("yfinance").setLevel(logging.CRITICAL)

RATE_LIMIT_COOLDOWN_S = 60.0

_COLMAP = {"Open": "open", "High": "high", "Low": "low", "Close": "close",
           "Adj Close": "adj_close", "Volume": "volume", "Dividends": "dividends",
           "Stock Splits": "splits"}

_QUOTE_TYPES = {"EQUITY": cat.HISSE, "INDEX": cat.ENDEKS, "CURRENCY": cat.DOVIZ,
                "ETF": "ETF", "FUTURE": "Vadeli işlem", "MUTUALFUND": cat.FON,
                "CRYPTOCURRENCY": "Kripto"}

_SUFFIX_COUNTRY = {".IS": "Türkiye", ".DE": "Almanya", ".F": "Almanya", ".L": "Birleşik Krallık",
                   ".PA": "Fransa", ".T": "Japonya", ".HK": "Hong Kong", ".TO": "Kanada",
                   ".AS": "Hollanda", ".MI": "İtalya", ".SW": "İsviçre", ".KS": "Güney Kore",
                   ".SS": "Çin", ".SZ": "Çin", ".NS": "Hindistan", ".AX": "Avustralya"}
_US_EXCHANGES = {"NMS", "NYQ", "NGM", "NCM", "ASE", "PCX", "BTS", "NYS", "NAS"}

# Takılan yfinance çağrıları arka planda biter; en fazla 2 eşzamanlı çağrı (kontrolsüz paralellik yok)
_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="yahoo")
_INFLIGHT = threading.BoundedSemaphore(2)
_CONFIGURED = False


def _configure() -> None:
    global _CONFIGURED
    if not _CONFIGURED:
        import yfinance as yf

        try:
            yf.config.debug.hide_exceptions = False  # hataları boş tablo yerine istisna olarak al
        except Exception:
            pass
        _CONFIGURED = True


def _country(symbol: str, exchange: str) -> str:
    for suffix, country in _SUFFIX_COUNTRY.items():
        if symbol.upper().endswith(suffix):
            return country
    if exchange in _US_EXCHANGES:
        return "ABD"
    return cat.BILINMIYOR


def _chain_text(exc: BaseException) -> str:
    parts, seen = [], set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        parts.append(f"{type(exc).__name__}: {exc}")
        exc = exc.__cause__ or exc.__context__
    return " <- ".join(parts)


def classify(exc: BaseException, *, search: bool = False) -> FinansError:
    """yfinance/curl istisnalarını panelin hata türlerine çevirir."""
    if isinstance(exc, FinansError):
        return exc
    text = _chain_text(exc)
    low = text.lower()
    name = type(exc).__name__
    if name == "YFRateLimitError" or "429" in text or "too many requests" in low:
        return RateLimitedError(text, retry_after=RATE_LIMIT_COOLDOWN_S)
    if "http error 404" in low or "404 client error" in low or "not found" in low:
        # Sağlayıcı yanıt verdi: sembol yok/kaldırılmış. Geçici değildir, yeniden denenmez.
        if search:
            return SearchUnavailableError(text, user_message="Arama uç noktası bulunamadı (HTTP 404).")
        return EmptyDataError(text, user_message=(
            "Sağlayıcı bu sembolü tanımıyor (HTTP 404): sembol hatalı, değişmiş veya işlemden "
            "kaldırılmış olabilir."))
    network_markers = ("timed out", "timeout", "curl: (28)", "curl: (6)", "curl: (7)", "curl: (35)",
                       "curl: (56)", "connection", "resolve host", "ssl", "network")
    if any(m in low for m in network_markers):
        return (SearchUnavailableError if search else PriceNetworkError)(text)
    if name in ("YFPricesMissingError", "YFTickerMissingError"):
        return EmptyDataError(text)
    if name == "YFTzMissingError":
        return EmptyDataError(text, user_message=(
            "Sağlayıcı bu sembol için saat dilimi/fiyat bilgisi döndürmedi (sembol geçersiz olabilir; "
            "nadiren ağ sorunu da bu sonucu verebilir — 'Tekrar dene' ile doğrulayın)."))
    return (SearchUnavailableError if search else PriceNetworkError)(text)


def call_with_deadline(fn, deadline_s: float, *, search: bool = False):
    """fn'i en fazla deadline_s saniye bekler. Süre aşılırsa ağ hatası döndürür (iş parçacığı
    arka planda kendi zaman aşımıyla biter). Aynı anda en fazla 2 çağrı."""
    if not _INFLIGHT.acquire(blocking=False):
        err = SearchUnavailableError if search else PriceNetworkError
        raise err("Önceki sağlayıcı istekleri hâlâ yanıt bekliyor; yeni istek gönderilmedi.")
    released = threading.Event()

    def run():
        try:
            return fn()
        finally:
            if not released.is_set():
                released.set()
                _INFLIGHT.release()

    fut = _EXECUTOR.submit(run)
    try:
        return fut.result(timeout=deadline_s)
    except FutureTimeout:
        err = SearchUnavailableError if search else PriceNetworkError
        raise err(f"Toplam süre sınırı ({deadline_s:.0f} sn) aşıldı; sağlayıcı yanıt vermedi.")
    except FinansError:
        raise
    except Exception as exc:
        raise classify(exc, search=search) from exc


def validate_price_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Bozuk veriyi reddeder (sessizce düzeltmez)."""
    if df is None or len(df) == 0:
        raise EmptyDataError("Boş fiyat tablosu.")
    if not isinstance(df.index, pd.DatetimeIndex):
        raise DataValidationError(f"Tarih dizini yok (dizin türü: {type(df.index).__name__}).")
    if "close" not in df.columns:
        raise DataValidationError(f"'close' sütunu yok; sütunlar: {list(df.columns)}")
    close = pd.to_numeric(df["close"], errors="coerce")
    if close.notna().sum() == 0:
        raise DataValidationError("Tüm kapanış değerleri eksik/sayısal değil.")
    bad = int((close <= 0).sum())
    if bad > 0.5 * close.notna().sum():
        raise DataValidationError(f"Kapanışların çoğu sıfır/negatif ({bad} satır).")
    if not np.isfinite(close.dropna()).all():
        raise DataValidationError("Sonsuz kapanış değerleri var.")
    return df


class YahooProvider:
    name = "yahoo"
    label = "Yahoo Finance (yfinance, resmî olmayan ücretsiz API)"

    def __init__(self, retries: int = 3, backoff: tuple[float, ...] = (2.0, 5.0),
                 attempt_timeout: float = 25.0, total_budget: float = 45.0,
                 search_timeout: float = 8.0):
        self.retries = retries
        self.backoff = backoff
        self.attempt_timeout = attempt_timeout
        self.total_budget = total_budget
        self.search_timeout = search_timeout

    # ------------------------------------------------------------------ fiyat
    def _history(self, symbol: str, **kw) -> tuple[pd.DataFrame, dict]:
        import yfinance as yf

        _configure()
        t = yf.Ticker(symbol)
        df = t.history(interval="1d", auto_adjust=False, actions=True,
                       timeout=min(15, self.attempt_timeout), **kw)
        meta = dict(getattr(t, "history_metadata", {}) or {})
        return df, meta

    def fetch(self, symbol: str) -> FetchResult:
        """Yalnızca GEÇİCİ hatalarda (ağ/süre aşımı) sınırlı, artan beklemeli yeniden deneme.
        429, boş veri ve bozuk veri yeniden denenmez. Toplam süre ``total_budget`` ile sınırlı."""
        start = time.monotonic()
        last: FinansError | None = None
        attempt = 0
        for attempt in range(self.retries):
            remaining = self.total_budget - (time.monotonic() - start)
            if remaining < 3:
                break
            try:
                df, meta = call_with_deadline(lambda: self._history(symbol, period="max"),
                                              min(self.attempt_timeout, remaining))
                df = validate_price_frame(standardize(df.rename(columns=_COLMAP)))
                return self._result(symbol, df, meta, attempts=attempt + 1)
            except FinansError as exc:
                last = exc
                if not exc.transient or isinstance(exc, RateLimitedError):
                    raise
            if attempt < self.retries - 1:
                wait = self.backoff[min(attempt, len(self.backoff) - 1)]
                if self.total_budget - (time.monotonic() - start) < wait + 3:
                    break
                time.sleep(wait)
        if last is None:
            last = PriceNetworkError("Süre bütçesi deneme yapılamadan tükendi.")
        last.detail = f"{last.detail} [{attempt + 1} deneme, {time.monotonic() - start:.0f} sn]"
        raise last

    def fetch_metadata(self, symbol: str) -> dict:
        """Sembol doğrulama için hafif istek (son 5 gün)."""
        df, meta = call_with_deadline(lambda: self._history(symbol, period="5d"),
                                      self.attempt_timeout)
        if df is None or df.empty:
            raise EmptyDataError(f"{symbol}: son 5 günde veri yok")
        return meta

    def _result(self, symbol: str, df: pd.DataFrame, meta: dict, attempts: int = 1) -> FetchResult:
        keep = {k: meta.get(k) for k in (
            "currency", "exchangeName", "fullExchangeName", "exchangeTimezoneName",
            "instrumentType", "longName", "shortName", "dataGranularity",
            "exchangeDataDelayedBy", "regularMarketTime", "firstTradeDate")
            if meta.get(k) is not None}
        try:  # normal seansın bitişi: son çubuğun tamamlanıp tamamlanmadığını anlamak için
            keep["session_end"] = pd.Timestamp(meta["currentTradingPeriod"]["regular"]["end"]).isoformat()
        except Exception:
            pass
        notes = ["Yahoo'da 'close' yalnızca bölünmelere göre düzeltilmiştir; 'adj_close' "
                 "bölünme + temettü düzeltmelidir."]
        if attempts > 1:
            notes.append(f"Veri {attempts}. denemede alındı (önceki denemeler geçici ağ hatası).")
        return FetchResult(data=df, provider=self.name, provider_label=self.label,
                           symbol=symbol, fetched_at=FetchResult.now(), meta=keep, notes=notes)

    # ------------------------------------------------------------------ arama
    def _search_raw(self, query: str, limit: int) -> list[dict]:
        import yfinance as yf

        _configure()
        return yf.Search(query, max_results=limit, news_count=0, lists_count=0,
                         timeout=self.search_timeout, raise_errors=True).quotes

    def search(self, query: str, limit: int = 10) -> list[Asset]:
        """Ağ/sınır hatasında SearchUnavailableError / RateLimitedError fırlatır;
        servis çalışıp sonuç yoksa BOŞ liste döndürür (ikisi karıştırılmaz)."""
        quotes = call_with_deadline(lambda: self._search_raw(query, limit),
                                    self.search_timeout, search=True)
        out = []
        for q in quotes or []:
            sym = q.get("symbol")
            if not sym:
                continue
            exch = q.get("exchange", "") or ""
            out.append(Asset(
                symbol=sym,
                name=q.get("longname") or q.get("shortname") or sym,
                instrument_type=_QUOTE_TYPES.get(q.get("quoteType", ""),
                                                 q.get("typeDisp") or cat.BILINMIYOR),
                exchange=q.get("exchDisp") or exch or cat.BILINMIYOR,
                country=_country(sym, exch),
                currency=cat.BILINMIYOR,  # arama yanıtı para birimi içermez; fiyat çekilince belirlenir
                provider=self.name,
                provider_exchange=exch,
                calendar="sağlayıcı verisindeki işlem günleri",
                source=cat.SOURCE_ONLINE,
            ))
        return out
