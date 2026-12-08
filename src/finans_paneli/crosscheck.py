"""İkinci kaynakla çapraz kontrol (BIST payları, BIST endeksleri, Dolar/TL).

İkinci kaynaklar:
* BIST payı: İş Yatırım ``HisseTekil`` (düzeltilmiş kapanış ``HGDG_KAPANIS``).
* BIST endeksi: İş Yatırım ``IndexHistoricalAll`` (günlük kapanış).
* Dolar/TL: TCMB döviz satış kuru (``HisseTekil`` yanıtındaki ``DD_DEGER``; TCMB'nin günlük XML
  dosyalarıyla birebir aynı olduğu 13.08.2018, 21.12.2021, 05.01.2015 ve 20.11.2026'da denetlendi).

Bu uç noktalar resmî API değildir, belgelenmemiştir ve haber vermeden değişebilir. Seyrek kullanılır
(varlık başına 12 saatte bir istek; disk önbelleği). Kontrol yalnız rapor üretir: birincil seri
DEĞİŞTİRİLMEZ, eksik gün ikinci kaynaktan doldurulmaz.

Yöntem. Ortak günlerde hizalanır. Seviye yerine log getiri karşılaştırılır, çünkü temettü düzeltmesi
iki kaynakta seriyi sabit bir oranla kaydırabilir: d_t = r_birincil,t − r_ikinci,t. Ayrışan gün
|d_t| > τ, τ = max(taban, 6·MAD-σ(d)). Taban: pay/endeks %0,5; Dolar/TL %1,5 (TCMB kuru 15:30'da
belirlenir, Yahoo günün sonunu verir: saat farkı tek başına günlük fark yaratır).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone

import numpy as np
import pandas as pd

KIND_STOCK, KIND_INDEX, KIND_FX = "stock", "index", "fx"
SOURCE_NAME = {KIND_STOCK: "İş Yatırım (pay kapanışı, düzeltilmiş)",
               KIND_INDEX: "İş Yatırım (endeks kapanışı)",
               KIND_FX: "TCMB döviz satış kuru (İş Yatırım verisi üzerinden)"}
STOCK_URL = "https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil"
INDEX_URL = ("https://www.isyatirim.com.tr/_Layouts/15/IsYatirim.Website/Common/"
             "ChartData.aspx/IndexHistoricalAll")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; finans-paneli/0.1)",
           "Referer": "https://www.isyatirim.com.tr/tr-tr/analiz/Sayfalar/default.aspx"}
FX_CARRIER = "THYAO"           # kur alanı her pay yanıtında aynı; uzun geçmişli likit bir pay taşıyıcı
START = pd.Timestamp("2000-01-01")
TIMEOUT = 20
MAX_AGE_H = 12.0
FLOOR = {KIND_STOCK: 0.005, KIND_INDEX: 0.005, KIND_FX: 0.015}
SIGMA_MULT = 6.0
LEVEL_TOL = {KIND_STOCK: 0.005, KIND_INDEX: 0.005, KIND_FX: 0.01}
RECENT = 250                   # son ~1 yıl: buradaki ayrışma notu etkiler

CLASS_DIV = "Temettü günü (fiyat türü farkı, beklenen)"
CLASS_SPLIT = "Bölünme/bedelsiz günü"
CLASS_DIFF = "Kaynaklar ayrışıyor"
CLASS_ONEDAY = "Tek günlük kapanış farkı (ertesi gün birleşiyor)"
CLASS_TIMING = "Saat farkı (ertesi gün birleşiyor; hata değil)"
RELIABLE_SHARE = 0.02          # yıllık ayrışma payı bunun altındaysa o yıl "uyumlu"


class CrossCheckError(Exception):
    pass


@dataclass
class CrossCheck:
    kind: str
    code: str
    source: str
    fetched_at: str
    from_cache: bool
    common_days: int = 0
    first_common: pd.Timestamp | None = None
    primary_last: pd.Timestamp | None = None
    second_last: pd.Timestamp | None = None
    sessions_ahead: list[str] = field(default_factory=list)     # ikinci kaynakta, birincilin son gününden sonra
    only_primary: list[str] = field(default_factory=list)       # ortak dönemde yalnız birincilde
    only_second: list[str] = field(default_factory=list)        # ortak dönemde yalnız ikincide
    median_abs_diff: float = float("nan")                       # medyan |d|, log getiri
    tau: float = float("nan")
    level_gap: float = float("nan")                             # son 250 günde medyan |q/q_son − 1|
    disagreements: list[dict] = field(default_factory=list)
    by_year: list[tuple[int, int, int]] = field(default_factory=list)   # (yıl, ortak gün, ayrışma)
    reliable_from: int | None = None          # bu yıldan beri her yıl ayrışma payı < %2
    status: str = ""
    reasons: list[str] = field(default_factory=list)            # notu etkileyen bulgular

    @property
    def ok(self) -> bool:
        return not self.reasons


# ------------------------------------------------------------------ hangi varlık, hangi kaynak
def plan(symbol: str, instrument_type: str | None, provider: str) -> tuple[str, str] | None:
    if provider not in ("yahoo", "isyatirim"):
        return None
    if symbol.upper() == "USDTRY=X":
        return KIND_FX, "USD"
    if symbol.upper().endswith(".IS"):
        code = symbol[:-3].upper()
        return (KIND_INDEX if (instrument_type or "").upper() == "INDEX" else KIND_STOCK), code
    return None


# ------------------------------------------------------------------ indirme ve çözme
def _http_get(url: str, params: dict) -> bytes:
    """Ağa çıkan tek nokta: İş Yatırım sağlayıcısınınki (testlerde değiştirilir)."""
    from .errors import FinansError
    from .providers import isyatirim as isy
    try:
        return isy.http_get(url, params)
    except FinansError as exc:
        raise CrossCheckError("ikinci kaynağa ulaşılamadı") from exc


def parse_stock(raw: bytes, column: str) -> pd.Series:
    try:
        body = json.loads(raw)
        rows = body.get("value") or []
    except (ValueError, AttributeError) as exc:
        raise CrossCheckError("ikinci kaynaktan beklenmeyen yanıt") from exc
    if not rows:
        raise CrossCheckError("ikinci kaynak bu sembol için veri vermedi")
    df = pd.DataFrame(rows)
    if column not in df or "HGDG_TARIH" not in df:
        raise CrossCheckError("ikinci kaynağın biçimi değişmiş")
    s = pd.Series(pd.to_numeric(df[column], errors="coerce").to_numpy(),
                  index=pd.to_datetime(df["HGDG_TARIH"], format="%d-%m-%Y"))
    return _tidy(s)


def parse_index(raw: bytes) -> pd.Series:
    """``{"data": [[epoch_ms, değer], ...]}``; zaman damgası İstanbul gece yarısı (UTC'de önceki gün
    21:00/22:00). İstanbul'a çevirip en yakın gece yarısına yuvarlanır."""
    try:
        rows = json.loads(raw)["data"]
    except (ValueError, KeyError, TypeError) as exc:
        raise CrossCheckError("ikinci kaynaktan beklenmeyen yanıt") from exc
    pairs = [(r[0], r[1]) for r in rows if isinstance(r, list) and len(r) >= 2 and None not in r[:2]]
    if not pairs:
        raise CrossCheckError("ikinci kaynak bu endeks için veri vermedi")
    a = np.asarray(pairs, float)
    local = pd.to_datetime(a[:, 0], unit="ms", utc=True).tz_convert("Europe/Istanbul").tz_localize(None)
    days = (local + pd.Timedelta(hours=12)).floor("D")
    return _tidy(pd.Series(a[:, 1], index=days))


