r"""Veri denetimi: OHLC tutarlılığı, bayat fiyat dizileri, aykırı hareket sınıflandırması, borsa takvimi
ve tek bakışta kalite notu. ``cleaning.clean_prices`` bu işlevleri sırayla uygular.

İlke (cleaning.py ile aynı): değer UYDURULMAZ. Hatalı olduğu gösterilebilen satır ya da alan çıkarılır
(NaN), her müdahale raporda tarihiyle listelenir.

Aykırı hareket sınıfları
------------------------
Aday: |r_t| > max(%10, 8·σ̂_t), r_t = ln(P_t / P_{t−1}), σ̂_t = 1,4826 · medyan(|r − medyan(r)|) son 60 günde
(t hariç; MAD tabanlı, büyük hareketlerden etkilenmez).
* Geri dönen sıçrama (hatalı fiyat): ertesi gün ters yönde ve |r_t + r_{t+1}| < 0,3·|r_t|. Fiyat bir gün
  sıçrayıp hemen eski seviyesine dönmüştür; gerçek bir piyasa hareketi 8σ'yı bir günde tamamen geri
  almaz. P_t çıkarılır (getiri r_{t−1→t+1} olarak kalır).
* Düzeltilmemiş bölünme: ±2 gün içinde bölünme kaydı var ve P_t/P_{t−1} bölünme oranının tersine %3 içinde
  yakın. Seri bölünmeye göre düzeltilmemiştir; analiz güvenilmez (kırmızı not), değer değiştirilmez.
* Bölünme kaydıyla açıklanan: kayıt var, oran uymuyor; bilgi.
* Açıklanmamış büyük hareket: gerçek olabilir (kriz) ya da kayıtsız bedelsiz/bölünme; korunur, kontrol önerilir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
import pandas as pd

SPIKE_MIN = 0.10
SPIKE_SIGMA = 8.0
SIGMA_WINDOW = 60
REVERSAL_RATIO = 0.3
SPLIT_TOL = 0.03
STALE_RUN = 5                 # art arda bu kadar aynı fiyat → bayat
OHLC_TOL = 1e-6

# Yahoo borsa kodu → exchange_calendars takvimi
EXCHANGE_CALENDARS = {
    "IST": "XIST",
    "NMS": "XNYS", "NGM": "XNYS", "NCM": "XNYS", "NYQ": "XNYS", "PCX": "XNYS", "ASE": "XNYS", "BTS": "XNYS",
    "NAS": "XNYS",
    "GER": "XETR", "FRA": "XFRA", "LSE": "XLON", "PAR": "XPAR", "AMS": "XAMS", "MIL": "XMIL", "MCE": "XMAD",
    "EBS": "XSWX", "TYO": "XTKS", "HKG": "XHKG", "TOR": "XTSE", "ASX": "XASX",
}

CLASS_TICK = "Geri dönen sıçrama (hatalı fiyat, çıkarıldı)"
CLASS_UNADJ = "Düzeltilmemiş bölünme (seri güvenilmez)"
CLASS_SPLIT = "Bölünme kaydıyla açıklanan"
CLASS_OPEN = "Büyük hareket (kayıt yok; çoğunlukla gerçek piyasa olayı)"
CLASS_LAST = "Son gün sıçraması (henüz doğrulanamaz)"
NO_ISSUE = "Denetimlerin hiçbirinde sorun bulunmadı."
CLASS_LIMIT ="Borsa fiyat limitini aşan hareket (düzeltilmemiş sermaye işlemi olası)"
CLASS_SCALE = "Ölçek kırılması (öncesi kullanılmadı)"

SCALE_BREAK = np.log(4.0)     # tek günde ×4 ya da ÷4: hiçbir varlıkta piyasa hareketi değil, birim/ölçek hatası
# BIST payları günlük fiyat limitiyle işlem görür (dönemine göre ±%10–20); bir günde %25'i aşan hareket ancak
# düzeltilmemiş bir sermaye işleminde (bedelsiz, bölünme, birleşme) ya da veri hatasında görülür.
LIMIT_MOVE = {"XIST": 0.25}


def scale_break_start(price: pd.Series, splits: pd.Series | None = None) -> tuple[int, list[dict]]:
    """Son ölçek kırılmasından sonraki ilk satırın konumu (0: kırılma yok). Bölünme kaydıyla açıklanan
    sıçramalar kırılma sayılmaz (düzeltilmemiş bölünme sınıfı ayrıca yakalar)."""
    r = np.log(price.astype(float)).diff()
    sp = splits.fillna(0) if splits is not None else pd.Series(0.0, index=price.index)
    breaks = []
    for d in r.index[(r.abs() > SCALE_BREAK).to_numpy()]:
        window = sp[(sp.index >= d - pd.Timedelta(days=3)) & (sp.index <= d + pd.Timedelta(days=3))]
        if not (window != 0).any():
            breaks.append({"tarih": d, "getiri": float(r[d]), "sinif": CLASS_SCALE})
    if not breaks:
        return 0, []
    return int(price.index.get_loc(breaks[-1]["tarih"])), breaks


@dataclass
class AuditReport:
    ohlc_fixed: list[str] = field(default_factory=list)            # yüksek/düşük/açılış alanı çıkarılan günler
    stale_runs: list[tuple[str, str, int]] = field(default_factory=list)   # (baş, son, uzunluk)
    stale_removed: int = 0
    anomalies: list[dict] = field(default_factory=list)            # tarih, getiri, sınıf
    calendar: str = ""                                             # kullanılan takvim (boş: yok)
    calendar_from: str = ""
    sessions_expected: int = 0
    sessions_missing: list[str] = field(default_factory=list)
    off_calendar_removed: list[str] = field(default_factory=list)  # takvim dışı, fiyatı değişmemiş satırlar
    off_calendar_kept: list[str] = field(default_factory=list)     # takvim dışı ama işlem görmüş gibi
    scale_cut_rows: int = 0                                        # ölçek kırılması öncesi çıkarılan satır

    @property
    def missing_share(self) -> float:
        return len(self.sessions_missing) / self.sessions_expected if self.sessions_expected else 0.0


# --------------------------------------------------------------------------------------------- OHLC

def fix_ohlc(df: pd.DataFrame, price_col: str = "close") -> tuple[pd.DataFrame, list[str]]:
    """Yüksek ≥ max(açılış, kapanış) ≥ min(açılış, kapanış) ≥ düşük ve yüksek ≥ düşük olmalı. Bozuk satırda
    kapanış korunur; açılış/yüksek/düşük NaN yapılır (aralık tahmincileri o günü kullanmaz)."""
    o, h, lo, c = (df[k].astype(float) for k in ("open", "high", "low", "close"))
    have = o.notna() & h.notna() & lo.notna() & c.notna() & (o > 0) & (h > 0) & (lo > 0)
    tol = OHLC_TOL * c.abs()
    bad = have & ((h + tol < np.maximum(o, c)) | (lo - tol > np.minimum(o, c)) | (h + tol < lo))
    out = df.copy()
    out.loc[bad, ["open", "high", "low"]] = np.nan
    return out, [d.strftime("%Y-%m-%d") for d in df.index[bad]]


# --------------------------------------------------------------------------------------------- bayat fiyat

def stale_runs(price: pd.Series, volume: pd.Series | None, min_run: int = STALE_RUN) -> np.ndarray:
    """Art arda ``min_run`` ve fazla aynı fiyat: dizinin ilk satırı dışındakiler işaretlenir. Hacim verisi
    varsa yalnız hacmi sıfır olan diziler (işlemli ama fiyatı değişmeyen hisse gerçek olabilir)."""
    p = price.to_numpy(float)
    same = np.r_[False, np.abs(np.diff(p)) <= 1e-9 * np.abs(p[1:])]
    vol_ok = np.ones(len(p), bool)
    if volume is not None and (volume.fillna(0) > 0).any():
        vol_ok = volume.fillna(0).to_numpy() == 0
    mark = np.zeros(len(p), bool)
    i = 1
    while i < len(p):
        if same[i]:
            j = i
            while j + 1 < len(p) and same[j + 1]:
                j += 1
            run = j - i + 2                                   # i−1 dahil
            if run >= min_run and vol_ok[i: j + 1].all():
                mark[i: j + 1] = True
            i = j + 1
        else:
            i += 1
    return mark


def _runs(index: pd.DatetimeIndex, mark: np.ndarray) -> list[tuple[str, str, int]]:
    out, i = [], 0
    while i < len(mark):
        if mark[i]:
            j = i
            while j + 1 < len(mark) and mark[j + 1]:
                j += 1
            out.append((index[i - 1].strftime("%Y-%m-%d"), index[j].strftime("%Y-%m-%d"), j - i + 2))
            i = j + 1
        else:
            i += 1
    return out


# --------------------------------------------------------------------------------------------- aykırı hareket

def robust_sigma(r: pd.Series, window: int = SIGMA_WINDOW) -> pd.Series:
    """t hariç son ``window`` günün MAD tabanlı oynaklığı."""
    past = r.shift(1)
    med = past.rolling(window, min_periods=20).median()
    mad = (past - med).abs().rolling(window, min_periods=20).median()
    return 1.4826 * mad


def classify_moves(price: pd.Series, splits: pd.Series | None = None, limit: float | None = None
                   ) -> tuple[list[dict], np.ndarray]:
    """Dönüş: (aykırı hareket listesi, çıkarılacak satır maskesi). Geri dönen sıçramalar yinelemeli
    çıkarılır (bir sıçrama çıkınca komşu getiriler yeniden hesaplanır)."""
    p = price.astype(float).copy()
    drop = np.zeros(len(p), bool)
    found: list[dict] = []
    split_days = (splits.fillna(0)[splits.fillna(0) != 0] if splits is not None
                  else pd.Series(dtype=float, index=pd.DatetimeIndex([])))
    for _ in range(50):                                        # yineleme sınırı
        live = p[~drop]
        r = np.log(live).diff()
        sig = robust_sigma(r)
        thr = np.maximum(SPIKE_MIN, SPIKE_SIGMA * sig.fillna(np.inf))
        cand = r.index[(r.abs() > thr).to_numpy()]
        removed = False
        for d in cand:
            k = live.index.get_loc(d)
            rt = float(r.iloc[k])
            if k + 1 < len(live):
                rn = float(r.iloc[k + 1])
                if np.sign(rn) == -np.sign(rt) and abs(rt + rn) < REVERSAL_RATIO * abs(rt) and abs(rn) > thr.iloc[k] / 2:
                    drop[p.index.get_loc(d)] = True
                    found.append({"tarih": d, "getiri": rt, "sinif": CLASS_TICK})
                    removed = True
                    break
        if not removed:
            break
    live = p[~drop]
    r = np.log(live).diff()
    thr = np.maximum(SPIKE_MIN, SPIKE_SIGMA * robust_sigma(r).fillna(np.inf))
    for d in r.index[(r.abs() > thr).to_numpy()]:
        k = live.index.get_loc(d)
        rt = float(r.iloc[k])
        near = split_days[(split_days.index >= d - pd.Timedelta(days=3)) & (split_days.index <= d + pd.Timedelta(days=3))]
        if len(near):
            ratio = float(near.iloc[0])
            unadj = ratio > 0 and abs(np.exp(rt) * ratio - 1) < SPLIT_TOL
            cls = CLASS_UNADJ if unadj else CLASS_SPLIT
        elif limit is not None and abs(np.exp(rt) - 1) > limit:
            cls = CLASS_LIMIT
        else:
            cls = CLASS_LAST if k == len(live) - 1 else CLASS_OPEN
        found.append({"tarih": d, "getiri": rt, "sinif": cls})
    found.sort(key=lambda x: x["tarih"])
    return found, drop


# --------------------------------------------------------------------------------------------- takvim

@lru_cache(maxsize=16)
def _calendar(code: str):
    import exchange_calendars as xc
    return xc.get_calendar(code)


def calendar_code(exchange: str | None) -> str:
    return EXCHANGE_CALENDARS.get((exchange or "").upper(), "")


def calendar_check(df: pd.DataFrame, price_col: str, exchange: str | None
                   ) -> tuple[str, str, int, list[str], np.ndarray, list[str]]:
    """Takvimde olup veride olmayan işlem günleri; veride olup takvimde olmayan günler.
    Dönüş: (takvim, başlangıç, beklenen, eksik günler, çıkarılacak maske, takvim dışı korunan günler).
    Takvim dışı satır yer tutucu belirtisi taşıyorsa çıkarılır: fiyat önceki günle aynı, ya da açılış =
    yüksek = düşük = kapanış (işlem görmemiş çubuk), ya da hacim sıfır. Ör. Yahoo'da BIST'in 8.2.2023
    deprem kapanışı ve bayram günleri düz çubuk ve birkaç lotluk hacimle gelir. İşlem görmüş gibi görünen
    takvim dışı satır korunur (takvim eksik olabilir) ve raporlanır."""
    index, price = df.index, df[price_col]
    code = calendar_code(exchange)
    drop = np.zeros(len(index), bool)
    if not code or len(index) < 2:
        return "", "", 0, [], drop, []
    cal = _calendar(code)
    lo = max(index[0], cal.first_session.tz_localize(None) if cal.first_session.tz else cal.first_session)
    hi = min(index[-1], cal.last_session.tz_localize(None) if cal.last_session.tz else cal.last_session)
    if lo >= hi:
        return code, "", 0, [], drop, []
    sessions = pd.DatetimeIndex(cal.sessions_in_range(lo, hi)).tz_localize(None).normalize()
    present = pd.DatetimeIndex(index)
    missing = sessions.difference(present)
    inside = (present >= lo) & (present <= hi)
    off = inside & ~present.isin(sessions)
    p = price.to_numpy(float)
    unchanged = np.r_[False, np.abs(np.diff(p)) <= 1e-9 * np.abs(p[1:])]
    o, h, lo_, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    tol = 1e-6 * np.abs(c)
    flat = (np.abs(h - lo_) <= tol) & (np.abs(o - c) <= tol)
    vol = df["volume"].to_numpy(float) if "volume" in df else np.full(len(df), np.nan)
    has_volume = np.nanmax(np.nan_to_num(vol, nan=0.0)) > 0 if len(vol) else False
    idle = (np.nan_to_num(vol, nan=0.0) == 0) if has_volume else np.zeros(len(df), bool)
    placeholder = unchanged | flat | idle
    drop = off & placeholder
    kept = [d.strftime("%Y-%m-%d") for d in present[off & ~placeholder]]
    return code, lo.strftime("%Y-%m-%d"), len(sessions), [d.strftime("%Y-%m-%d") for d in missing], drop, kept


# --------------------------------------------------------------------------------------------- not

GREEN, YELLOW, RED = "Yeşil", "Sarı", "Kırmızı"


def grade(audit: AuditReport, rows_clean: int, adjusted_invalid_rows: int, ppy: float = 252) -> tuple[str, list[str]]:
    """Tek bakışta güven notu ve nedenleri (en ağırdan hafife)."""
    red, yellow = [], []
    unadj = [a for a in audit.anomalies if a["sinif"] == CLASS_UNADJ]
    if unadj:
        red.append(f"{len(unadj)} günde bölünme düzeltilmemiş görünüyor; getiri ve risk hesapları bozulur.")
    if audit.missing_share > 0.02:
        red.append(f"Borsa takvimindeki işlem günlerinin %{audit.missing_share * 100:.1f}'i veride yok.")
    elif audit.missing_share > 0.005:
        yellow.append(f"Borsa takvimindeki işlem günlerinin %{audit.missing_share * 100:.1f}'i veride yok.")
    if rows_clean < 3 * ppy:
        yellow.append("Geçmiş 3 yıldan kısa; tahmin ve risk ölçüleri belirsizdir.")
    ticks = sum(a["sinif"] == CLASS_TICK for a in audit.anomalies)
    if ticks:
        yellow.append(f"{ticks} hatalı fiyat (geri dönen sıçrama) bulundu ve çıkarıldı.")
    # CLASS_OPEN nota girmez: uzun geçmişte krizler (1987, 2000, 2018 kur krizi) gerçektir; liste bilgi içindir.
    scale = [a for a in audit.anomalies if a["sinif"] == CLASS_SCALE]
    if scale:
        yellow.append(f"Ölçek kırılması: {scale[-1]['tarih']:%d.%m.%Y} öncesindeki fiyatlar farklı birimde "
                      f"(tek günde ×{np.exp(abs(scale[-1]['getiri'])):.0f}); o kısım kullanılmadı.")
    limit = sum(a["sinif"] == CLASS_LIMIT for a in audit.anomalies)
    if limit:
        yellow.append(f"{limit} gün borsa fiyat limitini aşan hareket var: düzeltilmemiş bedelsiz/bölünme olabilir; "
                      "o günlerin getirisi gerçek değildir.")
    if any(a["sinif"] == CLASS_LAST for a in audit.anomalies):
        yellow.append("Son gündeki büyük hareket henüz doğrulanamıyor (ertesi gün geri dönerse hatalı fiyattır).")
    if audit.stale_removed:
        yellow.append(f"{audit.stale_removed} işlem görmemiş gün (fiyat donmuş, hacim yok; işlem durdurma ya da "
                      "veri hatası) çıkarıldı; sonraki ilk getiri bu boşluğu kapsar.")
    if rows_clean and len(audit.ohlc_fixed) / rows_clean > 0.01:
        yellow.append(f"Satırların %{len(audit.ohlc_fixed) / rows_clean * 100:.1f}'inde yüksek/düşük fiyat tutarsız.")
    if adjusted_invalid_rows:
        yellow.append("Sağlayıcının düzeltilmiş fiyat geçmişinin başı bozuk; o kısım kullanılmadı.")
    if len(audit.off_calendar_kept) > 3:            # birkaç gün: takvimin kendi eksiği olabilir (ör. 1.5.2009)
        yellow.append(f"{len(audit.off_calendar_kept)} gün borsa takviminde yok ama işlem görmüş gibi.")
    if red:
        return RED, red + yellow
    if yellow:
        return YELLOW, yellow
    return GREEN, [NO_ISSUE]
