"""Dolap yerleşimi ve çalışma ayarları."""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import Compartment, Size


@dataclass(frozen=True)
class LockerLayout:
    """Bir dolabın adı, boyuta göre göz sayıları ve paket saklama süresi."""

    name: str = "Yurt A Blok Teslimat Dolabı"
    counts: dict[Size, int] = field(
        default_factory=lambda: {Size.S: 12, Size.M: 8, Size.L: 4}
    )
    hold_hours: int = 48

    def build_compartments(self) -> list[Compartment]:
        """Yerleşimden göz listesi üretir: S01..S12, M01..M08, L01..L04."""
        result: list[Compartment] = []
        for size in Size:
            for n in range(1, self.counts.get(size, 0) + 1):
                result.append(Compartment(id=f"{size.value}{n:02d}", size=size))
        return result

    @property
    def total(self) -> int:
        return sum(self.counts.values())
