# Architecture

## Data Flow

1. **Ingestion** — AWS CUR CSV is loaded via `CURLoader`. Columns are normalized to an internal schema (`usage_date`, `account_id`, `service`, `usage_type`, `usage_amount`, `cost`, `rate`, `region`, `environment`, `team`) plus optional pricing, capacity, and business fields. Optional Kaggle Cloud Budget Dataset exports can be converted into this same CUR-compatible shape with `scripts/normalize_kaggle_cloud_budget.py`.
2. **Aggregation** — daily totals (or per-service / per-region splits) are computed in pandas.
3. **Forecasting** — `ProphetXGBForecaster` is a two-stage model:
   - Stage 1: Prophet on `(ds, y)` learns long-range trend + weekly/yearly seasonality.
   - Stage 2: XGBoost on the residuals captures short-range patterns Prophet smooths over (lag effects, weekday spikes, end-of-month batches).
4. **Anomaly detection** — `AnomalyDetector` runs Isolation Forest on engineered features and a parallel rolling z-score over a 30-day window. Either detector firing flags the day.
5. **Decision analytics** — `finops_analytics.py` computes unit economics, pricing commitment savings, capacity headroom, revenue margin, and what-if scenarios.
6. **Serving** — FastAPI exposes everything as JSON. The React frontend polls the API and renders charts and tables.

## Why Prophet + XGBoost

Prophet alone handles seasonality well but tends to oversmooth abrupt shifts (e.g., end-of-month ETL spikes). XGBoost alone needs heavy feature engineering and is weak on long-horizon extrapolation. Combining them gives:

- Stable long-horizon forecasts from Prophet.
- Sharp short-horizon corrections from XGBoost residual modeling.
- Confidence intervals from Prophet, shifted by the residual correction.

## Why two anomaly detectors

Isolation Forest catches multivariate anomalies (cost is normal but the *pattern* is unusual). Rolling z-score catches obvious univariate spikes and is fully interpretable. Together they reduce both false positives and false negatives.

## Decision Science Layer

The analytics layer is designed around Data Scientist work in cloud economics:

- **Cloud pricing** — compares current spend to reserved instance and savings-plan style alternatives.
- **Resource allocation** — summarizes cost, usage, margin, and cost-per-unit by service.
- **Capacity planning** — estimates forecast usage, required capacity, utilization, headroom, and risk.
- **Revenue optimization** — tracks revenue, gross margin, budget variance, and low-margin services.
- **Scenario modeling** — projects cost, revenue, margin, and commitment savings under usage-growth assumptions.

## MLflow

Every `fit()` call opens a run and logs:
- `horizon_days`, `model`, `n_train_rows` (params)
- `mae`, `rmse`, `mape` (metrics)

Tracking URI defaults to `file:./mlflow` and can be overridden via `MLFLOW_TRACKING_URI`.
