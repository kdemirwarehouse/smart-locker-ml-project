"""Komut satırı: `smartlocker demo | seed | serve`."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from .config import LockerLayout
from .demo import run_walkthrough
from .notify import OutboxNotifier
from .service import LockerService
from .storage import Store


def _utf8_stdout() -> None:
    # Windows konsollarında Türkçe karakterler için
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def cmd_demo(_args: argparse.Namespace) -> int:
    service = LockerService(Store(), LockerLayout(), notifier=OutboxNotifier())
    run_walkthrough(service)
    return 0
