"""FastAPI uygulaması. Başlatmak için: `uvicorn smartlocker.api:create_app --factory`."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .clock import OffsetClock
from .config import LockerLayout, Settings
from .errors import KioskLockedError, LockerError
from .notify import OutboxNotifier
from .routes import demo, operator, public
from .service import LockerService
from .simulate import simulate_history
from .storage import Store

WEB_DIR = Path(__file__).parent / "web"

ERROR_STATUS = {
    "locker_full": 409,
    "duplicate_tracking": 409,
    "invalid_code": 404,
    "kiosk_locked": 429,
    "not_found": 404,
    "invalid_state": 409,
    "invalid_input": 422,
}


def create_app(settings: Optional[Settings] = None, service: Optional[LockerService] = None) -> FastAPI:
    settings = settings or Settings.from_env()
    if not settings.demo and not os.environ.get("LOCKER_OPERATOR_KEY"):
        print(f"[smartlocker] LOCKER_OPERATOR_KEY tanımlı değil; bu oturum için görevli anahtarı: {settings.operator_key}")
    clock = OffsetClock()
    if service is None:
        service = LockerService(
            Store(settings.db_path), LockerLayout(), clock=clock, notifier=OutboxNotifier()
        )
    app = FastAPI(
        title="Smart Locker API",
        version=__version__,
        description="Yurt ve ofisler için teslimat dolabı yönetimi.",
    )
    app.state.settings = settings
    app.state.service = service
    app.state.clock = clock
    app.include_router(public.router)

    app.include_router(operator.router)

    if settings.demo:
        app.include_router(demo.router)

    @app.exception_handler(LockerError)
    async def locker_error_handler(_: Request, exc: LockerError) -> JSONResponse:
        headers = None
        if isinstance(exc, KioskLockedError):
            headers = {"Retry-After": str(exc.retry_after_seconds)}
        return JSONResponse(
            status_code=ERROR_STATUS.get(exc.code, 400),
            content={"error": exc.code, "message": str(exc)},
            headers=headers,
        )

    if settings.demo and settings.seed_days > 0 and not service.store.list_events(limit=1):
        simulate_history(service, service.clock(), days=settings.seed_days)

    if WEB_DIR.exists():
        app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")

    return app