def _tidy(s: pd.Series) -> pd.Series:
    s = s[np.isfinite(s) & (s > 0)]
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s.index.name = None
    return s.astype(float)


def download(kind: str, code: str, today: pd.Timestamp | None = None) -> pd.Series:
    end = (today or pd.Timestamp.now()).normalize()
    if kind == KIND_INDEX:
        raw = _http_get(INDEX_URL, {"endeks": code, "period": "1440",
                                    "from": START.strftime("%Y%m%d000000"), "to": end.strftime("%Y%m%d235959")})
        return parse_index(raw)
    params = {"hisse": code if kind == KIND_STOCK else FX_CARRIER,
              "startdate": START.strftime("%d-%m-%Y"), "enddate": end.strftime("%d-%m-%Y")}
    return parse_stock(_http_get(STOCK_URL, params), "HGDG_KAPANIS" if kind == KIND_STOCK else "DD_DEGER")


# ------------------------------------------------------------------ disk önbelleği
def _cache_path(kind: str, code: str):
    from .data import cache_dir
    return cache_dir() / f"cross__{kind}__{code}.json"


def load_second(kind: str, code: str, refresh: bool = False) -> tuple[pd.Series, str, bool]:
    """(seri, çekilme zamanı ISO, önbellekten mi). Taze önbellek varsa ağa çıkılmaz; indirme
    başarısızsa eski önbellek kullanılır, o da yoksa CrossCheckError."""
    path = _cache_path(kind, code)
    cached = None
    if path.exists():
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
            cached = (pd.Series(body["values"], index=pd.to_datetime(body["dates"]), dtype=float), body["fetched_at"])
        except (ValueError, KeyError):
            cached = None
    if cached is not None and not refresh:
        age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(cached[1])).total_seconds() / 3600
        if age_h < MAX_AGE_H:
            return cached[0], cached[1], True
    try:
        s = download(kind, code)
    except CrossCheckError:
        if cached is not None:
            return cached[0], cached[1], True
        raise
    now = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps({"kind": kind, "code": code, "fetched_at": now,
                                "dates": [d.strftime("%Y-%m-%d") for d in s.index],
                                "values": [float(x) for x in s.to_numpy()]}), encoding="utf-8")
    return s, now, False


