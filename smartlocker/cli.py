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


def cmd_seed(args: argparse.Namespace) -> int:
    from .forecast import backtest, forecast_busy_hours
    from .models import EventType
    from .simulate import simulate_history

    service = LockerService(Store(args.db), LockerLayout(), notifier=OutboxNotifier())
    now = datetime.now()
    stats = simulate_history(service, now, days=args.days, daily_parcels=args.daily, seed=args.seed)
    print(f"{args.days} gün simüle edildi: {stats}")
    times = service.store.all_event_times([EventType.DROP_OFF, EventType.PICKUP])
    fc = forecast_busy_hours(times, now)
    print(fc.message)
    for p in fc.peak_hours:
        print(f"  yoğun saat: {p.ts:%d.%m %H:00}  beklenen işlem: {p.expected:.1f}")
    bt = backtest(times, now)
    if bt:
        print(f"Geriye dönük test: MAE {bt.mae_model:.2f} (baz çizgi {bt.mae_baseline:.2f}, "
              f"iyileşme %{bt.improvement * 100:.0f})")
    return 0
