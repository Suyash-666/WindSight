from datetime import datetime, timezone

from app.services.analytics import (
    aggregate_actuals,
    calculate_metrics,
    select_day_ahead_forecasts,
)


def test_actual_hourly_aggregation():
    records = [
        {
            "startTime": "2026-01-01T10:00:00Z",
            "generation": 10000,
        },
        {
            "startTime": "2026-01-01T10:30:00Z",
            "generation": 12000,
        },
    ]

    result = aggregate_actuals(records)

    hour = datetime(2026, 1, 1, 10, tzinfo=timezone.utc)

    assert result[hour] == 11000


def test_metrics_calculation():
    pairs = [
        (100, 110),
        (200, 220),
        (300, 330),
    ]

    result = calculate_metrics(pairs)

    assert result["count"] == 3
    assert result["mae_mw"] == 20
    assert result["rmse_mw"] == 21.6
    assert result["bias_mw"] == 20


def test_forecast_selection_respects_cutoff():
    forecasts = [
        {
            "startTime": "2026-01-02T12:00:00Z",
            "publishTime": "2026-01-01T08:30:00Z",
            "generation": 10000,
        },
        {
            "startTime": "2026-01-02T12:00:00Z",
            "publishTime": "2026-01-01T09:30:00Z",
            "generation": 12000,
        },
    ]

    result = select_day_ahead_forecasts(forecasts)

    delivery = datetime(2026, 1, 2, 12, tzinfo=timezone.utc)

    assert delivery in result
    assert result[delivery]["generation"] == 10000


def test_empty_metrics():
    result = calculate_metrics([])

    assert result["count"] == 0
    assert result["mae_mw"] is None


def test_negative_bias():
    pairs = [
        (100, 90),
        (200, 180),
    ]

    result = calculate_metrics(pairs)

    assert result["bias_mw"] == -15


def test_latest_eligible_forecast_is_selected():
    forecasts = [
        {
            "startTime": "2026-01-02T12:00:00Z",
            "publishTime": "2026-01-01T05:30:00Z",
            "generation": 9000,
        },
        {
            "startTime": "2026-01-02T12:00:00Z",
            "publishTime": "2026-01-01T08:30:00Z",
            "generation": 11000,
        },
    ]

    result = select_day_ahead_forecasts(forecasts)

    delivery = datetime(2026, 1, 2, 12, tzinfo=timezone.utc)

    assert result[delivery]["generation"] == 11000