# ------------------------------------------------------------------ karşılaştırma
def _robust_sigma(x: np.ndarray) -> float:
    x = x[np.isfinite(x)]
    if len(x) < 10:
        return 0.0
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def compare(primary: pd.Series, second: pd.Series, kind: str,
            events: pd.DataFrame | None = None, basis: str = "adj_close") -> dict:
    """Birincil (temizlenmiş) seri ile ikinci kaynağı karşılaştırır; CrossCheck alanlarını döndürür."""
    p, s = primary.dropna().astype(float), second.dropna().astype(float)
    p, s = p[p > 0], s[s > 0]
    out: dict = {"primary_last": p.index[-1] if len(p) else None,
                 "second_last": s.index[-1] if len(s) else None}
    lo, hi = max(p.index[0], s.index[0]), min(p.index[-1], s.index[-1])
    common = p.index.intersection(s.index)
    common = common[(common >= lo) & (common <= hi)]
    out["sessions_ahead"] = [d.strftime("%Y-%m-%d") for d in s.index[s.index > p.index[-1]]]
    span_p, span_s = p[(p.index >= lo) & (p.index <= hi)], s[(s.index >= lo) & (s.index <= hi)]
    out["only_primary"] = [d.strftime("%Y-%m-%d") for d in span_p.index.difference(common)]
    out["only_second"] = [d.strftime("%Y-%m-%d") for d in span_s.index.difference(common)]
    out["common_days"] = len(common)
    if len(common) < 30:
        out["disagreements"] = []
        return out
    out["first_common"] = common[0]
    a, b = p.reindex(common), s.reindex(common)
    d = (np.log(a).diff() - np.log(b).diff()).iloc[1:]
    sig = _robust_sigma(d.to_numpy())
    tau = max(FLOOR[kind], SIGMA_MULT * sig)
    out["median_abs_diff"] = float(np.median(np.abs(d)))
    out["tau"] = tau
    q = (a / b)
    tail = q.iloc[-RECENT:]
    out["level_gap"] = float(np.median(np.abs(tail / q.iloc[-1] - 1))) if kind != KIND_FX \
        else float(np.median(np.abs(tail - 1)))
    ev = events if events is not None else pd.DataFrame(index=common)
    div = ev["dividends"].fillna(0) if "dividends" in ev else pd.Series(dtype=float)
    spl = ev["splits"].fillna(0) if "splits" in ev else pd.Series(dtype=float)
    def in_gap(z: pd.Series) -> pd.Series:
        """Her ortak gün t için (önceki ortak gün, t] aralığında olay var mı (searchsorted, tek geçiş)."""
        if not len(z):
            return pd.Series(False, index=common)
        days = np.sort(z.index[z.to_numpy() != 0].to_numpy())
        c = np.searchsorted(days, common.to_numpy(), side="right")
        return pd.Series(np.r_[c[0] > 0, np.diff(c) > 0], index=common)

    split_hit, div_hit = in_gap(spl), in_gap(div)
    rows = []
    big = np.abs(d.to_numpy()) > tau
    dv = d.to_numpy()
    k = 0
    while k < len(d):
        if not big[k]:
            k += 1
            continue
        t = d.index[k]
        prev = common[common.get_loc(t) - 1]
        # bir gün ayrışıp ertesi gün geri dönen çift tek olaydır: o gün bir kaynağın fiyatı farklı
        pair = k + 1 < len(d) and big[k + 1] and np.sign(dv[k + 1]) == -np.sign(dv[k]) \
            and abs(dv[k] + dv[k + 1]) < tau
        if split_hit[t]:
            cls = CLASS_SPLIT
        elif basis == "close" and div_hit[t]:
            cls = CLASS_DIV
        elif pair:
            cls = CLASS_TIMING if kind == KIND_FX else CLASS_ONEDAY
        else:
            cls = CLASS_DIFF
        rows.append({"tarih": t, "birincil": float(np.log(a[t] / a[prev])),
                     "ikinci": float(np.log(b[t] / b[prev])), "sinif": cls,
                     "birincil_fiyat": float(a[t]), "ikinci_fiyat": float(b[t])})
        k += 2 if pair else 1
    out["disagreements"] = rows
    years = pd.Series(1, index=d.index).groupby(d.index.year).sum()
    bad = pd.Series([x["tarih"].year for x in rows if x["sinif"] in (CLASS_DIFF, CLASS_ONEDAY)], dtype=int)
    bad = bad.value_counts().reindex(years.index, fill_value=0)
    out["by_year"] = [(int(y), int(years[y]), int(bad[y])) for y in years.index]
    reliable = None
    for y in reversed(years.index):
        if bad[y] / years[y] >= RELIABLE_SHARE:
            break
        reliable = int(y)
    out["reliable_from"] = reliable
    return out


