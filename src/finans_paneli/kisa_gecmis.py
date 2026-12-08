"""Kısa geçmişli seriler (ör. yeni halka arz) için olasılıksal tahmin eşiği ve açıklayıcı mesaj.

Doğrulanmış model (``probabilistic``) kilitli olduğu için bu dosya modeli değiştirmez; yalnızca modelin
kendi eşiğini (uzun dönem varyansın ısınması + MIN_RESIDUALS sonucu bilinen artık + h) önceden
denetler ve kullanıcıya ne olduğunu ve tahminin ne zaman mümkün olacağını söyler.
"""

from __future__ import annotations

import pandas as pd

from .probabilistic import MIN_RESIDUALS

AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
         "Kasım", "Aralık")


def min_history(h: int) -> int:
    """h ufkunda tahmin için gereken en az gözlem (testte modelin gerçek sınırıyla karşılaştırılır)."""
    return 2 * MIN_RESIDUALS + h


def message(index: pd.DatetimeIndex, h: int, periods_per_year: float = 252.0) -> str | None:
    """Seri bu ufuk için kısaysa açıklayıcı mesaj, yeterliyse None."""
    n, need = len(index), min_history(h)
    if n >= need:
        return None
    if n == 0:
        return "Olasılıksal tahmin için veri yok."
    first, last = index[0], index[-1]
    when = last + pd.offsets.BDay(need - n)      # işlem günü ≈ iş günü; tatiller birkaç gün kaydırır
    return (f"Bu varlığın verisi {first.day} {AYLAR[first.month - 1]} {first.year} tarihinde başlıyor: "
            f"{n} gözlem var. Olasılıksal tahmin, aralıklarını kendi geçmiş hatalarına göre ayarladığı için "
            f"bu ufukta en az {need} gözlem (yaklaşık {need / periods_per_year:.0f} yıl) ister; bu seride en "
            f"erken {AYLAR[when.month - 1]} {when.year} civarında üretilebilir. Yeni halka arz edilen "
            "paylarda bu normaldir; grafik ve diğer sekmeler çalışır.")
