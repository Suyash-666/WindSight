import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware


BASE_DIR = Path(__file__).resolve().parents[1]
ANALYTICS_FILE = BASE_DIR / "data" / "raw" / "analytics.json"

app = FastAPI(
    title="WindSight API",
    description="UK Wind Generation Forecast Analytics",
    version="1.0.0",
)

origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_analytics():
    if not ANALYTICS_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail="Analytics data not available. Run the ingestion and analytics pipeline.",
        )

    try:
        with ANALYTICS_FILE.open(encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to load analytics data.",
        ) from error


@app.get("/")
def root():
    return {
        "name": "WindSight API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "service": "WindSight API",
    }


@app.get("/api/overview")
def overview():
    data = load_analytics()

    return {
        "metadata": data["metadata"],
        "accuracy": data["day_ahead_accuracy"],
    }


@app.get("/api/forecast")
def forecast(
    delivery_date: str | None = Query(
        default=None,
        description="Delivery date in YYYY-MM-DD format",
    ),
    limit: int = Query(default=744, ge=1, le=744),
):
    data = load_analytics()

    records = data["hourly_comparison"]

    if delivery_date:
        records = [
            record for record in records
            if record["start_time"].startswith(delivery_date)
        ]

    return {
        "count": min(len(records), limit),
        "data": records[:limit],
    }


@app.get("/api/accuracy")
def accuracy():
    data = load_analytics()

    return {
        "day_ahead": data["day_ahead_accuracy"],
    }


@app.get("/api/accuracy/lead-time")
def lead_time_accuracy():
    data = load_analytics()

    return {
        "data": data["lead_time_accuracy"],
    }


@app.get("/api/accuracy/daily")
def daily_accuracy():
    data = load_analytics()

    return {
        "data": [
            {
                "date": day,
                **metrics,
            }
            for day, metrics in data["daily_accuracy"].items()
        ],
    }
