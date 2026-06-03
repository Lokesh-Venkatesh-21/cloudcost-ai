# CloudCost AI: Cloud Pricing, Capacity Planning & FinOps Forecasting Platform

CloudCost AI is an end-to-end cloud economics platform for Data Scientist roles focused on cloud pricing, resource allocation, capacity planning, revenue optimization, forecasting, and AWS/Azure FinOps. It ingests AWS Cost & Usage Report-style billing data, forecasts cloud spend with a Prophet + XGBoost ensemble, flags cost anomalies, models pricing commitments and capacity headroom, tracks experiments in MLflow, and serves the results through a FastAPI backend and React dashboard.

> Built to demonstrate production-grade ML engineering practices relevant to FinOps and cloud-pricing roles.

---

## Project Spec

- **Goal**: Predict cloud spend and detect unusual cost behavior.
- **Primary dataset**: Generated AWS Cost & Usage Report sample (`data/samples/aws_cur_sample.csv`).
- **Optional Kaggle dataset**: [Cloud Budget Dataset](https://www.kaggle.com/datasets/rasikaekanayakadevlk/cloud-budget-dataset), selected because it includes AWS/Azure/GCP cost rows, budgets, anomaly labels, environments, departments, and service dimensions that map naturally to FinOps use cases.
- **Forecasting model**: Prophet baseline plus XGBoost residual correction.
- **Optimization modules**: Unit economics, pricing commitments, resource allocation, capacity risk, revenue margin, and what-if scenarios.
- **Backend**: FastAPI.
- **Frontend**: React + Vite + Recharts.
- **Tracking**: MLflow local file store.

---

## Highlights

- **Hybrid forecaster** — Prophet learns trend + seasonality, XGBoost corrects residuals using engineered calendar and lag features. Forecasts include 95% confidence intervals.
- **Hybrid anomaly detection** — Isolation Forest (unsupervised, multivariate) combined with rolling z-score (interpretable). Severity scoring built in.
- **MLflow tracking** — every training run logs parameters, metrics (MAE, RMSE, MAPE) and the artifact.
- **Cloud pricing optimizer** — estimates service-level savings from reserved instance and savings-plan style commitments.
- **Capacity planning** — forecasts service usage growth, target utilization, required capacity, and headroom risk.
- **Revenue optimization** — tracks revenue, gross margin, budget variance, and low-margin services.
- **What-if simulator** — models cost, usage, margin, and commitment savings under growth scenarios.
- **REST API** — FastAPI with auto-generated OpenAPI docs at `/docs`.
- **React dashboard** — Dashboard, Forecast, Anomalies, and Optimization pages built with Vite + Recharts.
- **Dockerized** — `docker-compose up` brings up backend, frontend, and MLflow server.
- **CI** — GitHub Actions runs backend tests and a Vite production build.

---

## Architecture

```
┌──────────────┐   ┌────────────────────┐   ┌──────────────┐
│ AWS CUR-like │──▶│  Data Loader       │──▶│  Forecasting │──┐
└──────────────┘   │  (pandas)          │   │  Prophet+XGB │  │
                   └────────────────────┘   └──────────────┘  │
                            │                         ┌──────────────┐
                            ├────────────────────────▶│  MLflow      │
                            │                         │  Tracking    │
                            ▼                         └──────────────┘
                   ┌────────────────────┐
                   │ Decision Analytics │
                   │ Pricing/Capacity   │
                   │ Revenue/What-if    │
                   └────────────────────┘
                            │
                            ▼
                   ┌────────────────────────────────────────────────┐
                   │           FastAPI REST API                     │
                   │  costs / forecast / anomalies / analytics      │
                   └────────────────────────────────────────────────┘
                                       │
                                       ▼
                            ┌────────────────────┐
                            │  React Dashboard   │
                            │  Vite + Recharts   │
                            └────────────────────┘
```

---

## Quick Start

### Prerequisites

- Python 3.11
- [`uv`](https://docs.astral.sh/uv/) for backend dependency management
- Node.js 20+ and npm for the React frontend
- Docker and Docker Compose only if you want the containerized path

### 1. Generate sample AWS CUR data

```bash
make install
make data
```

This creates `data/samples/aws_cur_sample.csv` — a realistic two-year AWS Cost & Usage Report-style file with 10 service SKUs, multiple accounts, regions, and intentional cost anomalies.

### 2. Optional: normalize a Kaggle FinOps dataset

Download the Kaggle [Cloud Budget Dataset](https://www.kaggle.com/datasets/rasikaekanayakadevlk/cloud-budget-dataset), place the CSV in `data/raw/`, then run:

```bash
make kaggle-data INPUT=data/raw/cloud_budget_dataset.csv
```

This writes `data/samples/aws_cur_sample.csv` in the same AWS CUR-compatible shape used by the API and training pipeline. By default it keeps AWS rows when the Kaggle file has a `cloud_provider` column.

### 3. Train the forecast model

```bash
make train
```

Outputs the trained ensemble to `backend/app/ml/artifacts/forecaster.joblib` and logs the run to `./mlflow`.

### 4. Run the stack

```bash
# Option A: locally (three terminals)
make run-backend     # http://localhost:8000
make run-frontend    # http://localhost:5173
make run-mlflow      # http://localhost:5000

# Option B: Docker
make data
docker-compose up --build
# Frontend → http://localhost:3000
# Backend  → http://localhost:8000/docs
# MLflow   → http://localhost:5000
```

---

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/health` | Liveness check |
| GET | `/api/v1/costs/summary` | Totals, daily average, top services |
| GET | `/api/v1/costs/daily` | Daily cost series (filterable by date, service) |
| GET | `/api/v1/costs/by-service` | Cost breakdown per service |
| GET | `/api/v1/forecast?horizon=30` | Daily forecast horizon, commonly used for monthly spend projections |
| GET | `/api/v1/anomalies?z_threshold=3.0` | Detected anomalies with severity |
| GET | `/api/v1/analytics/unit-economics` | Cost, usage, revenue, margin, and cost-per-unit by service |
| GET | `/api/v1/analytics/pricing-optimization` | Commitment coverage gaps and estimated savings |
| GET | `/api/v1/analytics/capacity-plan` | Forecast usage, required capacity, headroom, and risk |
| GET | `/api/v1/analytics/revenue-optimization` | Revenue, gross margin, budget variance, and revenue-at-risk |
| GET | `/api/v1/analytics/what-if` | Scenario simulation for growth and commitment coverage |

Interactive docs: `http://localhost:8000/docs`.

---

## ML Approach

### Forecasting (`backend/app/ml/forecaster.py`)

1. Prophet fits trend + weekly + yearly seasonality on daily spend.
2. Residuals are passed to XGBoost with features: day-of-week, day-of-month, month, quarter, weekend flag, month-end flag, lag-{1,7,14,30}, rolling 7/30 means.
3. Final prediction = Prophet baseline + XGBoost residual correction.
4. Confidence intervals come from Prophet and are shifted by the residual correction.

If Prophet's compiled Stan backend is unavailable in a local environment, the app falls back to a lightweight seasonal-trend baseline and still applies the XGBoost residual correction. Environments with a working Prophet backend use Prophet automatically.

Metrics logged to MLflow per run: MAE, RMSE, MAPE.

### Cloud Economics Analytics

- **Unit economics**: service-level cost per usage unit, revenue, margin, and cost share.
- **Pricing optimization**: compares current spend to reserved instance and savings-plan style commitment economics.
- **Capacity planning**: estimates forecast daily usage, required capacity, utilization, and headroom risk.
- **Revenue optimization**: tracks gross margin, budget variance, and revenue-at-risk from low-margin services.
- **What-if simulation**: projects cost, usage, revenue, margin, and commitment savings under growth scenarios.

### Anomaly Detection (`backend/app/ml/anomaly.py`)

Two detectors fire in parallel:
- **Isolation Forest** trained on engineered features (rolling stats, percentage changes).
- **Rolling z-score** over a 30-day window — interpretable and fast.

A point flagged by either is recorded with severity (`low` / `medium` / `high`) based on deviation magnitude.

---

## Project Layout

```
cloudcost-ai/
├── backend/
│   ├── app/
│   │   ├── api/routes.py          # FastAPI endpoints
│   │   ├── core/config.py         # Settings
│   │   ├── ml/
│   │   │   ├── forecaster.py      # Prophet + XGBoost ensemble
│   │   │   └── anomaly.py         # Isolation Forest + z-score
│   │   ├── models/schemas.py      # Pydantic schemas
│   │   ├── services/data_loader.py# CUR parsing
│   │   ├── services/finops_analytics.py
│   │   └── main.py                # FastAPI app
│   ├── tests/                     # pytest suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/                 # Dashboard, Forecast, Anomalies
│   │   ├── components/            # MetricCard, Loading
│   │   ├── services/api.js        # Axios client
│   │   └── App.jsx
│   ├── Dockerfile
│   └── package.json
├── scripts/
│   ├── generate_sample_cur.py     # AWS CUR-compatible synthetic data
│   ├── normalize_kaggle_cloud_budget.py
│   └── train.py                   # End-to-end training pipeline
├── data/raw/                      # Optional Kaggle CSV inputs
├── data/samples/                  # Generated normalized sample lives here
├── mlflow/                        # MLflow tracking store
├── .github/workflows/ci.yml
├── docker-compose.yml
└── Makefile
```

---

## Testing

```bash
make test
```

Covers the data loader, anomaly detector, and core API endpoints.

---

## Tech Stack

| Layer | Tools |
|---|---|
| ML | Prophet, XGBoost, scikit-learn (Isolation Forest), MLflow |
| Backend | FastAPI, Pydantic v2, pandas, uvicorn |
| Frontend | React 18, Vite, Recharts, axios, react-router |
| Infra | Docker, docker-compose, GitHub Actions |
| Data | AWS Cost & Usage Report schema, optional Kaggle Cloud Budget Dataset |
| Decision Science | Cloud pricing, capacity planning, resource allocation, margin optimization |

---

## Roadmap

- Per-service forecasts and budgets
- Slack/email alerts for high-severity anomalies
- Saved budgets vs forecast tracking
- Multi-cloud cost normalization