def judge(cc: CrossCheck) -> None:
    """Durum ve notu etkileyen bulgular."""
    reasons = []
    if cc.common_days < 30:
        cc.status = "Karşılaştırılamadı (ortak gün çok az)"
        return
    recent_from = None
    if cc.primary_last is not None:
        recent_from = cc.primary_last - pd.Timedelta(days=365)
    recent = [x for x in cc.disagreements if x["sinif"] in (CLASS_DIFF, CLASS_ONEDAY)
              and recent_from is not None and x["tarih"] >= recent_from]
    if recent:
        reasons.append(f"İkinci kaynakla son bir yılda {len(recent)} gün ayrışma var "
                       f"(son: {recent[-1]['tarih']:%d.%m.%Y}).")
    if len(cc.sessions_ahead) >= 2:
        reasons.append(f"Fiyat verisi geride: ikinci kaynakta {cc.primary_last:%d.%m.%Y} sonrasında "
                       f"{len(cc.sessions_ahead)} işlem günü daha var (son: {cc.second_last:%d.%m.%Y}).")
    if np.isfinite(cc.level_gap) and cc.level_gap > LEVEL_TOL[cc.kind]:
        reasons.append(f"Son bir yılda iki kaynağın seviyeleri arasında medyan %{cc.level_gap * 100:.2f} fark var.")
    cc.reasons = reasons
    cc.status = "Uyumlu" if not reasons else "Farklar var"


def apply_to_quality(quality, cc: CrossCheck | None):
    """Notu etkileyen çapraz kontrol bulgularını kalite raporunun KOPYASINA ekler (Yeşil → Sarı)."""
    from dataclasses import replace

    from .audit import GREEN, NO_ISSUE, YELLOW
    if cc is None or cc.ok:
        return quality
    reasons = [r for r in quality.grade_reasons if r != NO_ISSUE]
    return replace(quality, grade=YELLOW if quality.grade == GREEN else quality.grade,
                   grade_reasons=reasons + cc.reasons)


def check(primary: pd.Series, kind: str, code: str, events: pd.DataFrame | None = None,
          basis: str = "adj_close", refresh: bool = False, second: pd.Series | None = None,
          second_source: str = "", second_fetched_at: str = "") -> CrossCheck:
    """``second`` verilirse (ör. birincil İş Yatırım iken Yahoo serisi) indirme yapılmaz."""
    if second is None:
        second, fetched_at, from_cache = load_second(kind, code, refresh)
        source = SOURCE_NAME[kind]
    else:
        fetched_at, from_cache, source = second_fetched_at, True, second_source
    cc = CrossCheck(kind=kind, code=code, source=source, fetched_at=fetched_at, from_cache=from_cache)
    for k, v in compare(primary, second, kind, events, basis).items():
        setattr(cc, k, v)
    judge(cc)
    return cc
