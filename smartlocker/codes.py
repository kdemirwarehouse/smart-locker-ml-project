"""Teslim kodu üretimi."""

from __future__ import annotations

import secrets
from typing import Callable

CODE_LENGTH = 6
MAX_ATTEMPTS = 100


def generate_code(is_taken: Callable[[str], bool], length: int = CODE_LENGTH) -> str:
    """Kriptografik olarak rastgele, aktif paketler arasında benzersiz sayısal kod üretir."""
    for _ in range(MAX_ATTEMPTS):
        code = "".join(secrets.choice("0123456789") for _ in range(length))
        if not is_taken(code):
            return code
    raise RuntimeError("Benzersiz teslim kodu üretilemedi.")
