"""İş Yatırım: BIST payları için birincil fiyat kaynağı (Yahoo yedek ve karşılaştırma kaynağıdır).

Neden? Çapraz kontrolde Yahoo'nun BIST pay verisi 2012 öncesinde İş Yatırım'dan yılda 150–190 gün
ayrıştı (ör. 2008'de günlük ±%4, günlerce değişmeyen en yüksek fiyat). THYAO'da 3.1.2005'te ×982
ölçek kırılması var. İş Yatırım'da ikisi de yok. İş Yatırım bir Borsa İstanbul üyesidir.

Uç nokta ``HisseTekil`` resmî bir API değildir, belgelenmemiştir ve haber vermeden değişebilir; alınamazsa
panel Yahoo'ya döner (bkz. ``data.DataService.fetch``). Seyrek kullanılır: sembol başına önbellek süresi
kadar bir istek.

Alanlar: HG_KAPANIS / HG_MIN / HG_MAX ham (düzeltilmemiş) kapanış/en düşük/en yüksek; HGDG_KAPANIS
bedelsiz ve temettü düzeltmeli kapanış; HGDG_HACIM TL işlem hacmi. Açılış fiyatı yoktur.

Sermaye işlemleri ayrıca verilmez; düzeltme oranından çıkarılır: ρ_t = HGDG_KAPANIS / HG_KAPANIS. Düzeltme
yalnız işlem gününden ÖNCEKİ fiyatlara uygulandığından ρ o gün sıçrar, k = ρ_t / ρ_{t−1} > 1.
k ≥ ``SPLIT_MIN``: bedelsiz/bölünme (oran k, Yahoo'daki ``splits`` ile aynı anlamda). Daha küçük sıçrama:
nakit temettü, tutar = kapanış_{t−1}·(1 − 1/k). Açılış/yüksek/düşük/kapanış, Yahoo'nun tanımıyla aynı
olacak biçimde YALNIZ bölünmeye göre düzeltilir; ``adj_close`` kaynağın kendi düzeltilmiş kapanışıdır.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from ..errors import DataValidationError, EmptyDataError, PriceNetworkError
from .base import FetchResult, standardize

NAME = "isyatirim"
LABEL = "İş Yatırım"
STOCK_URL = "https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; finans-paneli/0.1)",
           "Referer": "https://www.isyatirim.com.tr/tr-tr/analiz/Sayfalar/default.aspx"}
START = pd.Timestamp("2000-01-01")
TIMEOUT = 20
SPLIT_MIN = 1.10            # düzeltme oranında bu kadar sıçrama: bedelsiz/bölünme; altı: temettü
                            # (%10'dan büyük nakit temettü nadirdir; %10–25 bedelsiz sıktır)
EVENT_EPS = 1e-4            # oran değişimi bundan küçükse olay yok (yuvarlama gürültüsü)
# Yahoo olmadan da çalışabilmek için gereken meta (Yahoo alınabilirse onunki kullanılır)
BIST_META = {"currency": "TRY", "exchangeName": "IST", "fullExchangeName": "Istanbul",
             "exchangeTimezoneName": "Europe/Istanbul", "instrumentType": "EQUITY",
             "dataGranularity": "1d"}


def http_get(url: str, params: dict) -> bytes:
    """Ağa çıkan tek nokta (testlerde değiştirilir)."""
    import requests
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
    except requests.RequestException as exc:
        raise PriceNetworkError(f"İş Yatırım: {type(exc).__name__}: {exc}",
                                user_message="İş Yatırım verisine ulaşılamadı.") from exc
    return r.content


def stock_params(code: str, today: pd.Timestamp | None = None) -> dict:
    end = (today or pd.Timestamp.now()).normalize()
    return {"hisse": code, "startdate": START.strftime("%d-%m-%Y"), "enddate": end.strftime("%d-%m-%Y")}


def rows(raw: bytes) -> pd.DataFrame:
    try:
        body = json.loads(raw)
        value = body.get("value") or []
    except (ValueError, AttributeError) as exc:
        raise DataValidationError("İş Yatırım: beklenmeyen yanıt") from exc
    if not value:
        raise EmptyDataError("İş Yatırım: boş yanıt",
                             user_message="İş Yatırım bu sembol için veri döndürmedi.")
    df = pd.DataFrame(value)
    if "HGDG_TARIH" not in df:
        raise DataValidationError("İş Yatırım: biçim değişmiş (HGDG_TARIH yok)")
    df.index = pd.to_datetime(df["HGDG_TARIH"], format="%d-%m-%Y")
    df.index.name = None
    return df[~df.index.duplicated(keep="last")].sort_index()


def _num(df: pd.DataFrame, col: str) -> pd.Series:
    s = pd.to_numeric(df[col], errors="coerce") if col in df else pd.Series(np.nan, index=df.index)
    return s.where(s > 0)


def to_standard(df: pd.DataFrame) -> pd.DataFrame:
    """İş Yatırım satırları → standart sütunlar (bkz. modül açıklaması)."""
    raw_c, adj = _num(df, "HG_KAPANIS"), _num(df, "HGDG_KAPANIS")
    ok = raw_c.notna() & adj.notna()
    if ok.sum() == 0:
        raise DataValidationError("İş Yatırım: kapanış alanları boş")
    df, raw_c, adj = df[ok], raw_c[ok], adj[ok]
    rho = adj / raw_c
    k = (rho / rho.shift(1)).fillna(1.0)
    # Yuvarlama: ham kapanış 2, düzeltilmiş 4 basamaklı. ρ'nun göreli yuvarlama hatası ≈ 0,005/ham +
    # 0,00005/düzeltilmiş; iki günün toplamının 2 katından küçük sıçrama olay sayılmaz. Ayrıca olay
    # kalıcıdır: ertesi gün ρ eski düzeyine dönmez (ρ_{t+1}/ρ_{t−1} de eşiği aşar).
    rel = 0.005 / raw_c + 0.00005 / adj
    eps = np.maximum(EVENT_EPS, 2 * (rel + rel.shift(1).fillna(rel)))
    k_next = (rho.shift(-1) / rho.shift(1)).fillna(k)
    event = (k > 1 + eps) & (k_next > 1 + eps)
    split = k.where(event & (k >= SPLIT_MIN), 0.0)
    div_k = k.where(event & (k < SPLIT_MIN), 1.0)
    dividends = (raw_c.shift(1) * (1 - 1 / div_k)).fillna(0.0)
    # yalnız bölünmeye göre düzeltme: t gününden SONRAKİ bölünmelerin çarpımına böl
    factor = split.replace(0.0, 1.0)
    later = factor[::-1].cumprod()[::-1].shift(-1).fillna(1.0)
    out = pd.DataFrame({
        "open": np.nan,
        "high": _num(df, "HG_MAX") / later,
        "low": _num(df, "HG_MIN") / later,
        "close": raw_c / later,
        "adj_close": adj,
        "volume": pd.to_numeric(df.get("HGDG_HACIM"), errors="coerce"),
        "dividends": dividends.where(dividends > 0, 0.0),
        "splits": split,
    }, index=df.index)
    # İstanbul gece yarısı (Yahoo ile aynı zaman damgası biçimi; temizleme yerel güne indirger)
    out.index = out.index.tz_localize("Europe/Istanbul")
    return standardize(out)


class IsYatirimProvider:
    name = NAME
    label = LABEL

    def fetch(self, symbol: str) -> FetchResult:
        if not symbol.upper().endswith(".IS"):
            raise EmptyDataError(f"İş Yatırım: {symbol} BIST payı değil")
        code = symbol[:-3].upper()
        data = to_standard(rows(http_get(STOCK_URL, stock_params(code))))
        return FetchResult(data=data, provider=NAME, provider_label=LABEL, symbol=symbol,
                           fetched_at=datetime.now(timezone.utc), meta=dict(BIST_META),
                           notes=["Açılış fiyatı bu kaynakta yok; hacim TL cinsindendir."])

    def search(self, query: str, limit: int = 10):
        return []
