import json
import math
import os
from collections import defaultdict
from datetime import datetime, timedelta, time
from pathlib import Path
from zoneinfo import ZoneInfo

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"

UK_TZ = ZoneInfo("Europe/London")

# Configurable pilot assumption.
DECISION_CUTOFF_HOUR = int(os.getenv("DECISION_CUTOFF_HOUR", "9"))


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_records(filename):
    with (DATA_DIR / filename).open(encoding="utf-8") as file:
        return json.load(file)


def aggregate_actuals(actual_records):
    """Convert half-hourly actual MW into hourly average MW."""

    grouped = defaultdict(list)

    for record in actual_records:
        timestamp = parse_time(record["startTime"])
        hour = timestamp.replace(minute=0, second=0, microsecond=0)

        grouped[hour].append(float(record["generation"]))

    hourly_actuals = {}

    for hour, values in grouped.items():
        if len(values) != 2:
            continue

        hourly_actuals[hour] = sum(values) / 2

    return hourly_actuals


def calculate_metrics(pairs):
    """Calculate forecast error metrics for matched observations."""

    if not pairs:
        return {
            "count": 0,
            "mae_mw": None,
            "rmse_mw": None,
            "bias_mw": None,
            "mean_actual_mw": None,
            "mean_forecast_mw": None,
        }

    errors = [
        forecast - actual
        for actual, forecast in pairs
    ]

    return {
        "count": len(pairs),
        "mae_mw": round(
            sum(abs(error) for error in errors) / len(errors), 2
        ),
        "rmse_mw": round(
            math.sqrt(sum(error ** 2 for error in errors) / len(errors)), 2
        ),
        "bias_mw": round(sum(errors) / len(errors), 2),
        "mean_actual_mw": round(
            sum(actual for actual, _ in pairs) / len(pairs), 2
        ),
        "mean_forecast_mw": round(
            sum(forecast for _, forecast in pairs) / len(pairs), 2
        ),
    }


def select_day_ahead_forecasts(forecast_records):
    """
    Select the latest forecast available before the configured
    previous-day decision cutoff for each delivery hour.
    """

    selected = {}

    for record in forecast_records:
        delivery = parse_time(record["startTime"])
        published = parse_time(record["publishTime"])

        delivery_local = delivery.astimezone(UK_TZ)

        cutoff_local = datetime.combine(
            delivery_local.date() - timedelta(days=1),
            time(DECISION_CUTOFF_HOUR, 0),
            tzinfo=UK_TZ,
        )

        cutoff_utc = cutoff_local.astimezone(delivery.tzinfo)

        if published > cutoff_utc:
            continue

        existing = selected.get(delivery)

        if existing is None or published > parse_time(existing["publishTime"]):
            selected[delivery] = record

    return selected


def calculate_lead_time_metrics(forecast_records, hourly_actuals):
    """Measure forecast error by hours ahead of delivery."""

    buckets = {
        "0-12 hours": [],
        "12-24 hours": [],
        "24-36 hours": [],
        "36-48 hours": [],
        "48+ hours": [],
    }

    for record in forecast_records:
        delivery = parse_time(record["startTime"])
        published = parse_time(record["publishTime"])

        actual = hourly_actuals.get(delivery.replace(
            minute=0, second=0, microsecond=0
        ))

        if actual is None:
            continue

        lead_hours = (delivery - published).total_seconds() / 3600

        if lead_hours < 0:
            continue
        elif lead_hours < 12:
            bucket = "0-12 hours"
        elif lead_hours < 24:
            bucket = "12-24 hours"
        elif lead_hours < 36:
            bucket = "24-36 hours"
        elif lead_hours < 48:
            bucket = "36-48 hours"
        else:
            bucket = "48+ hours"

        buckets[bucket].append(
            (actual, float(record["generation"]))
        )

    return {
        name: calculate_metrics(pairs)
        for name, pairs in buckets.items()
    }


def run_analytics():
    actual_records = load_records("actuals.json")
    forecast_records = load_records("forecasts.json")

    hourly_actuals = aggregate_actuals(actual_records)

    selected = select_day_ahead_forecasts(forecast_records)

    pairs = []

    daily_data = defaultdict(list)
    hourly_data = []

    for delivery, record in sorted(selected.items()):
        actual = hourly_actuals.get(delivery)

        if actual is None:
            continue

        forecast = float(record["generation"])

        pairs.append((actual, forecast))

        daily_data[delivery.date().isoformat()].append(
            (actual, forecast)
        )

        hourly_data.append({
            "start_time": delivery.isoformat(),
            "publish_time": record["publishTime"],
            "actual_mw": round(actual, 2),
            "forecast_mw": round(forecast, 2),
            "error_mw": round(forecast - actual, 2),
            "lead_hours": round(
                (delivery - parse_time(record["publishTime"]))
                .total_seconds() / 3600,
                2,
            ),
        })

    daily_results = {}

    for day, day_pairs in sorted(daily_data.items()):
        daily_results[day] = calculate_metrics(day_pairs)

    result = {
        "metadata": {
            "period": "January 2026",
            "timezone": "Europe/London",
            "decision_cutoff": f"{DECISION_CUTOFF_HOUR:02d}:00",
            "decision_rule": (
                "Latest forecast published no later than "
                "the previous day's configured cutoff"
            ),
            "actual_resolution": "30 minutes aggregated to hourly average MW",
            "forecast_resolution": "Hourly",
            "actual_records": len(actual_records),
            "forecast_records": len(forecast_records),
            "hourly_actual_intervals": len(hourly_actuals),
            "selected_forecast_intervals": len(selected),
            "matched_intervals": len(pairs),
            "unmatched_intervals": len(selected) - len(pairs),
        },
        "day_ahead_accuracy": calculate_metrics(pairs),
        "lead_time_accuracy": calculate_lead_time_metrics(
            forecast_records,
            hourly_actuals,
        ),
        "daily_accuracy": daily_results,
        "hourly_comparison": hourly_data,
    }

    output_path = DATA_DIR / "analytics.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=2)

    print("\n========== ANALYTICS RESULTS ==========")
    print(json.dumps(result["metadata"], indent=2))

    print("\nDAY-AHEAD ACCURACY")
    print(json.dumps(result["day_ahead_accuracy"], indent=2))

    print("\nLEAD-TIME ACCURACY")
    print(json.dumps(result["lead_time_accuracy"], indent=2))

    print("\nSaved results:", output_path)


if __name__ == "__main__":
    run_analytics()
