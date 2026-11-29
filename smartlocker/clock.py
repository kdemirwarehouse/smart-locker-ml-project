"""Demo için ileri sarılabilir saat."""

from __future__ import annotations

from datetime import datetime, timedelta


class OffsetClock:
    """Gerçek zamana eklenen ayarlanabilir kaydırma. `advance()` ile saat ileri alınır."""

    def __init__(self) -> None:
        self.offset = timedelta(0)

    def __call__(self) -> datetime:
        return datetime.now() + self.offset

    def advance(self, **kwargs) -> None:
        self.offset += timedelta(**kwargs)

    def reset(self) -> None:
        self.offset = timedelta(0)
