"""API routes for costs, forecasts, anomalies."""
from __future__ import annotations

from functools import lru_cache

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from app.core.config import settings
from app.ml.anomaly import AnomalyDetector
from app.ml.forecaster import ProphetXGBForecaster
from app.models.schemas import (
    AnomalyOut,
    AnomalyResponse,
    CapacityPlanResponse,
    CostPoint,
    CostSummary,
    ForecastPoint,
    ForecastResponse,
    HealthResponse,
    PricingOptimizationResponse,
    RevenueOptimizationResponse,
    ServiceCost,
    UnitEconomicsResponse,
    WhatIfResponse,
)
from app.services.data_loader import CURLoader
from app.services.finops_analytics import (
    capacity_plan,
    pricing_optimization,
    revenue_optimization,
    unit_economics,
    what_if,
)

router = APIRouter()


@lru_cache(maxsize=1)
def _loader() -> CURLoader:
    return CURLoader(settings.CUR_SAMPLE_PATH)


@lru_cache(maxsize=1)
def _data() -> pd.DataFrame:
    return _loader().load()


@router.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(version=settings.VERSION, mlflow_uri=settings.MLFLOW_TRACKING_URI)


@router.get("/costs/summary", response_model=CostSummary)
def cost_summary():
    df = _data()
    if df.empty:
        raise HTTPException(404, "No cost data available")

    total = float(df["cost"].sum())
    start = df["usage_date"].min().strftime("%Y-%m-%d")
    end = df["usage_date"].max().strftime("%Y-%m-%d")
    n_days = (df["usage_date"].max() - df["usage_date"].min()).days + 1

    svc = df.groupby("service")["cost"].sum().sort_values(ascending=False).head(10)
    top = [
        ServiceCost(service=s, cost=float(c), pct_of_total=float(c / total * 100))
        for s, c in svc.items()
    ]
    return CostSummary(
        total_cost=total,
        start_date=start,
        end_date=end,
        daily_avg=total / max(n_days, 1),
        top_services=top,
    )


@router.get("/costs/daily", response_model=list[CostPoint])
def daily_costs(
    start: str | None = Query(None, description="ISO date YYYY-MM-DD"),
    end: str | None = Query(None, description="ISO date YYYY-MM-DD"),
    service: str | None = None,
):
    df = _data()
    if service:
        df = df[df["service"] == service]
    if start:
        df = df[df["usage_date"] >= pd.Timestamp(start)]
    if end:
        df = df[df["usage_date"] <= pd.Timestamp(end)]

    daily = df.groupby("usage_date", as_index=False)["cost"].sum().sort_values("usage_date")
    return [
        CostPoint(date=r["usage_date"].strftime("%Y-%m-%d"), cost=float(r["cost"]))
        for _, r in daily.iterrows()
    ]


@router.get("/costs/by-service", response_model=list[ServiceCost])
def costs_by_service():
    df = _data()
    total = float(df["cost"].sum())
    svc = df.groupby("service")["cost"].sum().sort_values(ascending=False)
    return [
        ServiceCost(service=s, cost=float(c), pct_of_total=float(c / total * 100))
        for s, c in svc.items()
    ]


@router.get("/forecast", response_model=ForecastResponse)
def forecast(horizon: int = Query(30, ge=1, le=180)):
    df = _data()
    daily = (
        df.groupby("usage_date", as_index=False)["cost"]
        .sum()
        .rename(columns={"usage_date": "ds", "cost": "y"})
    )

    if settings.MODEL_PATH.exists():
        model = ProphetXGBForecaster.load(settings.MODEL_PATH)
        model.horizon_days = horizon
    else:
        model = ProphetXGBForecaster(horizon_days=horizon, mlflow_tracking=False)
        model.fit(daily)

    result = model.predict(daily)

    history = [
        CostPoint(date=r["ds"].strftime("%Y-%m-%d"), cost=float(r["y"]))
        for _, r in daily.tail(90).iterrows()
    ]
    forecast_points = [
        ForecastPoint(
            date=r["ds"].strftime("%Y-%m-%d"),
            yhat=float(r["yhat"]),
            yhat_lower=float(r["yhat_lower"]),
            yhat_upper=float(r["yhat_upper"]),
        )
        for _, r in result.forecast.iterrows()
    ]
    return ForecastResponse(
        history=history,
        forecast=forecast_points,
        metrics=result.metrics,
        horizon_days=horizon,
    )


@router.get("/anomalies", response_model=AnomalyResponse)
def anomalies(z_threshold: float = Query(3.0, ge=1.0, le=10.0)):
    df = _data()
    daily = (
        df.groupby("usage_date", as_index=False)["cost"]
        .sum()
        .rename(columns={"usage_date": "ds", "cost": "y"})
    )
    detector = AnomalyDetector(z_threshold=z_threshold)
    found = detector.detect(daily)
    out = [AnomalyOut(**a.__dict__) for a in found]
    return AnomalyResponse(
        anomalies=out,
        total_detected=len(out),
        high_severity_count=sum(1 for a in out if a.severity == "high"),
    )


@router.get("/analytics/unit-economics", response_model=UnitEconomicsResponse)
def unit_economics_route():
    return UnitEconomicsResponse(**unit_economics(_data()))


@router.get("/analytics/pricing-optimization", response_model=PricingOptimizationResponse)
def pricing_optimization_route(
    target_commitment_pct: float = Query(0.85, ge=0.0, le=1.0),
):
    return PricingOptimizationResponse(
        **pricing_optimization(_data(), target_commitment_pct=target_commitment_pct)
    )


@router.get("/analytics/capacity-plan", response_model=CapacityPlanResponse)
def capacity_plan_route(
    forecast_growth_pct: float = Query(0.45, ge=-0.5, le=2.0),
    target_utilization_pct: float = Query(0.72, ge=0.2, le=0.95),
):
    return CapacityPlanResponse(
        **capacity_plan(
            _data(),
            forecast_growth_pct=forecast_growth_pct,
            target_utilization_pct=target_utilization_pct,
        )
    )


@router.get("/analytics/revenue-optimization", response_model=RevenueOptimizationResponse)
def revenue_optimization_route():
    return RevenueOptimizationResponse(**revenue_optimization(_data()))


@router.get("/analytics/what-if", response_model=WhatIfResponse)
def what_if_route(
    service: str = Query(...),
    usage_growth_pct: float = Query(0.20, ge=-0.9, le=3.0),
    price_change_pct: float = Query(0.0, ge=-0.9, le=2.0),
    commitment_coverage_pct: float = Query(0.60, ge=0.0, le=1.0),
):
    try:
        return WhatIfResponse(
            **what_if(
                _data(),
                service=service,
                usage_growth_pct=usage_growth_pct,
                price_change_pct=price_change_pct,
                commitment_coverage_pct=commitment_coverage_pct,
            )
        )
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
