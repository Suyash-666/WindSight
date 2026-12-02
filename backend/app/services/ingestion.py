import json
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx


BASE_URL = "https://data.elexon.co.uk/bmrs/api/v1"

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"

DELIVERY_START = date(2026, 1, 1)
DELIVERY_END = date(2026, 1, 31)

# Actual generation is published during the delivery period
# and may include the final interval at the next midnight.
ACTUAL_PUBLISH_START = date(2026, 1, 1)
ACTUAL_PUBLISH_END = date(2026, 2, 1)

# Collect forecast vintages published from the day before
# January begins, through the end of January.
FORECAST_PUBLISH_START = date(2025, 12, 31)
FORECAST_PUBLISH_END = date(2026, 2, 1)


def fetch_window(client, dataset, start, end):
    """Fetch one publication-time window from Elexon."""

    params = {
        "publishDateTimeFrom": start.isoformat(),
        "publishDateTimeTo": end.isoformat(),
    }

    if dataset == "FUELHH":
        params["fuelType"] = "WIND"

    url = f"{BASE_URL}/datasets/{dataset}/stream"

    for attempt in range(4):
        try:
            response = client.get(url, params=params)

            if response.status_code == 429 or response.status_code >= 500:
                response.raise_for_status()

            response.raise_for_status()

            payload = response.json()

            if isinstance(payload, dict):
                records = payload.get("data", [])
            else:
                records = payload

            if not isinstance(records, list):
                raise ValueError(
                    f"Unexpected response format from {dataset}"
                )

            return records

        except (httpx.HTTPError, ValueError):
            if attempt == 3:
                raise

            wait = 2 ** attempt
            print(f"Retrying {dataset} in {wait} seconds...")
            time.sleep(wait)

    return []


def is_january_delivery(record):
    """Keep records whose delivery startTime is in January 2026."""

    start_time = record.get("startTime")

    if not start_time:
        return False

    delivery_date = datetime.fromisoformat(
        start_time.replace("Z", "+00:00")
    ).date()

    return DELIVERY_START <= delivery_date <= DELIVERY_END


def collect_dataset(client, dataset, publish_start, publish_end):
    """Collect records using daily publication-time windows."""

    all_records = []

    current = publish_start

    while current < publish_end:
        next_day = current + timedelta(days=1)

        print(
            f"{dataset}: fetching publication window "
            f"{current} to {next_day}"
        )

        records = fetch_window(
            client,
            dataset,
            current,
            next_day,
        )

        filtered = [
            record for record in records
            if is_january_delivery(record)
        ]

        all_records.extend(filtered)

        print(
            f"  Received: {len(records)} | "
            f"January delivery records: {len(filtered)}"
        )

        current = next_day

    # Remove exact duplicate records without discarding forecast vintages.
    unique = {}

    for record in all_records:
        if dataset == "WINDFOR":
            key = (
                record.get("publishTime"),
                record.get("startTime"),
            )
        else:
            key = (
                record.get("publishTime"),
                record.get("startTime"),
                record.get("fuelType"),
            )

        unique[key] = record

    return sorted(
        unique.values(),
        key=lambda record: (
            record.get("startTime", ""),
            record.get("publishTime", ""),
        ),
    )


def save_json(filename, records):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    path = DATA_DIR / filename

    with path.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)

    print(f"Saved {len(records)} records to {path}")


def main():
    timeout = httpx.Timeout(60.0, connect=15.0)

    with httpx.Client(timeout=timeout) as client:

        print("\n========== DOWNLOADING ACTUALS ==========\n")

        actuals = collect_dataset(
            client,
            "FUELHH",
            ACTUAL_PUBLISH_START,
            ACTUAL_PUBLISH_END,
        )

        print("\n========== DOWNLOADING FORECASTS ==========\n")

        forecasts = collect_dataset(
            client,
            "WINDFOR",
            FORECAST_PUBLISH_START,
            FORECAST_PUBLISH_END,
        )

    save_json("actuals.json", actuals)
    save_json("forecasts.json", forecasts)

    print("\n========== INGESTION SUMMARY ==========")

    actual_intervals = len({
        record["startTime"] for record in actuals
    })

    forecast_intervals = len({
        record["startTime"] for record in forecasts
    })

    forecast_publications = len({
        record["publishTime"] for record in forecasts
    })

    print("Actual records:", len(actuals))
    print("Unique actual delivery intervals:", actual_intervals)
    print("Forecast records:", len(forecasts))
    print("Unique forecast delivery intervals:", forecast_intervals)
    print("Unique forecast publication timestamps:", forecast_publications)

    print("\nExpected January actual intervals: 1488")

    if actual_intervals != 1488:
        print(
            "WARNING: Actual interval count differs from expected. "
            "Investigate missing or duplicate intervals."
        )
    else:
        print("Actual interval coverage: COMPLETE")


if __name__ == "__main__":
    main()
