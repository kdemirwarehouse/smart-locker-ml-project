"""Alan hataları. API katmanı bunları HTTP durum kodlarına çevirir."""

from __future__ import annotations


class LockerError(Exception):
    """Tüm Smart Locker hatalarının tabanı."""

    code = "locker_error"


class LockerFullError(LockerError):
    code = "locker_full"

    def __init__(self, size) -> None:
        self.size = size
        super().__init__(f"{getattr(size, 'value', size)} boyutlu paket için uygun boş göz yok.")


class DuplicateTrackingError(LockerError):
    code = "duplicate_tracking"

    def __init__(self, tracking_no: str) -> None:
        self.tracking_no = tracking_no
        super().__init__(f"{tracking_no} takip numaralı paket zaten dolapta.")


class InvalidPickupCodeError(LockerError):
    code = "invalid_code"

    def __init__(self) -> None:
        super().__init__("Teslim kodu geçersiz veya paket zaten alınmış.")


class KioskLockedError(LockerError):
    code = "kiosk_locked"

    def __init__(self, retry_after_seconds: int) -> None:
        self.retry_after_seconds = retry_after_seconds
        super().__init__(f"Çok fazla hatalı deneme. {retry_after_seconds} sn sonra tekrar deneyin.")


class NotFoundError(LockerError):
    code = "not_found"


class InvalidStateError(LockerError):
    code = "invalid_state"


class InvalidInputError(LockerError, ValueError):
    code = "invalid_input"
