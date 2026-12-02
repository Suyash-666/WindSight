# WindSight

**A wind generation forecast accuracy and decision-support dashboard for the UK electricity system.**

WindSight analyses Elexon wind generation forecasts against actual generation for January 2026. It helps users understand forecast error, systematic bias, and how accuracy changes with lead time.

## Problem

Wind generation is variable, making accurate forecasting important for electricity system planning. WindSight compares published forecasts with recorded actual generation to quantify forecast performance.

## Features

- Elexon BMRS actual and forecast data ingestion.
- Data validation and duplicate detection.
- Day-ahead forecast selection using publication timestamps.
- MAE, RMSE, and forecast bias calculations.
- Forecast accuracy analysis by lead time.
- Actual versus forecast dashboard charts.
- Daily accuracy analysis.
- Date filtering and CSV export.
- Docker-based deployment.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Charts | Recharts |
| Backend | Python, FastAPI |
| Data processing | Pandas, NumPy |
| Data source | Elexon BMRS API |
| Testing | Pytest |
| Deployment | Docker, Docker Compose |
| Web server | Nginx |

## Architecture

Elexon BMRS API → Data Ingestion → Validation → Analytics → FastAPI → React Dashboard

## Data Sources

WindSight uses two datasets from the Elexon BMRS API:

| Dataset | Purpose | Fields |
|---|---|---|
| FUELHH | Actual wind generation | `startTime`, `generation`, `fuelType` |
| WINDFOR | Wind generation forecasts | `startTime`, `publishTime`, `generation` |

Actual generation is filtered to `fuelType=WIND`.

The analysis covers January 1–31, 2026.

### Data Resolution

- Actual generation is provided at 30-minute resolution.
- Two half-hourly actual values are averaged to obtain hourly generation.
- Forecast data is analysed at hourly resolution.
- Forecast publication timestamps are retained to reconstruct forecast availability.

## Forecast Selection Methodology

For each delivery hour, WindSight selects the latest forecast whose `publishTime` is at or before the configured day-ahead decision cutoff.

The current pilot configuration uses **09:00 UK time on the day before delivery**.

This is a configurable analytical assumption, not a claim that 09:00 is an official market deadline.

Using `publishTime` prevents look-ahead bias. A forecast published after the decision cutoff must not be used to evaluate what was available at that decision time.

Timestamps are interpreted using the `Europe/London` timezone for decision-time selection.

## Forecast Accuracy Metrics

- **MAE (Mean Absolute Error):** Average absolute difference between forecast and actual generation.
- **RMSE (Root Mean Squared Error):** Gives greater weight to larger forecast errors.
- **Bias:** Average forecast minus actual generation. Positive bias indicates over-forecasting; negative bias indicates under-forecasting.

### January 2026 Results

| Metric | Result |
|---|---:|
| Matched hourly intervals | 744 |
| Average actual generation | 11,580.74 MW |
| Average selected forecast | 13,432.64 MW |
| MAE | 2,142.12 MW |
| RMSE | 2,611.70 MW |
| Bias | +1,851.90 MW |

The positive bias indicates that selected day-ahead forecasts were, on average, higher than recorded actual wind generation during this analysis period.

### Lead-Time Analysis

Forecast vintages are grouped by the time between publication and delivery:

- 0–12 hours
- 12–24 hours
- 24–36 hours
- 36–48 hours
- 48+ hours

MAE, RMSE, and bias are calculated for each bucket. Forecasts published after delivery are excluded.

## Scope and Limitations

- The project analyses wind generation forecasts and actual wind generation only.
- It does not include electricity demand data.
- It does not calculate residual demand, actual procurement requirements, or a complete system imbalance position.
- Forecast error can inform operational awareness, but it is not a direct measurement of procurement need.
- The 09:00 UK decision cutoff is a configurable pilot assumption.
- Results apply to January 2026 and should not be assumed to represent future forecast performance.


## Run with Docker

Requires Docker Desktop and Docker Compose.

Start: `docker compose up --build`

Dashboard: http://localhost:8080

API docs: http://localhost:8000/docs

Health check: http://localhost:8000/api/health

Stop: `docker compose down`

## Run Locally

### Backend

From the project root:

`cd backend`

`python -m venv .venv`

`source .venv/Scripts/activate`

`pip install -r requirements.txt`

`uvicorn app.main:app --reload`

### Frontend

Open a second terminal:

`cd frontend`

`npm install`

`echo "VITE_API_URL=http://localhost:8000" > .env`

`npm run dev`

Frontend: http://localhost:5173

Backend: http://localhost:8000

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API root |
| GET | `/api/health` | Health check |
| GET | `/api/overview` | Dashboard overview and headline metrics |
| GET | `/api/forecast` | Forecast and actual comparison records |
| GET | `/api/accuracy` | Day-ahead accuracy metrics |
| GET | `/api/accuracy/lead-time` | Accuracy by forecast lead time |
| GET | `/api/accuracy/daily` | Daily accuracy metrics |

Interactive API documentation: http://localhost:8000/docs

## Project Structure

```text
WindSight/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── schemas/
│   │   └── services/
│   │       ├── ingestion.py
│   │       ├── validation.py
│   │       └── analytics.py
│   ├── data/raw/
│   │   ├── actuals.json
│   │   ├── forecasts.json
│   │   └── analytics.json
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
└── README.md
```

## Testing

Run the backend tests from the backend directory:

`python -m pytest tests/ -v`

The analytics test suite covers hourly aggregation, metric calculations, forecast cutoff selection, empty datasets, bias direction, and latest eligible forecast selection.

## AI Usage Disclosure

AI tools were used as development assistance during the project for understanding requirements, planning the application structure, debugging, implementation guidance, and documentation support.

Data ingestion, validation, forecast selection methodology, analytics calculations, API integration, and application behaviour were tested during development. The developer remains responsible for reviewing and validating the final implementation and results.

## Live Deployment

- **Frontend Dashboard:** https://wind-sight-zeta.vercel.app/
- **Backend API:** https://windsight-api-0q4n.onrender.com
- **API Documentation:** https://windsight-api-0q4n.onrender.com/docs
- **Backend Health Check:** https://windsight-api-0q4n.onrender.com/api/health

## Future Improvements

- Add automated scheduled data ingestion.
- Support configurable decision cutoffs from the dashboard.
- Include additional months for seasonal and trend analysis.
- Add forecast error distribution and uncertainty visualisations.
- Integrate demand data in a future version to support broader system-level analysis.
- Add automated deployment and monitoring.

---

**WindSight — Making wind forecast performance easier to understand.**
