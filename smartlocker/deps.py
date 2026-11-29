"""FastAPI bağımlılıkları: servis, ayarlar ve erişim kontrolü."""

from __future__ import annotations

import secrets
from typing import Optional

from fastapi import Header, HTTPException, Request

from .config import Settings
from .service import LockerService


def get_service(request: Request) -> LockerService:
    return request.app.state.service


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def require_operator(
    request: Request, x_operator_key: Optional[str] = Header(default=None)
) -> None:
    expected = request.app.state.settings.operator_key
    if not x_operator_key or not secrets.compare_digest(x_operator_key, expected):
        raise HTTPException(status_code=401, detail="Geçersiz veya eksik görevli anahtarı.")


def require_courier(
    request: Request, x_courier_key: Optional[str] = Header(default=None)
) -> None:
    expected = request.app.state.settings.courier_key
    if expected is None:
        return  # anahtar tanımlı değilse paket bırakma açıktır (demo / kiosk içi kullanım)
    if not x_courier_key or not secrets.compare_digest(x_courier_key, expected):
        raise HTTPException(status_code=401, detail="Geçersiz veya eksik kurye anahtarı.")
