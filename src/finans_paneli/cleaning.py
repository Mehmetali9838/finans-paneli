"""Veri temizleme ve kalite raporu. Eksik değerler sessizce DOLDURULMAZ."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import audit as au

if TYPE_CHECKING:
    from .providers.base import FetchResult

# Seans sonu fiyatın kesinleştiği an değildir: BIST'te seans sonu 18:00, son fiyat ≈18:10
# (kapanış seansı); ücretsiz veri ayrıca gecikmeli olabilir.
CLOSE_FINAL_DELAY = pd.Timedelta(minutes=30)
# İşlem yoksa fiyatın da olmadığı türler (vadelide uzlaşma fiyatı, endekste hesaplanan değer vardır)
TRADED_ONLY = frozenset({"EQUITY", "ETF"})
MAX_ADJ_RATIO = 1.01  # adj_close / close için kabul edilen üst sınır

PRICE_ADJUSTED = "adj_close"
PRICE_RAW = "close"

PRICE_BASIS_TEXT = {
    PRICE_ADJUSTED: "Düzeltilmiş kapanış (bölünme + temettü)",
    PRICE_RAW: "Kapanış (Yahoo'da yalnızca bölünme düzeltmeli; temettü düzeltmesi yok)",
}


@dataclass
class QualityReport:
    rows_raw: int = 0
    rows_clean: int = 0
    first_date: pd.Timestamp | None = None
    last_date: pd.Timestamp | None = None
    source_timezone: str = "bilinmiyor"
    duplicates_removed: int = 0
    missing_price_removed: int = 0
    nonpositive_removed: int = 0
    gaps_over_4_days: int = 0
    largest_gap_days: int = 0
    largest_gaps: list[tuple[str, str, int]] = field(default_factory=list)
    extreme_moves: list[tuple[str, float]] = field(default_factory=list)
    splits: int = 0
    dividends: int = 0
    zero_volume_days: int = 0
    volume_available: bool = False
    adj_differs_from_close: bool = False
    price_basis: str = PRICE_ADJUSTED
    incomplete_last_dropped: str = ""   # çıkarılan tamamlanmamış son günün tarihi (varsa)
    adjusted_invalid_rows: int = 0      # düzeltilmiş kapanışı güvenilmez olan baştaki satırlar
    adjusted_valid_from: pd.Timestamp | None = None
    no_trade_removed: int = 0           # işlem olmayan gün satırları (tatil yer tutucusu)
    audit: au.AuditReport = field(default_factory=au.AuditReport)
    grade: str = au.GREEN
    grade_reasons: list[str] = field(default_factory=list)

    def adjustment_warning(self) -> str:
        if not self.adjusted_invalid_rows:
            return ""
        until = (f"{self.adjusted_valid_from:%d.%m.%Y} öncesinde" if self.adjusted_valid_from is not None
                 else "serinin tamamında")
        action = ("Bu satırlar analize ve tahmine alınmadı." if self.price_basis == PRICE_ADJUSTED
                  else "Ham kapanış kullanıldığı için analiz bu sütundan etkilenmiyor.")
        return (f"Sağlayıcının düzeltilmiş kapanışı (adj_close) {until} bozuk "
                f"({self.adjusted_invalid_rows} satır). {action}")

    def rows(self) -> list[tuple[str, str]]:
        fmt = lambda d: d.strftime("%Y-%m-%d") if d is not None else "—"  # noqa: E731
        return [
            ("Ham satır sayısı", f"{self.rows_raw}"),
            ("Temiz satır sayısı", f"{self.rows_clean}"),
            ("İlk / son gözlem", f"{fmt(self.first_date)} / {fmt(self.last_date)}"),
            ("Kaynak saat dilimi", self.source_timezone),
            ("Yinelenen tarih (sonuncusu tutuldu)", f"{self.duplicates_removed}"),
            ("Fiyatı eksik satır (çıkarıldı, doldurulmadı)", f"{self.missing_price_removed}"),
            ("Sıfır/negatif fiyat (çıkarıldı)", f"{self.nonpositive_removed}"),
            ("4 günden uzun boşluk sayısı", f"{self.gaps_over_4_days}"),
            ("En uzun boşluk (takvim günü)", f"{self.largest_gap_days}"),
            ("|günlük log getiri| > %20 olan gün", f"{len(self.extreme_moves)}"),
            ("Bölünme kaydı / temettü kaydı", f"{self.splits} / {self.dividends}"),
            ("Hacim verisi", "var" if self.volume_available else "yok / sıfır"),
            ("Sıfır hacimli gün", f"{self.zero_volume_days}"),
            ("Düzeltilmiş ≠ ham kapanış", "evet" if self.adj_differs_from_close else "hayır"),
            ("Kullanılan fiyat", PRICE_BASIS_TEXT[self.price_basis]),
            ("Tamamlanmamış son gün (çıkarıldı)", self.incomplete_last_dropped or "yok"),
            ("İşlem olmayan gün (çıkarıldı)", f"{self.no_trade_removed}"),
            ("Bozuk düzeltilmiş fiyat geçmişi", self.adjustment_warning() or "yok"),
            ("Yüksek/düşük tutarsız gün (alanlar çıkarıldı)", f"{len(self.audit.ohlc_fixed)}"),
            ("Bayat fiyat dizisi / çıkarılan satır", f"{len(self.audit.stale_runs)} / {self.audit.stale_removed}"),
            ("Hatalı fiyat (geri dönen sıçrama, çıkarıldı)",
             f"{sum(a['sinif'] == au.CLASS_TICK for a in self.audit.anomalies)}"),
            ("Borsa takvimi", (f"{self.audit.calendar}, {self.audit.calendar_from} sonrası"
                               if self.audit.calendar else "yok (bu tür için resmî takvim kullanılmıyor)")),
            ("Takvimde olup veride olmayan işlem günü",
             (f"{len(self.audit.sessions_missing)} / {self.audit.sessions_expected} "
              f"(%{self.audit.missing_share * 100:.2f})") if self.audit.calendar else "—"),
            ("Takvim dışı yer tutucu (çıkarıldı) / takvim dışı korunan",
             f"{len(self.audit.off_calendar_removed)} / {len(self.audit.off_calendar_kept)}"),
        ]


def to_local_dates(index: pd.Index, tz: str | None) -> pd.DatetimeIndex:
    """Zaman damgalarını borsanın yerel saatine çevirip takvim gününe indirger."""
    idx = pd.DatetimeIndex(index)
    if idx.tz is not None:
        if tz:
            idx = idx.tz_convert(tz)
        idx = idx.tz_localize(None)
    return idx.normalize()


def _utc(when) -> pd.Timestamp:
    t = pd.Timestamp.now(tz="UTC") if when is None else pd.Timestamp(when)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def _final_at(session_end: str, tz: str | None = None) -> pd.Timestamp:
    """Seans kapanışının kesinleştiği an (seans sonu + pay)."""
    end = pd.Timestamp(session_end)
    if end.tzinfo is None:
        end = end.tz_localize(tz or "UTC")
    return end + CLOSE_FINAL_DELAY


def new_close_available(session_end: str | None, fetched_at, now=None) -> bool:
    """Veri çekildikten sonra o seansın kapanışı kesinleşti mi (yani veri artık eski mi)?"""
    return bool(session_end) and _utc(fetched_at) < _final_at(session_end) <= _utc(now)


def is_incomplete_last_bar(last_date: pd.Timestamp, tz: str | None, session_end: str | None = None,
                           fetched_at=None) -> bool:
    """Son günlük çubuk, veri ÇEKİLDİĞİ anda henüz kesinleşmemiş miydi?

    Önbellekteki çubuk sonradan kendiliğinden kapanışa dönüşmez; bu yüzden bakıldığı an değil
    ``fetched_at`` esas alınır (verilmezse veri şimdi çekilmiş sayılır).
    * Seans bitişi bu güne aitse: çekilme < seans sonu + ``CLOSE_FINAL_DELAY`` → tamamlanmamış.
    * Değilse: çubuğun tarihi, çekilme anındaki yerel gün veya sonrası → tamamlanmamış (temkinli).
    """
    zone = tz or "UTC"
    at = _utc(fetched_at)
    day = pd.Timestamp(last_date).normalize()
    if session_end:
        final = _final_at(session_end, tz)
        if (final - CLOSE_FINAL_DELAY).tz_convert(zone).normalize().tz_localize(None) == day:
            return at < final
    return day >= at.tz_convert(zone).normalize().tz_localize(None)


def adjusted_history_start(df: pd.DataFrame) -> int:
    """Düzeltilmiş kapanışın güvenilir olduğu ilk satırın konumu (0: tamamı güvenilir).

    Geriye dönük düzeltme zincirleme olduğundan bir bozukluk kendisinden önceki her satırı bozar.
    Yahoo'da kapanış bölünmeye göre düzeltilmiştir; temettü düzeltmesi fiyatı yalnızca küçültür. Bozukluk:
    * adj_close ≤ 0, ya da adj_close > close × ``MAX_ADJ_RATIO``;
    * temettü ≥ önceki kapanış (ör. FROTO 2004: fiyat 1,13 TL, temettü eski TL ile 18.756).
    """
    close, adj = df["close"].to_numpy(float), df["adj_close"].to_numpy(float)
    ok = np.isfinite(close) & (close > 0) & np.isfinite(adj)
    bad = np.flatnonzero(ok & ((adj <= 0) | (adj > close * MAX_ADJ_RATIO)))
    start = int(bad[-1]) + 1 if len(bad) else 0
    if len(df) > 1:
        div, prev = df["dividends"].to_numpy(float)[1:], close[:-1]
        bad_div = np.flatnonzero((prev > 0) & (div >= prev))
        if len(bad_div):
            start = max(start, int(bad_div[-1]) + 1)
    return start


def no_trade_days(df: pd.DataFrame) -> np.ndarray:
    """Yahoo'nun tatil yer tutucuları: hacim 0, O=H=L=C ve önceki kapanışın aynısı.

    BIST hisselerinde 2016–2019 resmî tatilleri böyle gelir; sahte sıfır getiri üretir ve "işlem günü"
    ufkunu kaydırır. Hacim verisi hiç olmayan seride hiçbir satır işaretlenmez.
    """
    vol = df["volume"].to_numpy(float)
    if not len(df) or not np.nanmedian(np.nan_to_num(vol)) > 0:
        return np.zeros(len(df), dtype=bool)
    o, h, lo, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    tol = 1e-4 * np.abs(c)
    flat = (np.abs(o - c) <= tol) & (np.abs(h - c) <= tol) & (np.abs(lo - c) <= tol)
    unchanged = np.r_[False, np.abs(c[1:] - c[:-1]) <= tol[1:]]
    return (vol == 0) & flat & unchanged


def clean_fetched(res: FetchResult, basis: str = PRICE_ADJUSTED) -> tuple[pd.DataFrame, QualityReport]:
    """Sağlayıcı/önbellek sonucunu KENDİ çekilme anı ve seans bilgisiyle temizler.

    Uygulama ve betikler bunu kullanır. Türetilmiş seride son gün denetimi bileşenler
    birleştirilmeden önce yapıldığı için burada tekrarlanmaz.
    """
    return clean_prices(res.data, res.meta.get("exchangeTimezoneName"), basis,
                        session_end=res.meta.get("session_end"), fetched_at=res.fetched_at,
                        check_last_bar=res.provider != "derived",
                        drop_no_trade=res.meta.get("instrumentType") in TRADED_ONLY,
                        exchange=None if res.provider == "derived" else res.meta.get("exchangeName"))


def clean_prices(raw: pd.DataFrame, tz: str | None = None, basis: str = PRICE_ADJUSTED,
                 session_end: str | None = None, fetched_at=None,
                 check_last_bar: bool = True,
                 drop_no_trade: bool = False,
                 exchange: str | None = None) -> tuple[pd.DataFrame, QualityReport]:
    rep = QualityReport(rows_raw=len(raw))
    idx = pd.DatetimeIndex(raw.index)
    rep.source_timezone = str(idx.tz) if idx.tz is not None else (tz or "yok (tarih)")
    df = raw.copy()
    df.index = to_local_dates(idx, tz)
    df = df.sort_index()

    dup = df.index.duplicated(keep="last")
    rep.duplicates_removed = int(dup.sum())
    df = df[~dup]

    if basis == PRICE_ADJUSTED and df["adj_close"].notna().sum() == 0:
        basis = PRICE_RAW
    rep.price_basis = basis

    if drop_no_trade:
        idle = no_trade_days(df)
        rep.no_trade_removed = int(idle.sum())
        df = df[~idle]

    valid_start = adjusted_history_start(df)
    if valid_start:
        rep.adjusted_invalid_rows = valid_start
        rep.adjusted_valid_from = df.index[valid_start] if valid_start < len(df) else None
        if basis == PRICE_ADJUSTED:
            df = df.iloc[valid_start:]

    missing = df[basis].isna()
    rep.missing_price_removed = int(missing.sum())
    df = df[~missing]
    nonpos = df[basis] <= 0
    rep.nonpositive_removed = int(nonpos.sum())
    df = df[~nonpos]

    if check_last_bar and len(df) and is_incomplete_last_bar(df.index[-1], tz, session_end, fetched_at):
        rep.incomplete_last_dropped = df.index[-1].strftime("%Y-%m-%d")
        df = df.iloc[:-1]

    # ---- denetim (audit.py): OHLC, takvim, bayat fiyat, aykırı hareket; değer uydurulmaz
    a = rep.audit
    if len(df):
        df, a.ohlc_fixed = au.fix_ohlc(df)
        cut, scale = au.scale_break_start(df[basis], df["splits"])
        a.scale_cut_rows = cut
        df = df.iloc[cut:]
        (a.calendar, a.calendar_from, a.sessions_expected, a.sessions_missing, off,
         a.off_calendar_kept) = au.calendar_check(df, basis, exchange)
        a.off_calendar_removed = [d.strftime("%Y-%m-%d") for d in df.index[off]]
        df = df[~off]
        stale = au.stale_runs(df[basis], df["volume"])
        a.stale_runs, a.stale_removed = au._runs(df.index, stale), int(stale.sum())
        df = df[~stale]
        limit = au.LIMIT_MOVE.get(a.calendar) if drop_no_trade else None
        moves, ticks = au.classify_moves(df[basis], df["splits"], limit)
        a.anomalies = sorted(scale + moves, key=lambda x: x["tarih"])
        df = df[~ticks]

    df["price"] = df[basis].astype(float)
    rep.rows_clean = len(df)
    if len(df):
        rep.first_date, rep.last_date = df.index[0], df.index[-1]
        gaps = pd.Series(df.index[1:] - df.index[:-1], index=df.index[1:]).dt.days
        big = gaps[gaps > 4].sort_values(ascending=False)
        rep.gaps_over_4_days = int(len(big))
        rep.largest_gap_days = int(gaps.max()) if len(gaps) else 0
        prev = {d: p for d, p in zip(df.index[1:], df.index[:-1])}
        rep.largest_gaps = [(prev[d].strftime("%Y-%m-%d"), d.strftime("%Y-%m-%d"), int(g))
                            for d, g in big.head(10).items()]
        lr = np.log(df["price"]).diff()
        ext = lr[lr.abs() > 0.20]
        rep.extreme_moves = [(d.strftime("%Y-%m-%d"), float(v)) for d, v in ext.items()]
    rep.splits = int((df["splits"].fillna(0) != 0).sum())
    rep.dividends = int((df["dividends"].fillna(0) != 0).sum())
    vol = df["volume"]
    rep.volume_available = bool(vol.notna().any() and (vol.fillna(0) > 0).any())
    rep.zero_volume_days = int((vol.fillna(0) == 0).sum()) if rep.volume_available else 0
    rep.grade, rep.grade_reasons = au.grade(a, rep.rows_clean, rep.adjusted_invalid_rows)
    both = df[["close", "adj_close"]].dropna()
    rep.adj_differs_from_close = bool(len(both) and
                                      (np.abs(both["close"] / both["adj_close"] - 1) > 1e-6).any())
    return df, rep


def slice_dates(df: pd.DataFrame, start, end) -> pd.DataFrame:
    return df.loc[(df.index >= pd.Timestamp(start)) & (df.index <= pd.Timestamp(end))]
