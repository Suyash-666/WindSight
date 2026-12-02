import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"


def load_json(filename):
    path = DATA_DIR / filename
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def validate():
    actuals = load_json("actuals.json")
    forecasts = load_json("forecasts.json")

    print("\n========== DATA QUALITY REPORT ==========\n")

    # Expected January delivery intervals (UTC)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end = datetime(2026, 2, 1, tzinfo=timezone.utc)

    expected_actuals = {
        (start + timedelta(minutes=30 * i)).isoformat()
        .replace("+00:00", "Z")
        for i in range(31 * 48)
    }

    expected_forecasts = {
        (start + timedelta(hours=i)).isoformat()
        .replace("+00:00", "Z")
        for i in range(31 * 24)
    }

    actual_times = {
        record["startTime"] for record in actuals
    }

    forecast_times = {
        record["startTime"] for record in forecasts
    }

    print("ACTUAL GENERATION")
    print("-----------------")
    print("Total records:", len(actuals))
    print("Unique intervals:", len(actual_times))
    print("Expected intervals:", len(expected_actuals))
    print("Missing intervals:", len(expected_actuals - actual_times))
    print("Unexpected intervals:", len(actual_times - expected_actuals))

    actual_duplicates = len(actuals) - len(actual_times)
    print("Duplicate delivery intervals:", actual_duplicates)

    actual_invalid = [
        r for r in actuals
        if r.get("generation") is None or r["generation"] < 0
    ]

    print("Invalid generation values:", len(actual_invalid))

    print("\nWIND FORECAST")
    print("-------------")
    print("Total records:", len(forecasts))
    print("Unique delivery hours:", len(forecast_times))
    print("Expected delivery hours:", len(expected_forecasts))
    print("Missing delivery hours:", len(expected_forecasts - forecast_times))
    print("Unexpected delivery hours:", len(forecast_times - expected_forecasts))

    forecast_keys = [
        (r["publishTime"], r["startTime"])
        for r in forecasts
    ]

    print(
        "Duplicate publication/delivery pairs:",
        len(forecast_keys) - len(set(forecast_keys))
    )

    forecast_invalid = [
        r for r in forecasts
        if r.get("generation") is None or r["generation"] < 0
    ]

    print("Invalid generation values:", len(forecast_invalid))

    # Count vintages for every delivery hour
    vintage_counts = Counter(
        r["startTime"] for r in forecasts
    )

    counts = list(vintage_counts.values())

    print("Unique publication timestamps:", len({
        r["publishTime"] for r in forecasts
    }))

    print("Minimum vintages per hour:", min(counts))
    print("Maximum vintages per hour:", max(counts))
    print(
        "Average vintages per hour:",
        round(sum(counts) / len(counts), 2)
    )

    print("\nHALF-HOURLY ALIGNMENT")
    print("---------------------")

    missing_pairs = []

    for hour in sorted(forecast_times):
        hour_dt = parse_time(hour)

        first_half = hour_dt.isoformat().replace("+00:00", "Z")
        second_half = (
            hour_dt + timedelta(minutes=30)
        ).isoformat().replace("+00:00", "Z")

        if first_half not in actual_times or second_half not in actual_times:
            missing_pairs.append(hour)

    print("Forecast hours without both actual half-hours:", len(missing_pairs))

    if missing_pairs:
        print("Examples:", missing_pairs[:5])

    print("\nPUBLICATION TIME RANGE")
    print("----------------------")

    publication_times = [
        parse_time(r["publishTime"]) for r in forecasts
    ]

    print("Earliest:", min(publication_times))
    print("Latest:", max(publication_times))

    print("\n========== VALIDATION COMPLETE ==========")


if __name__ == "__main__":
    validate()
