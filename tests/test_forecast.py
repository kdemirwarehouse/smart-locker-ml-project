from datetime import datetime, timedelta

import numpy as np
import pytest

from smartlocker.forecast import (
    PeakForecaster,
    backtest,
    forecast_busy_hours,
    hourly_series,
)

START = datetime(2026, 2, 2, 0, 0)  # Pazartesi


def synthetic_events(days, seed=0):
    """Hafta içi 12:00'de 4, 19:00'da 2 olay; hafta sonu 12:00'de 1 olay."""
    rng = np.random.default_rng(seed)
    out = []
    for d in range(days):
        day = START + timedelta(days=d)
        weekend = day.weekday() >= 5
        n12 = max(0, int(rng.poisson(1 if weekend else 4)))
        n19 = 0 if weekend else int(rng.poisson(2))
        out += [day.replace(hour=12, minute=5)] * n12
        out += [day.replace(hour=19, minute=30)] * n19
    return out


def test_hourly_series_is_complete_and_zero_filled():
    events = [START.replace(hour=3, minute=10), START.replace(hour=5)]
    s = hourly_series(events, until=START + timedelta(hours=8))
    assert len(s) == 8  # 00:00 .. 07:00 (son tamamlanmış saat)
    assert s.loc[START.replace(hour=3)] == 1
    assert s.sum() == 2
    assert s.loc[START.replace(hour=0)] == 0


def test_hourly_series_empty():
    assert hourly_series([], until=START).empty


def test_forecast_refuses_with_short_history():
    events = synthetic_events(3)
    fc = forecast_busy_hours(events, now=START + timedelta(days=3, hours=1))
    assert not fc.ready
    assert fc.history_days == 3
    assert "en az 7" in fc.message
    assert fc.points == []


def test_forecast_finds_the_busy_hours():
    events = synthetic_events(28)
    now = START + timedelta(days=28)  # Pazartesi 00:00
    fc = forecast_busy_hours(events, now=now, hours=24, top_n=2)
    assert fc.ready and fc.history_days == 28
    assert len(fc.points) == 24
    peak_hours = sorted(p.ts.hour for p in fc.peak_hours)
    assert peak_hours == [12, 19]


def test_forecast_reflects_weekday_weekend_difference():
    events = synthetic_events(35)
    model = PeakForecaster().fit(hourly_series(events, START + timedelta(days=35)))
    monday_noon = datetime(2026, 3, 9, 12)
    saturday_noon = datetime(2026, 3, 14, 12)
    assert model.predict_hour(monday_noon) > model.predict_hour(saturday_noon) + 1.5


def test_unfitted_model_predicts_zero():
    assert PeakForecaster().predict_hour(START) == 0.0


def test_backtest_beats_global_mean_baseline():
    events = synthetic_events(42)
    result = backtest(events, until=START + timedelta(days=42))
    assert result is not None
    assert result.mae_model < result.mae_baseline
    assert result.improvement > 0.3


def test_backtest_needs_enough_data():
    assert backtest(synthetic_events(10), until=START + timedelta(days=10)) is None
