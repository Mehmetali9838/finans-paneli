"""Zaman sırasını koruyan, ilerleyen pencere (walk-forward) değerlendirmesi.

Kurallar
--------
* Rastgele bölme YOK. Tahmin anı (origin) t'de eğitime yalnızca hedefi t'de bilinen satırlar
  girer: ``s + h ≤ t`` (ileriye dönük hedef örtüşmesine karşı arındırma / embargo).
* Değerlendirme anları ikiye ayrılır: geliştirme (dev) ve en sondaki ayrı TEST dönemi.
  Dev'in son anları, hedefleri test dönemine taşmayacak şekilde budanır (``t + h < test başlangıcı``).
  Kod test dönemini model/parametre seçiminde kullanmaz; aralık kalibrasyonu yalnızca dev
  artıklarından yapılır. (Dönemin insan tarafından görülmüş olması ayrı bir konudur: bkz.
  config/degerlendirme_standart.json, 'aciklama'.)
* Modeller her ``refit_every`` anda yeniden eğitilir; blok içindeki tahminler yalnızca o ana
  kadar mevcut veriyi kullanır.
* Tüm modeller ORTAK tarihlerde karşılaştırılır; TDA'lı ve TDA'sız ML modelleri aynı satırlarda
  eğitilip aynı satırlarda test edilir (TDA'sız model de TDA özelliği tanımlı satırlarla sınırlıdır).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

from .models import AR, ML_BASE, ML_TDA, NAIVE, ARModel, make_ml

MODEL_ORDER = [NAIVE, AR, ML_BASE, ML_TDA]
DIRECTIONLESS = {NAIVE}


class InsufficientDataError(Exception):
    pass


@dataclass(frozen=True)
class EvalConfig:
    horizon: int = 1
    min_train: int = 250
    refit_every: int = 20
    holdout_frac: float = 0.25
    interval_level: float = 0.90
    ml_kind: str = "ridge"


@dataclass
class EvaluationResult:
    predictions: pd.DataFrame
    metrics: pd.DataFrame
    coverage: pd.DataFrame
    forecast: pd.DataFrame
    tda_comparison: dict
    info: dict
    messages: list[str] = field(default_factory=list)


def plan_origins(valid: np.ndarray, n: int, h: int, min_train: int,
                 holdout_frac: float) -> tuple[list[int], list[int]]:
    """valid: özellikleri tam olan konumlar (artan). (dev, test) değerlendirme anlarını döndürür."""
    valid = np.asarray(valid)
    cands = [int(t) for t in valid if t + h <= n - 1]
    E = [t for t in cands if np.searchsorted(valid, t - h, side="right") >= min_train]
    if not E:
        return [], []
    n_hold = max(1, int(round(len(E) * holdout_frac)))
    test = E[-n_hold:]
    dev = [t for t in E[:-n_hold] if t + h < test[0]]
    return dev, test


def train_rows(valid: np.ndarray, t: int, h: int) -> np.ndarray:
    """t anında hedefi bilinen eğitim satırları: s + h ≤ t."""
    valid = np.asarray(valid)
    return valid[valid + h <= t]


def _blocks(origins: list[int], size: int):
    for i in range(0, len(origins), size):
        yield origins[i: i + size]


def _metrics(df: pd.DataFrame, model: str) -> dict:
    y, p = df["y"].to_numpy(), df[model].to_numpy()
    e = y - p
    out = {"Model": model, "n": len(df),
           "Başlangıç": df.index.min().strftime("%Y-%m-%d") if len(df) else "—",
           "Bitiş": df.index.max().strftime("%Y-%m-%d") if len(df) else "—",
           "MAE (%)": np.mean(np.abs(e)) * 100 if len(df) else np.nan,
           "RMSE (%)": np.sqrt(np.mean(e ** 2)) * 100 if len(df) else np.nan}
    if model in DIRECTIONLESS:
        out["Yön doğruluğu (%)"] = np.nan
        out["Yön n"] = 0
        out["Not"] = "yön üretmez (ŷ=0)"
    else:
        m = (y != 0) & (p != 0)
        out["Yön doğruluğu (%)"] = np.mean(np.sign(y[m]) == np.sign(p[m])) * 100 if m.any() else np.nan
        out["Yön n"] = int(m.sum())
        pos = float(np.mean(p > 0) * 100) if len(p) else np.nan
        out["Not"] = ("hep pozitif tahmin: yön doğruluğu 'hep yukarı' oranına eşit"
                      if len(p) and (pos == 100.0 or pos == 0.0) else "")
    out["ŷ>0 oranı (%)"] = float(np.mean(p > 0) * 100) if len(p) and model not in DIRECTIONLESS else np.nan
    return out


DM_CAVEATS = (
    "Karşılaştırılan ML modelleri İÇ İÇEDİR (TDA'lı model TDA'sızın tüm özelliklerini içerir) ve "
    "pencere genişleyendir; bu durumda DM istatistiğinin standart (normal/t) dağılımı teorik olarak "
    "garanti değildir (Clark–McCracken). p-değeri yaklaşık bir göstergedir, kesin kanıt değildir.",
    "h>1'de ileri hedefler örtüşür; hatalar bağımlıdır. Newey–West (Bartlett, h−1 gecikme) varyansı "
    "ve Harvey–Leybourne–Newbold küçük örnek düzeltmesi uygulanır; yine de seri korelasyonun h−1'den "
    "uzun sürmesi veya oynaklık rejim değişimleri p-değerini etkileyebilir.",
    "Anlamlı fark bulunmaması modellerin EŞDEĞER olduğunu göstermez; yalnızca bu test döneminde "
    "farkın gürültüden ayırt edilemediğini gösterir.",
)


def diebold_mariano(e1: np.ndarray, e2: np.ndarray, h: int) -> dict:
    """Diebold–Mariano testi (iki yönlü), HLN düzeltmeli.

    Kayıp: kare hata, d_t = e1_t² − e2_t² (log getiri biriminde). d̄ > 0 → model 2 (ör. TDA'lı)
    daha düşük kare hata. Uzun dönem varyans: Newey–West, Bartlett ağırlıkları, h−1 gecikme
    (h adımlı tahminlerde MA(h−1) hata yapısı). Küçük örnek: Harvey–Leybourne–Newbold (1997)
    çarpanı √((n+1−2h+h(h−1)/n)/n), p-değeri t(n−1) dağılımından.
    """
    from scipy.stats import t as tdist

    e1, e2 = np.asarray(e1, float), np.asarray(e2, float)
    d = e1 ** 2 - e2 ** 2
    n = len(d)
    out = {"kayıp": "kare hata (log getiri)", "gecikme (NW)": max(h - 1, 0), "n": n,
           "d_ort": float(d.mean()) if n else np.nan, "DM": np.nan, "DM_HLN": np.nan,
           "p": np.nan, "not": ""}
    if n < 30:
        out["not"] = f"örnek çok küçük (n={n} < 30); test yapılmadı"
        return out
    dc = d - d.mean()
    var = dc @ dc / n
    for k in range(1, h):
        var += 2 * (1 - k / h) * (dc[k:] @ dc[:-k]) / n
    if not np.isfinite(var) or var <= 0:
        out["not"] = "uzun dönem varyans ≤ 0 (kayıp farkı sabit veya NW tahmini negatif); test yapılmadı"
        return out
    dm = d.mean() / np.sqrt(var / n)
    k = np.sqrt(max((n + 1 - 2 * h + h * (h - 1) / n) / n, 0.0))
    stat = dm * k
    out.update({"DM": float(dm), "DM_HLN": float(stat),
                "p": float(2 * tdist.sf(abs(stat), df=n - 1))})
    if n < 100:
        out["not"] = f"küçük örnek (n={n}); p-değerini temkinli yorumlayın"
    return out


MAX_THREADS = 2  # BLAS/OpenMP iş parçacığı sınırı (kontrolsüz paralellik yok)


def walk_forward(price: pd.Series, base: pd.DataFrame, tda: pd.DataFrame, cfg: EvalConfig,
                 progress=None) -> EvaluationResult:
    """Bkz. modül açıklaması. Hesap sıralıdır; sayısal kütüphanelerin iş parçacığı sayısı sınırlanır."""
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=MAX_THREADS):
        return _walk_forward(price, base, tda, cfg, progress)


def _walk_forward(price: pd.Series, base: pd.DataFrame, tda: pd.DataFrame, cfg: EvalConfig,
                  progress=None) -> EvaluationResult:
    h = cfg.horizon
    n = len(price)
    r = np.log(price).diff().to_numpy()
    y_all = np.log(price.shift(-h) / price).to_numpy()
    X_base = base.to_numpy(dtype=float)
    X_tda = np.hstack([X_base, tda.to_numpy(dtype=float)])
    valid = np.where(np.isfinite(X_tda).all(axis=1))[0]
    dev, test = plan_origins(valid, n, h, cfg.min_train, cfg.holdout_frac)
    need = f"(gerekli: en az {cfg.min_train} eğitim satırı + yeterli dev/test anı)"
    if len(dev) < 40 or len(test) < 20:
        raise InsufficientDataError(
            f"Yetersiz veri: özellikleri tam {len(valid)} gün, dev anı {len(dev)}, test anı "
            f"{len(test)} {need}. Tarih aralığını genişletin veya TDA penceresini küçültün.")

    preds = {m: np.full(n, np.nan) for m in MODEL_ORDER}
    seg = np.array([""] * n, dtype=object)
    messages: list[str] = []
    ar_orders: list[int] = []
    blocks = [(b, "Geliştirme") for b in _blocks(dev, cfg.refit_every)] + \
             [(b, "Test") for b in _blocks(test, cfg.refit_every)]
    for bi, (block, name) in enumerate(blocks):
        t0 = block[0]
        rows = train_rows(valid, t0, h)
        y_tr = y_all[rows]
        assert np.all(rows + h <= t0)  # sızıntı koruması
        ar = ARModel()
        try:
            ar.fit(r[1: t0 + 1])
            ar_orders.append(ar.p)
        except Exception as exc:
            ar = None
            messages.append(f"AR eğitimi başarısız ({price.index[t0].date()}): {exc}")
        fitted = {}
        for label, X in ((ML_BASE, X_base), (ML_TDA, X_tda)):
            try:
                fitted[label] = make_ml(cfg.ml_kind, h).fit(X[rows], y_tr)
            except Exception as exc:
                messages.append(f"{label} eğitimi başarısız ({price.index[t0].date()}): {exc}")
        for t in block:
            seg[t] = name
            preds[NAIVE][t] = 0.0
            if ar is not None:
                preds[AR][t] = ar.forecast_sum(r[1: t + 1], h)
            for label, X in ((ML_BASE, X_base), (ML_TDA, X_tda)):
                if label in fitted:
                    preds[label][t] = float(fitted[label].predict(X[t: t + 1])[0])
        if progress is not None:
            progress((bi + 1) / len(blocks), f"Blok {bi + 1}/{len(blocks)} ({name})")

    idx = dev + test
    P = pd.DataFrame({"y": y_all[idx], "segment": seg[idx], "fiyat_t": price.to_numpy()[idx],
                      **{m: preds[m][idx] for m in MODEL_ORDER}}, index=price.index[idx])
    before = len(P)
    P = P.dropna(subset=["y", *MODEL_ORDER])
    if len(P) < before:
        messages.append(f"{before - len(P)} an, bir modelin tahmini olmadığı için ortak "
                        f"karşılaştırmadan çıkarıldı.")

    # --- Ölçüler (ortak tarihler) ---
    rows_m = []
    for segname in ("Geliştirme", "Test"):
        sub = P[P["segment"] == segname]
        for m in MODEL_ORDER:
            rows_m.append({"Dönem": segname, **_metrics(sub, m)})
    test_df = P[P["segment"] == "Test"]
    up = test_df["y"][test_df["y"] != 0]
    metrics = pd.DataFrame(rows_m)

    # --- Tahmin aralıkları: dev artık kantilleri → test kapsamı ---
    a = (1 - cfg.interval_level) / 2
    dev_df = P[P["segment"] == "Geliştirme"]
    cov_rows, quant = [], {}
    for m in MODEL_ORDER:
        res_dev = (dev_df["y"] - dev_df[m]).to_numpy()
        lo, hi = np.quantile(res_dev, [a, 1 - a])
        quant[m] = (lo, hi)
        inside = ((test_df["y"] >= test_df[m] + lo) & (test_df["y"] <= test_df[m] + hi))
        cov_rows.append({"Model": m, "Nominal kapsam (%)": cfg.interval_level * 100,
                         "Test kapsamı (%)": inside.mean() * 100, "Test n": len(test_df),
                         "Ort. aralık genişliği (log getiri, %)": (hi - lo) * 100})
    coverage = pd.DataFrame(cov_rows)

    # --- TDA katkısı (aynı tarihler, aynı yöntem) ---
    comp = {}
    for segname, sub in (("Geliştirme", dev_df), ("Test", test_df)):
        e_b = (sub["y"] - sub[ML_BASE]).to_numpy()
        e_t = (sub["y"] - sub[ML_TDA]).to_numpy()
        dm = diebold_mariano(e_b, e_t, h)
        mb = _metrics(sub, ML_BASE)
        mt = _metrics(sub, ML_TDA)
        comp[segname] = {"n": len(sub),
                         "MAE TDA'sız (%)": mb["MAE (%)"], "MAE TDA'lı (%)": mt["MAE (%)"],
                         "MAE farkı (TDA'sız − TDA'lı, puan)": mb["MAE (%)"] - mt["MAE (%)"],
                         "Yön TDA'sız (%)": mb["Yön doğruluğu (%)"],
                         "Yön TDA'lı (%)": mt["Yön doğruluğu (%)"],
                         "DM (HLN, >0 TDA lehine)": dm["DM_HLN"], "DM p (yaklaşık)": dm["p"],
                         "DM n": dm["n"], "DM NW gecikme": dm["gecikme (NW)"], "DM notu": dm["not"],
                         "TDA'lının daha küçük mutlak hata verdiği an (%)":
                             float(np.mean(np.abs(e_t) < np.abs(e_b)) * 100) if len(sub) else np.nan}

    # --- Son tahmin: tüm bilinen hedeflerle eğit, son tarihten ileriye ---
    last = n - 1
    fc_rows = []
    last_price = float(price.iloc[-1])
    all_res = {m: (P["y"] - P[m]).to_numpy() for m in MODEL_ORDER}
    final_rows = train_rows(valid, last, h)
    final_preds = {NAIVE: 0.0}
    try:
        ar = ARModel()
        ar.fit(r[1:])
        final_preds[AR] = ar.forecast_sum(r[1:], h)
    except Exception as exc:
        messages.append(f"Son AR tahmini üretilemedi: {exc}")
    if last in set(valid.tolist()):
        for label, X in ((ML_BASE, X_base), (ML_TDA, X_tda)):
            try:
                mdl = make_ml(cfg.ml_kind, h).fit(X[final_rows], y_all[final_rows])
                final_preds[label] = float(mdl.predict(X[last: last + 1])[0])
            except Exception as exc:
                messages.append(f"Son {label} tahmini üretilemedi: {exc}")
    else:
        messages.append("Son tarihte özellikler eksik olduğu için ML son tahmini üretilmedi.")
    for m in MODEL_ORDER:
        if m not in final_preds:
            continue
        yhat = final_preds[m]
        lo, hi = np.quantile(all_res[m], [a, 1 - a])
        fc_rows.append({"Model": m, "Son fiyat": last_price,
                        "Tahmin log getiri (%)": yhat * 100,
                        "Tahmin basit getiri (%)": (np.exp(yhat) - 1) * 100,
                        "Karşılık gelen fiyat": last_price * np.exp(yhat),
                        f"Ampirik aralık alt ({cfg.interval_level:.0%} nominal)": last_price * np.exp(yhat + lo),
                        f"Ampirik aralık üst ({cfg.interval_level:.0%} nominal)": last_price * np.exp(yhat + hi)})
    forecast = pd.DataFrame(fc_rows)

    info = {"horizon": h, "n_obs": n, "valid_rows": len(valid), "dev_n": int((P["segment"] == "Geliştirme").sum()),
            "test_n": len(test_df), "refits": len(blocks),
            "dev_range": (dev_df.index.min(), dev_df.index.max()) if len(dev_df) else None,
            "test_range": (test_df.index.min(), test_df.index.max()) if len(test_df) else None,
            "last_date": price.index[-1], "last_price": last_price,
            "final_train_rows": len(final_rows),
            "ar_orders": pd.Series(ar_orders).value_counts().to_dict() if ar_orders else {},
            "test_up_share": float((up > 0).mean() * 100) if len(up) else np.nan,
            "interval_quantiles_dev": quant,
            "generated_at": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
            "config": asdict(cfg)}
    return EvaluationResult(P, metrics, coverage, forecast, comp, info, messages)


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, pd.Timestamp):
        return x.isoformat()
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, pd.DataFrame):
        return _jsonable(x.to_dict(orient="records"))
    return x


def result_record(ev: EvaluationResult, data_info: dict, tda_params: dict) -> dict:
    """Değerlendirmenin tekrar üretilebilir kaydı: yapılandırma + veri imzası + sonuçlar."""
    info = ev.info
    return _jsonable({
        "uretim_zamani_utc": info["generated_at"],
        "yapilandirma": {**info["config"], "tda": tda_params},
        "veri": data_info,
        "hedef": f"y_t = ln(P_(t+{info['horizon']}) / P_t), h = {info['horizon']} gözlem (varlığın kendi işlem takvimi)",
        "son_gozlem": info["last_date"], "son_fiyat": info["last_price"],
        "gelistirme": {"n": info["dev_n"], "aralik": info["dev_range"]},
        "test": {"n": info["test_n"], "aralik": info["test_range"]},
        "olcutler_ortak_tarihler": ev.metrics,
        "aralik_kapsami": ev.coverage,
        "tda_karsilastirma": ev.tda_comparison,
        "dm_varsayim_notlari": list(DM_CAVEATS),
        "son_tahmin": ev.forecast,
        "ar_mertebeleri": info["ar_orders"],
        "mesajlar": ev.messages,
    })
