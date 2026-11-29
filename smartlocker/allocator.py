"""Boyuta göre göz atama."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

from .errors import LockerFullError
from .models import Compartment, Size


@dataclass(frozen=True)
class Assignment:
    """Atama sonucu: hangi göz, önerilen boyut neydi, alternatif mi kullanıldı."""

    compartment: Compartment
    requested_size: Size
    fallback: bool = False
    reason: Optional[str] = None


def allocate(size: Size, compartments: Iterable[Compartment]) -> Assignment:
    """Paket boyutuna en uygun boş gözü seçer.

    Önce paketin kendi boyutundaki gözler denenir. O boyut doluysa bir üst
    boyuta (S -> M -> L) geçilir. Aynı boyutta kimlik sırasına göre ilk boş göz
    seçilir; böylece atama deterministik olur.
    """
    free = [c for c in compartments if c.is_free]
    for candidate_size in size.fitting_sizes():
        matches = sorted((c for c in free if c.size is candidate_size), key=lambda c: c.id)
        if matches:
            chosen = matches[0]
            if candidate_size is size:
                return Assignment(chosen, size)
            reason = (
                f"{size.value} boyutlu gözler dolu; paket bir üst boy "
                f"{candidate_size.value} gözüne ({chosen.id}) yerleştirildi."
            )
            return Assignment(chosen, size, fallback=True, reason=reason)
    raise LockerFullError(size)
