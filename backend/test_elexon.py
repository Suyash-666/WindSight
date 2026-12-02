
import httpx
import json
from collections import Counter


BASE_URL = "https://data.elexon.co.uk/bmrs/api/v1"

ENDPOINTS = {
    "FUELHH": {
        "url": f"{BASE_URL}/datasets/FUELHH/stream",
        "params": {
            "publishDateTimeFrom": "2026-01-01T00:00:00Z",
            "publishDateTimeTo": "2026-01-02T00:00:00Z",
            "fuelType": "WIND",
        },
    },
    "WINDFOR": {
        "url": f"{BASE_URL}/datasets/WINDFOR/stream",
        "params": {
            "publishDateTimeFrom": "2025-12-31T00:00:00Z",
            "publishDateTimeTo": "2026-01-01T00:00:00Z",
        },
    },
}

def analyze_records(name, config):
    response = httpx.get(
        config["url"],
        params=config["params"],
        timeout=60.0,
    )
    response.raise_for_status()
    records = response.json()

    print(f"\n--- {name} DATA ANALYSIS ---")

    start_times = [r["startTime"] for r in records]
    publish_times = [r["publishTime"] for r in records]

    print("Total records:", len(records))
    print("Unique delivery intervals:", len(set(start_times)))
    print("Delivery start range:", min(start_times), "to", max(start_times))
    print("Publication range:", min(publish_times), "to", max(publish_times))

    duplicates = {
        k: v for k, v in Counter(start_times).items() if v > 1
    }

    print("Duplicate delivery intervals:", len(duplicates))
    print("First 10 delivery timestamps:", sorted(set(start_times))[:10])

    if duplicates:
        print("Sample duplicates:", list(duplicates.items())[:5])




def inspect_endpoint(name, config):
    print(f"\n{'=' * 60}")
    print(f"Testing {name}")
    print("=" * 60)

    try:
        response = httpx.get(
            config["url"],
            params=config["params"],
            timeout=60.0,
        )

        print("Status:", response.status_code)
        response.raise_for_status()

        data = response.json()

        print("Response type:", type(data).__name__)

        if isinstance(data, dict):
            print("Response keys:", list(data.keys()))
            records = data.get("data", [])
        else:
            records = data

        print("Total records:", len(records))

        if records:
            print("\nFirst record:")
            print(json.dumps(records[0], indent=4))

            print("\nAvailable fields:")
            print(list(records[0].keys()))

        else:
            print("No records returned.")

    except Exception as error:
        print("ERROR:", str(error))


if __name__ == "__main__":
    for name, config in ENDPOINTS.items():
        inspect_endpoint(name, config)
        analyze_records(name, config)

from datetime import datetime


def inspect_time_resolution(name, config):
    response = httpx.get(
        config["url"],
        params=config["params"],
        timeout=60.0,
    )
    response.raise_for_status()
    records = response.json()

    print(f"\n--- {name} RESOLUTION CHECK ---")

    if name == "FUELHH":
        counts = Counter(r["settlementDate"] for r in records)
        print("Records by settlement date:", counts)

        periods = sorted(set(r["settlementPeriod"] for r in records))
        print("Settlement periods:", periods)

    timestamps = sorted(set(r["startTime"] for r in records))

    differences = [
        (
            datetime.fromisoformat(
                timestamps[i + 1].replace("Z", "+00:00")
            )
            - datetime.fromisoformat(
                timestamps[i].replace("Z", "+00:00")
            )
        ).total_seconds() / 60
        for i in range(len(timestamps) - 1)
    ]

    print("Unique timestamps:", len(timestamps))
    print("Interval distribution:", Counter(differences))


if __name__ == "__main__":
    for name, config in ENDPOINTS.items():
        inspect_time_resolution(name, config)
