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
