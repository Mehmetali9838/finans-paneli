"""Veri denetimi (audit.py): OHLC, bayat fiyat, aykırı hareket sınıfları, ölçek kırılması, borsa takvimi, not."""

import numpy as np
import pandas as pd

from finans_paneli import audit as au
from finans_paneli.cleaning import clean_prices


def _frame(price, start="2024-01-02", volume=1000.0, index=None):
    idx = index if index is not None else pd.bdate_range(start, periods=len(price))
    p = np.asarray(price, float)
    return pd.DataFrame({"open": p, "high": p * 1.01, "low": p * 0.99, "close": p, "adj_close": p,
                         "volume": volume, "dividends": 0.0, "splits": 0.0}, index=idx)


def _walk(n, seed=0, vol=0.01):
    return 100 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, vol, n)))


def test_ohlc_tutarsiz_alanlar_cikar_kapanis_kalir():
    df = _frame(_walk(10))
    df.iloc[3, df.columns.get_loc("high")] = df["close"].iloc[3] * 0.9      # yüksek < kapanış
    out, bad = au.fix_ohlc(df)
    assert bad == [df.index[3].strftime("%Y-%m-%d")]
    assert out[["open", "high", "low"]].iloc[3].isna().all() and out["close"].iloc[3] == df["close"].iloc[3]
    assert out.drop(index=df.index[3]).notna().all().all()


def test_bayat_fiyat_dizisi():
    p = _walk(30)
    p[10:16] = p[10]                                          # 6 aynı fiyat → 5 satır işaretli
    p[20:23] = p[20]                                          # 3 aynı fiyat → kısa, dokunulmaz
    m = au.stale_runs(pd.Series(p), pd.Series(np.where(np.arange(30) >= 10, 0.0, 1000.0)))
    assert m.sum() == 5 and m[11:16].all() and not m[10] and not m[21:23].any()
    assert not au.stale_runs(pd.Series(p), pd.Series(np.full(30, 1000.0))).any()   # işlemli: gerçek olabilir


def test_geri_donen_sicrama_cikarilir_gercek_cokus_korunur():
    p = _walk(200, 1)
    p[120] *= 1.6                                             # tek günlük hatalı fiyat
    p[160:] *= 0.75                                           # kalıcı −%25 (gerçek çöküş benzeri)
    found, drop = au.classify_moves(pd.Series(p, index=pd.bdate_range("2020-01-01", periods=200)))
    sinif = {f["tarih"]: f["sinif"] for f in found}
    idx = pd.bdate_range("2020-01-01", periods=200)
    assert drop[120] and drop.sum() == 1 and sinif[idx[120]] == au.CLASS_TICK
    assert sinif[idx[160]] == au.CLASS_OPEN


def test_bolunme_ve_limit_siniflari():
    idx = pd.bdate_range("2020-01-01", periods=200)
    p = _walk(200, 2)
    p[100:] /= 2.0                                            # 2'ye bölünme, seri düzeltilmemiş
    sp = pd.Series(0.0, index=idx)
    sp.iloc[100] = 2.0
    found, _ = au.classify_moves(pd.Series(p, index=idx), sp)
    assert [f["sinif"] for f in found if f["tarih"] == idx[100]] == [au.CLASS_UNADJ]
    q = _walk(200, 3)
    q[150:] *= 0.65                                           # BIST payında −%35: limit dışı
    found, _ = au.classify_moves(pd.Series(q, index=idx), None, limit=0.25)
    assert [f["sinif"] for f in found if f["tarih"] == idx[150]] == [au.CLASS_LIMIT]
    grade, reasons = au.grade(au.AuditReport(anomalies=[{"tarih": idx[100], "getiri": -0.69, "sinif": au.CLASS_UNADJ}]),
                              2000, 0)
    assert grade == au.RED and "bölünme" in reasons[0]


def test_olcek_kirilmasi_oncesi_kesilir():
    idx = pd.bdate_range("2004-06-01", periods=300)
    p = _walk(300, 4)
    p[:150] /= 1000                                           # eski birim (YTL öncesi gibi)
    start, br = au.scale_break_start(pd.Series(p, index=idx))
    assert start == 150 and br[0]["sinif"] == au.CLASS_SCALE
    sp = pd.Series(0.0, index=idx)
    sp.iloc[150] = 1000.0                                     # bölünme kaydı varsa ölçek kırılması sayılmaz
    assert au.scale_break_start(pd.Series(p, index=idx), sp)[0] == 0


def test_bist_takvimi_tatil_yer_tutucusu_ve_eksik_gun():
    sessions = pd.DatetimeIndex(au._calendar("XIST").sessions_in_range("2026-03-02", "2026-04-30")).tz_localize(None)
    holiday = pd.Timestamp("2026-03-20")                     # Ramazan Bayramı
    assert holiday not in sessions
    idx = sessions.drop(sessions[10]).union(pd.DatetimeIndex([holiday]))   # bir işlem günü eksik, tatil satırı var
    df = _frame(_walk(len(idx), 5), index=idx)
    k = idx.get_loc(holiday)
    df.iloc[k, :4] = df["close"].iloc[k - 1]                  # düz çubuk, önceki kapanışla aynı
    df.iloc[k, df.columns.get_loc("volume")] = 0.0
    code, _, n, missing, drop, kept = au.calendar_check(df, "close", "IST")
    assert code == "XIST" and n == len(sessions)
    assert missing == [sessions[10].strftime("%Y-%m-%d")] and drop[k] and drop.sum() == 1 and kept == []


def test_temizleme_hattinda_not_ve_rapor():
    p = _walk(900, 6)
    p[400] *= 1.7
    raw = _frame(p, start="2020-01-01")
    raw.index = raw.index.tz_localize("Europe/Istanbul")
    df, rep = clean_prices(raw, "Europe/Istanbul", check_last_bar=False)
    assert len(df) == 899 and rep.grade == au.YELLOW
    assert any("hatalı fiyat" in r for r in rep.grade_reasons)
    labels = dict(rep.rows())
    assert labels["Hatalı fiyat (geri dönen sıçrama, çıkarıldı)"] == "1"
    df2, rep2 = clean_prices(_frame(_walk(900, 7), start="2020-01-01"), check_last_bar=False)
    assert rep2.grade == au.GREEN
