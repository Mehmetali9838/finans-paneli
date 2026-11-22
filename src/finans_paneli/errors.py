"""Hata sınıflandırması. Ağ hatası ASLA "varlık yok" olarak yorumlanmaz.

Arama tarafı                         Fiyat tarafı
-----------                          ------------
SearchUnavailableError (ağ/sınır)    PriceNetworkError (geçici ağ hatası / süre aşımı)
AssetNotFoundError (servis çalıştı,  RateLimitedError (429; soğuma süresi)
  ama sonuç yok)                     EmptyDataError (sağlayıcı yanıt verdi ama veri boş)
                                     DataValidationError (bozuk/eksik veri)
"""

from __future__ import annotations


class FinansError(Exception):
    """Kullanıcıya kısa mesaj + ayrı teknik ayrıntı taşıyan temel hata."""

    user_message = "Beklenmeyen bir hata oluştu."
    transient = False

    def __init__(self, detail: str = "", *, user_message: str | None = None,
                 retry_after: float | None = None):
        super().__init__(detail or self.user_message)
        self.detail = detail
        if user_message:
            self.user_message = user_message
        self.retry_after = retry_after


class SearchUnavailableError(FinansError):
    user_message = "Çevrim içi arama servisine şu an erişilemiyor."
    transient = True


class AssetNotFoundError(FinansError):
    user_message = "Bu girdiyle eşleşen varlık bulunamadı."


class PriceNetworkError(FinansError):
    user_message = "Fiyat verisi alınamadı: sağlayıcıya bağlanılamadı veya süre aşıldı."
    transient = True


class RateLimitedError(FinansError):
    user_message = "Sağlayıcı istek sınırına ulaşıldı (HTTP 429); bir süre bekleyip tekrar deneyin."
    transient = True


class EmptyDataError(FinansError):
    user_message = ("Sağlayıcı bu sembol için fiyat verisi döndürmedi "
                    "(sembol desteklenmiyor veya hatalı olabilir).")


class DataValidationError(FinansError):
    user_message = "Sağlayıcıdan gelen fiyat verisi bozuk veya eksik; kullanılmadı."


class CooldownActiveError(FinansError):
    """Aynı başarısız istek kısa süre içinde tekrarlanmaz."""

    user_message = "Son deneme kısa süre önce başarısız oldu; tekrar denemeden önce bekleniyor."
    transient = True
